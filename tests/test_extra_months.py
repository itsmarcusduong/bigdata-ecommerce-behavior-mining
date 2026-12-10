"""ADR-0012: extra REES46 months - download provenance and union with the base events."""
import gzip
import hashlib

from bdm import io

ROWS = [
    "event_time,event_type,product_id,category_id,category_code,brand,price,user_id,user_session",
    "2019-12-01 00:00:01 UTC,view,10,20,a.b,x,1.5,7,s1",
    "2019-12-02 10:00:00 UTC,purchase,11,20,,y,2.0,8,s2",
    "bad line",
]


def _gz(tmp_path):
    p = tmp_path / "src.csv.gz"
    p.write_bytes(gzip.compress(("\n".join(ROWS) + "\n").encode()))
    return p


def test_download_records_exact_bytes_and_sha256(tmp_path):
    src = _gz(tmp_path)
    info = io.download_extra_month("2019-Dec", str(tmp_path / "out"), url=src.as_uri())
    data = src.read_bytes()
    assert info["bytes"] == len(data) and info["sha256"] == hashlib.sha256(data).hexdigest()
    assert open(info["path"], "rb").read() == data and info["month"] == "2019-Dec"


def test_union_keeps_schema_and_drops_malformed(spark, tmp_path):
    src = _gz(tmp_path)
    base = io.read_rees46_csv(spark, paths=[str(src)])
    assert base.count() == 2                                   # malformed line dropped, gzip read directly
    again = io.read_rees46_csv(spark, paths=[str(src)]).select(*io.EVENT_COLUMNS)
    both = base.select(*io.EVENT_COLUMNS).unionByName(again)
    assert both.count() == 4 and both.columns == list(io.EVENT_COLUMNS)
    days = {str(r.event_date) for r in both.select("event_date").distinct().collect()}
    assert days == {"2019-12-01", "2019-12-02"}
