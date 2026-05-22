import json
import urllib.request

from .models import LeadApplication


class HeuristicAiSummaryGenerator:
    def generate(self, lead: LeadApplication) -> str:
        company = f" з {lead.company}" if lead.company else ""
        budget = f" Бюджет: {lead.budget} USD." if lead.budget else " Бюджет не вказано."
        request = lead.message or "Клієнт залишив контакт без детального опису запиту."
        trimmed_request = request[:220] + ("..." if len(request) > 220 else "")
        request_ending = "" if trimmed_request.endswith((".", "!", "?", "...")) else "."

        return f"AI-summary: {lead.name}{company} звернувся із запитом: {trimmed_request}{request_ending}{budget} Джерело: {lead.source}."


class OpenAiSummaryGenerator:
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        endpoint: str = "https://api.openai.com/v1/chat/completions",
        fallback: HeuristicAiSummaryGenerator | None = None,
        extra_headers: dict[str, str] | None = None,
    ):
        self.api_key = api_key
        self.model = model
        self.endpoint = endpoint
        self.fallback = fallback
        self.extra_headers = extra_headers or {}

    def generate(self, lead: LeadApplication) -> str:
        request_payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "Summarize CRM/automation landing-page leads in Ukrainian. Return one concise business summary sentence.",
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "name": lead.name,
                            "company": lead.company,
                            "message": lead.message,
                            "budget": lead.budget,
                            "source": lead.source,
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            "temperature": 0.2,
        }
        data = json.dumps(request_payload, ensure_ascii=False).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            **self.extra_headers,
        }
        request = urllib.request.Request(
            self.endpoint,
            data=data,
            headers=headers,
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                response_payload = json.loads(response.read().decode("utf-8"))
        except Exception as error:
            return self._fallback_or_raise(lead, error)

        content = response_payload.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        if content:
            return content
        return self._fallback_or_raise(lead, RuntimeError("AI provider returned an empty summary"))

    def _fallback_or_raise(self, lead: LeadApplication, error: Exception) -> str:
        if self.fallback is not None:
            return self.fallback.generate(lead)
        raise RuntimeError("AI summary provider failed") from error
