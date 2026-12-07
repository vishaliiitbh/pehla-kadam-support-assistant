"""Transparent offline fallback rules; LLM remains the primary classifier."""
import difflib
import re

RULES = [
    ("stop_messages", r"\bstop\b|unsubscribe|mat bhejo|remove my number|do not (message|contact)"),
    ("job_guarantee_question", r"\bjobs?\b|placement|internship|compan(y|ies)|hiring|salary"),
    ("refund_request", r"refund|cancel my order|return my money|money back"),
    ("price_question", r"price|discount|coupon|promo|\bemi\b|mehenga|mahenga|expensive|\bcost\b|\bfees?\b|kitne ka"),
    ("payment_failed", r"payment failed|transaction failed|amount gone|paisa kat|deducted|debited|payment pending|shows payment|pending"),
    ("certificate_not_received", r"certificat|certi\b"),
    ("login_issue", r"login|log in|\botp\b|password|user not found|logout|sign in"),
    ("course_access", r"locked|khul|not loading|audio|video|lesson|module|purchased course|access|open"),
]
COMPILED = [(intent, re.compile(pattern, re.I)) for intent, pattern in RULES]
EXAMPLES = {
    "payment_failed": "payment failed money debited amount deducted transaction pending",
    "refund_request": "i want my money back please refund cancel purchase",
    "certificate_not_received": "where is my certificate not received certificate",
    "login_issue": "cannot login otp password sign in account",
    "course_access": "course not opening content missing module locked access",
    "price_question": "how much does the course cost fees discount emi",
    "job_guarantee_question": "will i get a job placement internship companies hire",
    "stop_messages": "stop messaging me unsubscribe remove my number",
}

def rule_classify(message):
    text = (message or "").strip()
    # Resolve the high-impact overlap: debited payment + no access is a payment issue.
    if re.search(r"debit|deduct|paisa kat|amount gone", text, re.I) and re.search(r"access|course|module", text, re.I):
        return "payment_failed"
    for intent, pattern in COMPILED:
        if pattern.search(text):
            return intent
    return None

def fallback_classify(message):
    msg = (message or "").lower()
    return max(EXAMPLES, key=lambda key: difflib.SequenceMatcher(None, msg, EXAMPLES[key]).ratio())
