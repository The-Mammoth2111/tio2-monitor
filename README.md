# 🔬 TiO2 Market Intelligence Monitor

Автоматичен седмичен мониторинг на пазара на титанов диоксид (TiO₂).  
Събира новини, генерира AI резюме на **Български** и изпраща email доклад.

---

## 🤖 Как работи (от 29.12.2026: Claude API)

Всеки **понеделник ~08:47 ч.** GitHub Actions пуска `src/main.py`:

1. **Claude търси новините сам в уеб** (инструментът `web_search` на Claude API) по обхвата от `config/companies.json` — до `MAX_SEARCHES` търсения (по подразбиране 50).
2. Връща доклада като JSON; кодът (`src/research.py`) пази само новини с истински линк и позната секция.
3. `src/render.py` прави имейл за телефон (една колона, без таблици) и го праща през Gmail.
4. Ако има Google ключ — записва и в Sheets („История“, „Архив“) и Drive. Без него докладът е само по имейл.
5. Ако нещо се счупи, до първия получател отива писмо „TiO₂ Monitor не успя“, а пускането е червено.

### Настройка (GitHub → Settings → Secrets and variables → Actions)

| Secret | Задължителен | Какво |
|---|---|---|
| `ANTHROPIC_API_KEY` | да | platform.claude.com → API Keys. В Console трябва да е разрешено **Web search**. |
| `GMAIL_USER` | да | Gmail адресът, от който се праща |
| `GMAIL_APP_PASSWORD` | да | myaccount.google.com → Security → App passwords |
| `RECIPIENT_EMAIL` | да | получатели, разделени със запетая; първият получава и писмата „не успя“ |
| `GOOGLE_CREDENTIALS_JSON`, `SHEETS_HISTORY_ID`, `SHEETS_ARCHIVE_ID` | не | за Sheets и Drive |

Variables (по желание): `ANTHROPIC_MODEL` (по подразбиране `claude-sonnet-5-6`), `ANTHROPIC_EFFORT` (`low` · `medium` · `high` · `xhigh` · `max`, по подразбиране `high`), `MAX_SEARCHES`.

**Пробно пускане:** Actions → TiO2 Monitor → Run workflow → `dry_run` = ✔ — прави доклада и го качва като артефакт, без имейл. С `dry_run` = ✘ праща истинския имейл.

**Тестове:** `python -m pytest tests` (без мрежа и без ключове).

> Старият път (`scraper.py`, `ai_summary.py`, `dedup.py`, големият шаблон в `email_report.py`) вече не се вика от `main.py`; остава за справка.

---

## 📋 Какво прави

Всеки **понеделник в 10:00 ч. (BG)** автоматично:

1. **Събира новини** от официалните сайтове на 11 компании + суровини + Google News RSS + медии
2. **Генерира AI резюме** на Български чрез Claude API
3. **Записва в Google Sheets** — История (всяка статия) + Архив (един ред/седмица)
4. **Архивира HTML доклад** в Google Drive
5. **Изпраща Email** с пълния стилизиран доклад

---

## 🏭 Следени компании (14)

Пълният списък е в `config/companies.json` — той е единственият източник; докладът подрежда компаниите оттам.

| Компания | Борса | Държава |
|---|---|---|
| Tronox | NYSE: TROX 📈 | 🇺🇸 |
| Chemours (Ti-Pure®) | NYSE: CC 📈 | 🇺🇸 |
| Kronos Worldwide | NYSE: KRO 📈 | 🇺🇸 |
| LB Group / Lomon Billions (ex-Henan Billions) | SZSE: 002601 📈 | 🇨🇳 |
| Jinan Yuxing Chemical | Частна 🔒 | 🇨🇳 |
| Shandong Doguide Group | Частна 🔒 | 🇨🇳 |
| Grupa Azoty Police (TYTANPOL®) | WSE: PCE 📈 | 🇵🇱 |
| Precheza (PRETIOX®) | Частна 🔒 (Agrofert) | 🇨🇿 |
| Indorama Advanced Oxides (Huelva) | Частна 🔒 | 🇪🇸 |
| INEOS Pigments (Ashtabula) | Частна 🔒 | 🇺🇸 |
| Guangdong Huiyun Titanium | SZSE: 300891 📈 | 🇨🇳 |
| Shandong Jinhai Titanium | Частна 🔒 | 🇨🇳 |
| Anhui Annada Titanium | SZSE: 002136 📈 | 🇨🇳 |
| Lanxing Dahua | Частна 🔒 | 🇨🇳 |

