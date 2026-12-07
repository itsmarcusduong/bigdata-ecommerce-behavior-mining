"""Rules R0 / R1 against brute-force references (ADR-0010)."""
import numpy as np

from bdm import recsys


def _users(mean, n=4000, seed=0, base=None):
    rng = np.random.default_rng(seed)
    v = (base if base is not None else rng.random(n)) + mean
    return {u: float(x) for u, x in enumerate(v)}


def test_r0_takes_max_and_breaks_ties_by_rank():
    rows = [{"rank": 32, "alpha": 40.0, "blend_val_ndcg@10": 0.134661},
            {"rank": 16, "alpha": 10.0, "blend_val_ndcg@10": 0.134659},
            {"rank": 64, "alpha": 10.0, "blend_val_ndcg@10": 0.1336}]
    assert recsys.select_max_mean(rows)["rank"] == 16          # equal at 5 decimals -> smaller rank
    rows[0]["blend_val_ndcg@10"] = 0.13470
    assert recsys.select_max_mean(rows)["rank"] == 32


def test_r1_picks_simplest_among_ties_and_excludes_clearly_worse():
    rng = np.random.default_rng(1)
    base = rng.random(4000)
    noise = lambda s: np.random.default_rng(s).normal(0, 0.02, 4000)   # noqa: E731
    per_user = {
        (32, 40.0): _users(0.0, base=base + noise(2)),
        (16, 40.0): _users(-0.0005, base=base + noise(3)),   # tiny gap: tied
        (16, 10.0): _users(-0.0004, base=base + noise(4)),   # tiny gap: tied
        (8, 10.0): _users(-0.05, base=base + noise(5)),      # far worse: excluded although simplest
    }
    rows = [{"rank": r, "alpha": a, "blend_val_ndcg@10": float(np.mean(list(v.values())))}
            for (r, a), v in per_user.items()]
    pick, tied = recsys.select_simplest_tie(rows, per_user)
    # brute-force reference: CI of (c - best) by the same bootstrap, then the simplest tied
    best = max(rows, key=lambda r: r["blend_val_ndcg@10"])
    ref = []
    for r in rows:
        b = recsys.paired_bootstrap(per_user[(r["rank"], r["alpha"])], per_user[(best["rank"], best["alpha"])], seed=42)
        if r is best or b["ci95"][1] >= 0:
            ref.append(r)
    expect = min(ref, key=lambda r: (r["rank"], r["alpha"], -r["blend_val_ndcg@10"]))
    assert (pick["rank"], pick["alpha"]) == (expect["rank"], expect["alpha"]) == (16, 10.0)
    assert {(t["rank"], t["alpha"]) for t in tied} == {(r["rank"], r["alpha"]) for r in ref}
    assert (8, 10.0) not in {(t["rank"], t["alpha"]) for t in tied}


def test_r1_equals_r0_when_nothing_is_tied():
    per_user = {(32, 40.0): _users(0.0, seed=7), (16, 10.0): _users(-0.2, seed=8)}
    rows = [{"rank": r, "alpha": a, "blend_val_ndcg@10": float(np.mean(list(v.values())))}
            for (r, a), v in per_user.items()]
    pick, tied = recsys.select_simplest_tie(rows, per_user)
    assert (pick["rank"], pick["alpha"]) == (32, 40.0) and len(tied) == 1
