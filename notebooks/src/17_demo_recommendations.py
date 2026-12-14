# %% [markdown]
# # 17 - Recommendations for sample users and ALS factors for the demo dashboard (ADR-0013)
# Presentation only: no model, rule or conclusion changes here. The setting is the one of `16s42` (ADR-0012): train on
# 01/10-30/11/2019, test 01-14/12, main model = history 7 days + ALS rank 16 / alpha 10, seed 42.
#
# 1. **Reproduction gate**: NDCG@10 of history, ALS and the blend on the common users must match
#    `results/16_dec_test_seed42.json` (|diff| <= 1e-4) on the full data.
# 2. **Sample users**: the first `BDM_DEMO_USERS` common users ordered by `F.hash(user_id)` (the order `evaluate` uses),
#    hits and misses alike; their mean NDCG@10 is reported next to the full-set value.
# 3. **Simulator**: ALS item factors of the `BDM_DEMO_ITEMS` items with the most users, Y^T Y over all items, and a check
#    that one-step fold-in (`recsys.als_fold_in`) reproduces Spark's ALS top-10 for the sample users.

# %%
import gc
import time

import numpy as np
from pyspark.sql import Window
from pyspark.sql import functions as F

from bdm import config, io, recsys
from bdm.results import mark_stage, save_result
from bdm.sessions import time_split, user_item_matrix

NB = "17_demo_recommendations"
SEED = int(os.environ.get("BDM_SEED", "42"))
HALF_LIFE = float(os.environ.get("BDM_HALF_LIFE", "7"))
RANK = int(os.environ.get("BDM_ALS_RANK", "16"))
ALPHA = float(os.environ.get("BDM_ALS_ALPHA", "10"))
REG = 0.05
CUTOFF = os.environ.get("BDM_CUTOFF", "2019-11-15")      # Kaggle key 17 bakes the 16s42 setting (2019-12-01)
DATA_END = os.environ.get("BDM_DATA_END", "")
EXTRA_MONTHS = [m for m in os.environ.get("BDM_EXTRA_MONTHS", "").split(",") if m]
EXTRA_URL = dict(kv.split("=", 1) for kv in os.environ.get("BDM_EXTRA_URL", "").split(",") if "=" in kv)
N_USERS = int(os.environ.get("BDM_DEMO_USERS", "40"))
N_ITEMS = int(os.environ.get("BDM_DEMO_ITEMS", "3000"))
N_EVENTS = 30
# reproduction gate: test NDCG@10 of results/16_dec_test_seed42.json (copied here; Kaggle has no results/ dir)
GATE = {"history": 0.11631963097537756, "als": 0.0860579118151368, "history_als": 0.12637568377278888}

spark = config.get_spark(f"17-demo-{SEED}", driver_memory=SPARK_MEM)
extra = []
for month in EXTRA_MONTHS:
    info = io.download_extra_month(month, "/tmp/bdm-extra" if config.on_kaggle() else str(config.WORK_DIR / "extra"),
                                   url=EXTRA_URL.get(month))
    extra.append(info)
    print("downloaded", {k: v for k, v in info.items() if k != "path"})
events = io.load_events(spark, FRACTION, extra_paths=[d["path"] for d in extra])
if DATA_END:
    events = events.filter(F.col("event_date") < F.lit(DATA_END).cast("date"))
train, test = time_split(events, CUTOFF)
train.cache(); test.cache()
truth, seen = recsys.truth_and_seen(train, test)
truth.cache(); seen.cache()
users = truth.select("user_id")
for d in extra:
    d.pop("path", None)
mark_stage(NB, "split", n_eval_users=truth.count())

# %% [markdown]
# ## Main model and baselines, refit as in `16s42`; reproduction gate

# %%
t0 = time.perf_counter()
pop = recsys.popularity_recs(train.filter(F.col("event_type") == "purchase"), users, 100).cache()
hist_r = recsys.history_recs(train, users, CUTOFF, half_life_days=HALF_LIFE).cache()
ui = user_item_matrix(train, min_user_items=3, min_item_users=5).cache()
mdl = recsys.train_als(ui, rank=RANK, reg=REG, alpha=ALPHA, max_iter=8, seed=SEED)
als_r = recsys.als_recs(mdl, users, 100).cache(); als_r.count()
blend = recsys.blend_recs(hist_r, als_r).cache(); blend.count()
common = als_r.select("user_id").join(hist_r.select("user_id"), "user_id").join(users, "user_id").cache()
n_common = common.count()
models = {"popularity": pop, "history": hist_r, "als": als_r, "history_als": blend}
full = {}
for name, r in models.items():
    full[name] = recsys.evaluate(r, truth, seen, users=common)["ndcg@10"]
