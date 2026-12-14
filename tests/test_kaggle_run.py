"""Run-parameter injection for tools/kaggle_run.py (no network)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import kaggle_run  # noqa: E402


def test_set_params_counts_matches_even_when_value_unchanged():
    code = 'F = float(os.environ.get("BDM_FRACTION", "0.05"))\nM = os.environ.get("BDM_SPARK_MEM", "20g")\n'
    new, n = kaggle_run.set_params(code, 0.05, "20g")
    assert n == 2 and new == code
    new, n = kaggle_run.set_params(code, 1.0, "16g")
    assert n == 2 and '"BDM_FRACTION", "1.0"' in new and '"BDM_SPARK_MEM", "16g"' in new


def test_every_notebook_has_parameters_and_valid_metadata(monkeypatch):
    seen = {}

    def fake(*args, **kw):
        d = Path(args[3])
        nb = json.loads(next(d.glob("*.ipynb")).read_text())
        seen[args] = ["".join(c["source"]) for c in nb["cells"]]
        meta = json.loads((d / "kernel-metadata.json").read_text())
        assert meta["id"].startswith("minhquangdng/bdm-") and meta["enable_internet"]
        return 0

    monkeypatch.setattr(kaggle_run, "kaggle", fake)
    for nb in kaggle_run.NOTEBOOKS:
        assert kaggle_run.push(nb, 0.25, "18g") == 0
    assert len(seen) == len(kaggle_run.NOTEBOOKS)
    for cells in seen.values():
        assert any('"BDM_FRACTION", "0.25"' in c for c in cells)


def test_kaggle_retries_on_rate_limit(monkeypatch):
    calls = []

    class R:
        def __init__(self, out, rc):
            self.stdout, self.stderr, self.returncode = out, "", rc

    outs = [R("429 Client Error: Too Many Requests", 1),
            R("Maximum batch CPU session count of 5 reached.", 0), R("ok", 0)]
    monkeypatch.setattr(kaggle_run.subprocess, "run", lambda *a, **k: (calls.append(a), outs.pop(0))[1])
    monkeypatch.setattr(kaggle_run.time, "sleep", lambda s: None)
    assert kaggle_run.kaggle("kernels", "push", "-p", "x", retries=5) == 0
    assert len(calls) == 3


def test_output_ignores_the_cloned_repo(monkeypatch, tmp_path):
    root = tmp_path / "proj"
    monkeypatch.setattr(kaggle_run, "ROOT", root)

    def fake(*args, **kw):
        dest = Path(args[args.index("-p") + 1])
        for sub, tag in (("results", "new"), ("repo/results", "stale")):
            (dest / sub / "figures").mkdir(parents=True, exist_ok=True)
            (dest / sub / "04_lsh_similarity.json").write_text(tag)
            (dest / sub / "figures" / "04_s_curve.png").write_text(tag)
        return 0

    monkeypatch.setattr(kaggle_run, "kaggle", fake)
    kaggle_run.output("04")
    assert (root / "results" / "04_lsh_similarity.json").read_text() == "new"
    assert (root / "results" / "figures" / "04_s_curve.png").read_text() == "new"


def test_seed_kernels_bake_their_seed(monkeypatch):
    texts = {}

    def fake(*args, **kw):
        d = Path(args[3])
        meta = json.loads((d / "kernel-metadata.json").read_text())
        texts[meta["id"]] = json.loads(next(d.glob("*.ipynb")).read_text())
        return 0

    monkeypatch.setattr(kaggle_run, "kaggle", fake)
    for nb, seed in (("11s42", "42"), ("11s7", "7"), ("11s2024", "2024")):
        assert kaggle_run.push(nb, 1.0, "20g") == 0
        cells = "".join("".join(c["source"]) for c in texts[f"minhquangdng/{kaggle_run.slug(nb)}"]["cells"])
        assert f'"BDM_SEED", "{seed}"' in cells
    assert len({kaggle_run.slug(nb) for nb in ("11s42", "11s7", "11s2024")}) == 3


def test_blend_test_kernels_follow_notebook_12(monkeypatch):
    """ADR-0008: the 13s* kernels must bake exactly the selected and comparison ALS of notebook 12."""
    res = Path(__file__).resolve().parents[1] / "results"
    sel = json.loads((res / "12_blend_component_validation.json").read_text())
    texts = {}

    def fake(*args, **kw):
        d = Path(args[3])
        meta = json.loads((d / "kernel-metadata.json").read_text())
        cells = json.loads(next(d.glob("*.ipynb")).read_text())["cells"]
        texts[meta["id"]] = "".join("".join(c["source"]) for c in cells)
        return 0

    monkeypatch.setattr(kaggle_run, "kaggle", fake)
    for nb, seed in (("13s42", "42"), ("13s7", "7"), ("13s2024", "2024")):
        assert kaggle_run.push(nb, 1.0, "20g") == 0
        cells = texts[f"minhquangdng/{kaggle_run.slug(nb)}"]
        assert f'"BDM_SEED", "{seed}"' in cells and '"BDM_RESULT_PREFIX", "13_blend_test"' in cells
        assert f'"BDM_ALS_RANK", "{sel["selected"]["rank"]}"' in cells
        assert f'"BDM_ALS_ALPHA", "{sel["selected"]["alpha"]:g}"' in cells
        assert f'"BDM_ALS2_RANK", "{sel["comparison"]["rank"]}"' in cells
        assert f'"BDM_ALS2_ALPHA", "{sel["comparison"]["alpha"]:g}"' in cells


def test_rank16_test_kernels_follow_notebook_12(monkeypatch):
    """ADR-0009: the 14s* kernels bake the selected ALS and the two rank-16 runners-up of notebook 12."""
    res = Path(__file__).resolve().parents[1] / "results"
    val = json.loads((res / "12_blend_component_validation.json").read_text())
    rank16 = [c for c in val["ranking"] if c["rank"] == 16]
    assert {(c["rank"], c["alpha"]) for c in rank16} == {(16, 10.0), (16, 40.0)}
    texts = {}

    def fake(*args, **kw):
        d = Path(args[3])
        meta = json.loads((d / "kernel-metadata.json").read_text())
        cells = json.loads(next(d.glob("*.ipynb")).read_text())["cells"]
        texts[meta["id"]] = "".join("".join(c["source"]) for c in cells)
        return 0

    monkeypatch.setattr(kaggle_run, "kaggle", fake)
    for nb, seed in (("14s42", "42"), ("14s7", "7"), ("14s2024", "2024")):
        assert kaggle_run.push(nb, 1.0, "20g") == 0
        cells = texts[f"minhquangdng/{kaggle_run.slug(nb)}"]
        assert f'"BDM_SEED", "{seed}"' in cells and '"BDM_RESULT_PREFIX", "14_blend16_test"' in cells
        assert f'"BDM_ALS_RANK", "{val["selected"]["rank"]}"' in cells
        assert f'"BDM_ALS_ALPHA", "{val["selected"]["alpha"]:g}"' in cells
        assert '"BDM_ALS2_RANK", "16"' in cells and '"BDM_ALS2_ALPHA", "10"' in cells
        assert '"BDM_ALS3_RANK", "16"' in cells and '"BDM_ALS3_ALPHA", "40"' in cells


def test_rule_kernels_bake_their_window(monkeypatch):
    """ADR-0010: 15o runs the official window, 15b the backtest window (validation 25-31/10, data before 08/11)."""
    texts = {}

    def fake(*args, **kw):
        d = Path(args[3])
        meta = json.loads((d / "kernel-metadata.json").read_text())
        cells = json.loads(next(d.glob("*.ipynb")).read_text())["cells"]
        texts[meta["id"]] = "".join("".join(c["source"]) for c in cells)
        return 0

    monkeypatch.setattr(kaggle_run, "kaggle", fake)
    for nb in ("15o", "15b"):
        assert kaggle_run.push(nb, 1.0, "20g") == 0
    off = texts[f"minhquangdng/{kaggle_run.slug('15o')}"]
    back = texts[f"minhquangdng/{kaggle_run.slug('15b')}"]
    assert '"BDM_RESULT_NAME", "15_rule_official"' in off and '"BDM_CUTOFF", "2019-11-15"' in off
    assert '"BDM_DATA_END", "")' in off
    assert '"BDM_RESULT_NAME", "15_rule_backtest"' in back
    assert '"BDM_CUTOFF", "2019-11-01"' in back and '"BDM_DATA_END", "2019-11-08"' in back


def test_second_backtest_kernel_uses_unused_weeks(monkeypatch):
    """ADR-0011: 15c validates on 18-24/10 with data before 25/10 only."""
    texts = {}

    def fake(*args, **kw):
        d = Path(args[3])
        meta = json.loads((d / "kernel-metadata.json").read_text())
        cells = json.loads(next(d.glob("*.ipynb")).read_text())["cells"]
        texts[meta["id"]] = "".join("".join(c["source"]) for c in cells)
        return 0

    monkeypatch.setattr(kaggle_run, "kaggle", fake)
    assert kaggle_run.push("15c", 1.0, "20g") == 0
    cells = texts[f"minhquangdng/{kaggle_run.slug('15c')}"]
    assert '"BDM_RESULT_NAME", "15_rule_backtest2"' in cells
    assert '"BDM_CUTOFF", "2019-10-25"' in cells and '"BDM_DATA_END", "2019-10-25"' in cells


def test_backtest_test_kernels_follow_15c(monkeypatch):
    """ADR-0011: 15s* bake R1's pick as ALS and R0's pick as ALS2 from results/15_rule_backtest2.json."""
    res = json.loads((Path(__file__).resolve().parents[1] / "results" / "15_rule_backtest2.json").read_text())
    assert not res["same_pick"]
    texts = {}

    def fake(*args, **kw):
        d = Path(args[3])
        meta = json.loads((d / "kernel-metadata.json").read_text())
        cells = json.loads(next(d.glob("*.ipynb")).read_text())["cells"]
        texts[meta["id"]] = "".join("".join(c["source"]) for c in cells)
        return 0

    monkeypatch.setattr(kaggle_run, "kaggle", fake)
    for nb, seed in (("15s42", "42"), ("15s7", "7"), ("15s2024", "2024")):
        assert kaggle_run.push(nb, 1.0, "20g") == 0
        cells = texts[f"minhquangdng/{kaggle_run.slug(nb)}"]
        assert f'"BDM_SEED", "{seed}"' in cells and '"BDM_RESULT_PREFIX", "15_backtest_test"' in cells
        assert '"BDM_CUTOFF", "2019-11-01"' in cells and '"BDM_DATA_END", "2019-11-08"' in cells
        assert f'"BDM_ALS_RANK", "{res["r1"]["rank"]}"' in cells
        assert f'"BDM_ALS_ALPHA", "{res["r1"]["alpha"]:g}"' in cells
        assert f'"BDM_ALS2_RANK", "{res["r0"]["rank"]}"' in cells
        assert f'"BDM_ALS2_ALPHA", "{res["r0"]["alpha"]:g}"' in cells


def test_december_test_kernels(monkeypatch):
    """ADR-0012: 16s* add 2019-Dec, test 01-14/12, main model 16/10 vs 32/40 and 64/10."""
    texts = {}

    def fake(*args, **kw):
        d = Path(args[3])
        meta = json.loads((d / "kernel-metadata.json").read_text())
        cells = json.loads(next(d.glob("*.ipynb")).read_text())["cells"]
        texts[meta["id"]] = ("".join("".join(c["source"]) for c in cells), meta["enable_internet"])
        return 0

    monkeypatch.setattr(kaggle_run, "kaggle", fake)
    for nb, seed in (("16s42", "42"), ("16s7", "7"), ("16s2024", "2024")):
        assert kaggle_run.push(nb, 1.0, "20g") == 0
        cells, internet = texts[f"minhquangdng/{kaggle_run.slug(nb)}"]
        assert internet and f'"BDM_SEED", "{seed}"' in cells
        for k, v in (("RESULT_PREFIX", "16_dec_test"), ("EXTRA_MONTHS", "2019-Dec"), ("CUTOFF", "2019-12-01"),
                     ("DATA_END", "2019-12-15"), ("ALS_RANK", "16"), ("ALS_ALPHA", "10"), ("ALS2_RANK", "32"),
                     ("ALS2_ALPHA", "40"), ("ALS3_RANK", "64"), ("ALS3_ALPHA", "10")):
            assert f'"BDM_{k}", "{v}"' in cells, k


def test_demo_kernel_matches_december_seed42(monkeypatch):
    """ADR-0013: key 17 bakes the 16s42 setting, and its gate values are those of results/16_dec_test_seed42.json."""
    texts = {}

    def fake(*args, **kw):
        d = Path(args[3])
        cells = json.loads(next(d.glob("*.ipynb")).read_text())["cells"]
        texts["17"] = "".join("".join(c["source"]) for c in cells)
        return 0

    monkeypatch.setattr(kaggle_run, "kaggle", fake)
    assert kaggle_run.push("17", 1.0, "20g") == 0
    cells = texts["17"]
    for k, v in (("SEED", "42"), ("EXTRA_MONTHS", "2019-Dec"), ("CUTOFF", "2019-12-01"), ("DATA_END", "2019-12-15"),
                 ("ALS_RANK", "16"), ("ALS_ALPHA", "10")):
        assert f'"BDM_{k}", "{v}"' in cells, k
    root = Path(__file__).resolve().parents[1]
    ref = {r["model"]: r["ndcg@10"] for r in json.loads((root / "results/16_dec_test_seed42.json").read_text())["test"]}
    for m in ("history", "als", "history_als"):
        assert f'"{m}": {ref[m]!r}' in cells, m
