#!/usr/bin/env python3
"""План веб-поиска и учёт результатов. Сеть не используется."""
import argparse
import json
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

FIELDS = {"kind", "name", "tier", "site", "bank", "market", "lang", "aliases", "terms", "card_type"}
KINDS = {"card", "package", "status"}
MODES = ("normal", "exhaustive")
RESULTS = ("pending", "found", "empty", "blocked")


def public(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("ожидается непустая строка")
    value = " ".join(value.split())
    if re.search(r'[@"/?&=]|(?:\d[ -]*){7}', value):
        raise ValueError("используйте только публичные названия без номеров, адресов и ссылок")
    return value


def card_type(name):
    debit = re.search(r"\b(debit\b|дебетов)", name, re.I)
    credit = re.search(r"\b(credit[ -]?cards?\b|кредитн\w* карт|кредитка\b)", name, re.I)
    if bool(debit) != bool(credit):
        return "debit" if debit else "credit"
    return None


def funding_type(item):
    return item.get("card_type") or card_type(item["name"]) or card_type(" ".join(item.get("terms", [])))


def validate(item):
    if not isinstance(item, dict) or set(item) - FIELDS or item.get("kind") not in KINDS:
        raise ValueError("проверьте kind и названия полей")
    if "name" not in item:
        raise ValueError("нужно название name")
    if "card_type" in item and (item["kind"] != "card" or item["card_type"] not in ("credit", "debit")):
        raise ValueError("card_type допускает debit или credit только для карты")
    for key, value in item.items():
        if key in ("terms", "aliases"):
            if not isinstance(value, list):
                raise ValueError(f"{key} должен быть списком")
            item[key] = [public(v) for v in value]
        elif key == "site":
            if not isinstance(value, str) or not re.fullmatch(r"[\w.-]+\.[a-zA-Z]{2,}(?:/[\w.-]+)*/?", value):
                raise ValueError("site — домен с необязательным путём страны, без https://")
        else:
            item[key] = public(value)


def searches(item, full):
    """Меньшее число означает более высокий приоритет."""
    kind, name = item["kind"], item["name"]
    base = f'"{name}"'
    tier = item.get("tier")
    label = f'{base} "{tier}"' if tier else base
    site = "site:" + item["site"] + " " if item.get("site") else ""
    market = item.get("market", "")
    bank = item.get("bank", "")
    lang = item.get("lang", "").lower()
    ru = lang.startswith("ru") or (not lang and (
        market.casefold() in {"ru", "russia", "россия", "рф"} or
        bool(re.search("[а-яё]", name + bank, re.I))))
    if kind == "card":
        funding = funding_type(item)
        if funding and not card_type(name):
            label += " " + ({"credit": "кредитная карта", "debit": "дебетовая карта"}[funding] if ru else funding + " card")
        yield 1, f'{site}{label} {market} "complimentary membership"'
        if bank:
            yield 1, f'"{bank}" {label} benefits {market}'
        yield 1, f'site:statusmatch.com {label} "card"'
        if full:
            yield 2, f'{site}{label} {market} hotel elite upgrade'
            if funding == "debit":
                yield 2, f'{site}{label} ' + ("статусные мили" if ru else "airline status miles")
            else:
                yield 2, f'{label} "credit card match" airline rewards'
            yield 2, f'{label} {market} car rental status'
            rewards = "travel rewards debit card" if funding == "debit" else "travel rewards credit card"
            yield 3, f'{label} "{rewards}" filetype:pdf'
    elif kind == "package":
        issuer = f'"{bank}" ' if bank and bank.casefold() not in name.casefold() else ""
        local = " статус карты лояльности" if ru else " loyalty status benefits"
        partners = " партнёры привилегии" if ru else " partner memberships"
        yield 1, site + label + local
        yield 1, issuer + label + partners
        if full:
            yield 2, site + label + (" магазины повысим статус" if ru else " shopping loyalty upgrade")
            yield 2, label + (" отели прокат статус" if ru else " hotel car rental status")
            yield 2, issuer + label + (" уровень в подарок" if ru else " complimentary elite tier")
            yield 2, label + (" статус за бонусы" if ru else " redeem points for status")
            yield 3, issuer + label + (" правила партнёров" if ru else " partner terms") + " filetype:pdf"
            if bank:
                yield 2, f'"{bank}"' + (" кобрендовые карты статусные мили" if ru else " co-branded cards elite credit")
            for alias in item.get("aliases", []):
                yield 2, issuer + f'"{alias}"' + local
    else:
        yield 1 if tier else 2, f'{label} "status match"'
        yield 2, f'{site}{base} ' + ("привилегии партнёры" if ru else "membership partners")
        if full:
            yield 1, f'site:statusmatcher.com/report "From" {label}'
            yield 2, f'{base} "car rental" status benefits'
            yield 2, f'{label} ' + ("подарить статус другу" if ru else "gift status benefits")
            yield 3, f'{base} "status match" filetype:pdf'
            yield 3, f'{label} airline hotel loyalty partners'
    if full:
        for alias in item.get("aliases", []):
            yield 2, f'"{alias}" status match partners'
        for term in item.get("terms", []):
            yield 2, f"{base} {term}"
        if ru:
            yield 2, f'{label} обмен статусов повышение'
            yield 3, f'site:t.me {base} статус'


def add(state, items, mode):
    if mode == "normal" and state["mode"] == "exhaustive":
        raise ValueError("для сокращённого поиска создайте новый план")
    upgrade = mode == "exhaustive" and state["mode"] == "normal"
    state["mode"] = mode or state["mode"]
    for item in items:
        validate(item)
        if item not in state["inputs"]:
            state["inputs"].append(item)
    rows = state["queries"]
    index = {row["query"].casefold(): row for row in rows}
    for item in state["inputs"] if upgrade else items:
        source = " · ".join(item[k] for k in ("name", "tier", "card_type", "bank", "market") if k in item)
        for priority, query in searches(item, state["mode"] == "exhaustive"):
            query = " ".join(query.split())
            key = query.casefold()
            if key not in index:
                row = dict(id=len(rows) + 1, priority=priority, query=query, sources=[], status="pending")
                rows.append(row)
                index[key] = row
            row = index[key]
            row["priority"] = min(priority, row["priority"])
            if source not in row["sources"]:
                row["sources"].append(source)


def record(state, results):
    rows = state["queries"]
    follow_up = []
    seen = set()
    for result in results:
        if not isinstance(result, list) or len(result) not in (4, 5):
            raise ValueError("нужны [id, статус, ссылка, комментарий]")
        num, status, url, note = result[:4]
        if len(result) == 5:
            if status != "found" or not isinstance(result[4], list):
                raise ValueError("список новых статусов допустим только для found")
            follow_up.extend(result[4])
        if type(num) is not int or not 1 <= num <= len(rows) or num in seen:
            raise ValueError("неизвестный или повторный id")
        seen.add(num)
        if status not in RESULTS[1:] or not isinstance(url, str) or not isinstance(note, str):
            raise ValueError("допустимы found, empty, blocked и строки для ссылки и комментария")
        if (status == "found" and not url) or (status != "empty" and not note.strip()):
            raise ValueError("для found нужны ссылка и результат, для blocked — причина")
        if url:
            link = urlsplit(url)
            if link.scheme not in ("http", "https") or not link.hostname or link.username is not None or re.search(r"\s", url):
                raise ValueError("укажите публичный URL")
        rows[num - 1].update(status=status, url=url, note=note.strip())
    if follow_up:
        add(state, follow_up, None)


def save(path, state):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as f:
        try:
            json.dump(state, f, ensure_ascii=False, indent=2)
            f.close()
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)


