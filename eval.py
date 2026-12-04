"""Run: python eval.py labels.json out/results.jsonl
labels.json: {"<email_id>": [{"title": "...", "date": "YYYY-MM-DD" or null, "owner": "me"}]}
Emails with no actionable items: label them as []. Include plenty (most real mail is negative)."""
import json, re, sys


def toks(s): return set(re.findall(r"\w+", s.lower()))
def jacc(a, b): a, b = toks(a), toks(b); return len(a & b) / len(a | b) if a | b else 0


def main(labels_path, results_path):
    labels = json.load(open(labels_path))
    preds = {}
    for line in open(results_path):
        r = json.loads(line); preds[r["email_id"]] = r
    tp = fp = fn = date_ok = own_ok = 0
    neg_total = neg_fp = ev_rej = ev_total = 0
    for eid, gold in labels.items():
        p = preds.get(eid, {"items": [], "rejected": []})
        ev_total += len(p["items"]) + len(p["rejected"]); ev_rej += len(p["rejected"])
        if not gold:
            neg_total += 1; neg_fp += bool(p["items"])
        used = set()
        for g in gold:
            best, bj = None, 0.4
            for i, it in enumerate(p["items"]):
                j = jacc(g["title"], it["title"])
                if i not in used and j >= bj: best, bj = i, j
            if best is None: fn += 1; continue
            used.add(best); tp += 1
            it = p["items"][best]
            got = (it["date"]["resolved"] or "")[:10] or None
            date_ok += (got == g.get("date")); own_ok += (it["owner"] == g.get("owner", it["owner"]))
        fp += len(p["items"]) - len(used)
    prec = tp / (tp + fp) if tp + fp else 0
    rec = tp / (tp + fn) if tp + fn else 0
    print(f"emails labeled: {len(labels)}  (negatives: {neg_total})")
    print(f"item precision: {prec:.2%}   item recall: {rec:.2%}")
    print(f"date accuracy (matched items): {date_ok/tp:.2%}" if tp else "date accuracy: n/a")
    print(f"owner accuracy (matched items): {own_ok/tp:.2%}" if tp else "owner accuracy: n/a")
    print(f"false-positive rate on negative emails: {neg_fp/neg_total:.2%}" if neg_total else "no negatives labeled!")
    print(f"items rejected for missing evidence: {ev_rej}/{ev_total}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
