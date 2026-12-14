from redlining import data


def test_fetch_acs_reads_saved_copy(tmp_path):
    """If a saved copy exists, fetch_acs reads it (no download) and keeps leading zeros."""
    path = tmp_path / "acs.csv"
    with open(path, "w") as f:
        f.write("NAME,tract\nTract 1,000100\n")
    df = data.fetch_acs(path)
    assert len(df) == 1
    assert df["tract"][0] == "000100"
