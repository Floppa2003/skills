#!/usr/bin/env python3
"""Построить или проверить указатель программ из sources.csv и categories.json."""

import argparse
import csv
import json
import re
from collections import defaultdict
from datetime import date
from itertools import groupby
from pathlib import Path
from urllib.parse import urlsplit

REFS = Path(__file__).resolve().parents[1] / "references"
CSV = REFS / "sources.csv"
INDEX = REFS / "index.md"
CATEGORIES = REFS / "categories.json"
FIELDS = "id programs kind source lang published basis topic finding limits url related_url event as_of".split()


def ranges(lines):
    parts = []
    for _, group in groupby(enumerate(lines), key=lambda pair: pair[1] - pair[0]):
        run = [number for _, number in group]
        parts.append(str(run[0]) if len(run) == 1 else f"{run[0]}–{run[-1]}")
    return ", ".join(parts) or "—"


def card_patterns(categories):
    """Сначала ищем длинные названия, чтобы World Elite не считалась ещё и World."""
    by_network = defaultdict(dict)
    if not categories.get("Категории банковских карт"):
        raise SystemExit("categories.json — нет раздела с категориями банковских карт")
    for tag in categories["Категории банковских карт"]:
        network, _, tier = tag.partition(" ")
        if not network or not tier:
            raise SystemExit(f"categories.json — укажите платёжную систему и категорию карты для {tag!r}")
        by_network[network][tier.casefold()] = tag
    for network, tiers in by_network.items():
        names = "|".join(map(re.escape, sorted(tiers, key=len, reverse=True)))
        brand = re.escape(network.casefold())
        # В «Best Western Rewards Visa Signature» категория следует за Visa.
        full = re.compile(rf"\b(?:{brand} ({names})|({names}) {brand}(?! (?:{names})\b))\b")
        separator = r"(?:, *| */ *| (?:и|или|and|or) )"
        more = re.compile(rf"{separator}({names})\b")
        # Условие может начинаться с перечня карт, а результат — тоже называться Gold.
        # Разбираем «Standard, Gold и Business/Corporate дают Gold» только до глагола.
        group = rf"(?:{names})(?:{separator}(?:{names}))*\b"
        short = re.compile(
            rf"\bдля ({group})"
            rf"|(?:^|[.;:] |, (?:а )?)({group})(?= (?:да[её]т|дают|предусмотрен\w*|[—–→]))"
        )
        yield network, tiers, full, more, short, re.compile(rf"\b(?:{names})\b")


def validate_cards(row, tags, patterns):
    required = set()
    networks = {network for network, *_ in patterns if network in tags}
    for field in ("topic", "finding", "limits"):
        text = " ".join(row[field].split()).casefold()
        for network, tiers, full, more, short, tier_name in patterns:
            # В карточных предложениях встречается и просто World Elite.
            if network in networks:
                required.update(tiers[t] for t in tier_name.findall(text) if " " in t)
            if networks == {network}:
                for group in short.finditer(text):
                    names = tier_name.findall(group[1] or group[2])
                    # «Для Gold и Platinum» может относиться к гостям отеля.
                    if group[1] and set(names) <= {"gold", "platinum", "titanium"}:
                        continue
                    if len(names) > 1 or names[0] in ("signature", "infinite"):
                        required.update(tiers[t] for t in names)
            for match in full.finditer(text):
                required.add(network)
                required.add(tiers[match[1] or match[2]])
                if match[1]:
                    end = match.end()
                    while extra := more.match(text, end):
                        required.add(tiers[extra[1]])
                        end = extra.end()
    missing = required.difference(tags)
    if missing:
        raise ValueError("в programs отсутствуют метки " + ", ".join(sorted(missing)))


def validate(row, seen, patterns):
    key = row["id"]
    if not key or any(c.isspace() for c in key) or key in seen:
        raise ValueError("пустой, некорректный или повторный id")
    for field in ("kind", "source", "basis", "topic"):
        if not row[field].strip():
            raise ValueError(f"не заполнено поле {field}")
    if row["basis"] != "Указатель" and not row["finding"].strip():
        raise ValueError("нужна находка или отметка «Указатель»")
    tags = row["programs"].split("|")
    if len(set(tags)) != len(tags) or any(
        not tag or tag != tag.strip() or "`" in tag or "://" in tag for tag in tags
    ):
        raise ValueError("проверьте теги programs")
    validate_cards(row, tags, patterns)
    try:
        if date.fromisoformat(row["as_of"]).isoformat() != row["as_of"]:
            raise ValueError
    except ValueError:
        raise ValueError("нужна дата as_of в формате ГГГГ-ММ-ДД") from None
    for field in ("url", "related_url"):
        url = row[field]
        if field == "related_url" and not url:
            continue
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None or any(c.isspace() for c in url):
            raise ValueError(f"в поле {field} нужна ссылка HTTPS")
    seen.add(key)
    return tags


