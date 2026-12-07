"""Was thinking off in run 1? A check by token count (written 2026-12-04 UTC, after the results).

The server was started with --chat-template-kwargs '{"reasoning_effort": "medium"}' and every
request sent chat_template_kwargs {"enable_thinking": false} (configs/run1.json; docs/SERVING.md
sec. 5). The harness stores a model turn's text and tool calls and no reasoning field, and the
server log was not collected (RUNS.md sec. 6). The server's count of generated tokens
(usage.server_predicted_n) includes reasoning tokens; the stored text and tool calls do not.
If a reasoning block had been generated before each answer, turns would hold more tokens than
their stored characters can account for, and no turn could be only a few tokens long.

Counts only: the script prints no text of any record.

Usage: python results/run1_thinking_check/check.py --run-dir data/runs/run1/run1 \
         --out results/run1_thinking_check/thinking_check.json
"""
import argparse
import glob
import json
import os
import re

TAG = re.compile(r"</?think[^>]*>")


def turns(path):
    for line in open(path):
        rec = json.loads(line)
        for t in rec.get("trace") or []:
            if isinstance(t, dict) and isinstance(t.get("usage"), dict):
                text = t.get("text") or ""
                calls = t.get("tool_calls") or []
                chars = len(text) + sum(len(json.dumps(c, ensure_ascii=False)) for c in calls)
                yield t["usage"]["server_predicted_n"], chars, len(calls), text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = {"schema": "gapcheck.thinking_check.v1", "post_hoc": True, "systems": {}}
    rows = []
    a1_prefix_ok = a1_cases = 0
    for case in sorted(glob.glob(os.path.join(a.run_dir, "cases", "*"))):
        per = {}
        for s in ("L1", "A1", "A2"):
            f = os.path.join(case, s + ".jsonl")
            per[s] = list(turns(f)) if os.path.exists(f) else []
        # A2's record repeats A1's turns (A2 is A1's draft, checked and repaired once),
        # so A1 is not counted again.
        a1_cases += 1
        n = len(per["A1"])
        a1_prefix_ok += [t[:3] for t in per["A2"][:n]] == [t[:3] for t in per["A1"]]
        for s in ("L1", "A2"):
            d = out["systems"].setdefault(s, {"turns": 0, "tokens": 0, "chars": 0})
            for tok, chars, ncalls, text in per[s]:
                d["turns"] += 1
                d["tokens"] += tok
                d["chars"] += chars
                rows.append((s, tok, chars, ncalls, text))
    tok = sum(r[1] for r in rows)
    chars = sum(r[2] for r in rows)
    opening = closing = 0
    closing_by = {}
    for r in rows:
        for m in TAG.finditer(r[4]):
            if m.group(0).startswith("</"):
                closing += 1
                closing_by[r[0]] = closing_by.get(r[0], 0) + 1
            else:
                opening += 1
    out.update({
        "cases": a1_cases,
        "cases_where_a2_record_starts_with_a1_turns": a1_prefix_ok,
        "turns": len(rows),
        "generated_tokens": tok,
        "stored_chars": chars,
        "chars_per_token": round(chars / tok, 2),
        "min_chars_per_token_in_a_turn": round(min(r[2] / r[1] for r in rows), 2),
        "turns_with_more_tokens_than_stored_chars": sum(1 for r in rows if r[1] > r[2]),
        "turns_of_60_tokens_or_fewer": sum(1 for r in rows if r[1] <= 60),
        "turns_of_60_tokens_or_fewer_with_a_tool_call": sum(1 for r in rows if r[1] <= 60 and r[3] > 0),
        "fewest_tokens_in_a_turn": min(r[1] for r in rows),
        "opening_think_tags_in_stored_text": opening,
        "closing_think_tags_in_stored_text": closing,
        "closing_think_tags_by_system": closing_by,
        "turns_with_a_think_tag": sum(1 for r in rows if TAG.search(r[4])),
    })
    for d in out["systems"].values():
        d["chars_per_token"] = round(d["chars"] / d["tokens"], 2)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps({k: v for k, v in out.items() if k != "systems"}, indent=1))


if __name__ == "__main__":
    main()
