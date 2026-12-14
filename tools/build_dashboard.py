"""Build the demo dashboard docs/demo/index.html from results/*.json (one self-contained file, works offline).

Every number on the page is read here from a results file and carried with its source ("file → key path"), so the
page shows where each value comes from and nothing is typed by hand. ``--check`` fails if the committed page is not
what the current results produce (CI). Usage: ``python tools/build_dashboard.py [--check]``.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
TEMPLATE = ROOT / "docs" / "demo" / "template.html"
OUT = ROOT / "docs" / "demo" / "index.html"
_cache: dict[str, dict] = {}


def load(name: str) -> dict:
    if name not in _cache:
        _cache[name] = json.loads((RES / f"{name}.json").read_text())
    return _cache[name]


def get(name: str, path: str):
    """Value at a dotted key path ("a.b.0.c") of results/<name>.json."""
    v = load(name)
    for part in path.split("."):
        v = v[int(part)] if isinstance(v, list) else v[part]
    return v


def fact(name: str, path: str) -> dict:
    """A value with its source, for the page's tooltips."""
    return {"v": clean(get(name, path)), "s": f"results/{name}.json → {path}"}


def clean(v):
    """JSON-safe copy (NaN → None)."""
    if isinstance(v, float) and math.isnan(v):
        return None
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items()}
    if isinstance(v, list):
        return [clean(x) for x in v]
    return v


def table(name: str, path: str, cols: list[str]) -> dict:
    rows = get(name, path)
    return {"rows": [{c: clean(r.get(c)) for c in cols} for r in rows], "s": f"results/{name}.json → {path}"}


def plan_rows() -> list[dict]:
    rows = []
    for line in (ROOT / "PLAN.md").read_text().splitlines():
        m = re.match(r"\| (M\d+)[^|]*\| ([^|]+) \| [^|]+ \| ([^|]+) \|", line)
        if m:
            rows.append({"m": m.group(1), "title": m.group(2).strip(), "status": m.group(3).strip()})
    return rows


def adr_rows() -> list[dict]:
    rows = []
    for line in (ROOT / "docs" / "decisions" / "README.md").read_text().splitlines():
        m = re.match(r"\| \[(\d{4})\]\(([^)]+)\) \| ([^|]+) \|", line)
        if m:
            rows.append({"n": m.group(1), "file": f"docs/decisions/{m.group(2)}", "title": m.group(3).strip()})
    return rows


def recsys_history() -> list[dict]:
    """Main-model NDCG@10 on test, milestone by milestone, with the window each was measured on."""
    def summ(name, model):
        return fact(name, f"test_summary.{model}.ndcg@10_mean")
    return [
        {"m": "M7 (v1.0.0)", "what": "history + ALS 64/10, chọn theo ADR-0002", "window": "15–30/11",
         "ndcg": summ("06_recommender", "history_als")},
        {"m": "M11 (v1.1.0)", "what": "history + ALS 128/10 (lưới mở rộng)", "window": "15–30/11",
         "ndcg": summ("11_recsys_test", "history_als")},
        {"m": "M12 (v1.2.0)", "what": "history + ALS 32/40 (chọn theo validation của bản trộn)", "window": "15–30/11",
         "ndcg": summ("13_blend_test", "history_als")},
        {"m": "M13 (v1.2.1)", "what": "history + ALS 16/10 (ứng viên hòa trên validation)", "window": "15–30/11",
         "ndcg": summ("14_blend16_test", "history_als_cmp")},
        {"m": "M15 (v1.3.0)", "what": "R1 chọn 16/10 trên cửa sổ kiểm lùi 2", "window": "01–07/11",
         "ndcg": summ("15_backtest_test", "history_als")},
        {"m": "M16 (v1.3.1)", "what": "mô hình chính 16/10, tháng chưa từng nhìn", "window": "01–14/12",
         "ndcg": summ("16_dec_test", "history_als")},
    ]


def demo() -> dict | None:
    p = RES / "17_demo_recommendations.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text())
    keep = ("gate", "n_common_users", "ndcg10_full", "ndcg10_sample_mean", "sample_rule", "users", "products",
            "config", "cutoff", "data_end")
    out = {k: clean(d[k]) for k in keep}
    out["simulator"] = {k: clean(d["simulator"][k]) for k in ("n_items_total", "catalog", "gram", "fold_in_check")}
    out["s"] = "results/17_demo_recommendations.json"
    return out


