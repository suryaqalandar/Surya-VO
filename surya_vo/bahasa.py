"""Memecah naskah menjadi potongan per bahasa (Indonesia, Arab, Inggris).

Aturan:
- Tulisan Arab (huruf hijaiyah) otomatis dibaca dengan mode bahasa Arab.
- Tanda [ar]...[/ar], [en]...[/en], [id]...[/id] memaksa bahasa tertentu,
  misalnya "[en]mindset[/en]" atau "[ar]Allah[/ar]".
- Selebihnya dibaca sebagai bahasa Indonesia.
"""
import re

KODE = {"id": "id", "ar": "arb", "en": "en"}
NAMA = {"id": "Indonesia", "arb": "Arab", "en": "Inggris"}

_TAG = re.compile(r"\[(id|ar|en)\](.*?)\[/\1\]", re.IGNORECASE | re.DOTALL)
# Huruf Arab + harakat + tanda baca Arab; spasi di antara kata Arab ikut tergabung
_HURUF_ARAB = r"؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿"
_RUN_ARAB = re.compile(rf"[{_HURUF_ARAB}](?:[{_HURUF_ARAB}\s]*[{_HURUF_ARAB}])?")
_ADA_HURUF = re.compile(r"[^\W_]", re.UNICODE)
_AWALAN_NON_HURUF = re.compile(r"[^\w\[]*", re.UNICODE)
_AKHIR_KALIMAT = re.compile(r"[.!?؟。…:;؛]\s*$")


def _pecah_arab(teks, bawaan):
    """Pisahkan deretan tulisan Arab dari teks lain."""
    hasil, pos = [], 0
    for m in _RUN_ARAB.finditer(teks):
        if m.start() > pos:
            hasil.append((bawaan, teks[pos:m.start()]))
        hasil.append(("arb", m.group(0)))
        pos = m.end()
    if pos < len(teks):
        hasil.append((bawaan, teks[pos:]))
    return hasil


def pecah(teks, deteksi_arab=True):
    """Kembalikan daftar (kode_bahasa, teks) yang sudah dirapikan dan digabung."""
    mentah, pos = [], 0
    for m in _TAG.finditer(teks):
        if m.start() > pos:
            mentah.append(("id", teks[pos:m.start()], False))
        mentah.append((KODE[m.group(1).lower()], m.group(2), True))
        pos = m.end()
    if pos < len(teks):
        mentah.append(("id", teks[pos:], False))

    potongan = []
    for kode, isi, ditandai in mentah:
        if deteksi_arab and not ditandai:
            potongan.extend(_pecah_arab(isi, kode))
        else:
            potongan.append((kode, isi))

    # Tanda baca di awal potongan (mis. ", segala puji") milik potongan sebelumnya
    geser = []
    for kode, isi in potongan:
        if geser:
            m = _AWALAN_NON_HURUF.match(isi)
            if m and m.group(0):
                geser[-1] = (geser[-1][0], geser[-1][1] + m.group(0))
                isi = isi[m.end():]
        geser.append((kode, isi))

    # Potongan tanpa huruf (sisa spasi/tanda baca) ditempel ke potongan sebelumnya
    rapi = []
    for kode, isi in geser:
        if not _ADA_HURUF.search(isi):
            if rapi:
                rapi[-1] = (rapi[-1][0], rapi[-1][1] + isi)
            continue
        if rapi and rapi[-1][0] == kode:
            rapi[-1] = (kode, rapi[-1][1] + isi)
        else:
            rapi.append((kode, isi))
    return [(k, " ".join(t.split())) for k, t in rapi if t.strip()]


def jeda_setelah(teks):
    """Jeda (detik) setelah potongan: lebih panjang jika potongan berakhir di akhir kalimat."""
    return 0.30 if _AKHIR_KALIMAT.search(teks) else 0.08


_BATAS_KALIMAT = re.compile(r"(?<=[.!?؟…])\s+")


def pecah_kalimat(teks):
    """Pecah teks menjadi kalimat; kalimat yang sangat pendek digabung ke sebelumnya."""
    hasil = []
    for k in _BATAS_KALIMAT.split(teks.strip()):
        k = k.strip()
        if not k:
            continue
        if hasil and len(_ADA_HURUF.findall(k)) < 12:
            hasil[-1] = hasil[-1] + " " + k
        else:
            hasil.append(k)
    return hasil
