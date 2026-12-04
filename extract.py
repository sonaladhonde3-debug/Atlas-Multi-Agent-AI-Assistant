"""Run: python extract.py emails.json  ->  out/results.jsonl"""
import json, os, re, sys
from pathlib import Path
from dotenv import load_dotenv
from pydantic import ValidationError
from schema import Email
from clean import clean_body
from dates import resolve

load_dotenv()
TZ = os.getenv("ATLAS_TZ", "Asia/Kolkata")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def evidence_ok(evidence: str, text: str) -> bool:
    return bool(evidence) and norm(evidence) in norm(text)


def process(email: Email, llm_fn) -> dict:
    text = clean_body(email.body)
    out = {"email_id": email.id, "thread_id": email.thread_id, "sent_at": email.sent_at,
           "items": [], "rejected": [], "error": None, "usage": {}}
    if not text:
        out["error"] = "empty_after_clean"
        return out
    result = None
    for attempt in range(2):  # one retry on malformed output
        try:
            result, out["usage"] = llm_fn(email.subject, email.sender, email.sent_at, text)
            break
        except (ValidationError, ValueError) as e:
            out["error"] = f"invalid_output: {e}"
    if result is None:
        return out
    out["error"] = None
    for it in result.items:
        d = it.model_dump()
        if not evidence_ok(it.evidence, text):   # no verifiable quote -> never shown
            out["rejected"].append({**d, "reason": "evidence_not_in_source"})
            continue
        d["date"] = resolve(it.date_phrase, email.sent_at, TZ)
        d["status"] = "suggested"                # nothing is confirmed automatically
        out["items"].append(d)
    return out


def main(path: str):
    from llm import extract_llm
    emails = [Email(**e) for e in json.loads(Path(path).read_text())]
    Path("out").mkdir(exist_ok=True)
    with open("out/results.jsonl", "w") as f:
        for i, e in enumerate(emails, 1):
            r = process(e, extract_llm)
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"[{i}/{len(emails)}] {e.subject[:50]!r}: {len(r['items'])} items, {len(r['rejected'])} rejected, err={r['error']}")


if __name__ == "__main__":
    main(sys.argv[1])