def build() -> dict:
    ov = "01_ingest_eda"
    data = {
        "overview": {k: fact(ov, f"overview.{k}") for k in
                     ("n_events", "n_users", "n_products", "n_sessions", "t_min", "t_max", "event_types")},
        "session_conversion": fact(ov, "session_stats.session_conversion"),
        "csv_bytes": fact("09_hadoop_real", "input_bytes"),
        "baskets": fact("03_frequent_itemsets", "instacart.n_baskets"),
        "dec": {k: fact("16_dec_test", f"extra_data.0.{k}") for k in ("rows", "users", "bytes", "sha256")},
        "cms": {k: fact("02_streaming_sketches", f"cms.{k}") for k in
                ("eps", "delta", "memory_mb", "n_stream", "n_distinct_products", "top_k_overlap",
                 "within_bound_fraction", "distributed_equals_sequential")},
        "cms_seeds": table("02_streaming_sketches", "cms_seeds",
                           ["seed", "never_under", "within_bound", "mean_abs_err", "max_abs_err", "bound"]),
        "bloom": {k: fact("02_streaming_sketches", f"bloom.{k}") for k in ("n_bits", "k", "empirical_fpr", "target_fpr",
                                                                           "memory_mb")},
        "dgim": {k: fact("02_streaming_sketches", f"dgim.{k}") for k in ("window", "max_rel_err", "mean_rel_err",
                                                                          "n_buckets")},
        "hll": table("02_streaming_sketches", "hll_salted", ["rsd", "mean_rel_err", "sd_rel_err", "within_2rsd"]),
        "itemsets": table("03_frequent_itemsets", "instacart.benchmark",
                          ["rel_support", "frequent_pairs", "apriori_candidates", "pcy_candidates", "same_result",
                           "t_apriori_s", "t_pcy_s", "t_fpgrowth_s"]),
        "lsh_all": {k: fact("04_lsh_similarity", f"lsh_all.{k}") for k in ("pairs", "seconds", "bands", "rows",
                                                                            "naive_extrapolated_hours")},
        "lsh_sets": fact("04_lsh_similarity", "n_product_sets"),
        "lsh_summary": table("04_lsh_similarity", "lsh_eval_summary",
                             ["subset", "threshold", "method", "n_true", "recall_mean", "recall_min", "precision_min",
                              "seconds"]),
        "lsh_scaling": table("04_lsh_similarity", "scaling", ["n_sets", "naive_s", "lsh_s"]),
        "graph": {k: fact("05_link_analysis", f"graph.{k}") for k in ("nodes", "edges")},
        "pagerank": {k: fact("05_link_analysis", f"pagerank.{k}") for k in ("iterations", "final_delta",
                                                                             "top1000_overlap_with_views")},
        "spearman": {k: fact("05_link_analysis", f"pagerank.spearman.rank.{k}") for k in ("views", "purchases")},
        "damping": table("05_link_analysis", "damping_sweep", ["beta", "iterations", "top1000_overlap_with_0.85"]),
        "topic": {k: fact("05_link_analysis", f"topic_sensitive.{k}") for k in ("topic", "mass_personalised",
                                                                                 "mass_global")},
        "rec_dec": {m: fact("16_dec_test", f"test_summary.{m}.ndcg@10_mean") for m in
                    ("history_als", "history_als_cmp", "history_als_cmp2", "history", "als", "popularity")},
        "rec_dec_users": fact("16_dec_test", "n_common_users"),
        "rec_dec_sig": table("16_dec_test", "significance", ["a", "b", "seed", "diff", "ci95", "verdict"]),
        "rec_history": recsys_history(),
        "rfm": table("07_segmentation_funnel", "rfm.profile",
                     ["segment", "users", "avg_recency", "avg_frequency", "avg_monetary"]),
        "rfm_buyers": fact("07_segmentation_funnel", "rfm.n_buyers"),
        "rfm_sil": fact("07_segmentation_funnel", "rfm.silhouette"),
        "funnel": table("07_segmentation_funnel", "funnel_top",
                        ["category", "view", "cart", "purchase", "view_to_cart", "cart_to_purchase"]),
        "hadoop": {
            "counts_s": fact("09_hadoop_real", "jobs.counts.seconds"),
            "pairs_s": fact("09_hadoop_real", "jobs.baskets_to_pairs.seconds"),
            "pair_counts_s": fact("09_hadoop_real", "jobs.pair_counts.seconds"),
            "spark_counts_s": fact("09_hadoop_real", "spark.counts_seconds"),
            "spark_pairs_s": fact("09_hadoop_real", "spark.pairs_seconds"),
            "map_input": fact("09_hadoop_real", "jobs.counts.counters.Map input records"),
            "event_keys": fact("09_hadoop_real", "compare_event_counts.keys_hadoop"),
            "event_mismatch": fact("09_hadoop_real", "compare_event_counts.mismatched_keys"),
            "pair_keys": fact("09_hadoop_real", "compare_pair_counts.keys_hadoop"),
            "pair_mismatch": fact("09_hadoop_real", "compare_pair_counts.mismatched_keys"),
        },
        "scaling": table("08_scalability_benchmark", "size_scaling",
                         ["fraction", "n_events", "t_aggregate", "t_fpgrowth", "t_pagerank5", "t_als3"]),
        "speedup": table("08_scalability_benchmark", "speedup",
                         ["cores", "speedup_aggregate", "speedup_fpgrowth", "speedup_pagerank5", "speedup_als3"]),
        "plan": plan_rows(),
        "adrs": adr_rows(),
        "demo": demo(),
    }
    commit = subprocess.run(["git", "log", "-1", "--format=%h %cs", "--", "results"], cwd=ROOT,
                            capture_output=True, text=True).stdout.strip()
    data["built_from"] = commit or "unknown"
    return data


def render(data: dict) -> str:
    text = TEMPLATE.read_text()
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return text.replace("/*__DATA__*/null", payload)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="fail if docs/demo/index.html is out of date")
    a = ap.parse_args()
    data = build()
    data["built_from"] = "results"   # keep the page stable across commits that do not touch results
    html = render(data)
    if a.check:
        if not OUT.exists() or OUT.read_text() != html:
            print("docs/demo/index.html is out of date: run python tools/build_dashboard.py", file=sys.stderr)
            return 1
        return 0
    OUT.write_text(html)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(html) / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
