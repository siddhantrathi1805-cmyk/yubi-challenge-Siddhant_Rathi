from pathlib import Path

from mm.__main__ import main

ROOT = Path(__file__).resolve().parents[1]


def test_end_to_end_cli_writes_reports(tmp_path):
    report = main(["--scenarios", str(ROOT / "data/scenarios.json"),
                   "--prices", str(ROOT / "data/sample_prices.csv"),
                   "--seeds", "2", "--steps", "300", "--out", str(tmp_path)])
    assert (tmp_path / "benchmark.json").exists()
    assert (tmp_path / "benchmark.md").exists()
    assert "AS+toxicity" in report["calm"] and "fixed-spread" in report["calm"]
