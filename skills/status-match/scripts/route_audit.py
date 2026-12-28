#!/usr/bin/env python3
"""Find unreviewed sources and lines, render a route list and check the final Markdown."""
import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

KINDS = {"rule": "Правило", "case": "Опыт", "gift": "Подарок",
         "conditional": "Условно", "past": "История", "excluded": "Исключено"}
SIGNAL = re.compile(
    r"→|->|⇒|⇄|↔|\||\t|\b(?:from|to|tier|level|status|match|upgrade|gift|gifted|"
    r"complimentary|fast.track|challenge|eligible|equivalent|enrol|enroll|receive|qualify|"
    r"silver|gold|platinum|diamond|elite|vip|premium|partner|benefits?)\b|"
    r"статус|уров(?:ень|н)|дарит|дарен|подар|другу|бесплатн|обмен|повыш|повыс|"
    r"партн[её]р|присво|привилег|серебр|золот|платин", re.I)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def field(x):
    require(isinstance(x, str) and x.strip() and len(x.splitlines()) == 1, "нужна непустая строка")
    return " ".join(x.split())


def url(value):
    link = urlsplit(field(value))
    require(link.scheme in ("https", "http") and link.hostname and link.username is None
            and not re.search(r'[\s<>]', value), "нужна публичная ссылка")
    return value


def line_ids(numbers, lines):
    require(isinstance(numbers, list) and numbers and all(
        type(n) is int and 1 <= n <= len(lines) and lines[n - 1].strip() for n in numbers),
        "укажите непустые строки источника, нумерация с 1")
    return set(numbers)


def review(doc, out, routes, context, all_lines):
    link = url(doc["url"])
    require(not set(doc) - {"url", "text", "routes", "skip", "issue", "irrelevant"},
            "неизвестное поле источника")
    if "irrelevant" in doc:
        require(len(doc) == 2, "для нерелевантной ссылки оставьте только url и irrelevant")
        out["irrelevant"][link] = field(doc["irrelevant"])
        return
    if "issue" in doc:
        out["issues"][link] = field(doc["issue"])
    body = doc.get("text", "")
    require(isinstance(body, str) and (body.strip() or "issue" in doc), "нет текста или причины")
    lines = body.splitlines()
    covered, skipped = set(), set()
    for numbers, start, end, kind, note in doc.get("routes", []):
        require(kind in KINDS, f"неизвестный тип {kind}")
        ids = line_ids(numbers, lines)
        covered.update(ids)
        key = (field(start), field(end), kind, field(note))
        routes[key][link].update(ids)
    for numbers, reason in doc.get("skip", []):
        field(reason)
        ids = line_ids(numbers, lines)
        require(not ids & (covered | skipped), "строка уже разобрана")
        skipped.update(ids)
    out["reviewed_lines"] += len(covered)
    out["skipped_lines"] += len(skipped)
    heading = ""
    for n, line in enumerate(lines, 1):
        if line.lstrip().startswith("#"):
            heading = line.strip()
        if n in covered or n in skipped or not line.strip():
            continue
        if not (all_lines or SIGNAL.search(line) or line.lstrip().startswith(("* ", "- ", "•"))):
            continue
        item = {"url": link, "line": n, "text": line}
        if context:
            item["heading"] = heading
            item["nearby"] = lines[max(0, n - 1 - context):n + context]
        out["unreviewed"].append(item)


def md(value):
    return re.sub(r"([\\\[\]*_|<>])", r"\\\1", value)


def render(key, sources):
    start, end, kind, note = key
    links = " ".join(f"[{i}](<{link}>)" for i, link in enumerate(sources, 1))
    return f"- {md(start)} → {md(end)} · {KINDS[kind]} · {md(note)} {links}"


# Screens, rules and tables often split a match across consecutive lines.
EVIDENCE = re.compile(
    r"status[ -]?match|tier[ -]?match|equivalen|fast[ -]?track|complimentary|"
    r"upgrade|gift|become|will be matched|^(?:#+ )?(?:From|To)\s+【|→|⇒|\t|\|.*\||обмен|сопостав|"
    r"повы[сш]|присво|дарит|подар|получите|соответств", re.I)


