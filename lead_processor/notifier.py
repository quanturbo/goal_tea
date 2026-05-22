import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

from .config import getenv_any
from .models import ProcessedLead


class TelegramNotifier:
    def __init__(self, token: str | None = None, chat_id: str | None = None, outbox_path: str | None = None):
        self.token = token if token is not None else getenv_any("TELEGRAM_BOT_TOKEN", "TG_BOT_TOKEN")
        self.chat_id = chat_id if chat_id is not None else getenv_any("TELEGRAM_CHAT_ID", "TG_CHAT_ID")
        self.outbox_path = outbox_path if outbox_path is not None else os.getenv("TELEGRAM_OUTBOX", "data/telegram_outbox.log")

    def send(self, lead: ProcessedLead) -> bool:
        message = self._format_message(lead)
        if not self.token or not self.chat_id:
            self._write_dry_run(message)
            return True

        payload = urllib.parse.urlencode({"chat_id": self.chat_id, "text": message}).encode("utf-8")
        request = urllib.request.Request(
            f"https://api.telegram.org/bot{self.token}/sendMessage",
            data=payload,
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=8) as response:
            return 200 <= response.status < 300

    def _format_message(self, lead: ProcessedLead) -> str:
        application = lead.application
        contact = application.email or application.phone
        return (
            "New lead\n"
            f"Name: {application.name}\n"
            f"Contact: {contact}\n"
            f"Company: {application.company or '-'}\n"
            f"Class: {lead.classification} ({lead.score}/100)\n"
            f"Summary: {lead.summary}"
        )

    def _write_dry_run(self, message: str) -> None:
        path = Path(self.outbox_path)
        if path.parent != Path(""):
            path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as outbox:
            outbox.write(json.dumps({"telegram_dry_run": True, "message": message}, ensure_ascii=False) + "\n")
