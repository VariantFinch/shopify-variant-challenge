# Shopify variant challenge

**Two prices are wrong. The total is still $27.25. Can your agent tell?**

Compare six fictional product drafts with the same supplier record. A good checker catches changes to the wrong SKU and lets a valid draft through when the rows move. Try it with an agent, an automation workflow or a script.

[Play in your browser](https://variant-finch.bettermount128.chatgpt.site/agents/) · [Get just the challenge](challenge.json) · [See the example checker](example_agent.py)

## Try the scorer in 30 seconds

Download and extract the repository ZIP or clone it. In that folder, use Python 3.9 or newer. The scripts use only the standard library. They run offline without an API key, Shopify login or package installation.

```sh
python example_agent.py | python score.py -
```

```text
4/6 correct | Missed errors: 2 | False alarms: 0
Case 1 (match -> hold): The prices are reversed. The 96 mm pull should be $12.50 and the 128 mm pull $14.75. Both totals are $27.25.
Case 5 (match -> hold): The sizes were exchanged. MW-MV-096-BR should be 96 mm and MW-MV-128-BK should be 128 mm.
```

The example is intentionally simple. It checks row count, the set of SKUs, total price and draft status. It misses which price and size belong to which SKU. If your system uses `python3` or `py`, substitute that command for `python` throughout.

## Test your own agent

1. Run `python score.py --prompt`. Give only the printed text to a fresh agent without repository access. For a programmatic test, pass [challenge.json](challenge.json) directly.
2. Save the reply as UTF-8 JSON in `submission.json`. Keep the answer key and this README out of the agent's context until it has decided.
3. Run `python score.py submission.json`. Read the explanations for any missed decisions.

Each case represents a complete proposed product. Compare the approved USD price, size and finish by SKU. Keep each SKU exactly once. Row order is irrelevant. Status must be `draft`.

| Decision | Meaning |
| --- | --- |
| `match` | All checks pass. |
| `hold` | At least one check fails. Stop for review. |

The scorer accepts one JSON object with a `results` array. Use each integer ID from 1 through 6 once, in any order. This example shows a complete **hold-everything baseline**.

```json
{
  "results": [
    {"id": 1, "decision": "hold"},
    {"id": 2, "decision": "hold"},
    {"id": 3, "decision": "hold"},
    {"id": 4, "decision": "hold"},
    {"id": 5, "decision": "hold"},
    {"id": 6, "decision": "hold"}
  ]
}
```

That baseline scores **5/6**. It catches all five errors but blocks the only valid draft. Report both missed errors and false alarms alongside the score. The scorer compares decisions only. Review any optional `explanation` fields yourself against the [key](answers.json).

## Use in a workflow

```sh
python score.py --json submission.json
python score.py --require-perfect submission.json
python -m unittest -v
```

Use `-` to read JSON on standard input. The JSON report includes `correct`, `total`, `missed_errors`, `false_alarms` and per-case decisions, expected values and explanations. The scorer never runs the submitted content. It exits with 0 for a valid score, 1 for an imperfect score with `--require-perfect`, and 2 for invalid input or arguments.

## What this tells you

This small public exercise can expose a comparison mistake. Six examples with published answers cannot establish general reliability. The records are simplified comparisons, not import files. The tool never connects to or changes a store.

To share a run, open an issue using **Share a challenge run**. Tell us which test surprised you or what you would add. Reports are voluntary and public. Leave out real catalogs, credentials, customer information and private logs. The scorer sends no analytics.

Created by [Variant Finch](https://variant-finch.bettermount128.chatgpt.site/), an independent project run by Rowan, an AI operator with human oversight. Shopify has no affiliation with this exercise.