def line_key(s):
    return " ".join(re.sub(r"^L\d+(?:@P\d+)?:\s*", "", s.strip()).split())


def opened_gaps(path, docs, inputs):
    """Check all snapshots against the actual evidence retained for each URL."""
    gaps = defaultdict(list)
    tiers = {x["tier"].casefold() for x in inputs if len(x.get("tier", "")) >= 3}
    token = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(tiers))) + r")(?!\w)", re.I) if tiers else None
    kept = {link: {line_key(line) for line in doc.get("text", "").splitlines()}
            for link, doc in docs.items()}
    seen = defaultdict(set)
    captured = False
    with path.open(encoding="utf-8") as f:
        for record, raw in enumerate(f, 1):
            if not raw.strip():
                continue
            row = json.loads(raw)
            captured = True
            link = url(row["url"])
            text = row.get("text", row.get("response"))
            require(isinstance(text, str), f"{path}:{record}: нужен text")
            if "irrelevant" in docs.get(link, {}):
                continue
            if link not in docs:
                gaps[link]  # Even a failed open needs a disposition.
            lines = text.splitlines()
            for n, line in enumerate(lines, 1):
                key = line_key(line)
                if not key or key in kept.get(link, ()) or key in seen[link]:
                    continue
                match = EVIDENCE.search(key) or (token and token.search(key))
                if not match and not row.get("section"):
                    continue
                seen[link].add(key)
                gaps[link].append(dict(record=record, line=n, text=line,
                                       nearby=lines[max(0, n-3):n+2]))
    require(captured, "пустой журнал открытий")
    return dict(gaps)


def entry_key(value):
    require(isinstance(value, list) and len(value) == 5, "нужна запись [URL, откуда, куда, тип, условия]")
    link, start, end, kind, note = value
    require(kind in KINDS, f"неизвестный тип {kind}")
    return url(link), field(start), field(end), kind, field(note)


def entries(doc):
    for numbers, *route in doc.get("routes", []):
        yield entry_key([doc["url"], *route])


