"""Kamus pelafalan: mengganti ejaan di naskah sebelum dibacakan, mis. "Allah" -> "Alloh".

Aturan disimpan di data/pelafalan.json sebagai daftar {"dari": ..., "ke": ...}.
"""
import json
import os
import re
import shutil
from pathlib import Path

KAMUS_BAWAAN = Path(__file__).resolve().parent.parent / "data" / "pelafalan.json"


def _lokasi_kamus():
    """Jika SURYA_VO_DATA diatur (mis. Google Drive di Colab), kamus disimpan di sana
    agar perubahan tidak hilang. Saat pertama kali, kamus bawaan disalin ke sana."""
    folder = os.environ.get("SURYA_VO_DATA")
    if not folder:
        return KAMUS_BAWAAN
    tujuan = Path(folder) / "pelafalan.json"
    if not tujuan.exists() and KAMUS_BAWAAN.exists():
        tujuan.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(KAMUS_BAWAAN, tujuan)
    return tujuan


FILE_PELAFALAN = _lokasi_kamus()


def validasi(aturan):
    bersih = []
    for a in aturan or []:
        dari = str((a or {}).get("dari", "")).strip()
        ke = str((a or {}).get("ke", "")).strip()
        if dari and ke:
            bersih.append({"dari": dari, "ke": ke})
    return bersih


def baca_aturan(path=FILE_PELAFALAN):
    try:
        return validasi(json.loads(Path(path).read_text(encoding="utf-8")))
    except FileNotFoundError:
        return []


def simpan_aturan(aturan, path=FILE_PELAFALAN):
    bersih = validasi(aturan)
    Path(path).write_text(json.dumps(bersih, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return bersih


def _sesuaikan_kapital(asli, pengganti):
    if asli.isupper() and asli != asli.lower():
        return pengganti.upper()
    if asli[0].islower():
        return pengganti[0].lower() + pengganti[1:]
    return pengganti[0].upper() + pengganti[1:]


def terapkan(teks, aturan=None):
    """Ganti kata utuh (tidak membedakan huruf besar/kecil).

    Aturan yang lebih panjang didahulukan agar "Rasulullah" tidak terpotong oleh "Allah".
    """
    if aturan is None:
        aturan = baca_aturan()
    for a in sorted(aturan, key=lambda x: len(x["dari"]), reverse=True):
        pola = re.compile(r"(?<!\w)" + re.escape(a["dari"]) + r"(?!\w)", re.IGNORECASE)
        teks = pola.sub(lambda m, ke=a["ke"]: _sesuaikan_kapital(m.group(0), ke), teks)
    return teks


def set_aturan(dari, ke, path=FILE_PELAFALAN):
    """Tambah atau ganti satu aturan (pencocokan "dari" tanpa beda huruf besar/kecil)."""
    aturan = baca_aturan(path)
    for a in aturan:
        if a["dari"].lower() == dari.strip().lower():
            a["ke"] = ke.strip()
            break
    else:
        aturan.append({"dari": dari.strip(), "ke": ke.strip()})
    return simpan_aturan(aturan, path)


def ganti_kata(teks, kata, pengganti):
    """Ganti kata utuh `kata` dengan `pengganti` (huruf besar/kecil diabaikan)."""
    return terapkan(teks, [{"dari": kata, "ke": pengganti}])
