"""Penjaga kualitas: menilai kandidat audio dengan Whisper, dan mastering hasil akhir."""
import re
import shutil
import subprocess
import unicodedata

NAMA_WHISPER = {"id": "indonesian", "arb": "arabic", "en": "english"}

_HARAKAT = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_SERAGAMKAN_ARAB = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})


def normalisasi(teks, bahasa):
    """Ratakan teks agar perbandingan adil: tanpa tanda baca, harakat, dan beda huruf besar/kecil."""
    teks = unicodedata.normalize("NFKC", teks or "")
    if bahasa == "arb":
        teks = _HARAKAT.sub("", teks).translate(_SERAGAMKAN_ARAB)
    else:
        teks = teks.lower()
    teks = re.sub(r"[^\w\s]", " ", teks)
    return " ".join(teks.split())


def jarak_edit(a, b):
    """Levenshtein per karakter."""
    if len(a) < len(b):
        a, b = b, a
    sebelum = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        kini = [i]
        for j, cb in enumerate(b, 1):
            kini.append(min(sebelum[j] + 1, kini[j - 1] + 1, sebelum[j - 1] + (ca != cb)))
        sebelum = kini
    return sebelum[-1]


def cer(target, hasil, bahasa):
    """Character error rate (0 = sempurna). Spasi diabaikan agar 'Al-looh' vs 'Allooh' tidak dihukum."""
    t = normalisasi(target, bahasa).replace(" ", "")
    h = normalisasi(hasil, bahasa).replace(" ", "")
    if not t:
        return 0.0
    return jarak_edit(t, h) / len(t)


def skor_kandidat(target, transkrip, bahasa, durasi_detik):
    """Skor makin kecil makin baik: kesalahan ucap + hukuman bila terlalu cepat/lambat."""
    skor = cer(target, transkrip, bahasa)
    huruf = len(normalisasi(target, bahasa).replace(" ", ""))
    if huruf >= 8 and durasi_detik > 0:
        laju = huruf / durasi_detik  # huruf per detik; bicara normal sekitar 10–18
        if laju > 22:
            skor += (laju - 22) * 0.02
        elif laju < 6:
            skor += (6 - laju) * 0.05
    return skor


# Rantai mastering: buang dengung rendah, kompresi halus, kenyaringan standar podcast/YouTube (-16 LUFS)
FILTER_MASTERING = (
    "highpass=f=70,"
    "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,"
    "loudnorm=I=-16:TP=-1.5:LRA=11"
)


def mastering(path_masuk, path_keluar):
    """Kembalikan True jika berhasil (butuh ffmpeg). Jika gagal, file asli tetap dipakai."""
    if not shutil.which("ffmpeg"):
        return False
    hasil = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(path_masuk), "-af", FILTER_MASTERING,
         "-ar", "44100", str(path_keluar)],
        capture_output=True,
    )
    return hasil.returncode == 0
