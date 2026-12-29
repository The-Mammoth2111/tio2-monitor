"""
render.py — Имейлът с доклада от Claude API.

Чете се на телефон: една колона, без таблици, кратки блокове.
Само прости тагове с inline стил — Gmail, Outlook и Thunderbird ги показват еднакво.
"""

from html import escape

from fx import eur_label, rates_line

STARS = {5: "🔴", 4: "🟠", 3: "🟡", 2: "⚪", 1: "⚪"}

WRAP = ("font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;font-size:15px;"
        "line-height:1.5;color:#1f2937;max-width:640px;margin:0 auto;padding:12px")
H2 = "font-size:20px;margin:0 0 4px;color:#111827"
H3 = "font-size:16px;margin:22px 0 8px;padding-top:14px;border-top:1px solid #e5e7eb;color:#1F3864"
MUTED = "color:#6b7280;font-size:13px"
LINK = "color:#1d4ed8"


def _e(v) -> str:
    return escape(str(v or ""), quote=True)


def _link(url: str, text: str) -> str:
    if not url.startswith(("http://", "https://")):
        return _e(text)
    return f'<a href="{_e(url)}" style="{LINK}">{_e(text)}</a>'


def render_report(report: dict, period_label: str, problems: list[str] | None = None,
                  drive_url: str = "", history_url: str = "") -> str:
    out = [f'<div style="{WRAP}">',
           f'<h2 style="{H2}">🔬 TiO₂ Monitor</h2>',
           f'<p style="{MUTED};margin:0 0 14px">{_e(period_label)}</p>']

    if report.get("headline"):
        out.append(f'<p style="font-size:16px;margin:0 0 10px"><b>{_e(report["headline"])}</b></p>')
    if report.get("summary"):
        out.append(f'<p style="margin:0 0 6px">{_e(report["summary"])}</p>')

    if report.get("key_numbers"):
        out.append(f'<h3 style="{H3}">Ключови числа</h3><ul style="padding-left:18px;margin:0">')
        for n in report["key_numbers"]:
            change = f' <span style="{MUTED}">({_e(n["change"])})</span>' if n.get("change") else ""
            name = _link(n.get("url", ""), n["name"]) if n.get("url") else _e(n["name"])
            eur = eur_label(n.get("amount"), n.get("currency"), n.get("unit"), report.get("fx"),
                            n.get("amount_max"))
            eur_html = f' <b style="color:#065f46">{_e(eur)}</b>' if eur else ""
            out.append(f'<li style="margin-bottom:4px">{name}: <b>{_e(n["value"])}</b>{eur_html}{change}</li>')
        out.append("</ul>")

    for sec in report.get("sections", []):
        out.append(f'<h3 style="{H3}">{_e(sec["title"])}</h3>')
        for it in sec["items"]:
            meta = " · ".join(x for x in (it.get("company") if it.get("company") != "ОБЩИ" else "",
                                          it.get("date"), it.get("source")) if x)
            out.append(
                '<p style="margin:0 0 12px">'
                f'{STARS.get(it["importance"], "⚪")} <b>{_e(it["title"])}</b><br>'
                f'{_e(it["detail"])}<br>'
                f'<span style="{MUTED}">{_e(meta)}</span> · {_link(it["url"], "източник")}'
                '</p>')

    if report.get("takeaway"):
        out.append(f'<h3 style="{H3}">Извод за Петрекс</h3><p style="margin:0">{_e(report["takeaway"])}</p>')

    if problems:
        out.append(f'<h3 style="{H3}">⚠️ Какво не стана</h3><ul style="padding-left:18px;margin:0">')
        out += [f"<li>{_e(p)}</li>" for p in problems]
        out.append("</ul>")

    links = []
    if drive_url:
        links.append(_link(drive_url, "доклад в Drive"))
    if history_url:
        links.append(_link(history_url, "История (Sheets)"))
    u = report.get("usage", {})
    fx_note = rates_line(report.get("fx"))
    footer = (f'🔴 5 · 🟠 4 · 🟡 3 — важност за Петрекс<br>'
              + (f'{_e(fx_note)}<br>' if fx_note else '')
              + f'Claude API ({_e(report.get("model", ""))}) · {u.get("searches", 0)} търсения'
              + (" · " + " · ".join(links) if links else ""))
    out.append(f'<p style="{MUTED};margin-top:24px;border-top:1px solid #e5e7eb;padding-top:10px">{footer}</p>')
    out.append("</div>")
    return "<!DOCTYPE html><html><head><meta charset=\"utf-8\">" \
           "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"></head><body style=\"margin:0\">" \
           + "\n".join(out) + "</body></html>"


def render_failure(period_label: str, reason: str) -> str:
    return (f'<div style="{WRAP}"><h2 style="{H2}">⚠️ TiO₂ Monitor не успя</h2>'
            f'<p style="{MUTED}">{_e(period_label)}</p>'
            f'<p>Докладът тази седмица не е направен: <b>{_e(reason)}</b></p>'
            '<p>Подробностите са в лога на пускането в GitHub (Actions → TiO2 Monitor).</p></div>')
