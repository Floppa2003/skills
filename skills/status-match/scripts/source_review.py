#!/usr/bin/env python3
"""Prioritize public sources, prepare a blind reading and reconcile two extractions."""
import argparse
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

from route_audit import EVIDENCE, field, opened_gaps, require, review, url
from search_plan import card_type, funding_type, save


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
    by_url = defaultdict(lambda: dict(titles=set(), previews=set(), kinds=set(), text="", sections=[],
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
                if hit["text"].strip() and hit["text"] not in doc["sections"]:
                    doc["sections"].append(hit["text"])
                    doc["text"] = "\n".join(doc["sections"])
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
        elif row["repeat"] and body.strip():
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


def identity(name):
    """Only typography. Keep numbers, plus signs, direction and recipient."""
    name = unicodedata.normalize("NFC", field(name)).casefold()
    return re.sub("[‐‑–—]", "-", name.replace("’", "'").replace("‘", "'"))


def groups(entries, aliases):
    result = defaultdict(set)
    for link, start, end, kind, note in entries:
        a, b = (aliases.get(identity(value), identity(value)) for value in (start, end))
        result[link, a, b].add((kind, note))
    return result


def compare_pairs(first, second, aliases):
    left, right = groups(first, aliases), groups(second, aliases)
    shared = left.keys() & right.keys()
    check = []
    for key in sorted(shared):
        if left[key] != right[key]:
            check.append(dict(pair=key, first=sorted(left[key]), second=sorted(right[key])))
    return dict(common_pairs=len(shared), first_only_pairs=sorted(left.keys() - shared),
                second_only_pairs=sorted(right.keys() - shared), check_terms=check)


def action_strength(item, tiers, rules):
    window = " ".join(item["nearby"]).casefold().replace("’", "'")
    exact = any(t in window for t in tiers)
    action = bool(re.search(r"become|eligible|match|upgrade|gift|complimentary|"
                            r"access to|получ|статус|подар|обмен|повыш|→", window))
    matrix = bool(re.search(r"\|.*\||\t|⇒|→|\bfrom\b.*\bto\b", window))
    return 4 * (exact and action) + 2 * rules + matrix + bool(EVIDENCE.search(item["text"]))


def release(args, state):
    active = state.setdefault("active", {})
    batches = state.setdefault("batches", {})
    history = state.setdefault("history", [])
    for worker, number, filename in args.returned:
        links = {u for u, owner in active.items() if owner == worker}
        require(links and str(batches.get(worker, 0)) == number, "неактивный исполнитель или номер порции")
        results = unique(Path(filename))
        require(results.keys() == links, "файл должен содержать только и все адреса этой порции")
        for doc in results.values():
            audit = dict(irrelevant={}, issues={}, reviewed_lines=0, skipped_lines=0, unreviewed=[])
            review(doc, audit, defaultdict(lambda: defaultdict(set)), 0, True)
            require(any(doc.get(k) for k in ("routes", "skip", "irrelevant", "issue")),
                    "верните разбор или причину пропуска для каждого URL")
        history.append(dict(worker=worker, batch=int(number), returned=sorted(links)))
        for link in links:
            del active[link]
        batches.pop(worker, None)
    for worker, reason in args.stopped:
        links = [u for u, owner in active.items() if owner == worker]
        require(links and worker not in args.free, "остановить можно только занятого исполнителя")
        history.append(dict(worker=worker, batch=batches.pop(worker, 0), stopped=field(reason), requeued=links))
        for link in links:
            del active[link]
    for worker in args.free:
        require(worker not in active.values(),
                f"{worker} занят, дождитесь результата и укажите --returned {worker} {batches.get(worker, 0)} ФАЙЛ")


def dispatch(args):
    """One coordinator. Refresh only the slots explicitly reported free."""
    work = args.plan.parent
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    ranked = unique(args.ranked)
    sources = work / "sources.jsonl"
    docs = unique(sources) if sources.exists() else {}
    state = work / "assignments.json"
    old = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {}
    require(args.free or args.returned or args.stopped, "нужны --free, --returned или --stopped")
    release(args, old)
    if not args.free:
        save(state, old)
        return
    active, attempts = old["active"], old.setdefault("attempts", {})
    opened = work / "opens.jsonl"
    gaps = opened_gaps(opened, docs, plan["inputs"]) if opened.exists() else {}
    require(args.batch > 0 and len(set(args.free)) == len(args.free), "проверьте batch и free")
    tiers = {t.casefold().replace("’", "'") for x in plan["inputs"]
             for t in [x.get("tier", "")] if len(t) >= 3}
    tasks = []
    candidates = set(ranked) | set(gaps) | set(docs)
    candidates.update(url(q["url"]) for q in plan["queries"] if q["status"] == "found")
    urls = work / "urls.txt"
    if urls.exists():
        candidates.update(url(u.strip()) for u in urls.read_text().splitlines() if u.strip())
    for link in candidates:
        meta = ranked.get(link, {})
        doc = docs.get(link)
        if doc:
            audit = dict(irrelevant={}, issues={}, reviewed_lines=0, skipped_lines=0, unreviewed=[])
            review(doc, audit, defaultdict(lambda: defaultdict(set)), 0, True)
            if link not in gaps and not audit["issues"] and not audit["unreviewed"]:
                continue
        if link in active:
            continue
        saved = gaps.get(link, [])
        priority = meta.get("priority", 2)
        rules = ("terms" in meta.get("signals", []) or
                 bool(re.search(r"\.pdf|/rules|/terms|/faq", link, re.I)))
        scored = sorted(((action_strength(item, tiers, rules), item) for item in saved),
                        key=lambda pair: -pair[0])
        value = scored[0][0] if scored else 0
        stage = 0 if value >= 4 else 1 if saved or doc or priority == 1 else 2
        # Rotate unfinished tasks behind fresh ones. Keep their attempt history.
        rank = (stage + 2 * attempts.get(link, 0), attempts.get(link, 0), -value, priority, -meta.get("score", 0), link)
        tasks.append((rank,
                      dict(url=link, priority=priority, gaps=len(saved),
                           sample=[item for _, item in scored[:2]], repeat=meta.get("repeat", False),
                           lines=[x["line"] for x in audit["unreviewed"]] if doc else [],
                           issue=doc.get("issue") if doc else None)))
    generation = old.get("sequence", 0) + 1
    selected = []
    for i, (_, task) in enumerate(sorted(tasks)[:args.batch * len(args.free)]):
        link = task["url"]
        task["worker"] = active[link] = args.free[i % len(args.free)]
        task["batch"] = old["batches"][task["worker"]] = generation
        attempts[link] = attempts.get(link, 0) + 1
        selected.append(task)
    if selected:
        old["sequence"] = generation
    save(state, old)
    for task in selected:
        emit(task)


def compare(args):
    require(not args.first.samefile(args.second), "нужны два отдельных разбора")
    packet = unique(args.packet)
    require(packet and all(set(d) == {"url", "text"} and isinstance(d["text"], str)
                           for d in packet.values()), "нужен непустой пакет с url и text")
    pending = []
    first = collect(args.first, packet, pending, "first")
    second = collect(args.second, packet, pending, "second")
    aliases = {}
    if args.aliases:
        for record in read(args.aliases):
            name, target = identity(record["alias"]), identity(record["canonical"])
            require(name not in aliases and name != target, "дублирующий псевдоним")
            aliases[name] = target
        require(not aliases.keys() & set(aliases.values()), "укажите итоговое имя без цепочек")
    comparison = compare_pairs(first, second, aliases)
    combined = first | second
    decisions = set()
    if args.final:
        final = collect(args.final, packet, pending, "final")
        kept = groups(final, aliases)
    if args.decisions:
        require(args.final, "для решений нужен --final")
        for doc in read(args.decisions):
            key = tuple(doc["entry"])
            field(doc["reason"])
            require(key in combined and key not in decisions, "неизвестное или повторное решение")
            pair = next(iter(groups([key], aliases)))
            if pair not in kept:
                if "maps_to" in doc:
                    replacement = tuple(doc["maps_to"])
                    require(replacement in final and replacement[0] == key[0],
                            "нужна сохранённая запись того же источника")
                else:
                    require(doc.get("reject") is True, "для потерянной пары нужны maps_to или reject")
            decisions.add(key)
    if args.final:
        require(not decisions & final, "сохранённый переход помечен как отклонённый")
        unresolved = combined - final - decisions
    else:
        unresolved = first ^ second
    emit(dict(**comparison, pages=len(packet), common=len(first & second), first_only=sorted(first - second),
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
    command = sub.add_parser("dispatch")
    command.add_argument("plan", type=Path)
    command.add_argument("ranked", type=Path)
    command.add_argument("--free", nargs="+", default=[])
    command.add_argument("--returned", nargs=3, action="append", default=[], metavar=("NAME", "BATCH", "FILE"))
    command.add_argument("--stopped", nargs=2, action="append", default=[], metavar=("NAME", "REASON"))
    command.add_argument("--batch", type=int, default=5)
    command = sub.add_parser("compare")
    command.add_argument("--aliases", type=Path)
    for name in ("packet", "first", "second"):
        command.add_argument(name, type=Path)
    command.add_argument("--final", type=Path)
    command.add_argument("--decisions", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "compare":
            return compare(args)
        if args.action == "dispatch":
            dispatch(args)
        else:
            queue(args)
    except (ValueError, KeyError, TypeError, OSError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
