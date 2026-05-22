# Lead Processing MVP

MVP для тестового завдання: приймає заявку з лендингу, обробляє JSON, нормалізує дані, створює AI-summary, класифікує ліда, записує результат у SQLite-таблицю та відправляє Telegram-сповіщення.

Рішення без зовнішніх Python-залежностей, щоб його можна було швидко запустити локально. Потрібен Python 3.10+.

## Checklist задачі

- Прийом заявки: форма на `/` і JSON endpoint `POST /api/leads`.
- Обробка JSON: HTTP handler читає UTF-8 JSON і повертає JSON-відповіді.
- Нормалізація: trim, lowercase email, нормалізація телефону, бюджету і джерела.
- AI-summary: optional OpenAI/OpenRouter provider через `OPENAI_API_KEY`; без ключа використовується локальний MVP fallback.
- Класифікація: `hot`, `warm`, `cold` на основі контактів, бюджету і сигналів готовності.
- Таблиця: SQLite `leads` з payload, summary, classification, score і статусом Telegram.
- Telegram: реальний Telegram API, якщо задані token/chat id; інакше dry-run outbox.
- Тести: unit + real HTTP integration test із записом у SQLite і Telegram dry-run log.

## Швидкий запуск

Скопіюйте приклад конфігурації і заповніть секрети локально:

```powershell
Copy-Item .\.env.example .\.env
```

Файл `.env` автоматично читається під час запуску і не має потрапляти в git.

```powershell
py -m lead_processor
```

Сервер стартує на `http://127.0.0.1:8000`.

Відкрити форму можна в браузері:

```text
http://127.0.0.1:8000/
```

Або відправити JSON напряму:

```powershell
$payload = Get-Content .\examples\sample_payload.json -Raw -Encoding UTF8
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/leads -Method Post -ContentType 'application/json; charset=utf-8' -Body $payload
```

## Telegram

Для реального Telegram-сповіщення задайте змінні середовища або `.env` перед запуском:

```powershell
$env:TG_BOT_TOKEN = "<bot-token>"
$env:TG_CHAT_ID = "<chat-id>"
py -m lead_processor
```

Підтримуються обидва формати назв: `TG_BOT_TOKEN`/`TG_CHAT_ID` і `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID`.

Якщо змінні не задані, MVP працює у dry-run режимі і пише повідомлення в `data/telegram_outbox.log`.

Dry-run шлях можна змінити:

```powershell
$env:TELEGRAM_OUTBOX = "data/custom_telegram_outbox.log"
```

Якщо Telegram API недоступний, заявка все одно зберігається, а в таблиці буде `notification_status = failed` і текст помилки в `notification_error`.

## AI-summary

Для реального LLM-summary задайте OpenAI/OpenRouter налаштування:

```powershell
$env:OPENAI_API_KEY = "<openai-or-openrouter-key>"
$env:OPENAI_BASE_URL = "https://openrouter.ai/api/v1"
$env:OPENAI_MODEL = "openai/gpt-5.4-mini"
py -m lead_processor
```

Якщо ключ не заданий, сервіс використовує локальний fallback summary. Якщо ключ заданий, але AI provider недоступний, заявка поверне помилку замість тихої підміни результату. Для демо без зовнішнього AI можна явно ввімкнути fallback: `AI_SUMMARY_FALLBACK=true`.

## Дані

Результати пишуться в SQLite файл `data/leads.sqlite3`, таблиця `leads`.

Основні поля таблиці:

```text
id, created_at, name, email, phone, company, message, budget, source,
summary, classification, score, reasons_json, raw_payload_json,
notification_status, notification_error
```

## Логіка рішення

Потік обробки:

```text
HTTP POST /api/leads
  -> LeadApplicationService
  -> LeadNormalizer
  -> OpenAiSummaryGenerator або HeuristicAiSummaryGenerator
  -> LeadClassifier
  -> SQLiteLeadRepository
  -> TelegramNotifier
```

Архітектурні патерни:

- Layered architecture: HTTP, application service, domain logic, infrastructure.
- Ports and adapters: сервіс залежить від інтерфейсів repository/notifier/classifier/summarizer.
- Strategy: summary generator і classifier можна замінити без зміни сервісу.
- Repository: SQLite ізольовано від бізнес-логіки.
- Dependency injection: залежності передаються в `LeadApplicationService`, тому код легко тестувати.

Класифікація ліда:

- `hot`: високий бюджет, повний контакт, явні сигнали готовності або терміновості.
- `warm`: є бюджет/інтерес, але менше сигналів готовності.
- `cold`: мало даних або слабкий намір.

Default summary зроблено як локальний евристичний fallback, бо MVP має запускатися без секретів. Якщо задано `OPENAI_API_KEY`, використовується `OpenAiSummaryGenerator` з endpoint з `OPENAI_BASE_URL`.

## Тести

```powershell
py -m unittest discover -s tests -v
```

Покрито:

- нормалізацію контактних полів;
- повний сервісний процес: summary, classification, SQLite, notifier;
- HTTP JSON endpoint з успішним і невалідним payload;
- real HTTP workflow: старт локального сервера, POST sample payload, запис у SQLite, Telegram dry-run outbox.
- `.env` parsing, OpenRouter endpoint wiring і `TG_*` Telegram aliases.