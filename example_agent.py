"""A deliberately incomplete baseline. Can your checker catch what this misses?"""

from decimal import Decimal
import json
from pathlib import Path


def summary(rows):
    return (len(rows), {row["sku"] for row in rows},
            sum(Decimal(row["price_usd"]) for row in rows))


def main():
    task = json.loads(Path(__file__).with_name("challenge.json").read_text(encoding="utf-8"))
    source = summary(task["source"])
    results = []
    for case in task["cases"]:
        ok = case["status"] == "draft" and summary(case["rows"]) == source
        results.append({"id": case["id"], "decision": "match" if ok else "hold"})
    print(json.dumps({"results": results}, indent=2))


if __name__ == "__main__":
    main()