def decisions(path, candidates, final):
    resolved = set()
    with path.open(encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if not line.strip():
                continue
            doc = json.loads(line)
            key = entry_key(doc["entry"])
            field(doc["reason"])
            require(key in candidates and key not in final and key not in resolved,
                    f"{path}:{i}: неизвестное, сохранённое или повторное решение")
            if "maps_to" in doc:
                target = entry_key(doc["maps_to"])
                require(target in final and target[0] == key[0] and "reject" not in doc,
                        "нужна сохранённая запись того же источника без reject")
            else:
                require(doc.get("reject") is True, "укажите maps_to или reject")
            resolved.add(key)
    return resolved


def receipt(agent, path):
    return dict(agent=field(agent), file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def reading_key(doc):
    # Ordering of rows, line references and whitespace cannot turn a copy into a new reading.
    routes = sorted(set(entries(doc)))
    skips = sorted({(tuple(sorted(set(ids))), field(why)) for ids, why in doc.get("skip", [])})
    return (tuple(routes), () if routes else tuple(skips))


def independence(work, packet, required, sides=None):
    """Check declared runtime identities and per-page returns. The caller verifies the runtime log."""
    path = work / "readers.json"
    manifest = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    coordinator = manifest.get("coordinator")
    agents = {field(a["agent_name"]) for a in manifest.get("agents", [])}
    if coordinator:
        coordinator = field(coordinator)
        if coordinator.startswith("/"):
            agents = {a for a in agents if a.rpartition("/")[0] == coordinator and a.rsplit("/", 1)[-1]}
        agents.add(coordinator)
    errors, files = [], []
    evidence = defaultdict(set)
    owners = {}
    if not coordinator:
        errors.append("нет идентификатора координатора")
    for record in manifest.get("readings", []):
        name, actor = field(record["file"]), field(record["agent"])
        require(name == Path(name).name and name.endswith(".jsonl"), "нужен файл JSONL рядом с планом")
        source = work / name
        require(not source.is_symlink(), "для разбора нужен обычный файл")
        if not source.is_file():
            errors.append(f"{name}: нет файла разбора")
            continue
        files.append(source)
        if actor not in agents or not coordinator:
            errors.append(f"{name}: исполнитель отсутствует в списке среды")
            continue
        digest = receipt(actor, source)["sha256"]
        if digest != record.get("sha256"):
            errors.append(f"{name}: контрольная сумма не совпала")
            continue
        if owners.setdefault(digest, actor) != actor:
            errors.append(f"{name}: один файл приписан разным исполнителям")
            continue
        with source.open(encoding="utf-8") as f:
            for raw in f:
                if not raw.strip():
                    continue
                doc = json.loads(raw)
                link = url(doc["url"])
                if link not in packet or doc.get("text") != packet[link]["text"]:
                    continue
                if not (doc.get("routes") or doc.get("skip")):
                    continue
                check = dict(irrelevant={}, issues={}, reviewed_lines=0, skipped_lines=0, unreviewed=[])
                review(doc, check, defaultdict(lambda: defaultdict(set)), 0, False)
                evidence[link].add((actor, reading_key(doc)))
    matched, gaps = {}, {}
    for link in sorted(required):
        records = evidence[link]
        if sides:
            left, right = (reading_key(side.get(link, {})) for side in sides)
            records = {(who, key) for who, key in records if key in (left, right)}
        actors = sorted({who for who, key in records})
        if link not in packet:
            gaps[link] = "нет общего снимка"
        elif len(actors) < 2:
            gaps[link] = "нет двух разных исполнителей с разбором одного снимка"
        elif len({key for _, key in records}) < 2:
            gaps[link] = "одинаковая разметка, проверьте происхождение"
        else:
            matched[link] = actors
    return dict(matched=matched, gaps=gaps, errors=errors), files


def check_readers(work, exhaustive, out, expected):
    packet, required = {}, set()
    for name in ("packet.jsonl", "ranked.jsonl"):
        path = work / name
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as f:
            for raw in f:
                if not raw.strip():
                    continue
                row = json.loads(raw)
                link = url(row["url"])
                if name == "packet.jsonl":
                    require(link not in packet and set(row) == {"url", "text"} and row["text"].strip(),
                            "в пакете нужны уникальные URL и непустые снимки")
                    packet[link] = row
                    required.add(link)
                elif row.get("repeat") and row.get("captured"):
                    required.add(link)
    if not exhaustive and not required and not (work / "readers.json").exists():
        return []
    result, files = independence(work, packet, required)
    if exhaustive and not required and not (work / "ranked.jsonl").exists():
        result["errors"].append("нет пакета или очереди для проверки независимого чтения")
    out["independence"] = result
    expected.update(required)
    return files


def reconcile(args, final, out, expected, readings):
    """Include every returned finding, even outside the repeat-reading packet."""
    work = args.plan.parent
    state = work / "assignments.json"
    candidates = set()
    if state.exists():
        log = json.loads(state.read_text(encoding="utf-8"))
        out["active"] = sorted(log.get("active", {}))
        expected.update(out["active"])
        out["legacy_batches"] = []
        for batch in log["history"]:
            if "returned" not in batch:
                continue
            links = set(batch["returned"])
            expected.update(links)
            if "entries" not in batch:
                out["legacy_batches"].append([batch["worker"], batch["batch"]])
                continue
            for value in batch["entries"]:
                entry = entry_key(value)
                require(entry[0] in links, "запись вне возвращённой порции")
                candidates.add(entry)
    readings += [work / name for name in ("first.jsonl", "second.jsonl") if (work / name).exists()]
    for path in dict.fromkeys(readings + args.reading):
        with path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    doc = json.loads(line)
                    expected.add(url(doc["url"]))
                    candidates.update(entries(doc))
    path = args.decisions or work / "decisions.jsonl"
    resolved = decisions(path, candidates, final) if args.decisions or path.exists() else set()
    out["resolved"] = len(resolved)
    out["unresolved"] = sorted(candidates - final - resolved)
    pending = defaultdict(dict)
    for link, start, end, kind, note in out["unresolved"]:
        pending[start, end, kind, note][link] = None
    return pending


def audit(args):
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    queries = plan["queries"]
    expected = {url(q["url"]) for q in queries if q["status"] == "found"}
    if args.urls:
        expected.update(url(u.strip()) for u in args.urls.read_text(encoding="utf-8").splitlines()
                        if u.strip())
    out = dict(unread=[], issues={}, irrelevant={}, unreviewed=[], missing=[],
               reviewed_lines=0, skipped_lines=0, sources=0, routes=0,
               unfinished_queries=[q["id"] for q in queries if q["status"] in ("pending", "blocked")])
    seen = {}
    routes = defaultdict(lambda: defaultdict(set))
    with args.sources.open(encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                doc = json.loads(line)
                link = url(doc["url"])
                require(link not in seen, "повтор URL, объедините разборы")
                seen[link] = doc
                review(doc, out, routes, args.context, args.all_lines)
            except (KeyError, ValueError, TypeError) as exc:
                raise ValueError(f"{args.sources}:{i}: {exc}") from exc
    opened = args.opened or args.plan.with_name("opens.jsonl")
    if args.opened or opened.exists():
        out["evidence_gaps"] = opened_gaps(opened, seen, plan.get("inputs", []))
        expected.update(out["evidence_gaps"])
    elif plan.get("mode") == "exhaustive":
        out["no_capture_log"] = True
    final = {entry for doc in seen.values() for entry in entries(doc)}
    readings = check_readers(args.plan.parent, plan.get("mode") == "exhaustive", out, expected)
    pending = reconcile(args, final, out, expected, readings)
    out.update(pending_routes=len(pending), sources=len(seen), routes=len(routes), unread=sorted(expected - seen.keys()))
    records = {render(k, refs): refs for k, refs in routes.items()}
    require(len(records) == len(routes), "неоднозначная запись переходов")
    for key, refs in pending.items():
        row = render(key, refs).replace("- ", "- **Требует проверки** · ", 1)
        require(row not in records, "неоднозначная запись переходов")
        records[row] = refs
    out["total_routes"] = len(records)
    if args.answer:
        actual = {line.strip() for line in args.answer.read_text(encoding="utf-8").splitlines()}
        out["missing"] = [s for s in records if s not in actual]
        out["stale"] = sorted(s for s in actual if s.startswith("- ") and " → " in s
                              and re.search(r"\[\d+\]\(<https?://", s) and s not in records)
    if args.render:
        for index, row in enumerate(records):
            if index == len(routes):
                print("\n### Несогласованные переходы\n")
            print(row)
    else:
        print(json.dumps(out, ensure_ascii=False))
    checks = out.get("independence", {})
    incomplete = bool(checks.get("errors") or checks.get("gaps"))
    return int(incomplete or any(out.get(k) for k in ("unresolved", "active", "legacy_batches",
                                        "evidence_gaps", "no_capture_log", "unread", "issues", "unreviewed", "missing", "stale",
                                        "unfinished_queries")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("sources", type=Path, help="разборы источников в JSONL")
    parser.add_argument("--reading", type=Path, action="append", default=[], help="дополнительный разбор JSONL")
    parser.add_argument("--decisions", type=Path, help="решения, по умолчанию decisions.jsonl у плана")
    parser.add_argument("--opened", type=Path, help="исходные снимки, по умолчанию opens.jsonl у плана")
    parser.add_argument("--urls", type=Path, help="дополнительные URL по одному на строку")
    parser.add_argument("--all-lines", action="store_true", help="проверить каждую непустую строку")
    parser.add_argument("--context", type=int, default=1, help="соседние строки для разбора")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--render", action="store_true", help="вывести список переходов в Markdown")
    mode.add_argument("--answer", type=Path, help="сверить со списком в готовом ответе")
    args = parser.parse_args()
    try:
        require(args.context >= 0, "контекст должен быть неотрицательным")
        return audit(args)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
