from .models import ProcessedLead
from .ports import Classifier, LeadRepository, Notifier, SummaryGenerator
from .normalizer import LeadNormalizer


class LeadApplicationService:
    def __init__(
        self,
        normalizer: LeadNormalizer,
        summarizer: SummaryGenerator,
        classifier: Classifier,
        repository: LeadRepository,
        notifier: Notifier,
    ):
        self.normalizer = normalizer
        self.summarizer = summarizer
        self.classifier = classifier
        self.repository = repository
        self.notifier = notifier

    def process(self, payload: dict) -> ProcessedLead:
        application = self.normalizer.normalize(payload)
        summary = self.summarizer.generate(application)
        classification = self.classifier.classify(application, summary)
        processed = ProcessedLead(
            application=application,
            summary=summary,
            classification=classification.label,
            score=classification.score,
            reasons=classification.reasons,
        )
        self.repository.save(processed)
        try:
            if self.notifier.send(processed):
                processed.notification_status = "sent"
                processed.notification_error = ""
            else:
                processed.notification_status = "failed"
                processed.notification_error = "notifier returned false"
        except Exception as error:
            processed.notification_status = "failed"
            processed.notification_error = str(error)
        self.repository.update_notification_status(processed)
        return processed
