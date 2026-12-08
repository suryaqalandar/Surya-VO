import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from surya_vo.bahasa import pecah  # noqa: E402


def test_indonesia_saja():
    assert pecah("Bersama kesulitan ada kemudahan.") == [("id", "Bersama kesulitan ada kemudahan.")]


def test_tulisan_arab_otomatis():
    teks = "Alloh berfirman: فَإِنَّ مَعَ الْعُسْرِ يُسْرًا. Artinya, bersama kesulitan ada kemudahan."
    assert pecah(teks) == [
        ("id", "Alloh berfirman:"),
        ("arb", "فَإِنَّ مَعَ الْعُسْرِ يُسْرًا."),
        ("id", "Artinya, bersama kesulitan ada kemudahan."),
    ]


def test_tanda_bahasa():
    teks = "Ini soal [en]growth mindset[/en], dan [ar]Allah[/ar] Maha Tahu."
    assert pecah(teks) == [
        ("id", "Ini soal"),
        ("en", "growth mindset,"),
        ("id", "dan"),
        ("arb", "Allah"),
        ("id", "Maha Tahu."),
    ]


def test_deteksi_arab_mati():
    assert pecah("Nama اللّٰه", deteksi_arab=False) == [("id", "Nama اللّٰه")]


def test_kata_arab_tunggal_di_tengah():
    assert pecah("dengan nama اللّٰه, segala puji") == [
        ("id", "dengan nama"), ("arb", "اللّٰه,"), ("id", "segala puji"),
    ]
