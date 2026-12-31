"""Protect the offline build and compare its exported geometry with Python."""

import csv
import shutil
import subprocess
from io import StringIO

import numpy as np
import pytest

from articulated import ROOT


def test_viewer_includes_review():
    html = (ROOT / "docs/index.html").read_text(encoding="utf8")
    for path in ("pair.js", "atlas.js", "style.css"):
        assert (ROOT / "web" / path).read_text(encoding="utf8") in html


@pytest.mark.skipif(
    not shutil.which("node"), reason="Node is needed to exercise the offline JS"
)
def test_review_export():
    # Exercise the real CSV function without a DOM or canvas.
    script = (ROOT / "web/pair.js").read_text(encoding="utf8") + """
const fields = {first: 0, second: 1, bone: 0, scenario: "offset30", seed: 46};
const $ = id => ({value: fields[id]});
const key = "offset30/46", method = "Refit";
const parts = [{name:"R_fibula"}];
const pts = [{i:0,p:[1,3,4],name:"05"},{i:0,p:[9,3,4],name:"06"}];
const pred = [[1,3,6],[9,3,6]];
const D = {src:{[key]:[[0,1,0]]}};
const apply = (m,p) => p.map((v,j)=>v+m[j]);
const sub = (a,b) => a.map((v,j)=>v-b[j]);
const norm = p => Math.hypot(...p);
const download = (rows, filename) => {
  console.error(filename);
  console.log(rows.join("\\n"));
};
review = {clicks:[[1,4,4],[9,2,4]], rating:"uncertain"};
saveReview();
"""
    result = subprocess.run(
        ["node", "-"], input=script, text=True, capture_output=True, check=True
    )
    assert result.stderr.strip() == "review-offset30-46-Refit-R_fibula-05-06.csv"
    rows = list(csv.DictReader(StringIO(result.stdout)))
    assert [r["role"] for r in rows] == ["A", "B", "M"]
    assert all(r["review_rating"] == "uncertain" for r in rows)
    for kind in ("source", "target", "fit", "mark"):
        a, b, midpoint = np.array(
            [[float(r[f"{kind}_{k}"]) for k in "xyz"] for r in rows]
        )
        np.testing.assert_allclose(midpoint, (a + b) / 2)
    assert [float(r["mark_error_mm"]) for r in rows] == [1, 1, 0]
    assert float(rows[2]["gap_mm"]) == float(rows[2]["fit_error_mm"]) == 2
