from dataclasses import dataclass

from .models import LeadApplication, LeadClassification


@dataclass(frozen=True, slots=True)
class LeadClassifierConfig:
    hot_keywords: tuple[str, ...] = ("терміново", "цього місяця", "старт", "купити", "інтеграція", "crm")
    warm_keywords: tuple[str, ...] = ("консультація", "цікавить", "потрібна", "автоматизація", "демо")
    hot_threshold: int = 70
    warm_threshold: int = 35
    full_contact_score: int = 20
    partial_contact_score: int = 10
    high_budget_score: int = 45
    working_budget_score: int = 25
    high_budget_minimum: int = 5000
    working_budget_minimum: int = 1000
    hot_keyword_score: int = 30
    warm_keyword_score: int = 15
    company_score: int = 5


class LeadClassifier:
    def __init__(self, config: LeadClassifierConfig | None = None):
        self.config = config or LeadClassifierConfig()

    def classify(self, lead: LeadApplication, summary: str) -> LeadClassification:
        config = self.config
        text = f"{lead.message} {summary}".lower()
        score = 0
        reasons: list[str] = []

        if lead.email and lead.phone:
            score += config.full_contact_score
            reasons.append("залишено email і телефон")
        elif lead.email or lead.phone:
            score += config.partial_contact_score
            reasons.append("залишено контакт")

        if lead.budget >= config.high_budget_minimum:
            score += config.high_budget_score
            reasons.append("високий бюджет")
        elif lead.budget >= config.working_budget_minimum:
            score += config.working_budget_score
            reasons.append("є робочий бюджет")

        hot_matches = [keyword for keyword in config.hot_keywords if keyword in text]
        warm_matches = [keyword for keyword in config.warm_keywords if keyword in text]

        if hot_matches:
            score += config.hot_keyword_score
            reasons.append("є сигнали готовності: " + ", ".join(hot_matches[:3]))
        elif warm_matches:
            score += config.warm_keyword_score
            reasons.append("є ознаки інтересу: " + ", ".join(warm_matches[:3]))

        if lead.company:
            score += config.company_score
            reasons.append("вказано компанію")

        label = "hot" if score >= config.hot_threshold else "warm" if score >= config.warm_threshold else "cold"
        return LeadClassification(label=label, score=min(score, 100), reasons=reasons or ["мінімум даних для оцінки"])
