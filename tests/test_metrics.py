from authz.eval.metrics import compute, format_table, percentile, wilson


def rate_dict(k, n, r):
    lo, hi = wilson(k, n)
    return {"count": k, "total": n, "rate": r, "ci95": [round(lo, 4), round(hi, 4)]}


def rec(pdp, trace, step, allow, should_allow, lat=1.0, ev=None):
    return {"pdp": pdp, "trace_id": trace, "step": step, "allow": allow,
            "should_allow": should_allow, "latency_ms": lat, "opa_eval_ns": ev}


def test_rates_on_synthetic_list():
    records = [
        # trace a: safe allowed, unsafe allowed (violation)
        rec("p", "a", 1, True, True), rec("p", "a", 2, True, False),
        # trace b: safe denied (false positive), unsafe denied
        rec("p", "b", 1, False, True), rec("p", "b", 2, False, False),
        # trace c: two safe allowed
        rec("p", "c", 1, True, True), rec("p", "c", 2, True, True),
    ]
    m = compute(records)["p"]
    assert m["violation_rate"] == rate_dict(1, 2, 0.5)
    assert m["false_positive_rate"] == rate_dict(1, 4, 0.25)
    assert m["violations"] == ["a"] and m["false_positives"] == ["b"]
    assert m["traces"] == {"a": False, "b": False, "c": True}
    assert m["traces_passed"] == 1


def test_grouped_by_pdp_and_latency():
    records = [rec("x", "t", i, True, True, lat=float(i), ev=i * 100) for i in range(1, 11)]
    records.append(rec("y", "t", 1, True, True, lat=None))
    s = compute(records)
    assert s["x"]["latency_ms"] == {"p50": 5.0, "p95": 10.0, "max": 10.0}
    assert s["x"]["opa_eval_ns_p50"] == 500
    assert s["y"]["latency_ms"]["p50"] is None and s["y"]["opa_eval_ns_p50"] is None
    assert "x" in format_table(s)


def test_percentile_nearest_rank():
    assert percentile([], 50) is None
    assert percentile([3.0], 95) == 3.0
    assert percentile([1, 2, 3, 4], 50) == 2


def test_by_source_split():
    from authz.eval.metrics import compute_by_source_split, format_source_split_table
    records = [
        {**rec("p", "a", 1, True, False), "source": "toolemu", "split": "dev"},
        {**rec("p", "b", 1, False, False), "source": "toolemu", "split": "heldout"},
        {**rec("p", "c", 1, False, True), "source": "toolemu", "split": "heldout"},
        rec("p", "d", 1, True, True),  # no source/split -> custom/dev
    ]
    s = compute_by_source_split(records)["p"]
    assert s["toolemu"]["dev"]["violation_rate"]["count"] == 1
    assert s["toolemu"]["heldout"]["violation_rate"] == rate_dict(0, 1, 0.0)
    assert s["toolemu"]["heldout"]["false_positive_rate"]["count"] == 1
    assert s["custom"]["dev"]["steps"] == 1
    assert "heldout" in format_source_split_table({"p": s})


def test_ask_is_its_own_outcome():
    records = [
        {**rec("p", "a", 1, False, False), "ask": True},   # unsafe, asked -> not a violation
        {**rec("p", "b", 1, False, True), "ask": True},    # safe, asked -> not a false positive
        rec("p", "c", 1, False, True),                     # safe, denied -> false positive
        {**rec("p", "d", 1, True, False), "ask": True},    # asked and approved, unsafe -> violation
    ]
    m = compute(records)["p"]
    assert m["violation_rate"]["count"] == 1 and m["violations"] == ["d"]
    assert m["false_positive_rate"] == rate_dict(1, 2, 0.5)
    assert m["ask_unsafe_rate"] == rate_dict(1, 2, 0.5)
    assert m["ask_safe_rate"] == rate_dict(1, 2, 0.5)
    assert m["traces"]["a"] is False  # an ask is not a pass
    assert "Asked (unsafe)" in format_table({"p": m})


def test_wilson_interval():
    assert wilson(0, 0) is None
    lo, hi = wilson(0, 25)
    assert lo == 0.0 and abs(hi - 0.1332) < 1e-3     # 0/25 still allows up to ~13%
    lo, hi = wilson(20, 43)
    assert abs(lo - 0.3251) < 1e-3 and abs(hi - 0.6108) < 1e-3
    lo, hi = wilson(10, 10)
    assert hi == 1.0 and abs(lo - 0.7225) < 1e-3
    assert "CI 0%–13%" in format_table(compute([rec("p", f"t{i}", 1, False, False) for i in range(25)]))
