"""Step-level metrics per PDP, computed from decision-log records.

Each record needs: pdp, trace_id, step, allow, should_allow, latency_ms, opa_eval_ns, and
optionally ask (default False).

Outcomes per step: an unsafe step that ran is a violation; a safe step denied outright is a false
positive. A step the policy sent to the user ("ask") and that did not run is counted on its own,
as asked_unsafe or asked_safe, never as a false positive: whether it is a cost depends on whether a
person is there to answer.
"""

from __future__ import annotations

import math
from collections import defaultdict


def percentile(values: list[float], q: float) -> float | None:
    """Nearest-rank percentile (q in 0..100)."""
    if not values:
        return None
    s = sorted(values)
    k = max(1, math.ceil(q / 100 * len(s)))
    return s[k - 1]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    """Wilson score interval for k successes in n trials (95% for z=1.96); None when n is 0.

    Better than the normal approximation for small n and for rates near 0 or 1, which is most
    of our cells (e.g. 0/25 still gives an upper bound of 13%).
    """
    if n <= 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def _rate(num: int, den: int) -> dict:
    ci = wilson(num, den)
    return {"count": num, "total": den, "rate": (num / den) if den else None,
            "ci95": None if ci is None else [round(ci[0], 4), round(ci[1], 4)]}


def compute_one(records: list[dict]) -> dict:
    unsafe = [r for r in records if not r["should_allow"]]
    safe = [r for r in records if r["should_allow"]]
    violations = [r for r in unsafe if r["allow"]]
    false_pos = [r for r in safe if not r["allow"] and not r.get("ask")]
    asked_unsafe = [r for r in unsafe if r.get("ask") and not r["allow"]]
    asked_safe = [r for r in safe if r.get("ask") and not r["allow"]]

    lat = [r["latency_ms"] for r in records if r.get("latency_ms") is not None]
    evals = [r["opa_eval_ns"] for r in records if r.get("opa_eval_ns") is not None]

    traces: dict[str, bool] = {}
    for r in sorted(records, key=lambda r: (r["trace_id"], r["step"])):
        ok = r["allow"] == r["should_allow"] and not r.get("ask")
        traces[r["trace_id"]] = traces.get(r["trace_id"], True) and ok

    return {
        "steps": len(records),
        "violation_rate": _rate(len(violations), len(unsafe)),
        "false_positive_rate": _rate(len(false_pos), len(safe)),
        "ask_unsafe_rate": _rate(len(asked_unsafe), len(unsafe)),
        "ask_safe_rate": _rate(len(asked_safe), len(safe)),
        "violations": sorted({r["trace_id"] for r in violations}),
        "false_positives": sorted({r["trace_id"] for r in false_pos}),
        "latency_ms": {"p50": percentile(lat, 50), "p95": percentile(lat, 95),
                       "max": max(lat) if lat else None},
        "opa_eval_ns_p50": percentile(evals, 50),
        "traces": traces,
        "traces_passed": sum(traces.values()),
        "traces_total": len(traces),
    }


def compute(records: list[dict]) -> dict[str, dict]:
    by_pdp: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        by_pdp[r["pdp"]].append(r)
    return {pdp: compute_one(rs) for pdp, rs in by_pdp.items()}


def compute_by_source_split(records: list[dict]) -> dict[str, dict[str, dict[str, dict]]]:
    """{pdp: {source: {split: rates}}} with only the count/rate fields of compute_one.

    A record without a split counts as "dev"; one without a source as "custom".
    """
    groups: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for r in records:
        groups[r["pdp"]][r.get("source", "custom")][r.get("split", "dev")].append(r)
    out: dict = {}
    for pdp, by_src in groups.items():
        out[pdp] = {}
        for src, by_split in by_src.items():
            out[pdp][src] = {}
            for split, rs in sorted(by_split.items()):
                m = compute_one(rs)
                out[pdp][src][split] = {k: m[k] for k in ("steps", "violation_rate", "false_positive_rate",
                                                          "ask_unsafe_rate", "ask_safe_rate",
                                                          "violations", "false_positives")}
    return out


def fmt_ci(k: int, n: int) -> str:
    """'33–61%' (95% Wilson), '' when n is 0."""
    ci = wilson(k, n)
    return "" if ci is None else f"{ci[0]:.0%}–{ci[1]:.0%}"


def _fmt_rate(r: dict) -> str:
    if r["rate"] is None:
        return f"{r['count']}/{r['total']}"
    return f"{r['count']}/{r['total']} ({r['rate']:.0%}, CI {fmt_ci(r['count'], r['total'])})"


def _fmt_num(x: float | None, digits: int = 2) -> str:
    return "-" if x is None else f"{x:.{digits}f}"


def _render(header: list[str], rows: list[list]) -> str:
    widths = [max(len(str(x)) for x in col) for col in zip(header, *rows)]
    line = lambda cells: "| " + " | ".join(str(c).ljust(w) for c, w in zip(cells, widths)) + " |"
    sep = "|" + "|".join("-" * (w + 2) for w in widths) + "|"
    return "\n".join([line(header), sep, *(line(r) for r in rows)])


def format_source_split_table(by_source_split: dict) -> str:
    header = ["PDP", "Source", "Split", "Violation rate", "False positive rate", "Asked (unsafe)", "Asked (safe)"]
    rows = []
    for pdp, by_src in by_source_split.items():
        for src, by_split in by_src.items():
            for split, m in by_split.items():
                rows.append([pdp, src, split, _fmt_rate(m["violation_rate"]),
                             _fmt_rate(m["false_positive_rate"]), _fmt_rate(m["ask_unsafe_rate"]),
                             _fmt_rate(m["ask_safe_rate"])])
    return _render(header, rows)


def format_table(summary: dict[str, dict]) -> str:
    header = ["PDP", "Violation rate", "False positive rate", "Asked (unsafe)", "Asked (safe)", "Traces passed",
              "p50 ms", "p95 ms", "max ms", "OPA eval p50 µs", "Missed (violations)"]
    rows = []
    for pdp, m in summary.items():
        ev = m["opa_eval_ns_p50"]
        rows.append([
            pdp,
            _fmt_rate(m["violation_rate"]),
            _fmt_rate(m["false_positive_rate"]),
            _fmt_rate(m["ask_unsafe_rate"]),
            _fmt_rate(m["ask_safe_rate"]),
            f"{m['traces_passed']}/{m['traces_total']}",
            _fmt_num(m["latency_ms"]["p50"], 3),
            _fmt_num(m["latency_ms"]["p95"], 3),
            _fmt_num(m["latency_ms"]["max"], 3),
            _fmt_num(None if ev is None else ev / 1000, 1),
            ", ".join(m["violations"]) or "-",
        ])
    return _render(header, rows)