def report(rows):
    counts = Counter(r["status"] for r in rows)
    return {s: counts[s] for s in RESULTS}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("add", help="массив оснований из stdin").add_argument("--mode", choices=MODES)
    sub.add_parser("record", help="массив результатов из stdin")
    nxt = sub.add_parser("next", help="следующая порция в порядке приоритета")
    nxt.add_argument("--limit", type=int, default=10)
    nxt.add_argument("--blocked", action="store_true")
    sub.add_parser("check", help="код 1 при непроверенных запросах или блокировках")
    args = parser.parse_args()
    path = args.plan.resolve()
    try:
        if Path(__file__).resolve().parents[1] in path.parents:
            raise ValueError("храните план вне папки скилла")
        if args.action == "add" and not path.exists():
            state = {"mode": "normal", "inputs": [], "queries": []}
        else:
            state = json.loads(path.read_text(encoding="utf-8"))
        if state["mode"] not in MODES or not isinstance(state["inputs"], list):
            raise ValueError("неверный формат плана")
        rows = state["queries"]
        if not isinstance(rows, list) or any(row["status"] not in RESULTS or row["id"] != i
                                             for i, row in enumerate(rows, 1)):
            raise ValueError("проверьте номера и состояния запросов")
        if args.action in ("add", "record"):
            data = json.load(sys.stdin)
            if not isinstance(data, list) or not data:
                raise ValueError("в stdin нужен непустой массив JSON")
            if args.action == "add":
                add(state, data, args.mode)
            else:
                record(state, data)
            save(path, state)
        out = dict(mode=state["mode"], total=len(rows), **report(rows))
        if args.action == "next":
            if args.limit < 1:
                raise ValueError("лимит должен быть положительным")
            status = "blocked" if args.blocked else "pending"
            selected = sorted((r for r in rows if r["status"] == status), key=lambda r: r["priority"])
            out = [{"id": r["id"], "query": r["query"]} for r in selected[:args.limit]]
        if args.action == "check":
            names = sorted({s for row in rows for s in row["sources"]})
            out["by_source"] = {s: report(r for r in rows if s in r["sources"]) for s in names}
        print(json.dumps(out, ensure_ascii=False))
        return int(args.action == "check" and (out["pending"] + out["blocked"] > 0))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.exit(main())
