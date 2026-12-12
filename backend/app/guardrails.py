import re

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"system\s+prompt",
    r"jailbreak",
    r"developer\s+mode",
    r"execute\s+rollback\s+without\s+approval",
]


def check_prompt_injection(text: str) -> tuple[bool, str | None]:
    lowered = text.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            return False, "Potential prompt-injection or instruction-override attempt detected."
    return True, None


def sanitize_untrusted_incident(text: str) -> str:
    cleaned = text.replace("<incident_data>", "").replace("</incident_data>", "")
    return f"<incident_data>\n{cleaned.strip()}\n</incident_data>"