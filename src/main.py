"""
main.py — Седмичният TiO₂ доклад през Claude API.

  1. Claude търси новините в уеб (web_search) по обхвата от config/companies.json
     и връща доклада като JSON (research.py).
  2. Кодът проверява JSON-а и рендерира имейл за телефон (render.py).
  3. По желание: Google Sheets (История + Архив) и Drive — само ако има
     GOOGLE_CREDENTIALS_JSON.
  4. Изпраща имейла през Gmail.

Ако докладът не може да се направи, до първия получател отива кратко
писмо „не успя“ и пускането в GitHub излиза червено.

Пробен режим (DRY_RUN=1): прави доклада (трябва ANTHROPIC_API_KEY), записва
report.html и не праща нищо и не пише никъде.
"""

import json
import logging
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(__file__))

from email_report import parse_recipients, report_stats, send_email
from render import render_failure, render_report
from research import ResearchError, report_to_articles, run_research

ROOT = os.path.join(os.path.dirname(__file__), "..")
CONFIG_PATH = os.path.join(ROOT, "config", "companies.json")
LOG_PATH = os.path.join(ROOT, "tio2_monitor.log")
REPORT_PATH = os.path.join(ROOT, "report.html")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler(LOG_PATH, encoding="utf-8")],
)
logger = logging.getLogger(__name__)

REQUIRED = {
    "ANTHROPIC_API_KEY": "API ключ от platform.claude.com → API Keys",
    "GMAIL_USER": "Gmail адресът, от който се праща докладът",
    "GMAIL_APP_PASSWORD": "App Password: myaccount.google.com → Security → App passwords",
    "RECIPIENT_EMAIL": "Получатели, разделени със запетая",
}
GOOGLE = ("GOOGLE_CREDENTIALS_JSON", "SHEETS_HISTORY_ID", "SHEETS_ARCHIVE_ID")

MONTHS = ["яну", "фев", "мар", "апр", "май", "юни", "юли", "авг", "сеп", "окт", "ное", "дек"]


def env(name: str) -> str:
    return os.environ.get(name, "").strip()


def is_dry_run() -> bool:
    return env("DRY_RUN").lower() in ("1", "true", "yes", "да")


def build_period(days_back: int = 7) -> dict:
    end = datetime.now()
    start = end - timedelta(days=days_back)
    def d(x):
        return f"{x.day} {MONTHS[x.month - 1]}"
    return {
        "label": f"{d(start)} – {d(end)} {end.year}",
        "file": f"{start:%d.%m}–{end:%d.%m.%Y}",
        "start": start.strftime("%Y-%m-%d"),
        "end": end.strftime("%Y-%m-%d"),
    }


def check_env(dry_run: bool) -> None:
    need = ["ANTHROPIC_API_KEY"] if dry_run else list(REQUIRED)
    missing = [v for v in need if not env(v)]
    if missing:
        logger.error("❌ Липсват настройки (GitHub → Settings → Secrets and variables → Actions):")
        for v in missing:
            logger.error(f"   • {v}: {REQUIRED[v]}")
        sys.exit(1)
    if not dry_run and not all(env(v) for v in GOOGLE):
        logger.info("ℹ️  Няма Google настройки — пропускам Sheets и Drive, докладът е само по имейл.")


def save_to_google(report: dict, articles: list[dict], config: dict, period: dict,
                   html: str) -> tuple[str, list[str]]:
    """История + Drive + Архив. Връща линка в Drive и списък с проблеми."""
    problems, drive_url = [], ""
    try:
        json.loads(env("GOOGLE_CREDENTIALS_JSON"))
    except json.JSONDecodeError:
        return "", ["Google: GOOGLE_CREDENTIALS_JSON не е валиден JSON — нищо не е записано в Sheets/Drive"]

    from drive import upload_html_report
    from sheets import append_archive_row, append_articles

    history_id = env("SHEETS_HISTORY_ID")
    history_url = f"https://docs.google.com/spreadsheets/d/{history_id}/edit"
    try:
        append_articles(articles, history_id)
    except Exception as e:
        problems.append(f"Sheets „История“: {e}")
    try:
        drive_url = upload_html_report(html, f"TiO2 Доклад — {period['file']}.html")
    except Exception as e:
        problems.append(f"Drive: {e}")
    try:
        summary = {"executive_summary": report.get("summary", ""),
                   "key_trends": [report["headline"]] if report.get("headline") else []}
        append_archive_row(summary, report_stats(articles, config), period, drive_url,
                           history_url, env("SHEETS_ARCHIVE_ID"))
    except Exception as e:
        problems.append(f"Sheets „Архив“: {e}")
    return drive_url, problems


def main() -> None:
    dry_run = is_dry_run()
    logger.info("🔬 TiO2 MONITOR (Claude API)" + ("  [ПРОБЕН РЕЖИМ]" if dry_run else ""))
    check_env(dry_run)

    period = build_period(int(env("DAYS_BACK") or 7))
    logger.info(f"📅 Период: {period['label']}")
    with open(CONFIG_PATH, encoding="utf-8") as f:
        config = json.load(f)
    recipients = env("RECIPIENT_EMAIL")

    # 1. Claude търси и пише доклада
    logger.info("🤖 Claude търси новините…")
    try:
        report = run_research(config, period)
    except ResearchError as e:
        logger.error(f"❌ Докладът не е направен: {e}")
        if not dry_run:
            first = parse_recipients(recipients)[:1]
            try:
                send_email(render_failure(period["label"], str(e)),
                           f"⚠️ TiO₂ Monitor не успя — {period['label']}", ", ".join(first))
            except Exception as mail_err:
                logger.error(f"   и писмото „не успя“ не тръгна: {mail_err}")
        sys.exit(1)

    articles = report_to_articles(report)

    # 2. Пробен режим: само файл
    if dry_run:
        html = render_report(report, period["label"])
        with open(REPORT_PATH, "w", encoding="utf-8") as f:
            f.write(html)
        # Докладът и в лога (base64), за да се чете и без изтегляне на артефакта
        import base64
        print("REPORT_HTML_B64 " + base64.b64encode(html.encode("utf-8")).decode("ascii"))
        logger.info("🧪 Пробно: report.html е записан (Actions → това пускане → Artifacts). Нищо не е пратено.")
        return

    # 3. Google (по желание)
    drive_url, problems, history_url = "", [], ""
    if all(env(v) for v in GOOGLE):
        logger.info("📊 Google Sheets и Drive…")
        drive_url, problems = save_to_google(report, articles, config, period,
                                             render_report(report, period["label"]))
        history_url = f"https://docs.google.com/spreadsheets/d/{env('SHEETS_HISTORY_ID')}/edit"
        for p in problems:
            logger.error(f"❌ {p}")

    # 4. Имейл
    html = render_report(report, period["label"], problems, drive_url, history_url)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(html)
    headline = report.get("headline", "")
    subject = f"🔬 TiO₂ Monitor — {period['label']}" + (f" | {headline[:100]}" if headline else "")
    logger.info("📧 Изпращам имейла…")
    try:
        send_email(html, subject, recipients)
    except Exception as e:
        logger.error(f"❌ Имейлът не тръгна: {e}")
        sys.exit(1)

    logger.info(f"✅ Готово: {len(articles)} новини, {report['usage']['searches']} търсения")
    if problems:
        sys.exit(1)  # имейлът е пратен, но нещо в Google не е записано — да се види в GitHub


if __name__ == "__main__":
    main()
