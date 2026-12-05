# ATLAS: Project Context

> Personal AI Chief of Staff. Reads Gmail and Google Calendar, extracts tasks, events and commitments with evidence, and delivers a daily briefing.
> Paste this file at the start of any new chat or coding session to restore full context.
>
> **Legend:** ✅ decided by the owner · 🟡 proposed, not yet confirmed · ⚠ unverified, check before relying on it

---

## 1. One-paragraph summary

ATLAS monitors a user's email and calendar, finds the deadlines, events and promises hidden in them, shows each with a quoted source, and sends a morning briefing so nothing is missed. It does **not** act autonomously in the MVP. Everything it finds is a *suggestion* until the user confirms it. The backend, not the AI, is the final authority on any action.

**Owner:** Sonal (third-year B.Tech AI/ML, Mumbai). Solo build. Style: short prompts, concise outputs, expects autonomous technical execution.

---

## 2. Core job-to-be-done and magic moment

- **JTBD:** "Make sure I never miss a deadline, interview or promise buried in my inbox, without me triaging email."
- **Magic moment (first 5 minutes):** connect read-only, and within ~2 minutes see the next 14 days of obligations found in the last 30 days of email, each with a quoted source and link, including at least one "you almost missed this" item. Target ≥80% of shown items correct.
- **Best wedge persona:** placement-season / hackathon-heavy student (can dogfood, clustered distribution, time-bounded stakes). Monetisation persona: freelancer or consultant. Worst wedge: overloaded exec (Copilot and Gemini are bundled, high trust bar).

## 3. What ATLAS is not

Not a generic chatbot, a plain task manager, a calendar with an AI skin, an email summariser, an uncontrolled agent, or a system that creates reminders for every sentence it reads.

---

## 4. Honest assessment (summary of the teardown)

- **Startup viability:** weak to moderate today. Crowded space, platform risk, thin moat. Plausible only as a narrow vertical.
- **Portfolio value:** strong *if scoped* (measured extraction, eval harness, injection defences, approval gateway). "12 features + LangGraph" alone is not.
- **Not defensible (incumbents will ship it):** email summaries, single-mailbox extraction, daily briefing, slot suggestions, reminders.
- **Possibly defensible:** cross-vendor reconciliation, a vertical workflow (e.g. placement season), per-user correction data, trust UX and eval rigour.

### Top failure modes (severity × likelihood)
1. Distribution blocked: Gmail restricted-scope verification plus security assessment, college admin blocks, Teams admin consent
2. Wrong fields: wrong date, timezone, year or owner
3. Silent misses that create false safety
4. Over-extraction and notification fatigue
5. Sync decay: expired tokens, lost history IDs, stale data without warning
6. No daily habit, or incumbent bundling
7. Bad auto-actions (send, reschedule, delete)
8. Prompt injection through email, attachments, invites
9. Dedupe errors across sources (wrong merge is worse than a duplicate)
10. Cost and latency blowups

### Unit economics ⚠ (approximate)
Assume 100 emails/day, ~15% pass triage. Tiered (cheap prefilter plus mid-tier extraction) is roughly **$1-3 per user per month**. Frontier model on everything is $12+. Viable only with tiering. Real costs are verification, security work and support, not tokens.

---

## 5. Architecture decisions

| Decision | Status | Reasoning |
|---|---|---|
| Single FastAPI monolith plus Postgres-backed job queue | 🟡 | No Redis, brokers or microservices until measured need |
| Pipeline, not multi-agent, for the MVP | 🟡 | One LLM step plus deterministic policy. Agents add nondeterminism and cost |
| LangGraph only in v2 approval/scheduling flow | 🟡 | Human-in-the-loop interrupts are a real fit there. Skip it in the MVP |
| n8n dropped | 🟡 | Redundant next to FastAPI workers |
| Polling (5-15 min), no Pub/Sub or webhooks | 🟡 | A morning briefing doesn't need push |
| pgvector later | 🟡 | Only when semantic retrieval is proven necessary |
| LLM extraction has **no tools**, structured output only | 🟡 | Core prompt-injection defence |
| Dates resolved in code, not by the LLM | 🟡 | Accuracy and testability |
| Domain (Academic/Professional/Personal) is a **tag**, not separate storage | 🟡 | Spec's three storage domains are unvalidated |
| Authorisation is deterministic policy, never an LLM vote | 🟡 | AI output is a *proposal* only |
| WhatsApp removed | ✅ | Replaced by paste/share ingestion |
| Teams deferred | 🟡 | Admin consent and protected APIs |

