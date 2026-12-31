"""
fx.py — Курсове на ЕЦБ и превръщане на цени в евро.

ЕЦБ публикува всеки работен ден около 16:00 CET колко единици от всяка
валута струва 1 €. Ключовите числа в доклада се превръщат тук, в кода;
за цените в текста курсовете се подават на модела в промпта.
"""

import logging
import xml.etree.ElementTree as ET

import requests

logger = logging.getLogger(__name__)

ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
NS = {"e": "http://www.ecb.int/vocabulary/2002-08-01/eurofxref"}

# Как моделът може да напише валутата → код по ISO
ALIASES = {
    "$": "USD", "US$": "USD", "USD": "USD", "ДОЛАРА": "USD",
    "CNY": "CNY", "RMB": "CNY", "¥": "CNY", "ЮАНА": "CNY", "YUAN": "CNY",
    "£": "GBP", "GBP": "GBP", "JPY": "JPY", "PLN": "PLN", "INR": "INR",
    "CZK": "CZK", "RON": "RON", "TRY": "TRY", "AUD": "AUD", "CAD": "CAD",
    "BRL": "BRL", "KRW": "KRW", "€": "EUR", "EUR": "EUR", "ЕВРО": "EUR",
}


def parse_ecb(xml_text: str) -> dict:
    """{'date': '2026-12-28', 'rates': {'USD': 1.0677, 'CNY': 7.132, ...}}"""
    root = ET.fromstring(xml_text)
    day = root.find(".//e:Cube[@time]", NS)
    if day is None:
        raise ValueError("няма дата в XML-а на ЕЦБ")
    rates = {c.get("currency"): float(c.get("rate")) for c in day.findall("e:Cube", NS)}
    return {"date": day.get("time"), "rates": rates}


def fetch_ecb_rates(timeout: int = 20) -> dict | None:
    """Днешните курсове на ЕЦБ или None (тогава докладът пак тръгва, само без евро в кода)."""
    try:
        resp = requests.get(ECB_URL, timeout=timeout)
        resp.raise_for_status()
        fx = parse_ecb(resp.text)
        logger.info(f"   Курсове ЕЦБ към {fx['date']}: 1 € = {fx['rates'].get('USD')} USD = "
                    f"{fx['rates'].get('CNY')} CNY")
        return fx
    except Exception as e:
        logger.warning(f"⚠️  Курсовете на ЕЦБ не се изтеглиха ({e}) — евро само там, където моделът ги даде")
        return None


def currency_code(cur: str | None) -> str | None:
    if not cur:
        return None
    return ALIASES.get(str(cur).strip().upper(), str(cur).strip().upper() or None)


def to_eur(amount: float, currency: str | None, fx: dict | None) -> float | None:
    code = currency_code(currency)
    if amount is None or not code:
        return None
    if code == "EUR":
        return float(amount)
    rate = (fx or {}).get("rates", {}).get(code)
    return float(amount) / rate if rate else None


def fmt_eur(value: float) -> str:
    """1661.4 → „1 661“; 12.34 → „12,34“; 0.9 → „0,90“ (български запис)."""
    if abs(value) >= 100:
        s = f"{round(value):,}".replace(",", " ")
    else:
        s = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    return s


def eur_label(amount, currency, unit, fx, amount_max=None) -> str:
    """„≈ 1 661 €/т“ или „≈ 280–328 €/т“; празно, ако не може или е вече в евро."""
    if currency_code(currency) == "EUR":
        return ""
    lo = to_eur(amount, currency, fx)
    if lo is None:
        return ""
    hi = to_eur(amount_max, currency, fx) if amount_max not in (None, "") else None
    num = fmt_eur(lo) + (f"–{fmt_eur(hi)}" if hi is not None else "")
    u = f"/{unit.lstrip('/')}" if unit else ""
    return f"≈ {num} €{u}"


def rates_line(fx: dict | None) -> str:
    if not fx:
        return ""
    r = fx["rates"]
    parts = [(f"{r[c]:.4f}" if r[c] < 10 else f"{r[c]:.2f}").replace(".", ",") + f" {c}"
             for c in ("USD", "CNY", "GBP", "JPY", "PLN") if c in r]
    return f"Курсове ЕЦБ към {fx['date']}: 1 € = " + " = ".join(parts)
