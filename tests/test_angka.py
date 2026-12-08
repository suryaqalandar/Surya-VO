import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from surya_vo.angka import normalisasi_angka, terbilang  # noqa: E402


def test_terbilang():
    assert terbilang(0) == "nol"
    assert terbilang(11) == "sebelas"
    assert terbilang(28) == "dua puluh delapan"
    assert terbilang(100) == "seratus"
    assert terbilang(286) == "dua ratus delapan puluh enam"
    assert terbilang(1000) == "seribu"
    assert terbilang(2024) == "dua ribu dua puluh empat"
    assert terbilang(1500000) == "satu juta lima ratus ribu"


def test_naskah():
    assert normalisasi_angka("Pada tahun 2024, lebih dari 70% anak muda") == \
        "Pada tahun dua ribu dua puluh empat, lebih dari tujuh puluh persen anak muda"
    assert normalisasi_angka("sejak abad ke-11") == "sejak abad kesebelas"
    assert normalisasi_angka("juara ke-1") == "juara pertama"
    assert normalisasi_angka("QS. Al-Insyirah ayat 5–6") == "QS. Al-Insyirah ayat lima sampai enam"
    assert normalisasi_angka("naik 2,5% menjadi Rp1.500.000") == \
        "naik dua koma lima persen menjadi satu juta lima ratus ribu rupiah"


def test_bagian_inggris_tidak_disentuh():
    assert normalisasi_angka("Ada [en]top 10 tips[/en] dan 3 hal") == "Ada [en]top 10 tips[/en] dan tiga hal"