За 📈 компаниите се следят и **тримесечни отчети** (`earnings_tracking`) и **рейтинги/целеви цени от банките** (`analyst_coverage`).

---|---|---|---|
| Tronox | — | NYSE: TROX 📈 | 🇺🇸 |
| Chemours | Ti-Pure® | NYSE: CC 📈 | 🇺🇸 |
| Kronos Worldwide | KRONOS® | NYSE: KRO 📈 | 🇺🇸 |
| INEOS Pigments (Ashtabula) | — | Частна 🔒 | 🇺🇸 |
| LB Group (Lomon Billions) | TIOXIDE® | Частна 🔒 | 🇨🇳 |
| Jinan Yuxing Chemical | R818 | Частна 🔒 | 🇨🇳 |
| Henan Billions Chemicals | — | Частна 🔒 | 🇨🇳 |
| Shandong Doguide Group | SR-240 | Частна 🔒 | 🇨🇳 |
| Grupa Azoty Police | TYTANPOL® | WSE: PCE 📈 | 🇵🇱 |
| Precheza | PRETIOX® | Частна 🔒 (Agrofert) | 🇨🇿 |
| Indorama Advanced Oxides (Huelva) | — | Частна 🔒 | 🇪🇸 |

---

## 🧪 Следени суровини

| Суровина | Значение | Индикатор |
|---|---|---|
| 🟡 **Сяра** ⚠️ | **КРИТИЧЕН разходен фактор** — 3-4 т H₂SO₄ на 1 т TiO₂ | Tampa FL contract · Middle East FOB · China CFR |
| 🔴 Сярна киселина (H₂SO₄) | Директна суровина сулфатен метод | ICIS / Chemanalyst |
| ⚫ Илменит / Рутил | Минерална суровина за всички | TZMI / Wood Mac |

**Производители засегнати от цената на сярата (сулфатен метод):**  
Grupa Azoty Police · Precheza · Kronos · LB Group · Shandong Doguide · Jinan Yuxing

---

## 🏦 Макроикономически индикатори

| Централна банка | Регион | Влияние върху TiO₂ |
|---|---|---|
| 🇺🇸 **Federal Reserve** | САЩ | Строителство, автомобили, потребление на бои |
| 🇪🇺 **ECB** | Еврозона | Ключов за Police, Precheza, Indorama, Kronos EU |
| 🇯🇵 **Bank of Japan** | Япония | Азиатско търсене, валутни курсове JPY/USD |
| 🇨🇳 **PBOC (LPR)** | Китай | Критичен за LB Group, Doguide, Yuxing + строителство |

💡 *Лихвените проценти влияят пряко на строителството и автомобилния сектор — двата най-големи потребителя на TiO₂.*

---

## 💱 Валутни курсове — износна конкурентоспособност

| Двойка | Приоритет | Влияние |
|---|---|---|
| 💶 **EUR/USD** | ВИСОК | Определя конкурентоспособността на европейския износ |
| 🇨🇳 **USD/CNY** | ВИСОК | Определя китайския ценови натиск |
| 🇯🇵 **USD/JPY** | СРЕДЕН | Азиатско търсене |

### Логика на влиянието

**📈 Силен долар** (EUR/USD ↓ под 1.05)  
→ Европейските производители (**Police, Precheza, Indorama, Kronos EU**) стават **по-конкурентни при износ** на изток и към САЩ — продуктите им са по-евтини в доларово изражение.

**📉 Слаб долар** (EUR/USD ↑ над 1.15)  
→ Европейският износ **поскъпва и губи конкурентоспособност**; американските (**Tronox, Chemours, INEOS**) и китайските производители печелят предимство.

**🇨🇳 USD/CNY нагоре** (слаб юан)  
→ Китайският износ поевтинява → повече ценови натиск върху Европа и САЩ.

---

## 📁 Структура

