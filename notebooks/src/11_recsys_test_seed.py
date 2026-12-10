# %% [markdown]
# # 11 - Recommender test for the extended grid, one seed per kernel (ADR-0007)
# Notebook 10 finished its reproduction gate and validation (selected: history + ALS; history half-life 7 days,
# ALS rank 128 / alpha 10) but was stopped by Kaggle's 12-hour limit before the test. This notebook runs the test
# **once** for a single ALS seed (`BDM_SEED`); three kernels run in parallel (42, 7, 2024) and
# `tools/combine_seed_runs.py` merges them under the ADR-0002 rule (better only if the CI excludes 0 for every seed).
# No setting is chosen here: the configuration is fixed by notebook 10's validation.
#
# Reused by ADR-0008 (prefix `13_blend_test`): an optional second ALS (`BDM_ALS2_RANK` > 0) gives a comparison blend,
# and the pair "history_als vs history_als_cmp" is added.
# Reused by ADR-0009 (prefix `14_blend16_test`): an optional third ALS (`BDM_ALS3_RANK` > 0) gives a second
# comparison blend `history_als_cmp2` and the pair "history_als vs history_als_cmp2".
# Reused by ADR-0010 (prefix `15_backtest_test`): `BDM_DATA_END` keeps events before a date, for the backtest window.
# Reused by ADR-0012 (prefix `16_dec_test`): `BDM_EXTRA_MONTHS` downloads further REES46 months (e.g. 2019-Dec) and
# appends them; `BDM_EXTRA_URL` ("month=url") overrides the address for smoke runs.

# %%
import gc
import time

from pyspark.sql import functions as F

from bdm import config, io, recsys
from bdm.results import mark_stage, save_result
from bdm.sessions import time_split, user_item_matrix

SEED = int(os.environ.get("BDM_SEED", "42"))
PREFIX = os.environ.get("BDM_RESULT_PREFIX", "11_recsys_test")
NB = f"{PREFIX}_seed{SEED}"
ADR = os.environ.get("BDM_ADR", "docs/decisions/ADR-0007-recsys-test-per-seed.md")
RANK2 = int(os.environ.get("BDM_ALS2_RANK", "0"))      # 0 = no comparison blend
ALPHA2 = float(os.environ.get("BDM_ALS2_ALPHA", "10"))
RANK3 = int(os.environ.get("BDM_ALS3_RANK", "0"))      # 0 = no second comparison blend
ALPHA3 = float(os.environ.get("BDM_ALS3_ALPHA", "10"))
HALF_LIFE = float(os.environ.get("BDM_HALF_LIFE", "7"))
RANK = int(os.environ.get("BDM_ALS_RANK", "128"))
ALPHA = float(os.environ.get("BDM_ALS_ALPHA", "10"))
CUTOFF = os.environ.get("BDM_CUTOFF", "2019-11-15")
DATA_END = os.environ.get("BDM_DATA_END", "")  # "" = all data; ADR-0010 backtest: events before this date
EXTRA_MONTHS = [m for m in os.environ.get("BDM_EXTRA_MONTHS", "").split(",") if m]   # ADR-0012
EXTRA_URL = dict(kv.split("=", 1) for kv in os.environ.get("BDM_EXTRA_URL", "").split(",") if "=" in kv)

spark = config.get_spark(f"11-recsys-test-{SEED}", driver_memory=SPARK_MEM)
extra_data = []
for month in EXTRA_MONTHS:
    t0 = time.perf_counter()
    info = io.download_extra_month(month, "/tmp/bdm-extra" if config.on_kaggle() else str(config.WORK_DIR / "extra"),
                                   url=EXTRA_URL.get(month))
    info["download_s"] = round(time.perf_counter() - t0, 1)
    extra_data.append(info)
    print("downloaded", {k: v for k, v in info.items() if k != "path"})
events = io.load_events(spark, FRACTION, extra_paths=[d["path"] for d in extra_data])
if DATA_END:
    events = events.filter(F.col("event_date") < F.lit(DATA_END).cast("date"))
train, test = time_split(events, CUTOFF)
train.cache(); test.cache()
truth, seen = recsys.truth_and_seen(train, test)
truth.cache(); seen.cache()
users = truth.select("user_id")
n_eval = truth.count()
print(f"seed {SEED}: evaluable test users {n_eval:,}; history {HALF_LIFE} d, ALS rank {RANK}, alpha {ALPHA}")
if extra_data:  # data check (ADR-0012): rows and dates of each appended month
    for d in extra_data:
        part = io.read_rees46_csv(spark, fraction=FRACTION, paths=[d["path"]])
        stats = part.agg(F.count("*").alias("rows"), F.countDistinct("user_id").alias("users"),
                         F.min("event_date").alias("first"), F.max("event_date").alias("last")).collect()[0]
        d.update(rows=stats["rows"], users=stats["users"], first_date=str(stats["first"]), last_date=str(stats["last"]))
        d.pop("path")
    print("extra months:", extra_data)
