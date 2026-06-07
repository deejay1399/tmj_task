import csv
import sys
import argparse
import re
from datetime import date, datetime
from difflib import SequenceMatcher
from pathlib import Path

REFERENCE_DATE      = date(2026, 5, 29)
QUIET_DAYS          = 21
FUZZY_CUTOFF        = 0.85
OUTPUT_CSV          = "quiet_tutors.csv"

def norm(name: str) -> str:
    return " ".join(name.strip().lower().split())

def name_parts(name: str) -> list[str]:
    cleaned = re.sub(r"[^a-z0-9\s]", "", norm(name))
    return cleaned.split()

def token_sort(name: str) -> str:
    return " ".join(sorted(norm(name).split()))

def fuzzy(a: str, b: str) -> float:
    return SequenceMatcher(None, token_sort(a), token_sort(b)).ratio()

def best_match(log_name: str, roster: list[str]) -> tuple[str | None, float]:
    best, score = None, 0.0
    for r in roster:
        s = fuzzy(log_name, r)
        if s > score:
            score, best = s, r
    return (best, score) if score >= FUZZY_CUTOFF else (None, score)

def alias_match(log_name: str, roster: list[str]) -> str | None:
    log = name_parts(log_name)
    if len(log) < 2:
        return None

    log_first = log[0]
    log_last = log[-1]
    matches = []

    for candidate in roster:
        parts = name_parts(candidate)
        if len(parts) < 2:
            continue

        first = parts[0]
        last = parts[-1]
        same_last = log_last == last
        same_first = log_first == first
        first_initial = len(log_first) == 1 and first.startswith(log_first)
        first_prefix = len(log_first) >= 3 and first.startswith(log_first)

        if same_last and (same_first or first_initial or first_prefix):
            matches.append(candidate)

    return matches[0] if len(matches) == 1 else None

def parse_date(raw: str) -> date | None:
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(raw.strip(), fmt).date()
        except ValueError:
            continue
    return None

def urgency(days: int | None) -> str:
    if days is None or days >= 90: return "CRITICAL — never / 90+ days"
    if days >= 42:                  return "HIGH — 6+ weeks"
    return                                  "QUIET — 3+ weeks"

def load_tutors(path: str) -> dict[str, dict]:
    tutors = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            row = {k.strip(): v.strip() for k, v in row.items()}
            key = norm(row.get("name", ""))
            if key:
                tutors[key] = row
    return tutors

def load_sessions(path: str) -> list[dict]:
    sessions, skipped = [], 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        for i, row in enumerate(csv.DictReader(f), start=2):
            row = {k.strip(): v.strip() for k, v in row.items()}
            parsed = parse_date(row.get("date", ""))
            if parsed is None:
                print(f"  [SKIP] Row {i}: bad date '{row.get('date')}'")
                skipped += 1
                continue
            row["_date"] = parsed
            sessions.append(row)
    if skipped:
        print(f"  → {skipped} rows skipped\n")
    return sessions

def last_seen_per_tutor(
    sessions: list[dict], tutors: dict[str, dict]
) -> tuple[dict[str, date], list[dict]]:
    roster   = list(tutors.keys())
    cache:     dict[str, str | None] = {}
    last_seen: dict[str, date]       = {}
    unmatched: list[dict]            = []

    for row in sessions:
        log = norm(row.get("tutor_name", ""))
        if not log:
            continue

        if log not in cache:
            if log in tutors:
                cache[log] = log
            else:
                matched = alias_match(log, roster)
                if matched:
                    cache[log] = matched
                    canonical = tutors[matched]["name"]
                    print(f"  [ALIAS] '{row['tutor_name']}' → '{canonical}'")
                else:
                    matched, score = best_match(log, roster)
                    cache[log] = matched
                    if matched:
                        canonical = tutors[matched]["name"]
                        print(f"  [FUZZY] '{row['tutor_name']}' → '{canonical}' ({score:.2f})")

        key = cache[log]
        if key is None:
            unmatched.append(row)
        elif row["_date"] > last_seen.get(key, date.min):
            last_seen[key] = row["_date"]

    return last_seen, unmatched

