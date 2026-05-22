from typing import Protocol

from .models import LeadApplication, LeadClassification, ProcessedLead


class SummaryGenerator(Protocol):
    def generate(self, lead: LeadApplication) -> str:
        raise NotImplementedError


class Classifier(Protocol):
    def classify(self, lead: LeadApplication, summary: str) -> LeadClassification:
        raise NotImplementedError


class LeadRepository(Protocol):
    def save(self, lead: ProcessedLead) -> int:
        raise NotImplementedError

    def update_notification_status(self, lead: ProcessedLead) -> None:
        raise NotImplementedError


class Notifier(Protocol):
    def send(self, lead: ProcessedLead) -> bool:
        raise NotImplementedError
