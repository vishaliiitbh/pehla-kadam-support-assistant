"""Load and validate the policy supplied with the hiring task."""
from pathlib import Path
import re

DEFAULT_INTENTS = [
    "payment_failed", "refund_request", "certificate_not_received", "login_issue",
    "course_access", "price_question", "job_guarantee_question", "stop_messages",
]

def load_policy(path: str) -> tuple[str, list[str]]:
    text = Path(path).read_text(encoding="utf-8-sig")
    match = re.search(r"Intents to use\s*\(exactly these 8\)\s*:\s*(.+)", text, re.I)
    if not match:
        match = re.search(r"Intents to use[^:]*:\s*(.+)", text, re.I)
    intents = [x.strip() for x in match.group(1).split(",") if x.strip()] if match else []
    if len(intents) != 8 or len(set(intents)) != 8:
        raise ValueError(
            "Policy must contain exactly 8 comma-separated intents after "
            "'Intents to use (exactly these 8):'."
        )
    return text, intents
