import csv
import io
import statistics
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "folder,module,args",
    [
        ("pilot", "analyze", []),
        ("density", "summarize_density", ["research/density/trials.csv"]),
    ],
)
def test_research_summary(folder, module, args):
    output = subprocess.check_output(
        [sys.executable, "-m", f"research.{folder}.{module}", *args],
        cwd=ROOT,
        text=True,
    )
    actual = list(csv.DictReader(io.StringIO(output)))
    with (ROOT / "research" / folder / "summary.csv").open() as f:
        expected = list(csv.DictReader(f))
    assert len(actual) == len(expected)
    for result, reference in zip(actual, expected):
        assert result.keys() == reference.keys()
        for field, value in reference.items():
            if field.endswith(("_mm", "_deg")):
                assert float(result[field]) == pytest.approx(float(value), abs=1e-8)
            else:
                assert result[field] == value
    if folder == "pilot":
        anchors = [float(r[k]) for r in actual for k in ("A_mm", "B_mm")]
        assert len(anchors) == 12
        assert round(statistics.median(anchors), 2) == 12.66
        assert round(statistics.median(float(r["M_mm"]) for r in actual), 2) == 9.20
    else:
        assert len(actual) == 4
        assert all(int(r["legs"]) == 40 for r in actual)


def test_density_requires_complete_groups_and_consistent_decisions():
    from research.density.summarize_density import validate

    with (ROOT / "research/density/trials.csv").open() as f:
        rows = list(csv.DictReader(f))
    with pytest.raises(ValueError, match="Missing 40"):
        validate(rows[40:])
    with pytest.raises(ValueError, match="Duplicate"):
        validate(rows + [rows[0]])
    rows[0]["tibia_median"] = rows[0]["fibula_median"] = "4.0"
    rows[0]["triggered"] = "1"
    with pytest.raises(ValueError, match="4 mm decision"):
        validate(rows)
