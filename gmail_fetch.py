"""Read-only Gmail fetch. Run: python gmail_fetch.py 30  -> emails.json
Needs credentials.json (OAuth desktop client) from Google Cloud Console.
Add your own account as a test user on the consent screen."""
import base64, json, sys
from email.utils import parsedate_to_datetime
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]  # read-only, nothing else


def creds():
    try:
        c = Credentials.from_authorized_user_file("token.json", SCOPES)
        if c.valid:
            return c
        if c.expired and c.refresh_token:
            c.refresh(Request())
            return c
    except Exception:
        pass
    c = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES).run_local_server(port=0)
    open("token.json", "w").write(c.to_json())
    return c


def decode(data: str) -> str:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)).decode("utf-8", "replace")


def body_of(payload) -> str:
    plain, html = [], []
    def walk(p):
        mt, data = p.get("mimeType", ""), p.get("body", {}).get("data")
        if data and mt == "text/plain": plain.append(decode(data))
        elif data and mt == "text/html": html.append(decode(data))
        for sub in p.get("parts", []) or []: walk(sub)
    walk(payload)
    return "\n".join(plain) or "\n".join(html)


def main(days: int):
    svc = build("gmail", "v1", credentials=creds())
    q = f"newer_than:{days}d"  # Spam and Trash are excluded by default
    ids, tok = [], None
    while True:
        r = svc.users().messages().list(userId="me", q=q, pageToken=tok, maxResults=100).execute()
        ids += [m["id"] for m in r.get("messages", [])]
        tok = r.get("nextPageToken")
        if not tok: break
    out = []
    for i, mid in enumerate(ids, 1):
        m = svc.users().messages().get(userId="me", id=mid, format="full").execute()
        h = {x["name"].lower(): x["value"] for x in m["payload"]["headers"]}
        try: sent = parsedate_to_datetime(h["date"]).isoformat()
        except Exception: continue
        out.append({"id": mid, "thread_id": m["threadId"], "sender": h.get("from", ""),
                    "subject": h.get("subject", ""), "sent_at": sent, "body": body_of(m["payload"])})
        if i % 50 == 0: print(f"{i}/{len(ids)}")
    json.dump(out, open("emails.json", "w"), ensure_ascii=False, indent=1)
    print(f"saved {len(out)} emails -> emails.json")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 30)
