import re
from decimal import Decimal, InvalidOperation
from typing import Any

from .exceptions import ValidationError
from .models import LeadApplication


class LeadNormalizer:
    EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

    def normalize(self, payload: dict[str, Any]) -> LeadApplication:
        if not isinstance(payload, dict):
            raise ValidationError("JSON body must be an object")

        name = self._clean_text(payload.get("name"))
        email = self._clean_text(payload.get("email")).lower()
        phone = self._normalize_phone(payload.get("phone"))
        company = self._clean_text(payload.get("company"))
        message = self._clean_text(payload.get("message"))
        source = self._clean_text(payload.get("source")) or "landing"
        budget = self._normalize_budget(payload.get("budget"))

        if not name:
            raise ValidationError("name is required")
        if not email and not phone:
            raise ValidationError("email or phone is required")
        if email and not self.EMAIL_RE.fullmatch(email):
            raise ValidationError("email must be valid")
        if phone and not self._is_valid_phone(phone):
            raise ValidationError("phone must contain 10 to 15 digits")

        return LeadApplication(
            name=name,
            email=email,
            phone=phone,
            company=company,
            message=message,
            budget=budget,
            source=source,
            raw_payload=payload,
        )

    def _clean_text(self, value: Any) -> str:
        if value is None:
            return ""
        return " ".join(str(value).strip().split())

    def _normalize_phone(self, value: Any) -> str:
        text = self._clean_text(value)
        if not text:
            return ""
        prefix = "+" if text.startswith("+") else ""
        digits = re.sub(r"\D", "", text)
        if not digits:
            return ""
        return f"{prefix}{digits}"

    def _is_valid_phone(self, value: str) -> bool:
        digits = re.sub(r"\D", "", value)
        return 10 <= len(digits) <= 15

    def _normalize_budget(self, value: Any) -> int:
        if value in (None, ""):
            return 0
        if isinstance(value, bool):
            raise ValidationError("budget must be a non-negative number")
        if isinstance(value, (int, float)):
            if value < 0:
                raise ValidationError("budget must be a non-negative number")
            return int(value)

        numeric_text = self._extract_numeric_budget(str(value))
        try:
            amount = Decimal(numeric_text)
        except InvalidOperation as error:
            raise ValidationError("budget must be a non-negative number") from error
        if amount < 0:
            raise ValidationError("budget must be a non-negative number")
        return int(amount)

    def _extract_numeric_budget(self, value: str) -> str:
        text = self._clean_text(value).replace(" ", "")
        if not text or "-" in text:
            raise ValidationError("budget must be a non-negative number")

        numeric_text = re.sub(r"^[^\d]+|[^\d.,]+$", "", text)
        thousands_pattern = r"\d{1,3}(,\d{3})+(\.\d+)?"
        decimal_pattern = r"\d+([.,]\d+)?"

        if re.fullmatch(thousands_pattern, numeric_text):
            return numeric_text.replace(",", "")
        if re.fullmatch(decimal_pattern, numeric_text):
            return numeric_text.replace(",", ".")
        raise ValidationError("budget must be a non-negative number")
