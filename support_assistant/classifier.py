"""LLM-first classification with strict validation and deterministic fallback."""
import json
import re
from pathlib import Path
from .config import BATCH_SIZE
from .llm import HuggingFaceLLM
from .rules import rule_classify, fallback_classify

def _extract_json(raw: str):
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("Model did not return a JSON object.")
    return json.loads(raw[start:end + 1])

def classify_messages(rows, intents, policy_text, llm=None, log=print):
    """Classify every row. LLM is attempted first; fallback is explicit in metadata."""
    llm = llm or HuggingFaceLLM()
    results = {}
    system = Path(__file__).parent / "prompts" / "classify_system.txt"
    prompt = system.read_text(encoding="utf-8")
    for start in range(0, len(rows), BATCH_SIZE):
        batch = rows[start:start + BATCH_SIZE]
        messages = [{"message_id": r["message_id"], "message": r["message"]} for r in batch]
        try:
            raw = llm.chat(
                [{"role": "system", "content": prompt + "\n\nPOLICY:\n" + policy_text},
                 {"role": "user", "content": json.dumps(
                     {"allowed_intents": intents, "messages": messages},
                     ensure_ascii=False)}],
                max_tokens=1800, temperature=0.0
            )
            parsed = _extract_json(raw)
            for item in parsed.get("results", []):
                mid, intent = str(item.get("message_id", "")), item.get("intent")
                if intent in intents:
                    try:
                        confidence = float(item.get("confidence", 0.75))
                    except (TypeError, ValueError):
                        confidence = 0.75
                    results[mid] = (intent, max(0.0, min(1.0, confidence)), "huggingface")
            missing = [r for r in batch if r["message_id"] not in results]
            if missing:
                log(f"Batch {start // BATCH_SIZE + 1}: {len(missing)} invalid/missing model labels; applying fallback.")
        except Exception as exc:
            log(f"Batch {start // BATCH_SIZE + 1}: HF classification failed ({exc}); applying fallback.")
        for row in batch:
            if row["message_id"] not in results:
                intent = rule_classify(row["message"])
                if intent:
                    results[row["message_id"]] = (intent, 0.70, "rule_fallback")
                else:
                    results[row["message_id"]] = (fallback_classify(row["message"]), 0.35, "similarity_fallback")
    return results