def source_key(row):
    # Для площадок с несколькими сообществами одного домена недостаточно.
    parsed = urlsplit(row["url"])
    host = parsed.hostname.removeprefix("www.")
    path = parsed.path.strip("/").casefold()
    if host == "t.me":
        return host, path.removeprefix("s/").split("/")[0]
    if host == "reddit.com" and path.startswith("r/"):
        return host, path.split("/")[1]
    if host == "threads.com":
        return host, path.split("/")[0]
    # Архивы публикаций нескольких каналов могут жить на одном сайте.
    return host, row["source"].split(" · ")[0].casefold() if row["kind"] == "Telegram" else ""


def source_priority(item):
    _, row = item
    return (row["basis"] in ("Архив", "Ненадёжно"),
            row["programs"].split("|")[0] != "Поиск", row["basis"] == "Указатель")


def catalog_lines(sources):
    sections = {
        "Справочники": "Базы обменов и подборки",
        "Форумы": "Форумы",
        "Reddit": "Reddit",
        "Telegram": "Telegram",
        "Блоги и СМИ": "Блоги и СМИ",
        "Другие": "Другие источники",
    }
    groups = defaultdict(list)
    for entries in sources.values():
        # Предпочитаем общую подборку, затем отдельный отчёт с проверяемой ссылкой.
        _, row = min(entries, key=source_priority)
        kind = row["kind"] if row["kind"] in sections else "Другие"
        label = row["source"] if kind == "Другие" else row["source"].split(" · ")[0]
        label = label.replace("[", "(").replace("]", ")")
        url = row["url"].replace(">", "%3E").replace("|", "%7C")
        languages = sorted({r["lang"] for _, r in entries if r["lang"]})
        by_basis = defaultdict(list)
        for n, r in entries:
            basis = r["basis"] if r["basis"] in ("Архив", "Ненадёжно") else ""
            by_basis[basis].append(n)
        topics = list(dict.fromkeys(r["topic"] for n, r in entries if n in by_basis[""]))
        if row["programs"].split("|")[0] == "Поиск":
            topic = row["topic"]
        elif len(topics) > 2:
            topic = ", ".join(sorted({tag for _, r in entries for tag in r["programs"].split("|")
                                      if tag != "Поиск"}, key=str.casefold))
        else:
            topic = " · ".join(topics) or row["topic"]
        refs = [f"{basis.lower()} {ranges(by_basis[basis])}".strip()
                for basis in ("", "Архив", "Ненадёжно") if by_basis[basis]]
        cells = [f"[{label}](<{url}>)", ", ".join(languages) or "—", topic, " · ".join(refs)]
        groups[kind].append((label.casefold(), "| " + " | ".join(c.replace("|", " / ") for c in cells) + " |"))

    yield ""
    yield "## Поиск"
    yield ""
    yield " · ".join(f"[{title}](#{title.lower().replace(' ', '-')}) ({len(groups[kind])})"
                     for kind, title in sections.items() if groups[kind])
    yield ""
    yield ("Ссылки ведут к подборкам или отдельным публикациям. В последнем столбце указаны "
           "строки со всеми материалами площадки в [базе](sources.csv). "
           "Правила самих программ собраны [выше](#программы-и-партнёры).")
    yield ""
    yield ("[Поиск по стране и языку](evidence.md#поиск-по-стране-и-языку) охватывает и правила программ, "
           "и отзывы. Язык публикации сам по себе не определяет, кому доступна акция.")
    for kind, title in sections.items():
        if groups[kind]:
            yield ""
            yield f"### {title}"
            yield ""
            yield "| Площадка | Язык | Что искать | Строки в базе |"
            yield "| --- | --- | --- | --- |"
            for _, line in sorted(groups[kind]):
                yield line


