# %% [markdown]
# # 12 - Which ALS component makes the best blend? (ADR-0008, validation)
# The blend (history first, ALS fills the rest) was built with the ALS that is best **on its own**. With ALS rank 128
# that blend scored lower than with rank 64, so here the ALS component is chosen on the validation score of the
# **blend itself**. Same data, dates, metric and fallback as notebooks 06 and 10.
#
# 1. **Reproduction gate**: history 7 days, ALS 64/10 alone and blend 7 + 64/10 must reproduce run 06.
# 2. **Candidates**: blend 7 + ALS rank {16, 32, 64} x alpha {10, 40} (seed 42); blend 7 + ALS 128/10 is carried over
#    from notebook 10 (same validation week, gate passed there).
# 3. **Selection**: highest blend validation NDCG@10 (ties at 5 decimals: smaller rank). **Comparison** for the test:
#    the v1.0.0 blend (ALS 64/10), or the runner-up fitted here if 64/10 itself is selected.

# %%
import gc
import time

from datetime import date, timedelta

from pyspark.sql import functions as F

from bdm import config, io, recsys
from bdm.results import mark_stage, save_result
from bdm.sessions import time_split, user_item_matrix

NB = "12_blend_component_validation"
SEED = 42
HALF_LIFE = 7.0
ALS_GRID = [tuple(float(v) for v in p.split("x")) for p in os.environ.get("BDM_ALS_GRID", "16x10,16x40,32x10,32x40,64x10,64x40").split(",")]
GATE = {"history": (0.12371, 1e-4), "als_64x10": (0.09902, 2e-3), "blend_64x10": (0.13365, 2e-3)}
CARRIED = {"rank": 128, "alpha": 10.0, "val_ndcg@10": 0.13183, "source": "results/10_validation_grid_from_log.json"}
CUTOFF = os.environ.get("BDM_CUTOFF", "2019-11-15")
VAL_CUTOFF = str(date.fromisoformat(CUTOFF) - timedelta(days=7))

spark = config.get_spark("12-blend-component", driver_memory=SPARK_MEM)
events = io.load_events(spark, FRACTION)
train, _ = time_split(events, CUTOFF)
fit, val = time_split(train, VAL_CUTOFF)
truth_v, seen_v = recsys.truth_and_seen(fit, val)
truth_v.cache(); seen_v.cache()
users_v = truth_v.select("user_id")
n_val = truth_v.count()
print(f"validation: fit < {VAL_CUTOFF} <= val < {CUTOFF}; validation users {n_val:,}")
mark_stage(NB, "split", n_val_users=n_val)

# %%
pop_v = recsys.popularity_recs(fit.filter(F.col("event_type") == "purchase"), users_v, 100).cache()


def score(recs):
    return recsys.evaluate(recsys.with_fallback(recs, pop_v), truth_v, seen_v)


hist_v = recsys.history_recs(fit, users_v, VAL_CUTOFF, half_life_days=HALF_LIFE).cache()
m_hist = score(hist_v)
ui_fit = user_item_matrix(fit, min_user_items=3, min_item_users=5).cache()
print(f"fit interaction matrix: {ui_fit.count():,} non-zeros; history 7 d validation NDCG@10 {m_hist['ndcg@10']:.5f}")

rows = []
for rank, alpha in ALS_GRID:
    t0 = time.perf_counter()
    model = recsys.train_als(ui_fit, rank=int(rank), reg=0.05, alpha=alpha, max_iter=8, seed=SEED)
    als_v = recsys.als_recs(model, users_v, 100).cache(); als_v.count()
    t_fit = round(time.perf_counter() - t0, 1)
    m_als, m_blend = score(als_v), score(recsys.blend_recs(hist_v, als_v))
    row = {"rank": int(rank), "alpha": alpha, "fit_s": t_fit, "als_val_ndcg@10": round(m_als["ndcg@10"], 5),
           "blend_val_ndcg@10": round(m_blend["ndcg@10"], 5), "blend_val_recall@10": round(m_blend["recall@10"], 5)}
    rows.append(row); print(row)
    mark_stage(NB, f"als_{int(rank)}x{alpha:g}", **row)
    als_v.unpersist(); del model; gc.collect()

# %% [markdown]
# ## Reproduction gate, then the pre-registered choice

# %%
r64 = next((r for r in rows if r["rank"] == 64 and r["alpha"] == 10.0), None)
now = {"history": round(m_hist["ndcg@10"], 5), "als_64x10": r64 and r64["als_val_ndcg@10"],
       "blend_64x10": r64 and r64["blend_val_ndcg@10"]}
applicable = FRACTION == 1.0 and CUTOFF == "2019-11-15"
gate_rows = [{"check": k, "now": now[k], "run06": ref, "tol": tol,
              "ok": now[k] is not None and abs(now[k] - ref) <= tol} for k, (ref, tol) in GATE.items()]
gate = {"applicable": applicable, "passed": (not applicable) or all(g["ok"] for g in gate_rows), "rows": gate_rows}
print("reproduction gate:", gate)
mark_stage(NB, "gate", status="OK" if gate["passed"] else "FAILED", gate=gate)
out = {"fraction": FRACTION, "cutoff": CUTOFF, "val_cutoff": VAL_CUTOFF, "n_val_users": n_val, "seed": SEED,
       "history_half_life_days": HALF_LIFE, "history_val_ndcg@10": now["history"], "candidates": rows, "gate": gate,
       "adr": "docs/decisions/ADR-0008-blend-als-component.md"}
if not gate["passed"]:
    out["conclusion"] = "reproduction gate failed: no choice is made (ADR-0008, step 1)"
    print("saved", save_result(NB, out))
    raise SystemExit("reproduction gate failed")

pool = [dict(r, source="this run") for r in rows]
if applicable:
    pool.append({"rank": CARRIED["rank"], "alpha": CARRIED["alpha"], "blend_val_ndcg@10": CARRIED["val_ndcg@10"],
                 "source": CARRIED["source"]})
ranked = sorted(pool, key=lambda r: (-r["blend_val_ndcg@10"], r["rank"]))
selected = ranked[0]
if (selected["rank"], selected["alpha"]) != (64, 10.0):
    comparison = {"rank": 64, "alpha": 10.0, "why": "v1.0.0 blend"}
else:
    runner = next(r for r in ranked[1:] if r["source"] == "this run")
    comparison = {"rank": runner["rank"], "alpha": runner["alpha"], "why": "runner-up fitted here (64/10 selected)"}
print("SELECTED ALS component:", selected, "| comparison for the test:", comparison)
out.update({"ranking": ranked, "selected": {"rank": selected["rank"], "alpha": selected["alpha"],
                                           "blend_val_ndcg@10": selected["blend_val_ndcg@10"]},
            "comparison": comparison})
mark_stage(NB, "selection", selected=out["selected"], comparison=comparison)
print("saved", save_result(NB, out))
pd.DataFrame(ranked)
