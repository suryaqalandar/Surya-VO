"""Uji jalur sintesis multibahasa dengan model tiruan (tanpa mengunduh model)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from surya_vo.mesin import Mesin  # noqa: E402


class ModelTiruan:
    sampling_rate = 24000

    def __init__(self):
        self.panggilan = []

    def generate(self, text, language, voice_clone_prompt, speed, num_step, **kw):
        self.panggilan.append({"text": list(text), "language": list(language), **kw})
        # 0,1 detik audio per karakter, isinya penanda bahasa
        nilai = {"id": 0.1, "arb": 0.2, "en": 0.3}
        return [np.full(len(t) * 240, nilai[l], dtype=np.float32) for t, l in zip(text, language)]


def buat_mesin():
    m = Mesin()
    m.model = ModelTiruan()
    m._prompt = lambda profil: object()
    return m


def test_campuran_tiga_bahasa():
    m = buat_mesin()
    teks = "Alloh berfirman: فَإِنَّ مَعَ الْعُسْرِ يُسْرًا. Inilah [en]growth mindset[/en] mukmin."
    (audio,), (segmen,) = m._sintesis([teks], "x", langkah=16)
    assert [k for k, _ in segmen] == ["id", "arb", "id", "en", "id"]
    p = m.model.panggilan[0]
    assert p["language"] == ["id", "arb", "id", "en", "id"]
    assert p["pad_duration"] == 0.02
    # Audio = semua potongan + 4 jeda
    total_seg = sum(len(t) * 240 for _, t in segmen)
    assert len(audio) > total_seg
    nilai = {round(float(v), 1) for v in np.unique(audio)}
    assert {0.0, 0.1, 0.2, 0.3} <= nilai  # jeda hening + tiga bahasa


def test_satu_bahasa_tidak_dipotong():
    m = buat_mesin()
    (audio,), (segmen,) = m._sintesis(["Bersama kesulitan ada kemudahan."], "x")
    assert segmen == [("id", "Bersama kesulitan ada kemudahan.")]
    assert "pad_duration" not in m.model.panggilan[0]
    assert len(audio) == len("Bersama kesulitan ada kemudahan.") * 240


def test_batch_dipecah_per_8():
    m = buat_mesin()
    teks = " ".join(f"kata{i} [en]word{i}[/en]" for i in range(6))  # 12 potongan
    m._sintesis([teks], "x")
    assert [len(p["text"]) for p in m.model.panggilan] == [8, 4]


def test_ringkas_segmen():
    assert Mesin.ringkas_segmen([("id", "Halo.")]) == "Halo."
    assert Mesin.ringkas_segmen([("id", "Alloh berfirman:"), ("arb", "إِنَّ")]) == \
        "[Indonesia] Alloh berfirman:\n[Arab] إِنَّ"
