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
