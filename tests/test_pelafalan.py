import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from surya_vo.pelafalan import terapkan  # noqa: E402


def test_allah():
    assert terapkan("Dengan pertolongan Allah.") == "Dengan pertolongan Alloh."
    assert terapkan("Insya Allah, masya Allah") == "Insya Alloh, masya Alloh"


def test_insyirah():
    assert terapkan("QS. Al-Insyirah ayat 5–6") == "QS. Al-Insyiroh ayat 5–6"


def test_gabungan():
    assert terapkan("Rasulullah bersabda") == "Rasululloh bersabda"
    assert terapkan("Allahu Akbar") == "Allohu Akbar"


def test_kata_lain_tetap():
    assert terapkan("Bismillah, alhamdulillah") == "Bismillah, alhamdulillah"


def test_kapital():
    assert terapkan("ALLAH") == "ALLOH"
    assert terapkan("allah") == "alloh"


def test_ganti_kata_dan_set_aturan(tmp_path):
    from surya_vo.pelafalan import ganti_kata, set_aturan, baca_aturan
    assert ganti_kata("Nama Allah, puji bagi allah.", "Allah", "Allooh") == "Nama Allooh, puji bagi allooh."
    f = tmp_path / "k.json"
    f.write_text('[{"dari": "Allah", "ke": "Alloh"}]', encoding="utf-8")
    set_aturan("allah", "Al-looh", f)
    set_aturan("Insyirah", "Insyiroh", f)
    assert baca_aturan(f) == [{"dari": "Allah", "ke": "Al-looh"}, {"dari": "Insyirah", "ke": "Insyiroh"}]


def test_kamus_disalin_ke_folder_data(tmp_path, monkeypatch):
    import importlib
    import surya_vo.pelafalan as pl
    monkeypatch.setenv("SURYA_VO_DATA", str(tmp_path))
    pl2 = importlib.reload(pl)
    try:
        assert pl2.FILE_PELAFALAN == tmp_path / "pelafalan.json"
        assert pl2.FILE_PELAFALAN.exists()
        assert pl2.baca_aturan() == pl2.baca_aturan(pl2.KAMUS_BAWAAN)
    finally:
        monkeypatch.delenv("SURYA_VO_DATA")
        importlib.reload(pl)
