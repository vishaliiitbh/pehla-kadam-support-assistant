"""CSV orchestration and timestamped output generation."""
import csv
import datetime as dt
from pathlib import Path
from .classifier import classify_messages
from .llm import HuggingFaceLLM
from .policy import load_policy
from .replies import draft_reply

REQUIRED_COLUMNS = {"message_id", "message"}

def read_messages(csv_path):
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("The CSV is empty.")
    if not REQUIRED_COLUMNS.issubset(rows[0].keys()):
        raise ValueError("CSV must contain columns: message_id, message")
    seen = set()
    for index, row in enumerate(rows, 1):
        row["message_id"] = (row.get("message_id") or "").strip()
        row["message"] = (row.get("message") or "").strip()
        if not row["message_id"]:
            raise ValueError(f"Row {index} has an empty message_id.")
        if row["message_id"] in seen:
            raise ValueError(f"Duplicate message_id found: {row['message_id']}")
        if not row["message"]:
            raise ValueError(f"Row {index} has an empty message.")
        seen.add(row["message_id"])
    return rows

def choose_draft_rows(rows, draft_count=10):
    """Round-robin across intents to maximize intent coverage, then fill to count."""
    chosen, used = [], set()
    intents_in_order = []
    for row in rows:
        if row["intent"] not in intents_in_order:
            intents_in_order.append(row["intent"])
    for intent in intents_in_order:
        candidate = next((r for r in rows if r["intent"] == intent and r["message_id"] not in used), None)
        if candidate and len(chosen) < draft_count:
            chosen.append(candidate)
            used.add(candidate["message_id"])
    for row in rows:
        if len(chosen) >= draft_count:
            break
        if row["message_id"] not in used:
            chosen.append(row)
            used.add(row["message_id"])
    return chosen

def run_workflow(csv_path, policy_path, output_dir, hf_token="", model=None,
                 draft_count=10, log=print, progress=lambda n, total: None):
    policy_text, intents = load_policy(policy_path)
    rows = read_messages(csv_path)
    log(f"Loaded {len(rows)} messages and {len(intents)} policy intents.")
    llm = HuggingFaceLLM(token=hf_token, model=model) if model else HuggingFaceLLM(token=hf_token)
    classified = classify_messages(rows, intents, policy_text, llm=llm, log=log)
    for row in rows:
        intent, confidence, source = classified[row["message_id"]]
        row.update(intent=intent, confidence=confidence, classification_source=source, draft_reply="")
    picks = choose_draft_rows(rows, min(max(int(draft_count), 0), len(rows)))
    log(f"Selected {len(picks)} messages for replies, prioritizing intent coverage.")
    for index, row in enumerate(picks, 1):
        reply, source = draft_reply(row["message"], row["intent"], policy_text, llm=llm)
        row["draft_reply"] = reply
        row["reply_source"] = source
        progress(index, len(picks))
        log(f"Drafted {row['message_id']} ({row['intent']}; {source}).")
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_path = out_dir / f"output_{stamp}.csv"
    # Exact requested Google-Sheet-friendly schema. Blank replies for other rows.
    with output_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["message_id", "intent", "draft_reply"])
        for row in rows:
            writer.writerow([row["message_id"], row["intent"], row["draft_reply"]])
    counts = {intent: sum(r["intent"] == intent for r in rows) for intent in intents}
    report = {
        "created_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "messages_processed": len(rows),
        "drafts_generated": len(picks),
        "intent_counts": counts,
        "classification_sources": {s: sum(r["classification_source"] == s for r in rows)
                                   for s in ("huggingface", "rule_fallback", "similarity_fallback")},
        "reply_sources": {s: sum(r.get("reply_source") == s for r in picks)
                          for s in ("huggingface", "template_fallback")},
        "model": llm.model,
        "api_requests": llm.requests,
        "input_tokens_reported": llm.input_tokens,
        "output_tokens_reported": llm.output_tokens,
        "cost_note": "Token usage is reported only when the provider returns usage. Check Hugging Face billing for actual USD cost; do not assume API calls are free."
    }
    report_path = out_dir / f"run_report_{stamp}.json"
    import json
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    log(f"Intent totals: {counts}")
    log(f"Saved CSV: {output_path}")
    log(f"Saved run report: {report_path}")
    return str(output_path), report
