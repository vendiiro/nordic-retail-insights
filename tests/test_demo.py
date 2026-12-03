from retail import demo


def test_demo_runs_offline(tmp_path, capsys):
    demo.main(["--data-dir", str(tmp_path)])
    out = capsys.readouterr().out
    assert "rows_total" in out and "net_sales" in out
    assert (tmp_path / "online_retail_sample.csv").exists()
