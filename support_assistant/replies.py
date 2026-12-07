"""Reply generation, policy guardrails and conservative template fallback."""
from pathlib import Path
import re
from .llm import HuggingFaceLLM

TEMPLATES = {
"payment_failed": "Hello, sorry for the trouble. If the amount was debited, it is automatically reversed within 5-7 working days. Please share your UPI transaction ID so we can check the payment.",
"refund_request": "Hello, a full refund is available within 7 days of purchase if less than 30% of the course has been watched. Otherwise, a refund is not available, but we can offer a course switch. Please share your purchase date and course progress.",
"certificate_not_received": "Hello, certificates are issued within 24 hours of passing the final test. Name corrections take 48 hours. Please share your registered mobile number so we can check the status.",
"login_issue": "Hello, sorry about the login trouble. Please share your registered mobile number or email (never your password or OTP), and we will help check your account.",
"course_access": "Hello, sorry you cannot access the course. Please share your registered mobile number and course name so we can check your access.",
"price_question": "Hello, each course costs Rs 249, and Data Analytics Pro costs Rs 1,499. Discount codes are not available right now, and EMI is not available.",
"job_guarantee_question": "Hello, we do not promise a job, placement or internship. The course provides skills, a certificate and practice to help you prepare.",
"stop_messages": "You have been unsubscribed.",
}
HINGLISH_WORDS = set("kya hai nahi nhi mat bhejo kab milega chahiye paisa kat gaya gayi ho ke baad dilwaoge itna mehenga kyun galti se liya tha khula khul raha rahi mein jata karte mujhe mera meri".split())

def is_hinglish(message):
    words = re.findall(r"[a-z]+", (message or "").lower())
    return any(word in HINGLISH_WORDS for word in words)

def valid_reply(reply, intent):
    if not reply or len(reply.split()) >= 60:
        return False
    if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", reply):
        return False
    if intent == "stop_messages":
        return len(reply.split()) <= 12 and not re.search(r"\?|please share|also|additionally", reply, re.I)
    return True

def _language_fallback(intent, message):
    reply = TEMPLATES[intent]
    if not is_hinglish(message):
        return reply
    # Short, policy-faithful Hinglish templates.
    hi = {
      "payment_failed": "Namaste, agar paisa debit hua hai toh auto-reversal 5-7 working days mein hota hai. Kripya UPI transaction ID share karein, taaki hum payment check kar sakein.",
      "refund_request": "Namaste, purchase ke 7 din ke andar aur 30% se kam course dekhne par full refund mil sakta hai. Warna refund nahi hoga, lekin course switch kar sakte hain. Purchase date aur progress batayein.",
      "certificate_not_received": "Namaste, final test pass karne ke 24 ghante ke andar certificate issue hota hai. Name correction mein 48 ghante lagte hain. Kripya registered mobile number share karein.",
      "login_issue": "Namaste, login dikkat ke liye khed hai. Kripya registered mobile number ya email share karein. Password ya OTP share na karein.",
      "course_access": "Namaste, course access ki dikkat ke liye khed hai. Kripya registered mobile number aur course ka naam share karein, hum access check karenge.",
      "price_question": "Namaste, har course Rs 249 ka hai aur Data Analytics Pro Rs 1,499 ka hai. Abhi discount codes aur EMI available nahi hain.",
      "job_guarantee_question": "Namaste, hum job, placement ya internship ka vaada nahi karte. Course skills, certificate aur practice deta hai.",
      "stop_messages": "Aap unsubscribe ho gaye hain.",
    }
    return hi[intent]

def draft_reply(message, intent, policy_text, llm=None):
    if intent not in TEMPLATES:
        raise ValueError(f"Unknown intent: {intent}")
    llm = llm or HuggingFaceLLM()
    prompt = (Path(__file__).parent / "prompts" / "draft_system.txt").read_text(encoding="utf-8")
    try:
        candidate = llm.chat(
            [{"role": "system", "content": prompt + "\n\nREPLY POLICY:\n" + policy_text},
             {"role": "user", "content": f"Intent: {intent}\nCustomer message: {message}"}],
            max_tokens=180, temperature=0.2
        ).strip().strip('"')
        if valid_reply(candidate, intent):
            return candidate, "huggingface"
    except Exception:
        pass
    fallback = _language_fallback(intent, message)
    if not valid_reply(fallback, intent):
        fallback = TEMPLATES[intent]
    return fallback, "template_fallback"
