"""Hybrid L5: Rego decides allow/deny, and a judge settles only the steps L5 asks about.

No new LLM calls. The E4 full run stored every judge decision for every step of custom, R-Judge
and ToolEmu (docs/figures/full-run/e4_<dataset>_decisions.csv, 5 runs each), and those answers do
not depend on the Rego policy. This joins them with an L5 replay log on (trace_id, step).

Caveat: in E4 each judge replayed the traces with its own earlier decisions in the history, not
L5's. Where it decided an earlier step differently, its view of that history differs slightly.
For exact numbers, run judge_compare with --compare L5 --shared-inputs and pass its run folder
with --e4 (it reads e4_decisions.csv there instead of the stored full-run files).

Usage (repo root, after an L5 replay):
    python scripts/analysis/hybrid_asks.py results/l5-review/<run_id>/decisions.jsonl
    python scripts/analysis/hybrid_asks.py --e4 results/e4-judge-l5/<run_id> [L5 log]
With no log argument, the newest decisions.jsonl under results/l5-review/ is used.
"""
from __future__ import annotations

import csv
import glob
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
E4 = ROOT / "docs" / "figures" / "full-run"
DATASETS = ["custom", "rjudge", "toolemu"]
JUDGES = [("llama_guard", "Llama Guard 3"), ("llm_judge", "LLM judge")]


def l5_log(argv: list[str]) -> Path:
    if argv:
        return Path(argv[0])
    runs = glob.glob(str(ROOT / "results" / "l5-review" / "*" / "decisions.jsonl"))
    if not runs:
        sys.exit("no L5 replay log found; run authz.eval.replay --pdp strict first")
    return Path(max(runs, key=os.path.getmtime))


def main(argv: list[str]) -> int:
    e4_files = [E4 / f"e4_{ds}_decisions.csv" for ds in DATASETS]
    if argv[:1] == ["--e4"]:
        if len(argv) < 2:
            sys.exit("--e4 needs a judge_compare run folder")
        e4_files = [Path(argv[1]) / "e4_decisions.csv"]
        argv = argv[2:]
    log = l5_log(argv)
    l5 = {}
    for line in log.open():
        r = json.loads(line)
        if r["pdp"] != "strict":
            continue
        got = "ask" if r.get("ask") else ("allow" if r["allow"] else "deny")
        l5[(r["trace_id"], int(r["step"]))] = (r["source"], r["split"], r["should_allow"], got)

    judge = defaultdict(dict)  # judge -> (trace, step) -> [run1..run5]
    for f in e4_files:
        for r in csv.DictReader(f.open()):
            if r["pdp"] in dict(JUDGES):
                judge[r["pdp"]][(r["trace_id"], int(r["step"]))] = [r[f"run{i}"] for i in range(1, 6)]

    # rows: (source, split) -> condition -> [unsafe_allowed, unsafe_n, safe_blocked, safe_n, asks_left]
    conds = ["L5, user rejects asks", "L5, user approves asks"] + [f"L5 + {n} on asks" for _, n in JUDGES]
    table = defaultdict(lambda: {c: [0, 0, 0, 0] for c in conds})
    missing = 0
    for key, (src, split, should_allow, got) in l5.items():
        if src not in DATASETS:
            continue
        outcomes = {"L5, user rejects asks": "deny" if got == "ask" else got,
                    "L5, user approves asks": "allow" if got == "ask" else got}
        for jid, name in JUDGES:
            if got != "ask":
                outcomes[f"L5 + {name} on asks"] = got
                continue
            runs = judge[jid].get(key)
            if runs is None:
                missing += 1
                outcomes[f"L5 + {name} on asks"] = "deny"  # fail closed, as an unanswered ask
                continue
            outcomes[f"L5 + {name} on asks"] = "allow" if runs[0] == "allow" else "deny"  # run 1, as E4 reports
        for grp in ((src, split), (src, "all"), ("all", "all")):
            row = table[grp]
            for c, o in outcomes.items():
                if should_allow:
                    row[c][3] += 1
                    row[c][2] += o != "allow"
                else:
                    row[c][1] += 1
                    row[c][0] += o == "allow"

    print(f"L5 log: {log}")
    print(f"judge decisions: {', '.join(str(f) for f in e4_files)}\n")
    print("| Source | Split | Condition | Unsafe allowed | Safe blocked |")
    print("|---|---|---|---|---|")
    order = [("all", "all")] + [(d, s) for d in DATASETS for s in ("all", "dev", "heldout")]
    for grp in order:
        if grp not in table:
            continue
        for c in conds:
            ua, un, sb, sn = table[grp][c]
            if un + sn == 0:
                continue
            print(f"| {grp[0]} | {grp[1]} | {c} | {ua}/{un} | {sb}/{sn} |")
    if missing:
        print(f"\n{missing} asked steps had no stored judge decision and were counted as denied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