```
tio2-monitor/
├── .github/workflows/weekly_monitor.yml   ← GitHub Actions cron
├── src/
│   ├── main.py           ← Главен orchestrator
│   ├── scraper.py        ← Web scraping + RSS + Суровини
│   ├── dedup.py          ← Дедупликация
│   ├── ai_summary.py     ← Claude API
│   ├── sheets.py         ← Google Sheets
│   ├── drive.py          ← Google Drive
│   └── email_report.py   ← HTML Email
├── config/companies.json ← Конфигурация (компании + суровини)
├── requirements.txt
└── .env.example
```

---

## ⚙️ Инсталация и настройка

### 1. Клонирай репото

```bash
git clone https://github.com/The-Mammoth2111/tio2-monitor.git
cd tio2-monitor
pip install -r requirements.txt
```

### 2. Вземи API ключовете

| Credential | Откъде |
|---|---|
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com) → API Keys |
| `GMAIL_APP_PASSWORD` | Google Акаунт → Сигурност → 2-Step → **App Passwords** |
| `GOOGLE_CREDENTIALS_JSON` | Google Cloud Console → Service Account → JSON key |

### 3. Google Sheets (вече създадени)

| Sheet | ID |
|---|---|
| История на докладите | `1hIS_KRRCTVzA-g-KeBM2dnSWlwPnWMMw3l2YW2tPF60` |
| Архив на Доклади | `1jMDLrPRZgTG_O6CwdoX8EP5ev52bUrbTWeW9MYKAvdM` |

### 4. Добави GitHub Secrets

**Settings → Secrets and variables → Actions → New repository secret**

| Secret | Стойност |
|---|---|
| `ANTHROPIC_API_KEY` | ключ от console.anthropic.com |
| `GMAIL_USER` | Gmail адресът, от който се изпраща |
| `GMAIL_APP_PASSWORD` | App Password (не обикновената парола) |
| `RECIPIENT_EMAIL` | един или няколко адреса, разделени със запетая |
| `GOOGLE_CREDENTIALS_JSON` | целият JSON на service account-а |
| `SHEETS_HISTORY_ID` | `1hIS_KRRCTVzA-g-KeBM2dnSWlwPnWMMw3l2YW2tPF60` |
| `SHEETS_ARCHIVE_ID` | `1jMDLrPRZgTG_O6CwdoX8EP5ev52bUrbTWeW9MYKAvdM` |

Двата Sheets трябва да са споделени (Editor) с имейла на service account-а (`...@...iam.gserviceaccount.com`).

По избор, в **Variables** (не Secrets): `ANTHROPIC_MODEL` — сменя модела на Claude без промяна в кода (по подразбиране `claude-sonnet-5-5`).

---

## 🔄 Стартиране

**Автоматично:** всеки понеделник 07:00 UTC (= 10:00 ч. BG) — винаги истинско пускане.

**Ръчно от GitHub:** Actions → *TiO2 Monitor — Седмичен доклад* → **Run workflow**.
- `dry_run = true` (по подразбиране): **пробно пускане** — събира новините и прави доклада, но не пише в Sheets/Drive и не изпраща имейл. Не изисква secrets.
- `dry_run = false`: истинско пускане.

Докладът (`report.html`) и логът (`tio2_monitor.log`) се пазят 30 дни: Actions → пускането → **Artifacts**.

Ако липсва настройка, логът казва точно коя и откъде се взима.

---

## 📊 Изходни данни

### Google Sheets — История
`Дата | Компания | Тип | Заглавие | Резюме | Извор | URL | AI Важност (1-5) | AI Причина`

### Google Sheets — Архив
Един ред на седмица с AI резюме и линкове към HTML доклада. Колоните се подреждат според заглавния ред на таблицата.

### Статични таблици в конфигурацията
Секциите с фонови данни (натоварване, маржове, капацитет, прекъсвания, пазари…) имат поле `data_as_of`.
Ако датата е по-стара от 30 дни, докладът показва сив етикет „може да са остарели“. Обнови данните и датата в `config/companies.json`.

---

## 🛠 Технологии

- **Python 3.11** · **GitHub Actions** · **Claude API** · **gspread** · **Google Drive API** · **feedparser** · **BeautifulSoup4** · **Gmail SMTP**

---

## 📜 Лиценз

MIT License