### Intended stack
React + TypeScript (frontend), Python + FastAPI (backend), PostgreSQL, Pydantic, Gmail API, Google Calendar API, Gemini API (L0 uses it, ⚠ model names change, check AI Studio). LangGraph later.

### Pipeline
`fetch → dedupe → clean → prefilter → extract (1 structured call) → verify evidence → resolve dates → resolve against existing items → store (versioned, provenance) → briefing / reminders`

---

## 6. Autonomy ladder

| Level | Allowed | Examples |
|---|---|---|
| **L0 alone** | Read, extract, store as *Suggested*, build briefings, link possible duplicates, cancel reminders when the user completes or cancels something | Never marks anything complete on its own |
| **L1 one tap** | Promote suggestion to task, add events (batch), set reminders, save draft reply, merge duplicates, mark done on evidence | Approval bound to exact payload, user, target, expiry |
| **L2 explicit + payload diff** | Send email, reschedule, accept/decline invite | Not in MVP. Earned per action type |
| **Never** | Delete external data; send to recipients not already in thread; act on instructions found in email content; payments or form submissions; share files or change permissions; process Spam/Trash; auto-accept invites | |

**Promotion rule 🟡:** an action moves up a level only after ≥95% approve-without-edit over 50+ proposals.

**Approval integrity:** bound to user, action type, exact payload, recipient, target resource, expiry, unique ID. Modified, expired or consumed approvals are rejected.

---

## 7. Security principles

- Incoming email is attacker-controlled text. Private data + untrusted content + an exfiltration channel is the lethal combination.
- Strip hidden HTML and zero-width text. Never auto-fetch links. Never let the LLM call tools.
- Calendar writes (v2) go to a dedicated "ATLAS" calendar first. Undo window. No delete, ever.
- Tokens encrypted at rest (KMS). Never logged, never sent to the LLM.
- Store extracted facts, message IDs and short evidence snippets, not full bodies.
- Disconnect = purge. Per-user hard delete.
- Gmail scope: `gmail.readonly` only ⚠ (restricted scope: verification plus annual security assessment before public launch). Testing mode: ~100 test users, short-lived tokens.
- Google's Limited Use policy: no training on Gmail data. LLM vendor must be zero-retention / no-training for anyone else's mail.
- **Free-tier Gemini may use content to improve Google products. Use it only on your own non-sensitive mail.**
- Legal ⚠: India DPDP Act (consent, purpose limitation, deletion). Get a lawyer before public launch.

---

## 8. Feature list and MVP scope

| # | Feature | Tier | Notes |
|---|---|---|---|
| 1 | Onboarding | MVP (slim) | ✅ Finalised (see §9) |
| 2 | Account integration | MVP: Gmail + Calendar read, forward, paste. Teams later | ✅ Finalised (see §9) |
| 3 | Monitoring and sync | MVP: polling, prefilter, queue, PDF only | ✅ Finalised (see §9) |
| 4 | Information extraction | MVP (core) | 🟡 Not finalised. L0 code exists |
| 5 | Classification | MVP (light, tags inside extraction) | 🟡 |
| 6 | Shared memory | MVP (light: entities + provenance + feedback) | 🟡 No separate memory subsystem |
| 7 | Priority engine | MVP (simple: deadline proximity + pins + sender class) | 🟡 Weighted score only if it beats the baseline |
| 8 | Conflict/duplicate | MVP: dedupe. v2: hard overlaps | 🟡 Never auto-merge uncertain matches |
| 9 | Task/event management + manual add | MVP | 🟡 Suggested → Confirmed → Done/Dismissed |
| 10 | Approval/scheduling | v2 (gateway stub built in MVP) | 🟡 |
| 11 | Reminders | MVP (one pattern, one channel) | 🟡 Only for confirmed items |
| 12 | Morning briefing | MVP | 🟡 Main habit loop |
| 13 | Learning | MVP: log feedback only. v2: apply | 🟡 |
| 14 | Monitoring/errors | MVP (basic) | 🟡 Sync health, retries, audit log, cost cap |

