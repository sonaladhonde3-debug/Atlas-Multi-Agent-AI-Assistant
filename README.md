# ATLAS L0: email → evidence-backed tasks

First build phase of **ATLAS**, a personal AI chief of staff. This phase answers one question: *can we reliably turn real emails into tasks, events and commitments, with quoted proof and correct dates?* It's a pipeline you run from the command line. There is no UI, database or reminders yet.

```
Gmail (read-only) → clean → LLM extraction → evidence check → date resolution → results.jsonl → eval
```

## What it does

- Fetches your recent emails with a **read-only** Gmail scope (Spam and Trash excluded).
- Cleans them: HTML to text, strips quoted replies, zero-width characters and hidden text.
- Makes one structured LLM call per email (Gemini, JSON schema enforced). The model has **no tools** and treats the email as untrusted data.
- **Rejects any item whose evidence quote isn't verbatim in the email.**
- Resolves dates **in code** (DD/MM order, email send date as the base, timezone-aware). The LLM never produces the final date.
- Marks every item `suggested`. Nothing is auto-confirmed.
- Scores the results against your hand-labeled set.

## Project layout

| File | Purpose |
|---|---|
| `schema.py` | Pydantic contract for extraction results and emails |
| `clean.py` | Email cleaning (pure functions) |
| `dates.py` | Deterministic date and time resolution |
| `llm.py` | The only file that talks to the model. Swap providers here |
| `extract.py` | Pipeline runner → `out/results.jsonl` |
| `gmail_fetch.py` | Read-only Gmail fetch → `emails.json` |
| `eval.py` | Precision, recall, date/owner accuracy, false-positive rate |
| `test_offline.py` | Offline tests (no API key or Gmail needed) |
| `.env.example` | Config template |

## Setup

Requires Python 3.10+.

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python test_offline.py            # expect: all offline tests passed
```

### 1. Gemini key
Create a key in Google AI Studio, then copy `.env.example` to `.env`:

```
GEMINI_API_KEY=your_key
ATLAS_MODEL=gemini-3.5-flash-lite
ATLAS_TZ=Asia/Kolkata
```

Model IDs change. Copy the exact name from AI Studio if you get "model not found".

> **Privacy:** the Gemini free tier may use your content to improve Google's products. Use it only on your own non-sensitive mail (no banking, OTPs, medical or private threads). Use the paid tier for anyone else's email.

### 2. Gmail access (one-time)
1. Create a project in Google Cloud Console (use a **personal** Gmail, not a college Workspace account).
2. Enable the **Gmail API**.
3. Configure the **OAuth consent screen**: External, publishing status **Testing**, and add your own address as a **test user**.
4. Create an **OAuth client ID** of type **Desktop app**, download the JSON, rename it `credentials.json`, and put it in this folder.

If the console keeps redirecting between accounts, use an incognito window or a separate browser profile signed into just one account.

## Run

```bash
python gmail_fetch.py 30                 # last 30 days → emails.json (opens a browser to log in)
# Remove sensitive emails from emails.json if you're on the free tier
python extract.py emails.json            # → out/results.jsonl
python eval.py labels.json out/results.jsonl
```

- On first login Google shows "hasn't verified this app". That's expected in testing mode. Click Advanced and continue.
- In testing mode the token expires after about a week. Delete `token.json` and re-run if login fails.
- If you hit rate limits, add `time.sleep(4)` in the loop in `extract.py`, or run smaller batches.

## Labeling format (`labels.json`)

```json
{
  "<gmail message id>": [
    {"title": "Submit DS assignment", "date": "2026-12-04", "owner": "me"}
  ],
  "<another id>": []
}
```

- `[]` means no actionable item. **Make most of your ~100 labels negatives**, because that's what a real inbox looks like.
- `date` is `YYYY-MM-DD` or `null`.

## Reading the eval

| Metric | Meaning | Starting target |
|---|---|---|
| Item precision | How often shown items are real | ≥90% for anything that would interrupt a user |
| Item recall | How many real items were found | High, especially for deadlines under 72h |
| Date accuracy | Resolved date matches your label | ≥95% |
| Owner accuracy | "me" vs "other" correct | High |
| False positives on negatives | Tasks invented from junk mail | Low |
| Rejected for missing evidence | Model quoted text not in the email | Lower is better |

Targets are starting points, not standards.

## Output format (`out/results.jsonl`)

One JSON object per email: `email_id`, `thread_id`, `sent_at`, `items[]`, `rejected[]`, `error`, `usage`. Each item has `type`, `title`, `owner`, `date_phrase`, resolved `date` (`resolved`, `precision`, `status`), `interpretation`, `change`, `evidence`, `confidence`, and `status: "suggested"`.

## Security notes

- Scope is `gmail.readonly` only. No send, modify or delete.
- Email is untrusted. The model has no tools and returns JSON only. Hidden HTML text is stripped.
- Never commit `.env`, `credentials.json` or `token.json`. Add them to `.gitignore`.
- `emails.json` and `out/` contain your real email content, so keep them private and delete them when done.

## Known limitations

- No prefilter yet, so every email costs an LLM call.
- No Calendar, PDF attachments, threading context, or dedupe across sources.
- Relative dates like "Friday" sent on a Friday, or "next Friday", can resolve ambiguously. Add cases to `test_offline.py` as you find them.
- The `google-genai` call shape and model IDs may need adjusting to current docs. Fix `llm.py` only.

## What comes next

Review feed (Confirm / Edit / Dismiss) → morning briefing → prefilter and job queue → real onboarding and forward/paste → reminders, dedupe, calendar read. See `PROJECT_CONTEXT.md` for the full plan, decisions and open questions.
