from typing import Any

TRIAGE_RECOMMENDATIONS: dict[str, dict[str, Any]] = {
    "emergency_ambulance": {
        "urgency": "EMERGENCY",
        "action": "Call emergency services (911) immediately.",
        "timeframe": "Immediately",
        "care_setting": "Emergency Room via Ambulance",
    },
    "emergency": {
        "urgency": "EMERGENCY",
        "action": "Go to the nearest emergency room immediately.",
        "timeframe": "Immediately",
        "care_setting": "Emergency Room",
    },
    "consultation_24": {
        "urgency": "URGENT",
        "action": "See a doctor within 24 hours.",
        "timeframe": "Within 24 hours",
        "care_setting": "Urgent Care or Emergency Room",
    },
    "consultation": {
        "urgency": "NON-URGENT",
        "action": "Schedule an appointment with your doctor.",
        "timeframe": "Within a few days",
        "care_setting": "Primary Care Physician",
    },
    "self_care": {
        "urgency": "SELF-CARE",
        "action": "You can manage this at home. Monitor symptoms and see a doctor if they worsen.",
        "timeframe": "As needed",
        "care_setting": "Home care",
    },
}

DEFAULT_RECOMMENDATION = {
    "urgency": "UNKNOWN",
    "action": "Please consult a healthcare professional for proper evaluation.",
    "timeframe": "As appropriate",
    "care_setting": "Primary Care Physician",
}


def get_recommendation(triage_level: str) -> dict[str, Any]:
    return TRIAGE_RECOMMENDATIONS.get(triage_level.lower(), DEFAULT_RECOMMENDATION)


def build_recommendation_message(triage: dict[str, Any]) -> str:
    level = triage.get("triage_level", "unknown")
    rec = get_recommendation(level)
    label = triage.get("label", level)
    return (
        f"Triage Assessment: {label}\n"
        f"Urgency: {rec['urgency']}\n"
        f"Recommended Action: {rec['action']}\n"
        f"Timeframe: {rec['timeframe']}\n"
        f"Care Setting: {rec['care_setting']}"
    )
