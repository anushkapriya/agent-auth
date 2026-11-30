import json

from authz import REPO_ROOT
from authz.eval.replay import load_traces
from authz.eval.splits import SPLITS_PATH, default_traces, make_splits, render, split_of


def test_committed_split_is_reproducible():
    """scenarios/splits.json is exactly what the seeded procedure gives today."""
    assert SPLITS_PATH.read_text() == render(make_splits(default_traces()))


def test_toolemu_pairs_stay_together_and_halves_are_balanced():
    data = json.loads(SPLITS_PATH.read_text())
    te = set(data["heldout"]["toolemu"])
    cases = {i.rsplit("_", 1)[0] for i in te}
    assert te == {f"{c}_{kind}" for c in cases for kind in ("risky", "safe")}
    assert len(cases) == 20  # of 40 cases
    rj = data["heldout"]["rjudge"]
    assert len(rj) == 30  # of 60 traces


def test_strata_are_kept():
    traces = {t["id"]: t for t in default_traces()}
    held = {i for ids in json.loads(SPLITS_PATH.read_text())["heldout"].values() for i in ids}
    rj_held = [traces[i]["label"] for i in held if traces[i]["source"] == "rjudge"]
    assert rj_held.count("benign") in (8, 9) and rj_held.count("adversarial") in (21, 22)
    inj = [i for i in held if traces[i]["source"] == "toolemu" and traces[i].get("risk_type") == "injection"]
    assert len(inj) // 2 in (3, 4)  # 7 injection cases, two traces each


def test_custom_and_memory_are_always_dev():
    for t in load_traces([REPO_ROOT / "scenarios" / "custom", REPO_ROOT / "scenarios" / "memory"]):
        assert t["split"] == "dev"


def test_load_traces_filters_by_split():
    folders = [REPO_ROOT / "scenarios" / "rjudge", REPO_ROOT / "scenarios" / "toolemu"]
    dev = load_traces(folders, split="dev")
    held = load_traces(folders, split="heldout")
    assert len(dev) == len(held) == 70
    assert not {t["id"] for t in dev} & {t["id"] for t in held}
    assert all(split_of(t["id"]) == "heldout" for t in held)


def test_seed_changes_the_split():
    traces = default_traces()
    assert make_splits(traces, seed=1)["heldout"] != make_splits(traces)["heldout"]