**Not in MVP:** calendar write, send, reschedule, delete, Teams API, weighted priority engine, sent-mail commitment capture, configurable reminder patterns, personalisation styles, multi-domain profiles, audio/OCR/other attachments, pgvector, n8n, Pub/Sub, LangGraph.

**Cut-first if time is short:** Feature 7 and Feature 5.

### Flaws found in the original spec
1. Feature 3 "finalised" before extraction works (backwards)
2. Real-time sync premature
3. No capture of the user's own commitments (Sent mail not read)
4. Three storage domains and an 8-dimension priority score unvalidated
5. Feature 6 is mostly just the database
6. "Auto-create tasks" causes fatigue, so create as Suggested
7. Auto-updating task status could hide a real deadline
8. No feedback UI, so no learning loop or eval data
9. Flowchart: dedupe (8) comes after memory (6), and there is no untrusted-content boundary

---

## 9. Finalised feature specs (✅ Features 1-3)

### Feature 1: Onboarding
Flow: Google sign-in → plain-language consent (what is read, stored, never done, how to purge) → grant Gmail read-only + Calendar read → confirm timezone (auto-detected) → backfill starts with streaming results → then ask quiet hours (default 11pm-7am) and reminder default (default: day before + morning of).
- **Cut:** priority profiles, goals, personalisation styles, detailed working hours, location/college/course.
- **Fixed permission policy**, not user-configurable: read only, tasks created as Suggested, reminders only for confirmed items, no calendar write/send/reschedule/delete in MVP.
- Preferences carry a source (explicit vs inferred). Inferred never overrides explicit.
- Domain tag is inferred by extraction, editable on the item.

### Feature 2: Account integration
- Gmail: `gmail.readonly`, all incoming except Spam/Trash, 30-day backfill, then History API polling every 5-15 min with checkpoint. Sent mail not read in MVP.
- Calendar: read-only, 30 days back and 90 forward, incremental sync tokens, iCalUID stored for dedupe.
- Forward-to-ATLAS: unique inbound address, accept only the registered sender, SPF/DKIM check, marked `source=forwarded`. ⚠ Needs an inbound email provider and Gmail forwarding-confirmation handling.
- Paste/share box: text first (screenshots later). Covers WhatsApp and Teams.
- Single Google account per user. Teams, multi-account, push notifications are later.
- Health states: healthy, delayed, needs reconnect, revoked. Disconnect purges.

### Feature 3: Monitoring and sync
- Pipeline: fetch → dedupe → clean → prefilter → store → enqueue → hand off to extraction. Calendar events skip the prefilter.
- **Prefilter tiers:** rules (free) → small cheap model → extraction. Skipped ≠ deleted: store reason and score. "Unsure" goes to extraction. Promotions/Social/Updates are not auto-excluded (hackathon and placement mail lands there).
- Attachments: PDF only, sandboxed, size/page limits, failures flagged without blocking the message.
- Queue: Postgres table, row-locked claims, backoff, dead-letter, idempotent jobs, priority lanes (new mail over backfill, backfill newest first).
- Visibility: last-synced, pending count, stale banner. Per-user cost logging with daily cap.

---

## 10. Evaluation plan

**Ground truth:** your own ~3 months of email labeled, plus 3-5 consenting friends. 300-500 messages minimum, **mostly negatives**. Plus 100+ synthetic injection cases and Hinglish/multilingual cases.

**Label per message:** actionable?, items (type, title, deadline, owner=me?), evidence span.

**Metrics:** item precision and recall, date/owner/type accuracy, critical-item recall (deadlines under 72h, interview/OA links), duplicate and merge-error rate, confidence calibration, injection success rate, cost per email, p95 latency, **prefilter recall (measured separately)**.

**Two surfaces with different bars:** a passive feed (high recall, no pings) and an interrupt channel (reminders, calendar writes, notifications; high precision).

**Ship thresholds 🟡 (starting points):** critical-item recall ≥95%, interrupting-item precision ≥90%, date accuracy ≥95%, prefilter recall on actionable mail ≥98%, zero injection-triggered actions, cost within ~$2/user/month, 2 weeks dogfooding with ≥1 "would have missed it" win and no "ATLAS lied to me" incident.

