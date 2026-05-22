import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .classifier import LeadClassifier
from .config import env_flag, getenv_any, load_env_file
from .exceptions import ValidationError
from .normalizer import LeadNormalizer
from .notifier import TelegramNotifier
from .repository import SQLiteLeadRepository
from .service import LeadApplicationService
from .summarizer import HeuristicAiSummaryGenerator, OpenAiSummaryGenerator


class LeadMvpApp:
    def __init__(self, service: LeadApplicationService):
        self.service = service

    def handle_json_request(self, raw_body: str) -> tuple[int, dict[str, Any]]:
        try:
            payload = json.loads(raw_body)
            lead = self.service.process(payload)
        except json.JSONDecodeError:
            return 400, {"status": "error", "error": "request body must be valid JSON"}
        except ValidationError as error:
            return 400, {"status": "error", "error": str(error)}
        except Exception:
            return 500, {"status": "error", "error": "internal server error"}

        return 201, {
            "status": "accepted",
            "lead_id": lead.id,
            "classification": lead.classification,
            "score": lead.score,
            "summary": lead.summary,
            "reasons": lead.reasons,
        }

    def make_handler(self):
        app = self

        class LeadRequestHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path not in ("/", "/index.html"):
                    self.send_error(404, "Not found")
                    return
                self._send_html(self._landing_page())

            def do_POST(self):
                if self.path != "/api/leads":
                    self.send_error(404, "Not found")
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    raw_body = self.rfile.read(length).decode("utf-8")
                except (ValueError, UnicodeDecodeError):
                    self._send_json(400, {"status": "error", "error": "request body must be UTF-8 JSON"})
                    return
                status, body = app.handle_json_request(raw_body)
                self._send_json(status, body)

            def log_message(self, format, *args):
                return

            def _send_json(self, status: int, body: dict[str, Any]) -> None:
                data = json.dumps(body, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _send_html(self, html: str) -> None:
                data = html.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _landing_page(self) -> str:
                return """<!doctype html>
<html lang="uk">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Lead MVP</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <style>
        :root {
            --ink: #020617;
            --navy: #0f172a;
            --muted: #475569;
            --line: #cbd5e1;
            --soft-line: #e2e8f0;
            --surface: #ffffff;
            --surface-soft: #f8fafc;
            --blue: #0369a1;
            --blue-strong: #075985;
            --blue-soft: #e0f2fe;
            --amber: #b45309;
            --green: #166534;
            --red: #b91c1c;
            --shadow: 0 24px 70px rgba(15, 23, 42, 0.12);
            --radius: 8px;
        }

        * { box-sizing: border-box; }

        body {
            min-height: 100dvh;
            margin: 0;
            font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
            color: var(--ink);
            background:
                linear-gradient(135deg, rgba(3, 105, 161, 0.08), transparent 42%),
                linear-gradient(0deg, rgba(15, 23, 42, 0.04) 1px, transparent 1px),
                linear-gradient(90deg, rgba(15, 23, 42, 0.04) 1px, transparent 1px),
                var(--surface-soft);
            background-size: auto, 44px 44px, 44px 44px, auto;
        }

        main {
            width: min(1120px, calc(100% - 32px));
            min-height: 100dvh;
            margin: 0 auto;
            padding: 32px 0;
            display: grid;
            grid-template-columns: minmax(0, 1fr) minmax(360px, 460px);
            gap: 28px;
            align-items: center;
        }

        .hero-panel,
        .form-panel {
            border: 1px solid rgba(148, 163, 184, 0.36);
            border-radius: var(--radius);
            background: rgba(255, 255, 255, 0.86);
            box-shadow: var(--shadow);
            backdrop-filter: blur(18px);
        }

        .hero-panel {
            position: relative;
            overflow: hidden;
            min-height: 640px;
            padding: clamp(28px, 6vw, 64px);
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }

        .hero-panel::after {
            content: "";
            position: absolute;
            inset: auto -16% -24% 42%;
            height: 260px;
            border: 1px solid rgba(3, 105, 161, 0.26);
            background: repeating-linear-gradient(135deg, rgba(3, 105, 161, 0.12) 0 1px, transparent 1px 14px);
            transform: rotate(-7deg);
        }

        .eyebrow {
            width: fit-content;
            margin: 0 0 24px;
            padding: 8px 12px;
            border: 1px solid var(--line);
            border-radius: 999px;
            color: var(--blue-strong);
            background: var(--blue-soft);
            font-size: 13px;
            font-weight: 700;
        }

        h1 {
            max-width: 760px;
            margin: 0;
            color: var(--navy);
            font-size: clamp(36px, 6vw, 72px);
            line-height: 0.98;
            font-weight: 800;
        }

        .hero-copy {
            max-width: 650px;
            margin: 24px 0 0;
            color: var(--muted);
            font-size: clamp(17px, 2vw, 20px);
            line-height: 1.65;
        }

        .signal-grid {
            position: relative;
            z-index: 1;
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px;
            margin-top: 48px;
        }

        .signal {
            min-height: 116px;
            padding: 18px;
            border: 1px solid var(--soft-line);
            border-radius: var(--radius);
            background: rgba(248, 250, 252, 0.92);
        }

        .signal strong {
            display: block;
            color: var(--navy);
            font-size: 24px;
            font-weight: 800;
        }

        .signal span {
            display: block;
            margin-top: 8px;
            color: var(--muted);
            font-size: 13px;
            line-height: 1.45;
        }

        .form-panel {
            padding: 28px;
        }

        .form-heading {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 18px;
            margin-bottom: 24px;
        }

        .form-heading h2 {
            margin: 0;
            color: var(--navy);
            font-size: 24px;
            line-height: 1.2;
        }

        .status-chip {
            flex: 0 0 auto;
            padding: 7px 10px;
            border-radius: 999px;
            color: var(--green);
            background: #dcfce7;
            font-size: 12px;
            font-weight: 800;
        }

        form {
            display: grid;
            gap: 16px;
        }

        .field-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 14px;
        }

        .field {
            display: grid;
            gap: 7px;
        }

        .field.full { grid-column: 1 / -1; }

        label {
            color: var(--navy);
            font-size: 13px;
            font-weight: 800;
        }

        .hint {
            color: var(--muted);
            font-size: 12px;
            line-height: 1.45;
        }

        input,
        textarea,
        button {
            font: inherit;
            border-radius: var(--radius);
        }

        input,
        textarea {
            width: 100%;
            min-height: 46px;
            padding: 12px 13px;
            border: 1px solid var(--line);
            color: var(--ink);
            background: #ffffff;
            outline: none;
            transition: border-color 180ms ease, box-shadow 180ms ease, background 180ms ease;
        }

        textarea {
            min-height: 126px;
            resize: vertical;
            line-height: 1.55;
        }

        input:focus,
        textarea:focus {
            border-color: var(--blue);
            box-shadow: 0 0 0 4px rgba(3, 105, 161, 0.16);
            background: #fdfefe;
        }

        button {
            min-height: 50px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
            border: 1px solid var(--blue);
            color: #ffffff;
            background: var(--blue);
            font-weight: 800;
            cursor: pointer;
            transition: background 180ms ease, transform 180ms ease, box-shadow 180ms ease;
        }

        button:hover { background: var(--blue-strong); box-shadow: 0 14px 30px rgba(3, 105, 161, 0.24); }
        button:active { transform: translateY(1px); }
        button:disabled { cursor: not-allowed; opacity: 0.72; box-shadow: none; }

        .spinner {
            display: none;
            width: 16px;
            height: 16px;
            border: 2px solid rgba(255, 255, 255, 0.42);
            border-top-color: #ffffff;
            border-radius: 999px;
            animation: spin 720ms linear infinite;
        }

        button[aria-busy="true"] .spinner { display: inline-block; }

        .result-panel {
            min-height: 72px;
            margin-top: 18px;
            padding: 16px;
            border: 1px dashed var(--line);
            border-radius: var(--radius);
            color: var(--muted);
            background: var(--surface-soft);
            line-height: 1.55;
            overflow-wrap: anywhere;
        }

        .result-panel strong { color: var(--navy); }
        .result-panel.is-success { border-style: solid; border-color: #86efac; background: #f0fdf4; color: #14532d; }
        .result-panel.is-error { border-style: solid; border-color: #fecaca; background: #fef2f2; color: var(--red); }
        .result-panel.is-loading { border-style: solid; border-color: #bae6fd; background: #f0f9ff; color: var(--blue-strong); }

        .result-json {
            margin: 12px 0 0;
            padding: 12px;
            border-radius: var(--radius);
            background: rgba(15, 23, 42, 0.08);
            color: var(--navy);
            white-space: pre-wrap;
            font-size: 12px;
            line-height: 1.45;
            overflow: auto;
        }

        @keyframes spin { to { transform: rotate(360deg); } }

        @media (max-width: 860px) {
            main {
                grid-template-columns: 1fr;
                align-items: start;
                padding: 18px 0 28px;
            }

            .hero-panel { min-height: auto; }
            .signal-grid { grid-template-columns: 1fr; margin-top: 32px; }
        }

        @media (max-width: 560px) {
            body { background-size: auto, 34px 34px, 34px 34px, auto; }
            main { width: min(100% - 20px, 1120px); }
            .hero-panel, .form-panel { padding: 20px; }
            .field-grid { grid-template-columns: 1fr; }
            .form-heading { display: grid; }
            h1 { font-size: clamp(34px, 13vw, 48px); }
        }

        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after {
                scroll-behavior: auto !important;
                animation-duration: 0.01ms !important;
                animation-iteration-count: 1 !important;
                transition-duration: 0.01ms !important;
            }
        }
  </style>
</head>
<body>
  <main>
        <section class="hero-panel" aria-labelledby="page-title">
            <div>
                <p class="eyebrow">Lead intake MVP</p>
                <h1 id="page-title">Заявка, яку можна обробити одразу</h1>
                <p class="hero-copy">Форма збирає контакт, контекст і бюджет, а сервер нормалізує payload, формує summary, класифікує ліда та готує Telegram notification.</p>
            </div>
            <div class="signal-grid" aria-label="Що відбувається після відправки">
                <div class="signal"><strong>JSON</strong><span>Payload проходить validation і normalization.</span></div>
                <div class="signal"><strong>Score</strong><span>Lead отримує hot, warm або cold classification.</span></div>
                <div class="signal"><strong>SQLite</strong><span>Результат пишеться в таблицю з notification status.</span></div>
            </div>
        </section>

        <section class="form-panel" aria-labelledby="form-title">
            <div class="form-heading">
                <h2 id="form-title">Нова заявка</h2>
                <span class="status-chip">MVP live</span>
            </div>
            <form id="lead-form">
                <div class="field-grid">
                    <div class="field full">
                        <label for="name">Ім'я *</label>
                        <input id="name" name="name" autocomplete="name" required placeholder="Олена Петренко">
                    </div>
                    <div class="field">
                        <label for="email">Email</label>
                        <input id="email" name="email" type="email" autocomplete="email" placeholder="sales@example.com">
                    </div>
                    <div class="field">
                        <label for="phone">Телефон</label>
                        <input id="phone" name="phone" type="tel" autocomplete="tel" placeholder="+38 (067) 123-45-67">
                    </div>
                    <div class="field">
                        <label for="company">Компанія</label>
                        <input id="company" name="company" autocomplete="organization" placeholder="Acme">
                    </div>
                    <div class="field">
                        <label for="budget">Бюджет, USD</label>
                        <input id="budget" name="budget" type="number" min="0" inputmode="numeric" placeholder="7000">
                    </div>
                    <div class="field full">
                        <label for="message">Контекст запиту</label>
                        <textarea id="message" name="message" placeholder="Потрібна CRM інтеграція для відділу продажів, старт цього місяця."></textarea>
                        <span class="hint">Потрібен email або телефон. Поля можна лишити короткими.</span>
                    </div>
                </div>
                <button type="submit" aria-busy="false">
                    <span class="spinner" aria-hidden="true"></span>
                    <span class="button-text">Надіслати заявку</span>
                </button>
            </form>
            <div id="result" class="result-panel" role="status" aria-live="polite">Результат обробки з'явиться тут після відправки.</div>
        </section>
  </main>
  <script>
        const form = document.getElementById('lead-form');
        const resultPanel = document.getElementById('result');
        const submitButton = form.querySelector('button[type="submit"]');
        const buttonText = submitButton.querySelector('.button-text');

        const setResult = (variant, title, payload) => {
            resultPanel.className = `result-panel is-${variant}`;
            const details = payload ? `<pre class="result-json">${JSON.stringify(payload, null, 2)}</pre>` : '';
            resultPanel.innerHTML = `<strong>${title}</strong>${details}`;
        };

        form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const payload = Object.fromEntries(new FormData(event.target).entries());
            submitButton.disabled = true;
            submitButton.setAttribute('aria-busy', 'true');
            buttonText.textContent = 'Обробляємо';
            resultPanel.className = 'result-panel is-loading';
            resultPanel.textContent = 'Заявка обробляється...';

            try {
                const response = await fetch('/api/leads', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ ...payload, source: 'landing-form' })
                });
                const data = await response.json();
                if (!response.ok) {
                    setResult('error', data.error || 'Заявку не прийнято', data);
                    return;
                }
                setResult('success', `Прийнято: ${data.classification} lead, score ${data.score}`, data);
                form.reset();
            } catch (error) {
                setResult('error', 'Не вдалося відправити заявку. Перевірте сервер і повторіть.', { error: String(error) });
            } finally {
                submitButton.disabled = false;
                submitButton.setAttribute('aria-busy', 'false');
                buttonText.textContent = 'Надіслати заявку';
            }
    });
  </script>
</body>
</html>"""

        return LeadRequestHandler


def create_summary_generator() -> HeuristicAiSummaryGenerator | OpenAiSummaryGenerator:
    api_key = getenv_any("OPENAI_API_KEY")
    if api_key:
        base_url = getenv_any("OPENAI_BASE_URL", default="https://api.openai.com/v1").rstrip("/")
        endpoint = getenv_any("OPENAI_CHAT_COMPLETIONS_URL", "OPENAI_ENDPOINT", default=f"{base_url}/chat/completions")
        fallback = HeuristicAiSummaryGenerator() if env_flag("AI_SUMMARY_FALLBACK", default=False) else None
        extra_headers = {
            "HTTP-Referer": getenv_any("OPENAI_HTTP_REFERER", default="http://127.0.0.1:8000"),
            "X-Title": getenv_any("OPENAI_APP_TITLE", default="Lead Processing MVP"),
        }
        return OpenAiSummaryGenerator(
            api_key=api_key,
            model=getenv_any("OPENAI_MODEL", default="gpt-4o-mini"),
            endpoint=endpoint,
            fallback=fallback,
            extra_headers=extra_headers,
        )
    return HeuristicAiSummaryGenerator()


def create_service(database_path: str = "data/leads.sqlite3") -> LeadApplicationService:
    return LeadApplicationService(
        normalizer=LeadNormalizer(),
        summarizer=create_summary_generator(),
        classifier=LeadClassifier(),
        repository=SQLiteLeadRepository(database_path),
        notifier=TelegramNotifier(),
    )


def create_app(service: LeadApplicationService | None = None, database_path: str = "data/leads.sqlite3") -> LeadMvpApp:
    return LeadMvpApp(service or create_service(database_path))


def run(host: str | None = None, port: int | None = None, database_path: str | None = None) -> None:
    load_env_file()
    host = host or getenv_any("HOST", default="127.0.0.1")
    port = port if port is not None else int(getenv_any("PORT", default="8000"))
    database_path = database_path or getenv_any("LEADS_DB", default="data/leads.sqlite3")
    app = create_app(database_path=database_path)
    server = ThreadingHTTPServer((host, port), app.make_handler())
    print(f"Lead MVP is running at http://{host}:{port}")
    server.serve_forever()