def build_report(
    tutors: dict[str, dict],
    last_seen: dict[str, date],
    ref: date,
    threshold: int,
) -> list[dict]:
    rows = []
    for key, info in tutors.items():
        if key in last_seen:
            last  = last_seen[key]
            days  = (ref - last).days
            last_str = last.isoformat()
        else:
            last_str, days = "Never", None

        quiet = days is None or days >= threshold
        if not quiet:
            continue

        sort_key = days if days is not None else 9999
        rows.append({
            "tutor_id":     info.get("tutor_id", ""),
            "name":         info.get("name", ""),
            "subject":      info.get("subject", ""),
            "phone":        info.get("phone", ""),
            "email":        info.get("email", ""),
            "last_session": last_str,
            "days_inactive": days if days is not None else "Never",
            "urgency":      urgency(days),
            "_sort":        sort_key,
        })

    return sorted(rows, key=lambda r: r["_sort"], reverse=True)

def print_report(report, unmatched, ref, threshold):
    bar = "─" * 66
    print(f"\n{'═'*66}")
    print(f"  TMJ TUTORING — QUIET TUTOR REPORT")
    print(f"  As of: {ref}  |  Threshold: {threshold} days ({threshold//7} weeks)")
    print(f"  Quiet tutors found: {len(report)}")
    print(f"{'═'*66}\n")

    if not report:
        print("  ✅ All tutors active within threshold.\n")
        return

    for r in report:
        flag = "🔴" if "CRITICAL" in r["urgency"] else "🟠" if "HIGH" in r["urgency"] else "🟡"
        print(f"  {flag}  {r['urgency']}")
        print(f"     ID      : {r['tutor_id']}")
        print(f"     Name    : {r['name']}  [{r['subject']}]")
        print(f"     Contact : {r['phone']}  |  {r['email']}")
        print(f"     Silent for {r['days_inactive']} days  (last: {r['last_session']})")
        print(f"  {bar}")

    if unmatched:
        seen = set()
        print(f"\n  ⚠️  {len(unmatched)} session rows could not be matched — review manually:")
        for row in unmatched:
            n = row.get("tutor_name", "(blank)")
            if n not in seen:
                print(f"     • '{n}'  [{row.get('date')}]")
                seen.add(n)
        print()

def write_csv(report, path):
    if not report:
        return
    fields = ["tutor_id","name","subject","phone","email","last_session","days_inactive","urgency"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(report)
    print(f"  📄 Saved → {path}\n")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sessions",       default="sessions.csv")
    ap.add_argument("--tutors",         default="tutors.csv")
    ap.add_argument("--reference-date", default=REFERENCE_DATE.isoformat())
    ap.add_argument("--threshold-days", type=int, default=QUIET_DAYS)
    ap.add_argument("--output",         default=OUTPUT_CSV)
    args = ap.parse_args()

    ref       = datetime.strptime(args.reference_date, "%Y-%m-%d").date()
    threshold = args.threshold_days

    for p in [args.tutors, args.sessions]:
        if not Path(p).exists():
            print(f"ERROR: file not found — {p}", file=sys.stderr); sys.exit(1)

    print(f"\nLoading {args.tutors}...")
    tutors = load_tutors(args.tutors)
    print(f"  → {len(tutors)} tutors\n")

    print(f"Loading {args.sessions}...")
    sessions = load_sessions(args.sessions)
    print(f"  → {len(sessions)} sessions\n")

    print("Matching names...")
    last_seen, unmatched = last_seen_per_tutor(sessions, tutors)
    print(f"  → {len(last_seen)} matched  |  {len(unmatched)} unmatched\n")

    report = build_report(tutors, last_seen, ref, threshold)
    print_report(report, unmatched, ref, threshold)
    write_csv(report, args.output)

if __name__ == "__main__":
    main()