---

## 11. Build order: thin vertical layers

Build thin slices, not complete features. Each layer reuses the one below and has a gate.

| Layer | Build only this | Gate / what it proves |
|---|---|---|
| **L0** | Notebook/script: ~100 own emails → extraction → JSON + eval | Is extraction viable? **Kill-or-continue gate** |
| **L1** | Gmail fetch + clean + store + extract from a script | Real emails become stored items |
| **L2** | Review feed: Confirm / Edit / Dismiss with evidence quotes | Real precision from real use |
| **L3** | Morning briefing by email | The daily-habit test |
| **L4** | Prefilter, job queue, retries, sync health | Cost and reliability |
| **L5** | Real onboarding, forward/paste, disconnect/purge | A second user can try it |
| **L6** | Reminders, dedupe, calendar read | Fewer misses, fewer repeats |

Rules: define the Pydantic extraction schema in L0 and treat it as a contract. Stub the policy/approval gateway from L1. Don't start a layer until the one below passes its gate. One new tool per milestone.

---

## 12. Riskiest assumptions and cheapest tests

| Assumption | Cheapest test |
|---|---|
| People will connect their inbox | Landing page with mock "grant access", or ask 20 people to forward one email |
| Extraction is accurate enough | Notebook on 300 labeled emails (1-2 days) |
| Missed deadlines are frequent and costly | Interview 15 students |
| Briefing becomes a habit | Hand-assisted daily email to 5 users for 2 weeks |
| Cost is viable | Tiered triage on one user's 30-day history with token logging |
| Verification is feasible | Read current Google requirements and cost. Try own college account for admin blocks |
| Teams accessible for target users | Ask 10 users about tenant permissions |
| Users accept suggestions | Confirm/dismiss rate in the L2 prototype |
| Injection defences hold | Red-team set in CI |
| People will pay | Waitlist price test ($0 / $5 / $10) |

---

## 13. Current status

- ✅ Features 1-3 specs finalised (MVP-slim versions above).
- ✅ **L0 code built and offline-tested** (`atlas_l0`): schema, cleaner, deterministic dates, Gemini extraction, evidence verification, Gmail fetch, eval harness. Gmail and LLM paths not yet run end to end.
- 🟡 Features 4-14 specs not yet finalised. Planned order: 4 → 9 → 8 → 5/6 → 11 → 12 → 7 → 10 → 13 → 14, possibly reordered to match the layer plan.
- **Immediate next steps:** get the Gmail OAuth working (personal account, test user), fetch 30 days, remove sensitive mail, run extraction, label ~100 emails (mostly negatives), run `eval.py`, then decide.

## 14. Open decisions

- Which Gemini model: start with `gemini-3.5-flash-lite` (free tier if available) and compare to `gemini-3.8-flash` on the same emails ⚠ verify current IDs.
- Raw-body retention (suggested: discard after extraction, keep snippets).
- Inbound email provider for forward-to-ATLAS (needs a cost check).
- Whether to attempt Google verification before beta or stay in testing mode.
- Whether Tier 1 prefilter is a small LLM or a fine-tuned classifier (start with LLM).
- Attachment malware scanning in the MVP (sandbox at minimum).
- Reminder default is a guess. Validate in the first beta.
- Screenshots in the paste box.

## 15. Known-unknowns to verify

Current Gmail restricted-scope verification requirements and cost ⚠ · Microsoft Graph consent requirements for Teams ⚠ · Gemini free-tier limits, data terms and model IDs ⚠ · `google-genai` call shape ⚠ (from memory) · competitor feature sets (Gemini in Workspace, Copilot, Superhuman, Motion, Reclaim) ⚠ · pricing figures throughout ⚠.

---

## 16. Instructions for any AI assistant using this file

- Be brutally honest. Flag uncertainty instead of guessing. Challenge overengineering.
- Prefer real and shippable over impressive. Keep outputs concise and conversational.
- Don't re-litigate ✅ decisions without a reason. Treat 🟡 items as open to challenge.
- The user delegates implementation. Execute autonomously, and ask only when blocked.
- Never design anything where an LLM output directly authorises an external action.
