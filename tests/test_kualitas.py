import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from surya_vo.kualitas import cer, normalisasi, skor_kandidat  # noqa: E402


def test_normalisasi_arab_tanpa_harakat():
    assert normalisasi("فَإِنَّ مَعَ الْعُسْرِ يُسْرًا.", "arb") == "فان مع العسر يسرا"


def test_cer_sempurna_dan_salah():
    assert cer("Bersama kesulitan ada kemudahan.", "bersama kesulitan, ada kemudahan", "id") == 0
    assert cer("فَإِنَّ مَعَ الْعُسْرِ يُسْرًا", "فإن مع العسر يسرا", "arb") == 0
    assert cer("فَإِنَّ مَعَ الْعُسْرِ يُسْرًا", "فإنم العسر يسره", "arb") > 0.1


def test_skor_memilih_yang_benar():
    target = "Bersama kesulitan ada kemudahan."
    baik = skor_kandidat(target, "Bersama kesulitan ada kemudahan.", "id", 2.2)
    salah = skor_kandidat(target, "Bersama kesulitan kemudahan.", "id", 2.0)
    terburu = skor_kandidat(target, "Bersama kesulitan ada kemudahan.", "id", 1.0)
    pelan = skor_kandidat(target, "Bersama kesulitan ada kemudahan.", "id", 3.6)
    assert baik < salah
    assert baik < terburu
    assert baik < pelan  # bacaan terlalu pelan tidak boleh menang


def test_penyimpanan_mati_tanpa_token(monkeypatch, tmp_path):
    from surya_vo import penyimpanan
    monkeypatch.delenv("HF_DATASET", raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    assert not penyimpanan.aktif()
    assert penyimpanan.unduh_semua(tmp_path) is False
    penyimpanan.simpan(tmp_path, "pelafalan.json")  # tidak melakukan apa-apa, tidak error
