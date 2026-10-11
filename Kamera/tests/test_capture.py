"""Tests für das Aufnahmeprotokoll (ohne Webcam)."""

from dartvision.capture import META_COLUMNS, _append_meta, next_number, read_meta


def test_append_meta_new_and_old_format(tmp_path):
    new = tmp_path / "neu"
    new.mkdir()
    _append_meta(new, {"bild": "0001.jpg", "position": 1, "dart": "ja", "spitze": "weiss"})
    rows = read_meta(new)
    assert rows[0]["spitze"] == "weiss" and list(rows[0]) == META_COLUMNS

    old = tmp_path / "alt"
    old.mkdir()
    (old / "aufnahmen.csv").write_text("bild;position;zeit;dart;anzeige_board\n0001.jpg;1;x;ja;\n",
                                       encoding="utf-8-sig")
    _append_meta(old, {"bild": "0002.jpg", "position": 2, "dart": "nein", "spitze": "schwarz"})
    rows = read_meta(old)
    assert [r["bild"] for r in rows] == ["0001.jpg", "0002.jpg"]
    assert "spitze" not in rows[1]  # altes Format bleibt erhalten


def test_next_number_skips_sorted_out_images(tmp_path):
    folder = tmp_path / "sitzung"
    (folder / "bilder").mkdir(parents=True)
    (folder / "aussortiert").mkdir()
    for name in ("0001.jpg", "0002.jpg"):
        (folder / "bilder" / name).write_bytes(b"")
    (folder / "aussortiert" / "0005.jpg").write_bytes(b"")
    assert next_number(folder) == 6