def render():
    categories = json.loads(CATEGORIES.read_text(encoding="utf-8"))
    patterns = list(card_patterns(categories))
    programs = defaultdict(lambda: ([], []))
    discovery = defaultdict(list)
    seen = set()
    with CSV.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            if next(reader, None) != FIELDS:
                raise ValueError("неверный заголовок")
            for line, values in enumerate(reader, 2):
                if reader.line_num != line or len(values) != len(FIELDS):
                    raise ValueError("нужна одна строка с полным набором столбцов")
                row = dict(zip(FIELDS, values))
                tags = validate(row, seen, patterns)
                if row["kind"] != "Программы" or "Поиск" in tags:
                    discovery[source_key(row)].append((line, row))
                programs[tags[0]][0].append(line)
                for tag in tags[1:]:
                    programs[tag][1].append(line)
        except (ValueError, csv.Error) as exc:
            raise SystemExit(f"sources.csv, строка {reader.line_num or 1} — {exc}") from exc
    if not seen:
        raise SystemExit("В базе нет записей")
    programs.pop("Поиск", None)
    assigned = set()
    for title, tags in categories.items():
        if not title.strip() or not isinstance(tags, list) or not tags:
            raise SystemExit(f"categories.json — проверьте раздел {title!r}")
        for tag in tags:
            if tag in assigned:
                raise SystemExit(f"categories.json — повторная категория для {tag}")
            if tag not in programs:
                raise SystemExit(f"categories.json — в sources.csv нет метки {tag}")
            assigned.add(tag)
    missing = programs.keys() - assigned
    if missing:
        raise SystemExit("Добавьте в categories.json метки " + ", ".join(sorted(missing)))

    output = [
        "<!-- Generated by scripts/index_sources.py from sources.csv and categories.json. -->", "",
        "# Указатель программ", "",
        f"[База источников](sources.csv) · Записей — {len(seen)}.",
        "", "## Программы и партнёры", "",
    ]
    for title, tags in categories.items():
        anchor = title.lower().replace(" ", "-")
        output.append(f"- [{title}](#{anchor}) ({len(tags)})")
    if discovery:
        output.append("- [Где искать предложения и отзывы](#поиск)")
    output.extend([
        "", "В таблицах указаны номера строк в [базе источников](sources.csv). "
        "Например, у отеля можно найти как правила его программы, "
        "так и предложения банков и авиакомпаний, где он упоминается.",
    ])
    for title, tags in categories.items():
        output.extend(["", f"### {title}", ""])
        if all(not programs[tag][0] for tag in tags):
            output.extend(["| Название | Строки в базе |", "| --- | --- |"])
            for tag in sorted(tags, key=str.casefold):
                output.append(f"| `{tag}` | {ranges(programs[tag][1])} |")
            continue
        output.extend(["| Программа или партнёр | Основная тема | Другие упоминания |",
                       "| --- | --- | --- |"])
        for tag in sorted(tags, key=str.casefold):
            main, related = programs[tag]
            output.append(f"| `{tag}` | {ranges(main)} | {ranges(related)} |")
    if discovery:
        output.extend(catalog_lines(discovery))
    return "\n".join(output) + "\n"


def find_sources(terms, lang):
    terms = [term.casefold() for term in terms]
    with CSV.open(encoding="utf-8", newline="") as stream:
        for line, row in enumerate(csv.DictReader(stream), 2):
            if lang and lang.upper() not in row["lang"].upper().replace(" ", "").split("/"):
                continue
            text = " ".join(row[k] for k in ("source", "programs", "topic", "finding", "limits")).casefold()
            if terms and not any(term in text for term in terms):
                continue
            print(line, row["lang"] or "—", row["basis"], row["source"], row["topic"], row["url"], sep="\t")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="проверить указатель без записи")
    parser.add_argument("--find", nargs="+", help="найти любое из указанных названий или частей слов")
    parser.add_argument("--lang", help="ограничить поиск языком материала")
    args = parser.parse_args()
    if args.find or args.lang is not None:
        if args.check:
            parser.error("запускайте поиск и проверку указателя по отдельности")
        find_sources(args.find or [], args.lang)
        raise SystemExit
    content = render()
    if args.check:
        if not INDEX.is_file() or INDEX.read_text(encoding="utf-8") != content:
            raise SystemExit("Обновите references/index.md запуском index_sources.py без --check")
    else:
        INDEX.write_text(content, encoding="utf-8")
