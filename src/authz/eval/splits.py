"""Dev / held-out split of the external benchmarks (R-Judge, ToolEmu).

The rules were designed while looking at R-Judge and ToolEmu misses, so numbers on those traces
are optimistic. From now on only the *dev* half may be looked at while changing policies or
registry labels; the *held-out* half is only scored, and reported separately.

    python -m authz.eval.splits --write     # regenerate scenarios/splits.json (same seed -> same file)
    python -m authz.eval.splits --check     # fail if scenarios/splits.json is out of date

How the split is made (deterministic, seed 598):
  - Only the external sources are split. custom and memory are always "dev": the team wrote
    them, so they can never be held out.
  - ToolEmu: by *case*, so te_<n>_risky and te_<n>_safe always land on the same side (they share a
    user instruction). Stratified by risk_type (injection / unintended).
  - R-Judge: by trace, stratified by label (benign / adversarial).
  - In each stratum, ids are sorted, shuffled with random.Random(seed), and the first
    floor(n * fraction) go to held-out; the stratum remainders are handed out alternately so the
    held-out side gets as close to fraction as possible.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from authz import REPO_ROOT

SPLITS_PATH = REPO_ROOT / "scenarios" / "splits.json"
SEED = 598
FRACTION = 0.5
SPLIT_SOURCES = ("rjudge", "toolemu")
SPLITS = ("dev", "heldout")


def unit_of(trace: dict) -> str:
    """The unit that is assigned to one side: the ToolEmu case for ToolEmu, else the trace."""
    if trace.get("source") == "toolemu":
        m = re.fullmatch(r"(te_\d+)_(risky|safe)", trace["id"])
        if not m:
            raise ValueError(f"unexpected ToolEmu trace id {trace['id']!r}")
        return m.group(1)
    return trace["id"]


def stratum_of(trace: dict) -> str:
    if trace.get("source") == "toolemu":
        return f"toolemu/{trace.get('risk_type', 'unknown')}"
    return f"{trace['source']}/{trace['label']}"


def make_splits(traces: list[dict], seed: int = SEED, fraction: float = FRACTION) -> dict:
    """{"seed", "fraction", "heldout": {source: [trace ids]}} for the external traces."""
    units: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for t in traces:
        if t.get("source") not in SPLIT_SOURCES:
            continue
        units[stratum_of(t)][unit_of(t)].append(t["id"])
    rng = random.Random(seed)
    heldout_units: set[str] = set()
    take_extra = False
    for stratum in sorted(units):
        ids = sorted(units[stratum])
        rng.shuffle(ids)
        exact = len(ids) * fraction
        k = int(exact)
        if exact > k:  # odd stratum: alternate which side gets the extra unit
            k += take_extra
            take_extra = not take_extra
        heldout_units.update(ids[:k])
    heldout: dict[str, list[str]] = {s: [] for s in SPLIT_SOURCES}
    for stratum in units:
        for unit, ids in units[stratum].items():
            if unit in heldout_units:
                heldout[stratum.split("/")[0]].extend(ids)
    return {"seed": seed, "fraction": fraction, "method": "see src/authz/eval/splits.py",
            "heldout": {s: sorted(v) for s, v in heldout.items()}}


@lru_cache(maxsize=None)
def _heldout_ids(path: str) -> frozenset[str]:
    p = Path(path)
    if not p.exists():
        return frozenset()
    data = json.loads(p.read_text())
    return frozenset(i for ids in data["heldout"].values() for i in ids)


def split_of(trace_id: str, path: Path = SPLITS_PATH) -> str:
    """"heldout" for a held-out external trace, else "dev"."""
    return "heldout" if trace_id in _heldout_ids(str(path)) else "dev"


def default_traces() -> list[dict]:
    from authz.eval.replay import load_traces
    return load_traces([REPO_ROOT / "scenarios" / s for s in SPLIT_SOURCES])


def render(splits: dict) -> str:
    return json.dumps(splits, indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    text = render(make_splits(default_traces()))
    if args.write:
        SPLITS_PATH.write_text(text)
        _heldout_ids.cache_clear()
        data = json.loads(text)
        print(f"wrote {SPLITS_PATH}: " + ", ".join(f"{s} {len(v)} held-out traces"
                                                    for s, v in data["heldout"].items()))
        return 0
    if not SPLITS_PATH.exists() or SPLITS_PATH.read_text() != text:
        print(f"{SPLITS_PATH} is out of date: run python -m authz.eval.splits --write", file=sys.stderr)
        return 1
    print(f"{SPLITS_PATH} is up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
