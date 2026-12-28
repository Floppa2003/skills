#!/usr/bin/env python3
"""Подсказки для веб-поиска по массиву публичных названий из stdin."""
import argparse
import json
import re
import sys

FIELDS = {"kind", "name", "tier", "site", "bank", "market", "lang", "aliases", "terms", "card_type"}
KINDS = {"card", "package", "status"}
MODES = ("normal", "exhaustive")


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
    if not isinstance(item, dict) or set(item) - FIELDS or not isinstance(item.get("kind"), str) or item["kind"] not in KINDS:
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=MODES, default="normal")
    args = parser.parse_args()
    suggestions = {}
    try:
        items = json.load(sys.stdin)
        if not isinstance(items, list) or not items:
            raise ValueError("ожидается непустой массив JSON")
        for item in items:
            validate(item)
            for priority, query in searches(item, args.mode == "exhaustive"):
                query = " ".join(query.split())
                key = query.casefold()
                if key not in suggestions or priority < suggestions[key][0]:
                    suggestions[key] = (priority, query)
    except ValueError as exc:
        parser.error(str(exc))
    for _, query in sorted(suggestions.values(), key=lambda pair: pair[0]):
        print(query)


if __name__ == "__main__":
    main()
