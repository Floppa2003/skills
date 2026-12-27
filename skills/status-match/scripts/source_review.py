#!/usr/bin/env python3
"""Prioritize public sources, prepare a blind reading and reconcile two extractions."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

from route_audit import field, require, review, url
from search_plan import card_type, funding_type


def read(path):
    with path.open(encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if line.strip():
                row = json.loads(line)
                require(isinstance(row, dict), f"{path}:{i}: нужен объект JSON")
                yield row


def emit(data):
    print(json.dumps(data, ensure_ascii=False))


def normalize(s):
    return " ".join(re.findall(r"\w+", s.casefold().replace("_", " ")))


def score(link, doc, inputs):
    host = urlsplit(link).hostname
    raw = "\n".join([unquote(link), *doc["titles"], *doc["previews"], doc["text"]])
    text = " " + normalize(raw) + " "
    kinds = doc["kinds"]
    signals = []
    title = "\n".join([unquote(link), *doc["titles"]])
    funding = card_type(title)
    brand = tier = site = issuer = other_card = False
    for item in inputs:
        domain = item.get("site", "").split("/")[0].lower()
        on_site = bool(domain and (host == domain or host.endswith("." + domain)))
        site |= on_site
        names = [item["name"], *item.get("aliases", [])]
        if item.get("bank") and f' {normalize(item["bank"])} ' in text:
            issuer = True
        matched = any(f" {normalize(n)} " in text for n in names)
        if item.get("kind") == "card" and funding and (matched or on_site):
            wanted = funding_type(item)
            if wanted and wanted != funding:
                other_card = True
                continue
        if matched:
            brand = True
            tier |= bool(item.get("tier") and f' {normalize(item["tier"])} ' in text)
    primary = doc["primary"] or site
    table = ("table" in kinds or bool(re.search(
        r"матриц|таблиц|eligibility table|matching tiers|conversion chart|matrix|"
        r"tier comparison|match chart|tier mapping", raw, re.I))
        or bool(re.search(r"\t|\|", doc["text"]))
        or any(line.count("|") >= 2 for line in doc["previews"]))
    partner = ("partner" in kinds or bool(re.search(
        r"партн[её]р|partner|co.brand|alliance|collaborat", title, re.I)))
    terms = "terms" in kinds or bool(re.search(
        r"\b(terms|faq|conditions|eligibility|rules|pdf)\b|правила|условия", raw, re.I))
    offer = bool(re.search(
        r"status.?match|tier.?match|upgrade|gift|complimentary|fast.?track|обмен|повыс|подар", raw, re.I))
    for label, active in (("primary", primary), ("brand", brand), ("tier", tier),
                          ("issuer", issuer), ("other_card", other_card),
                          ("table", table), ("partner", partner), ("terms", terms), ("offer", offer)):
        if active:
            signals.append(label)
    explicit = bool(kinds & {"table", "partner"})
    repeat = table or partner or doc["repeat"]
    if kinds == {"other"} and not doc["repeat"]:
        repeat = False
    points = (5 * primary + 3 * brand + issuer + 2 * tier + 5 * table + 4 * partner
              + 2 * terms + 3 * offer + 4 * explicit + 6 * doc["repeat"])
    if other_card and not brand and not doc["repeat"]:
        priority = 2
    elif explicit or doc["repeat"] or (primary and (repeat or offer or terms)):
        priority = 1
    elif repeat or primary or (brand and (offer or tier or terms)):
        priority = 2
    else:
        priority = 3
    return dict(url=link, priority=priority, score=points, signals=signals, repeat=repeat)


def queue(args):
    if args.action == "rank" and args.workers is not None:
        require(args.workers >= 2, "для независимого чтения нужны минимум два исполнителя")
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    by_url = defaultdict(lambda: dict(titles=set(), previews=set(), kinds=set(), text="",
                                      primary=False, repeat=False))
    for row in plan["queries"]:
        if row["status"] == "found":
            by_url[url(row["url"])]
    for row in read(args.candidates):
        for hit in row.get("results", [row] if "url" in row else []):
            doc = by_url[url(hit["url"])]
            for key in ("primary", "repeat"):
                require(type(hit.get(key, False)) is bool, f"{key} должен быть true или false")
                doc[key] |= hit.get(key, False)
            if hit.get("kind"):
                require(hit["kind"] in ("table", "partner", "terms", "other"), "неизвестный kind")
                doc["kinds"].add(hit["kind"])
            doc["titles"].add(hit.get("title", ""))
            doc["previews"].add(hit.get("preview", ""))
            if hit.get("text"):
                require(isinstance(hit["text"], str), "text должен быть строкой")
                require(not doc["text"] or doc["text"] == hit["text"],
                        f"объедините разные версии текста {hit['url']}")
                doc["text"] = hit["text"]
    ranked = [score(link, doc, plan["inputs"]) for link, doc in by_url.items()]
    order = sorted(ranked, key=lambda x: (x["priority"], -x["score"], x["url"]))
    for index, row in enumerate(order):
        body = by_url[row["url"]]["text"]
        if args.action == "rank":
            if args.workers:
                row["worker"] = 1 + index % args.workers
                if row["repeat"]:
                    row["reviewer"] = 1 + (index + 1) % args.workers
            emit(dict(row, captured=bool(body.strip())))
        elif row["repeat"]:
            emit({"url": row["url"], "text": body})


def unique(path):
    docs = {}
    for doc in read(path):
        link = url(doc["url"])
        require(link not in docs, f"повтор ссылки в {path}")
        docs[link] = doc
    return docs


def collect(path, packet, pending, label):
    docs = unique(path)
    entries = set()
    for link, source in packet.items():
        doc = docs.get(link)
        if not doc:
            pending.append([label, link, "нет разбора"])
            continue
        if not source["text"].strip():
            pending.append([label, link, "нет исходного текста"])
            continue
        require(doc.get("text", source["text"]) == source["text"], f"изменён текст {link}")
        if "irrelevant" not in doc:
            doc["text"] = source["text"]
        audit = dict(irrelevant={}, issues={}, reviewed_lines=0, skipped_lines=0, unreviewed=[])
        review(doc, audit, defaultdict(lambda: defaultdict(set)), 0, True)
        if audit["unreviewed"] or audit["issues"]:
            pending.append([label, link, doc.get("issue") or
                            [x["line"] for x in audit["unreviewed"]]])
        for ids, start, end, kind, note in doc.get("routes", []):
            entries.add((link, field(start), field(end), kind, field(note)))
    return entries


def compare(args):
    require(not args.first.samefile(args.second), "нужны два отдельных разбора")
    packet = unique(args.packet)
    require(packet and all(set(d) == {"url", "text"} and isinstance(d["text"], str)
                           for d in packet.values()), "нужен непустой пакет с url и text")
    pending = []
    first = collect(args.first, packet, pending, "first")
    second = collect(args.second, packet, pending, "second")
    combined = first | second
    decisions = set()
    if args.decisions:
        require(args.final, "для решений нужен --final")
        for doc in read(args.decisions):
            key = tuple(doc["entry"])
            field(doc["reason"])
            require(key in combined and key not in decisions, "неизвестное или повторное решение")
            decisions.add(key)
    if args.final:
        final = collect(args.final, packet, pending, "final")
        require(not decisions & final, "сохранённый переход помечен как отклонённый")
        unresolved = combined - final - decisions
    else:
        unresolved = first ^ second
    emit(dict(pages=len(packet), common=len(first & second), first_only=sorted(first - second),
              second_only=sorted(second - first), unresolved=sorted(unresolved), pending=pending))
    return int(bool(unresolved or pending))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("rank", "packet"):
        command = sub.add_parser(name)
        if name == "rank":
            command.add_argument("--workers", type=int, help="распределить чтение между N агентами")
        command.add_argument("plan", type=Path)
        command.add_argument("candidates", type=Path)
    command = sub.add_parser("compare")
    for name in ("packet", "first", "second"):
        command.add_argument(name, type=Path)
    command.add_argument("--final", type=Path)
    command.add_argument("--decisions", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "compare":
            return compare(args)
        queue(args)
    except (ValueError, KeyError, TypeError, OSError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
