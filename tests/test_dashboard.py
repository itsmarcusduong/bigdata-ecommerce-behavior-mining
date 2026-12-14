"""Demo dashboard (docs/demo/index.html): built from results/*.json, every shown number carries its source."""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_dashboard  # noqa: E402


def _facts(o):
    if isinstance(o, dict):
        if set(o) == {"v", "s"}:
            yield o
        else:
            for v in o.values():
                yield from _facts(v)
    elif isinstance(o, list):
        for v in o:
            yield from _facts(v)


def test_every_fact_matches_its_results_file():
    data = build_dashboard.build()
    n = 0
    for f in _facts(data):
        m = re.match(r"results/(.+)\.json → (.+)$", f["s"])
        assert m, f["s"]
        assert build_dashboard.clean(build_dashboard.get(m.group(1), m.group(2))) == f["v"], f["s"]
        n += 1
    assert n > 50


def test_committed_page_is_up_to_date():
    r = subprocess.run([sys.executable, "tools/build_dashboard.py", "--check"], cwd=ROOT,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_page_embeds_valid_json_and_no_template_marker():
    html = (ROOT / "docs/demo/index.html").read_text()
    assert "/*__DATA__*/" not in html
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
    data = json.loads(m.group(1))
    ref = json.loads((ROOT / "results/01_ingest_eda.json").read_text())["n_events"]
    assert data["overview"]["n_events"]["v"] == ref
