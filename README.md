# Pehla Kadam — Support Triage Assistant

A modular Tkinter desktop application for the Beep Gen AI Tools & Automation task.

## What it does

- Reads `support_messages_200.csv` (required columns: `message_id`, `message`).
- Reads the supplied `reply_policy.txt` and extracts its exact eight intent labels.
- Uses a Hugging Face chat model to classify every message into exactly one allowed intent.
- Uses deterministic rules/similarity only when the model request or its output fails. These fallbacks are recorded in `run_report_*.json`.
- Drafts up to 10 replies, selecting one message per available intent first, then filling the remaining slots.
- Enforces fewer than 60 words, no emojis, policy-only content, and a one-line STOP response.
- Writes a timestamped `output_YYYY-MM-DD_HH-MM-SS.csv` with exactly:
  `message_id,intent,draft_reply`
- Writes a timestamped JSON run report with intent totals, fallback counts, request count and token usage when returned by the provider.

## Project structure

```text
pehla_kadam_support_assistant/
├── app.py
├── reply_policy.txt
├── requirements.txt
├── .env.example
├── README.md
├── support_assistant/
│   ├── config.py
│   ├── policy.py
│   ├── llm.py
│   ├── classifier.py
│   ├── rules.py
│   ├── replies.py
│   ├── pipeline.py
│   ├── gui.py
│   └── prompts/
│       ├── classify_system.txt
│       └── draft_system.txt
└── tests/
```

## Setup (Windows)

1. Install Python 3.10 or newer.
2. Extract the ZIP.
3. Open Command Prompt in the extracted folder:
   ```bat
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. Create a Hugging Face access token with Inference Providers permission:
   https://huggingface.co/settings/tokens
5. Run:
   ```bat
   py app.py
   ```
6. In the app, select the support CSV, policy TXT and output folder. Paste your HF token and click **Run workflow**.

The token is not saved to disk by this app. It is held in memory for the current run. You can also set `HF_TOKEN` in your environment before launch.

## Model and Hugging Face usage

Default model: `Qwen/Qwen2.5-7B-Instruct-1M` through the Hugging Face Inference Providers OpenAI-compatible router:
`https://router.huggingface.co/v1/chat/completions`

You can change the model in the GUI. The selected model must currently be served by an Inference Provider and accessible to your token.

**Important cost honesty:** Hugging Face Inference Providers are not guaranteed to be free for Free accounts. Hugging Face's current pricing documentation states Free users have no included monthly Inference Providers credits (pricing can change); requests may require purchased credits. Therefore this project uses an open-weight Hugging Face model, but does not claim hosted inference is free. Check your HF billing page before running a large batch. The app records token usage if the provider returns it, but actual provider billing is authoritative.

Pricing documentation: https://huggingface.co/docs/inference-providers/pricing

## Cost per 1,000 messages

Do not claim a fabricated fixed cost. Calculate it from actual usage:
- Let `C` = actual USD charge shown by Hugging Face for one run.
- Let `N` = number of messages processed.
- Cost per 1,000 = `(C / N) * 1000`.

For the 200-message task, multiply the observed run charge by 5 to project 1,000 messages, assuming similar message length, model, batch size and number of drafts. If the run is covered by credits, report both the cash charge for that run and the provider's normal pay-as-you-go charge separately if available. Do not label a credit-covered run as inherently free.

The JSON report includes `input_tokens_reported`, `output_tokens_reported`, and API request count when the provider returns usage. For an accurate dollar figure, compare the run's usage/cost in Hugging Face Settings → Inference Providers billing/usage.

## Output / Google Sheets

The output CSV is UTF-8 with BOM for spreadsheet compatibility. Import it into Google Sheets using **File → Import → Upload**. It contains exactly the three requested columns. Only selected 10 rows have a non-empty `draft_reply`.

## Prompt files

The exact prompts used by the workflow are in:
- `support_assistant/prompts/classify_system.txt`
- `support_assistant/prompts/draft_system.txt`

The policy file is appended to both prompts at runtime.

## Known limitations / honest caveats

- LLM labels are not guaranteed correct. Review low-confidence and fallback rows before sending anything to customers.
- The confidence value is a model-reported heuristic, not a calibrated probability.
- Hugging Face provider availability, rate limits, pricing and model routing can change.
- The workflow does not connect to WhatsApp or send messages. It only prepares a CSV for human review.
- The workflow does not create a Google Sheet automatically; import the generated CSV into Sheets.
- If no valid HF token/provider access is available, the fallback classifier still produces one of the eight labels, but its accuracy may be lower. The run report makes fallback usage visible.
