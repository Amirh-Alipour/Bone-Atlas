from pathlib import Path

import numpy as np
import pytest

from report import read, summarize, transform

RESULTS = Path(__file__).resolve().parents[1] / "results"


def test_committed_results():
    rows = read(RESULTS / "trials.csv")
    stats = summarize(rows)
    expected = read(RESULTS / "summary.csv")
    assert len(stats) == len(expected) == 180
    for new, saved in zip(stats, expected):
        for k, v in new.items():
            if isinstance(v, str):
                assert saved[k] == v
            else:
                assert float(saved[k]) == pytest.approx(v)
    for r in rows:
        matrix = transform(r)
        assert np.isfinite(matrix).all()
        assert np.linalg.det(matrix[:, :3]) == pytest.approx(1, abs=1e-8)


def test_reject_duplicate():
    rows = read(RESULTS / "trials.csv")
    with pytest.raises(ValueError, match="Duplicate"):
        summarize(rows + [rows[0]])


def test_reject_unpaired():
    rows = read(RESULTS / "trials.csv")
    with pytest.raises(ValueError, match="Unpaired"):
        summarize(rows[:-1])
