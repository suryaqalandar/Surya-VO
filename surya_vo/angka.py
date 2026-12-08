"""Mengubah angka dalam naskah menjadi kata bahasa Indonesia agar dibaca dengan benar.

Contoh: "2024" -> "dua ribu dua puluh empat", "70%" -> "tujuh puluh persen",
"ke-11" -> "kesebelas", "5-6" -> "lima sampai enam", "2,5" -> "dua koma lima".
Bagian berbahasa Arab/Inggris ([ar]/[en] atau tulisan Arab) tidak disentuh.
"""
import re

_SATUAN = ["", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan",
           "sepuluh", "sebelas"]


def terbilang(n):
    n = int(n)
    if n < 0:
        return "minus " + terbilang(-n)
    if n < 12:
        return _SATUAN[n] if n else "nol"
    if n < 20:
        return _SATUAN[n - 10] + " belas"
    if n < 100:
        sisa = n % 10
        return _SATUAN[n // 10] + " puluh" + (" " + _SATUAN[sisa] if sisa else "")
    if n < 200:
        return "seratus" + (" " + terbilang(n - 100) if n > 100 else "")
    if n < 1000:
        sisa = n % 100
        return _SATUAN[n // 100] + " ratus" + (" " + terbilang(sisa) if sisa else "")
    if n < 2000:
        return "seribu" + (" " + terbilang(n - 1000) if n > 1000 else "")
    for besar, nama in ((10 ** 12, "triliun"), (10 ** 9, "miliar"), (10 ** 6, "juta"), (1000, "ribu")):
        if n >= besar:
            sisa = n % besar
            return terbilang(n // besar) + " " + nama + (" " + terbilang(sisa) if sisa else "")
    return str(n)


def _desimal(utuh, pecahan):
    return terbilang(int(utuh.replace(".", ""))) + " koma " + " ".join(
        terbilang(int(d)) if d != "0" else "nol" for d in pecahan)


def _ubah(teks):
    # ke-11 / ke 11 -> kesebelas ; ke-1 -> pertama
    teks = re.sub(r"\bke-?\s?1\b(?![\d,.])", "pertama", teks, flags=re.IGNORECASE)
    teks = re.sub(r"\bke-?\s?(\d+)\b", lambda m: "ke" + terbilang(m.group(1)), teks, flags=re.IGNORECASE)
    # rentang 5-6 / 5–6 -> lima sampai enam
    teks = re.sub(r"\b(\d+)\s?[-–—]\s?(\d+)\b",
                  lambda m: terbilang(m.group(1)) + " sampai " + terbilang(m.group(2)), teks)
    # rupiah: Rp1.500.000 / Rp 25.000 -> "satu juta lima ratus ribu rupiah"
    teks = re.sub(r"\bRp\.?\s?(\d{1,3}(?:\.\d{3})+|\d+)(?:,-)?",
                  lambda m: terbilang(m.group(1).replace(".", "")) + " rupiah", teks)
    # persen: 70% / 2,5%
    teks = re.sub(r"(\d+(?:[.,]\d+)?)\s?%", lambda m: _ubah(m.group(1)) + " persen", teks)
    # desimal pakai koma: 2,5
    teks = re.sub(r"\b(\d+),(\d+)\b", lambda m: _desimal(m.group(1), m.group(2)), teks)
    # ribuan bertitik: 1.500.000
    teks = re.sub(r"\b\d{1,3}(?:\.\d{3})+\b", lambda m: terbilang(m.group(0).replace(".", "")), teks)
    # bilangan biasa
    teks = re.sub(r"\b\d+\b", lambda m: terbilang(m.group(0)), teks)
    return teks


_TAG = re.compile(r"(\[(ar|en)\].*?\[/\2\])", re.IGNORECASE | re.DOTALL)


def normalisasi_angka(teks):
    """Ubah angka di bagian berbahasa Indonesia saja."""
    bagian = _TAG.split(teks)
    hasil, i = [], 0
    while i < len(bagian):
        potong = bagian[i]
        if i + 2 < len(bagian) + 1 and _TAG.fullmatch(potong or ""):
            hasil.append(potong)
            i += 2  # lewati grup bahasa
            continue
        hasil.append(_ubah(potong) if potong else potong)
        i += 1
    return "".join(hasil)
