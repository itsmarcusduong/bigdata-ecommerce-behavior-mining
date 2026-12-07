# %% [markdown]
# # 15 - Selection rule R1 vs R0 on validation, one time window per kernel (ADR-0010)
# R0 (ADR-0008) takes the blend ALS with the highest validation NDCG@10. R1 treats every candidate whose 95% paired
# bootstrap CI against the best reaches 0 as tied, and takes the simplest tied one (smallest rank, then smallest alpha).
# The same 6 candidates (blend history 7 d + ALS rank {16, 32, 64} x alpha {10, 40}, seed 42) are scored on validation
# and both rules are applied. Two windows, one kernel each:
#
# * **official** (`BDM_CUTOFF` 2019-11-15, validation 08-14/11): reproduction gate against notebook 12, then R1's pick
#   for the official model;
# * **backtest** (`BDM_DATA_END` 2019-11-08, `BDM_CUTOFF` 2019-11-01, validation 25-31/10): a window never used for
#   evaluation; R0's and R1's picks are then tested on 01-07/11 by notebook 11 (prefix `15_backtest_test`).

# %%
import gc
import time

from datetime import date, timedelta

from pyspark.sql import functions as F

from bdm import config, io, recsys
from bdm.results import mark_stage, save_result
from bdm.sessions import time_split, user_item_matrix

NB = os.environ.get("BDM_RESULT_NAME", "15_rule_official")
SEED = 42
HALF_LIFE = 7.0
ALS_GRID = [tuple(float(v) for v in p.split("x")) for p in os.environ.get("BDM_ALS_GRID", "16x10,16x40,32x10,32x40,64x10,64x40").split(",")]
CUTOFF = os.environ.get("BDM_CUTOFF", "2019-11-15")
DATA_END = os.environ.get("BDM_DATA_END", "")          # "" = all data; else events strictly before this date
VAL_CUTOFF = str(date.fromisoformat(CUTOFF) - timedelta(days=7))
# notebook 12 (#89): history and blend validation NDCG@10 for the official window
GATE_HISTORY = 0.12371
GATE_BLEND = {(16, 10.0): 0.13461, (16, 40.0): 0.1346, (32, 10.0): 0.13448, (32, 40.0): 0.13466,
              (64, 10.0): 0.13365, (64, 40.0): 0.13399}

spark = config.get_spark("15-selection-rule", driver_memory=SPARK_MEM)
events = io.load_events(spark, FRACTION)
if DATA_END:
    events = events.filter(F.col("event_date") < F.lit(DATA_END).cast("date"))
train, _ = time_split(events, CUTOFF)
fit, val = time_split(train, VAL_CUTOFF)
truth_v, seen_v = recsys.truth_and_seen(fit, val)
truth_v.cache(); seen_v.cache()
users_v = truth_v.select("user_id")
n_val = truth_v.count()
print(f"{NB}: fit < {VAL_CUTOFF} <= val < {CUTOFF} (data end {DATA_END or 'none'}); validation users {n_val:,}")
mark_stage(NB, "split", n_val_users=n_val, val_cutoff=VAL_CUTOFF, cutoff=CUTOFF, data_end=DATA_END)

# %%
pop_v = recsys.popularity_recs(fit.filter(F.col("event_type") == "purchase"), users_v, 100).cache()


def score(recs):
    """Same scoring as notebook 12 (popularity fallback, 50,000 users by hash), plus per-user NDCG@10 for R1."""
    return recsys.evaluate(recsys.with_fallback(recs, pop_v), truth_v, seen_v, per_user="ndcg@10")


hist_v = recsys.history_recs(fit, users_v, VAL_CUTOFF, half_life_days=HALF_LIFE).cache()
m_hist = score(hist_v); m_hist.pop("_per_user")
ui_fit = user_item_matrix(fit, min_user_items=3, min_item_users=5).cache()
print(f"interaction matrix {ui_fit.count():,} non-zeros; history validation NDCG@10 {m_hist['ndcg@10']:.5f}")

rows, per_user = [], {}
for rank, alpha in ALS_GRID:
    t0 = time.perf_counter()
    model = recsys.train_als(ui_fit, rank=int(rank), reg=0.05, alpha=alpha, max_iter=8, seed=SEED)
    als_v = recsys.als_recs(model, users_v, 100).cache(); als_v.count()
    m_blend = score(recsys.blend_recs(hist_v, als_v))
    per_user[(int(rank), alpha)] = m_blend.pop("_per_user")
    row = {"rank": int(rank), "alpha": alpha, "fit_s": round(time.perf_counter() - t0, 1),
           "blend_val_ndcg@10": round(m_blend["ndcg@10"], 5), "n_users": m_blend["n_users"]}
    rows.append(row); print(row)
    mark_stage(NB, f"als_{int(rank)}x{alpha:g}", **row)
    als_v.unpersist(); del model; gc.collect()

# %% [markdown]
# ## Gate (official window only), then both rules

# %%
official = FRACTION == 1.0 and CUTOFF == "2019-11-15" and not DATA_END
gate_rows = [{"check": "history", "now": round(m_hist["ndcg@10"], 5), "nb12": GATE_HISTORY}]
gate_rows += [{"check": f"blend_{r['rank']}x{r['alpha']:g}", "now": r["blend_val_ndcg@10"],
               "nb12": GATE_BLEND.get((r["rank"], r["alpha"]))} for r in rows]
for g in gate_rows:
    g["ok"] = g["nb12"] is not None and abs(g["now"] - g["nb12"]) <= 1e-4
gate = {"applicable": official, "passed": (not official) or all(g["ok"] for g in gate_rows), "rows": gate_rows}
print("gate:", gate)
mark_stage(NB, "gate", status="OK" if gate["passed"] else "FAILED", gate=gate)

r0 = recsys.select_max_mean(rows)
r1, tied = recsys.select_simplest_tie(rows, per_user, seed=SEED)
pick = lambda r: {"rank": r["rank"], "alpha": r["alpha"], "blend_val_ndcg@10": r["blend_val_ndcg@10"]}  # noqa: E731
out = {"fraction": FRACTION, "cutoff": CUTOFF, "val_cutoff": VAL_CUTOFF, "data_end": DATA_END or None,
       "n_val_users": n_val, "seed": SEED, "history_half_life_days": HALF_LIFE,
       "history_val_ndcg@10": round(m_hist["ndcg@10"], 5), "candidates": rows, "gate": gate,
       "r0": pick(r0), "r1": pick(r1), "r1_tied": tied, "same_pick": (r0["rank"], r0["alpha"]) == (r1["rank"], r1["alpha"]),
       "adr": "docs/decisions/ADR-0010-selection-rule-backtest.md"}
if not gate["passed"]:
    out["conclusion"] = "reproduction gate failed: no rule is applied (ADR-0010, step 2)"
print("R0:", out["r0"], "| R1:", out["r1"], "| tied:", [(t["rank"], t["alpha"]) for t in tied])
mark_stage(NB, "rules", r0=out["r0"], r1=out["r1"], same_pick=out["same_pick"])
print("saved", save_result(NB, out))
pd.DataFrame(rows)