fit_s = round(time.perf_counter() - t0, 1)

gate = {"reference": "results/16_dec_test_seed42.json", "tolerance": 1e-4, "checked": False, "passed": None,
        "diffs": {}}
if FRACTION >= 1.0 and CUTOFF == "2019-12-01":
    gate["diffs"] = {m: abs(full[m] - GATE[m]) for m in GATE}
    gate["checked"] = True
    gate["passed"] = all(v <= gate["tolerance"] for v in gate["diffs"].values())
print("n_common", n_common, "ndcg@10", full, "gate", gate)
mark_stage(NB, "gate", gate=gate, ndcg10=full, seconds=fit_s)

# %% [markdown]
# ## Sample users: history, top-10 of each model, real purchases in test

# %%
sample_ids = [r["user_id"] for r in common.orderBy(F.hash("user_id"), "user_id").limit(N_USERS).collect()]
sample = spark.createDataFrame([(int(u),) for u in sample_ids], "user_id long")
w_last = Window.partitionBy("user_id").orderBy(F.desc("event_time"), F.desc("product_id"))
last_ev = (train.join(F.broadcast(sample), "user_id")
           .withColumn("rk", F.row_number().over(w_last)).filter(F.col("rk") <= N_EVENTS)
           .select("user_id", "event_time", "event_type", "product_id").collect())
counts = (train.join(F.broadcast(sample), "user_id").groupBy("user_id", "event_type").count().collect())
lists = {name: {r["user_id"]: list(r["recs"]) for r in m.join(F.broadcast(sample), "user_id").collect()}
         for name, m in models.items()}
truth_s = {r["user_id"]: set(r["truth"]) for r in truth.join(F.broadcast(sample), "user_id").collect()}
seen_s = {r["user_id"]: set(r["seen"]) for r in seen.join(F.broadcast(sample), "user_id").collect()}
ui_s = {}
for r in ui.join(F.broadcast(sample), "user_id").collect():
    ui_s.setdefault(r["user_id"], []).append((int(r["product_id"]), float(r["rating"])))

demo_users, shown = [], set()
for u in sample_ids:
    s = seen_s.get(u, set())
    t = truth_s.get(u, set())
    top = {name: [i for i in lists[name].get(u, []) if i not in s][:10] for name in models}
    hist = sorted([r for r in last_ev if r["user_id"] == u], key=lambda r: r["event_time"], reverse=True)
    demo_users.append({
        "user_id": int(u),
        "event_counts": {r["event_type"]: r["count"] for r in counts if r["user_id"] == u},
        "recent_events": [{"time": str(r["event_time"]), "type": r["event_type"], "product_id": int(r["product_id"])}
                          for r in hist],
        "bought_in_train": sorted(int(i) for i in s),
        "top10": {name: [int(i) for i in v] for name, v in top.items()},
        "test_purchases": sorted(int(i) for i in t),
        "ndcg@10": {name: recsys.ndcg_at_k(v, t, 10) for name, v in top.items()},
    })
    shown |= {r["product_id"] for r in hist} | set(t) | {i for v in top.values() for i in v}
sample_mean = {name: float(np.mean([d["ndcg@10"][name] for d in demo_users])) for name in models}
print("sample mean ndcg@10", sample_mean)
mark_stage(NB, "sample_users", n=len(demo_users), sample_mean=sample_mean)

# %% [markdown]
# ## Simulator data: ALS item factors, Y^T Y over all items, fold-in check against Spark