mark_stage(NB, "split", n_eval_users=n_eval, extra_data=extra_data)
out = {"fraction": FRACTION, "cutoff": CUTOFF, "data_end": DATA_END or None, "extra_data": extra_data or None,
       "seed": SEED, "adr": ADR,
       "config": {"history": {"half_life_days": HALF_LIFE}, "als": {"rank": RANK, "alpha": ALPHA, "reg": 0.05, "max_iter": 8}}}
if RANK2:
    out["config"]["als_comparison"] = {"rank": RANK2, "alpha": ALPHA2, "reg": 0.05, "max_iter": 8}
if RANK3:
    out["config"]["als_comparison2"] = {"rank": RANK3, "alpha": ALPHA3, "reg": 0.05, "max_iter": 8}

# %% [markdown]
# ## Refit on all training data and score once on test

# %%
t0 = time.perf_counter()
pop = recsys.popularity_recs(train.filter(F.col("event_type") == "purchase"), users, 100).cache()
hist_r = recsys.history_recs(train, users, CUTOFF, half_life_days=HALF_LIFE).cache()
ui = user_item_matrix(train, min_user_items=3, min_item_users=5).cache()
mdl = recsys.train_als(ui, rank=RANK, reg=0.05, alpha=ALPHA, max_iter=8, seed=SEED)
als_r = recsys.als_recs(mdl, users, 100).cache(); als_r.count()
als_seconds = round(time.perf_counter() - t0, 1)
del mdl; gc.collect()
mark_stage(NB, "refit", seconds=als_seconds)
blend = recsys.blend_recs(hist_r, als_r).cache(); blend.count()
if RANK2:
    t1 = time.perf_counter()
    mdl2 = recsys.train_als(ui, rank=RANK2, reg=0.05, alpha=ALPHA2, max_iter=8, seed=SEED)
    als2 = recsys.als_recs(mdl2, users, 100).cache(); als2.count()
    del mdl2; gc.collect()
    blend_cmp = recsys.blend_recs(hist_r, als2).cache(); blend_cmp.count()
    mark_stage(NB, "refit_comparison", seconds=round(time.perf_counter() - t1, 1))
if RANK3:
    t2 = time.perf_counter()
    mdl3 = recsys.train_als(ui, rank=RANK3, reg=0.05, alpha=ALPHA3, max_iter=8, seed=SEED)
    als3 = recsys.als_recs(mdl3, users, 100).cache(); als3.count()
    del mdl3; gc.collect()
    blend_cmp2 = recsys.blend_recs(hist_r, als3).cache(); blend_cmp2.count()
    mark_stage(NB, "refit_comparison2", seconds=round(time.perf_counter() - t2, 1))
common = als_r.select("user_id").join(hist_r.select("user_id"), "user_id").join(users, "user_id").cache()
n_common = common.count()
print(f"users history and ALS can both serve: {n_common:,} of {n_eval:,}; refit {als_seconds:.0f}s")

models = {"popularity": pop, "history": hist_r, "als": als_r, "history_als": blend}
if RANK2:
    models["history_als_cmp"] = blend_cmp
if RANK3:
    models["history_als_cmp2"] = blend_cmp2
test_rows, per_user, coverage = [], {}, {}
for name, r in models.items():
    m = recsys.evaluate(r, truth, seen, users=common, per_user="ndcg@10")
    per_user[name] = m.pop("_per_user"); test_rows.append({"model": name, "seed": SEED, **m})
    coverage[name] = recsys.evaluate(recsys.with_fallback(r, pop), truth, seen)
mark_stage(NB, "test", ndcg10={r["model"]: r["ndcg@10"] for r in test_rows})
pd.DataFrame(test_rows)

# %% [markdown]
# ## Paired bootstrap for the pairs fixed in ADR-0007

# %%
pairs = [("history_als", "history"), ("history_als", "als"), ("history_als", "popularity"), ("history", "als")]
if RANK2:
    pairs.append(("history_als", "history_als_cmp"))
if RANK3:
    pairs.append(("history_als", "history_als_cmp2"))
sig = []
for a, b in pairs:
    boot = recsys.paired_bootstrap(per_user[a], per_user[b], seed=SEED)
    sig.append({"a": a, "b": b, "seed": SEED, **boot, "verdict": recsys.verdict(boot)})
pd.DataFrame(sig)

# %%
out.update({"n_eval_users": n_eval, "n_common_users": n_common, "test": test_rows,
            "models_full_coverage_with_popularity_fallback": coverage, "significance": sig,
            "fit_seconds": {"als": als_seconds}})
print("saved", save_result(NB, out))
mark_stage(NB, "saved")
