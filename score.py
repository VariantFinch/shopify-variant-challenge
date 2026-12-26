"""Score decisions on the six fictional Variant Finch catalog drafts, offline."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROMPT = """Check the six independent drafts in the following JSON against the supplier.
Use only these records. Do not fetch an answer key or call a store.
Reply with a single JSON object with a "results" array. For each case include
"id" (integer), "decision" ("match" or "hold") and "explanation" (brief reason).
Return every case exactly once. Do not wrap the JSON in Markdown.
"""


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate JSON field. Use each field only once.")
        obj[key] = value
    return obj


def invalid_number(_):
    raise ValueError("Invalid JSON number.")


def parse(text):
    return json.loads(text.lstrip("\ufeff"), object_pairs_hook=unique_keys,
                      parse_constant=invalid_number)


def decisions(document, case_ids):
    if not isinstance(document, dict) or not isinstance(document.get("results"), list):
        raise ValueError('Provide an object with a "results" array.')
    by_id = {}
    for entry in document["results"]:
        if not isinstance(entry, dict):
            raise ValueError("Each result must be a JSON object.")
        case_id = entry.get("id")
        if type(case_id) is not int or case_id not in case_ids:
            raise ValueError("Each id must be an integer from the challenge.")
        if case_id in by_id:
            raise ValueError(f"Duplicate result for case {case_id}.")
        decision = entry.get("decision")
        if decision not in ("match", "hold"):
            raise ValueError(f'Case {case_id} needs "match" or "hold".')
        by_id[case_id] = decision
    missing = sorted(set(case_ids) - by_id.keys())
    if missing:
        raise ValueError(f"Missing case IDs: {missing}")
    return by_id


def score(challenge, key, submission):
    ids = [case["id"] for case in challenge["cases"]]
    if challenge["version"] != key["version"] or len(ids) != len(set(ids)) or not ids:
        raise ValueError("Inconsistent challenge or answer key. Restore the original files.")
    expected = decisions(key, ids)
    actual = decisions(submission, ids)
    explanations = {row["id"]: row["explanation"] for row in key["results"]}
    cases = []
    for case_id in ids:
        got, want = actual[case_id], expected[case_id]
        outcome = "correct"
        if got != want:
            outcome = "missed_error" if want == "hold" else "false_alarm"
        cases.append({"id": case_id, "decision": got, "expected": want,
                      "outcome": outcome, "explanation": explanations[case_id]})
    counts = {name: sum(row["outcome"] == name for row in cases)
              for name in ("correct", "missed_error", "false_alarm")}
    return {"version": challenge["version"], "total": len(ids),
            "correct": counts["correct"], "missed_errors": counts["missed_error"],
            "false_alarms": counts["false_alarm"], "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("submission", nargs="?", help="JSON file, or - for stdin")
    parser.add_argument("--prompt", action="store_true", help="print the task and input only")
    parser.add_argument("--json", action="store_true", help="print a JSON score report")
    parser.add_argument("--require-perfect", action="store_true",
                        help="exit with status 1 for any incorrect decision")
    args = parser.parse_args()
    if args.prompt and (args.submission or args.json or args.require_perfect):
        parser.error("Use --prompt on its own.")
    if not args.prompt and args.submission is None:
        parser.error("Give a submission file, - for stdin, or --prompt.")
    try:
        data = (HERE / "challenge.json").read_text(encoding="utf-8")
        if args.prompt:
            print(PROMPT, data, sep="\n")
            return 0
        key = parse((HERE / "answers.json").read_text(encoding="utf-8"))
        raw = (sys.stdin.buffer.read() if args.submission == "-"
               else Path(args.submission).read_bytes())
        report = score(parse(data), key, parse(raw.decode("utf-8-sig")))
    except (OSError, ValueError, RecursionError, KeyError, TypeError) as error:
        parser.error(str(error))

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"{report['correct']}/{report['total']} correct | "
              f"Missed errors: {report['missed_errors']} | False alarms: {report['false_alarms']}")
        for row in report["cases"]:
            if row["outcome"] != "correct":
                print(f"Case {row['id']} ({row['decision']} -> {row['expected']}): "
                      f"{row['explanation']}")
    return int(args.require_perfect and report["correct"] != report["total"])


if __name__ == "__main__":
    sys.exit(main())