# %%
fac = mdl.itemFactors.collect()
item_ids = np.array([r["id"] for r in fac], dtype=np.int64)
Y = np.array([r["features"] for r in fac], dtype=float)
gram = Y.T @ Y
row_of = {int(i): k for k, i in enumerate(item_ids)}
item_users = ui.groupBy("product_id").agg(F.countDistinct("user_id").alias("n_users"))
catalog_ids = [int(r["product_id"]) for r in item_users.orderBy(F.desc("n_users"), "product_id").limit(N_ITEMS * 2)
               .collect() if int(r["product_id"]) in row_of][:N_ITEMS]
cat_rows = np.array([row_of[i] for i in catalog_ids])
cat_set = set(catalog_ids)


def top_ids(scores, rows, k=10, exclude=()):
    order = np.argsort(-scores[rows], kind="stable")
    out = []
    for j in order:
        i = int(item_ids[rows[j]])
        if i not in exclude:
            out.append(i)
        if len(out) == k:
            break
    return out


all_rows = np.arange(len(item_ids))
uf = {int(r["id"]): np.array(r["features"]) for r in
      mdl.userFactors.join(F.broadcast(sample.select(F.col("user_id").cast("int").alias("id"))), "id").collect()}
check = []
for u in sample_ids:
    pairs = [(row_of[i], r) for i, r in ui_s.get(u, []) if i in row_of]
    if not pairs or int(u) not in uf:
        continue
    x = recsys.als_fold_in(Y, gram, [p[0] for p in pairs], [p[1] for p in pairs], ALPHA, REG)
    sf, sx = Y @ uf[int(u)], Y @ x
    spark_top = [int(i) for i in lists["als"][u][:10]]
    check.append({
        "user_id": int(u),
        "cosine_user_vector": float(x @ uf[int(u)] / (np.linalg.norm(x) * np.linalg.norm(uf[int(u)]))),
        "overlap10_all_items": len(set(top_ids(sx, all_rows)) & set(spark_top)) / 10,
        "overlap10_catalog": len(set(top_ids(sx, cat_rows)) & set(top_ids(sf, cat_rows))) / 10,
    })
fold_in_check = {k: float(np.mean([c[k] for c in check])) for k in
                 ("cosine_user_vector", "overlap10_all_items", "overlap10_catalog")}
fold_in_check["n_users"] = len(check)
print("fold-in check", fold_in_check)
mark_stage(NB, "fold_in_check", **fold_in_check)

# %%
need = sorted(shown | cat_set)
need_df = spark.createDataFrame([(i,) for i in need], "product_id long")
meta = (train.join(F.broadcast(need_df), "product_id").groupBy("product_id")
        .agg(F.max("category_code").alias("category_code"), F.max("brand").alias("brand"),
             F.round(F.avg("price"), 2).alias("price"),
             F.sum(F.when(F.col("event_type") == "purchase", 1).otherwise(0)).alias("purchases")).collect())
products = {int(r["product_id"]): {"category": r["category_code"], "brand": r["brand"], "price": r["price"],
                                   "purchases": int(r["purchases"])} for r in meta}
pop_top = [int(i) for i in lists["popularity"][sample_ids[0]][:100]] if sample_ids else []
catalog = [{"product_id": i, "factor": [round(float(v), 5) for v in Y[row_of[i]]]} for i in catalog_ids]

out = {"adr": "docs/decisions/ADR-0013-demo-recommendations.md", "fraction": FRACTION, "cutoff": CUTOFF,
       "data_end": DATA_END, "extra_data": extra or None, "seed": SEED,
       "config": {"history": {"half_life_days": HALF_LIFE}, "als": {"rank": RANK, "alpha": ALPHA, "reg": REG,
                                                                    "max_iter": 8},
                  "event_weights": {"view": 1, "cart": 3, "purchase": 5}},
       "gate": gate, "n_common_users": n_common, "ndcg10_full": full, "ndcg10_sample_mean": sample_mean,
       "sample_rule": f"first {N_USERS} common users ordered by F.hash(user_id)",
       "users": demo_users, "products": products, "popularity_top100": pop_top,
       "simulator": {"n_items_total": int(len(item_ids)), "catalog": catalog,
                     "gram": [[round(float(v), 6) for v in row] for row in gram], "fold_in_check": fold_in_check,
                     "fold_in_per_user": check},
       "fit_seconds": fit_s}
print("saved", save_result(NB, out))
mark_stage(NB, "saved")
del mdl; gc.collect()
