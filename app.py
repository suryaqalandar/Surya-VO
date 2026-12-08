"""Surya VO: web app voice over dengan suara kloning sendiri (gratis, OmniVoice).

Jalankan:  python app.py            -> buka http://127.0.0.1:7860
Di Colab:  python app.py --share    -> dapat link publik sementara
"""
import argparse
import os

# Di Hugging Face Spaces: data disimpan sementara di /tmp, lalu disinkronkan ke repo dataset privat
DI_SPACES = bool(os.environ.get("SPACE_ID"))
if DI_SPACES:
    os.environ.setdefault("SURYA_VO_DATA", "/tmp/surya-vo-data")

import gradio as gr  # noqa: E402

try:  # ZeroGPU: GPU dipinjam hanya selama fungsi berjalan
    import spaces

    def GPU(durasi):
        return spaces.GPU(duration=durasi)
except ImportError:
    def GPU(durasi):
        return lambda fn: fn

from surya_vo import bahasa, pelafalan, penyimpanan  # noqa: E402
from surya_vo.mesin import FOLDER_DATA, Mesin  # noqa: E402

if penyimpanan.aktif():
    print("Mengambil profil suara & kamus dari", os.environ["HF_DATASET"])
    penyimpanan.unduh_semua(FOLDER_DATA)

mesin = Mesin()
if DI_SPACES:
    mesin.muat()  # ZeroGPU: model dimuat sekali saat mulai

# nama: (langkah difusi, jumlah kandidat per kalimat)
KUALITAS = {
    "Cepat": (16, 1),
    "Bagus": (32, 1),
    "Studio (terbaik)": (48, 3),
}


def _ada_gpu():
    try:
        import torch
        return torch.cuda.is_available()
    except Exception:
        return False


KUALITAS_AWAL = "Studio (terbaik)" if _ada_gpu() else "Bagus"
INFO_KUALITAS = ("Studio: tiap kalimat dibuat 3 kali, lalu Whisper memilih yang ucapannya paling tepat. "
                 "Paling bagus, sekitar 3–4× lebih lama. Disarankan dengan GPU.")


def pilihan_profil():
    daftar = mesin.daftar_profil()
    nilai = "surya-vo" if "surya-vo" in daftar else (daftar[0] if daftar else None)
    return gr.update(choices=daftar, value=nilai)


# ---------- Generate ----------
def _durasi_vo(teks, profil, kecepatan, kualitas, *rest, **kw):
    """Perkiraan detik GPU yang diminta ZeroGPU: makin panjang naskah / mode Studio, makin lama."""
    langkah, kandidat = KUALITAS.get(kualitas, (32, 1))
    detik = 15 + len(teks or "") / 40 * (langkah / 32) * (1 + 1.2 * (kandidat - 1))
    return int(min(300, max(30, detik)))


def pratinjau(teks, pakai, arab, angka_kata):
    teks = mesin.siapkan_teks(teks or "", pakai, angka_kata)
    segmen = bahasa.pecah(teks, arab)
    return Mesin.ringkas_segmen(segmen) if segmen else ""


@GPU(_durasi_vo)
def buat_vo(teks, profil, kecepatan, kualitas, pakai, arab, master, angka_kata, tempo_oto,
            progress=gr.Progress()):
    if not profil:
        raise gr.Error("Belum ada profil suara. Buat dulu di tab Kloning.")
    progress(0.1, desc="Memuat model (pertama kali agak lama)…")
    try:
        mesin.muat()
        langkah, kandidat = KUALITAS[kualitas]
        progress(0.3, desc="Membuat suara…" if kandidat == 1 else "Mode Studio: membuat & memilih kandidat terbaik…")
        hasil = mesin.generate(teks, profil, kecepatan, langkah, pakai, deteksi_arab=arab,
                               kandidat=kandidat, master=master, baca_angka=angka_kata,
                               tempo_otomatis=tempo_oto)
    except ValueError as e:
        raise gr.Error(str(e))
    unduhan = [p for p in (hasil["mp3"], hasil["wav"]) if p]
    status = f"Selesai: {hasil['durasi']:.1f} detik audio · {mesin.keterangan_perangkat}"
    if hasil["tempo"] > 1.01:
        status += f" · tempo otomatis {hasil['tempo']:.2f}× (rekaman acuan agak pelan)"
    if hasil["laporan"]:
        sempurna = sum(1 for l in hasil["laporan"] if l["skor"] < 0.05)
        status += f" · Studio: {sempurna}/{len(hasil['laporan'])} kalimat terverifikasi tepat"
    return hasil["wav"], unduhan, hasil["teks"], status


# ---------- Kloning ----------
@GPU(60)
def transkrip_otomatis(audio):
    if not audio:
        raise gr.Error("Unggah atau rekam suara dulu.")
    gr.Info("Mentranskrip… (pertama kali perlu mengunduh model Whisper)")
    return mesin.transkripsi(audio)


@GPU(60)
def simpan_profil(nama, audio, transkrip, setuju):
    if not setuju:
        raise gr.Error("Centang pernyataan bahwa rekaman ini suara Anda sendiri.")
    try:
        nama_profil, durasi = mesin.simpan_profil(nama, audio, transkrip)
    except ValueError as e:
        raise gr.Error(str(e))
    catatan = ""
    if durasi < 3:
        catatan = " Rekaman di bawah 3 detik; hasil bisa kurang mirip."
    elif durasi > 20:
        catatan = " Rekaman lebih dari 20 detik; potong jadi 5–15 detik agar lebih cepat dan mirip."
    status = f"Profil '{nama_profil}' tersimpan ({durasi:.1f} detik).{catatan}"
    return status, pilihan_profil(), pilihan_profil()


def lihat_profil(nama):
    if not nama:
        return None, ""
    return mesin.info_profil(nama)


def hapus_profil(nama):
    if nama:
        mesin.hapus_profil(nama)
    return f"Profil '{nama}' dihapus.", pilihan_profil(), pilihan_profil()


# ---------- Pelafalan ----------
def muat_tabel():
    return [[a["dari"], a["ke"]] for a in pelafalan.baca_aturan()]


def simpan_tabel(tabel):
    baris = tabel.values.tolist() if hasattr(tabel, "values") else (tabel or [])
    persis = {a["dari"] for a in pelafalan.baca_aturan() if a.get("persis")}
    aturan = pelafalan.simpan_aturan([
        {"dari": r[0], "ke": r[1], "persis": str(r[0]).strip() in persis} for r in baris if len(r) >= 2])
    return [[a["dari"], a["ke"]] for a in aturan], f"Kamus tersimpan ({len(aturan)} aturan)."


def pasang_istilah():
    aturan = pelafalan.pasang_bawaan()
    return [[a["dari"], a["ke"]] for a in aturan], (
        f"Kamus bawaan terbaru terpasang ({len(aturan)} aturan): Allah→Alloh, SWT, SAW, Insya Allah, QS., WHO, dll. "
        "Salam pembuka/penutup lengkap dibaca dengan lafal Arab.")


# ---------- Uji ejaan ----------
MAKS_VARIAN = 6


@GPU(120)
def uji_ejaan(profil, kata, varian_teks, kalimat, kualitas, arab, progress=gr.Progress()):
    if not profil:
        raise gr.Error("Belum ada profil suara. Buat dulu di tab Kloning.")
    varian = [v.strip() for v in (varian_teks or "").splitlines() if v.strip()][:MAKS_VARIAN]
    progress(0.2, desc=f"Membuat {len(varian)} versi…")
    try:
        hasil = mesin.uji_ejaan(kalimat, kata, varian, profil, KUALITAS[kualitas][0], deteksi_arab=arab)
    except ValueError as e:
        raise gr.Error(str(e))
    keluaran = []
    for i in range(MAKS_VARIAN):
        if i < len(hasil):
            h = hasil[i]
            keluaran.append(gr.update(value=h["wav"], label=f"{i + 1}. {h['varian']}  ·  “{h['teks']}”", visible=True))
        else:
            keluaran.append(gr.update(value=None, visible=False))
    pilihan = gr.update(choices=[h["varian"] for h in hasil], value=None, visible=True)
    return [*keluaran, pilihan, gr.update(visible=True), "Dengarkan semuanya, lalu pilih yang paling pas."]


def simpan_ejaan(kata, pilihan):
    if not pilihan:
        raise gr.Error("Pilih salah satu ejaan dulu.")
    aturan = pelafalan.set_aturan(kata, pilihan)
    tabel_baru = [[a["dari"], a["ke"]] for a in aturan]
    return tabel_baru, f"Tersimpan: **{kata.strip()}** → dibaca **{pilihan}**. Generate VO berikutnya memakai ejaan ini."


PANDUAN_3_BAHASA = """
**Tulisan Arab** (huruf hijaiyah, sebaiknya berharakat) otomatis dibaca dengan **lafal Arab**:
`Alloh berfirman: فَإِنَّ مَعَ الْعُسْرِ يُسْرًا. Artinya, bersama kesulitan ada kemudahan.`

**Istilah Inggris**, beri tanda `[en]…[/en]`: `Ini soal [en]growth mindset[/en] dalam beragama.`

**Memaksa lafal Arab untuk tulisan Latin**: `[ar]…[/ar]`. **Memaksa lafal Indonesia**: `[id]…[/id]`.

**Istilah Islami di tengah kalimat** (Allah, Rasulullah, Insya Allah, SWT, SAW, dll.) cukup ditulis Latin:
**Kamus** otomatis mengubah ejaannya (Allah → Alloh) supaya kalimat tetap utuh dan lancar.
**Salam lengkap** (Assalamu'alaikum warahmatullahi wabarakatuh) otomatis dibaca dengan lafal Arab.
**Angka** (2024, 70%, ke-11, Rp25.000) otomatis dibaca sebagai kata.
Ketuk **Pratinjau teks** untuk melihat pembagian bahasanya sebelum generate.
"""


with gr.Blocks(title="Surya VO") as demo:
    gr.Markdown("# Surya VO\nVoice over dengan suara kloning sendiri. Gratis, tanpa API, berjalan di komputer Anda.")

    with gr.Tab("Generate"):
        naskah = gr.Textbox(label="Naskah", lines=8, placeholder="Tulis naskah voice over di sini…")
        with gr.Row():
            profil = gr.Dropdown(label="Suara", choices=mesin.daftar_profil(), interactive=True, allow_custom_value=True)
            kecepatan = gr.Slider(0.7, 1.3, value=1.0, step=0.05, label="Kecepatan bicara")
            kualitas = gr.Radio(list(KUALITAS), value=KUALITAS_AWAL, label="Kualitas", info=INFO_KUALITAS)
        with gr.Row():
            pakai_kamus = gr.Checkbox(value=True, label="Terapkan kamus pelafalan")
            pakai_arab = gr.Checkbox(value=True, label="Tulisan Arab dibaca dengan lafal Arab")
            pakai_master = gr.Checkbox(value=True, label="Mastering (volume standar YouTube/podcast)")
        with gr.Row():
            pakai_angka = gr.Checkbox(value=True, label="Angka dibaca sebagai kata (2024, 70%, ke-11, Rp)")
            pakai_tempo = gr.Checkbox(value=True, label="Tempo otomatis (percepat bila rekaman acuan pelan)")
        with gr.Accordion("Cara menulis naskah 3 bahasa (Indonesia, Arab, Inggris)", open=False):
            gr.Markdown(PANDUAN_3_BAHASA)
        with gr.Row():
            btn_pratinjau = gr.Button("Pratinjau teks")
            btn_buat = gr.Button("Generate VO", variant="primary")
        teks_dibaca = gr.Textbox(label="Teks yang dibacakan (per bahasa)", interactive=False, lines=3)
        audio_hasil = gr.Audio(label="Hasil", type="filepath")
        file_hasil = gr.File(label="Unduh (MP3 / WAV)", file_count="multiple")
        status_gen = gr.Markdown()

    with gr.Tab("Kloning"):
        gr.Markdown(
            "Rekam atau unggah **5–15 detik** suara Anda yang jernih (ruangan tenang, tanpa musik), "
            "lalu tulis **persis** kalimat yang diucapkan. Gaya bicara di rekaman akan ditiru, "
            "jadi bicaralah seperti saat membuat VO."
        )
        rekaman = gr.Audio(label="Rekaman suara", sources=["upload", "microphone"], type="filepath")
        transkrip = gr.Textbox(label="Transkrip rekaman", lines=3)
        btn_transkrip = gr.Button("Transkrip otomatis (Whisper)")
        nama_profil = gr.Textbox(label="Nama profil", value="Surya VO")
        setuju = gr.Checkbox(label="Saya menyatakan rekaman ini adalah suara saya sendiri (atau saya punya izin pemiliknya).")
        btn_simpan = gr.Button("Simpan profil suara", variant="primary")
        status_klon = gr.Markdown()

        gr.Markdown("### Profil tersimpan")
        with gr.Row():
            profil_ada = gr.Dropdown(label="Profil", choices=mesin.daftar_profil(), interactive=True, allow_custom_value=True)
            btn_hapus = gr.Button("Hapus profil", variant="stop")
        ref_audio = gr.Audio(label="Rekaman acuan", type="filepath", interactive=False)
        ref_teks = gr.Textbox(label="Transkrip", interactive=False)

    with gr.Tab("Uji Ejaan"):
        gr.Markdown(
            "Bandingkan beberapa ejaan untuk satu kata, misalnya cara menulis **Allah** agar terbaca pas. "
            "Semua versi dibuat sekaligus. Pilih yang terbaik, lalu simpan ke kamus."
        )
        with gr.Row():
            uji_profil = gr.Dropdown(label="Suara", choices=mesin.daftar_profil(), interactive=True, allow_custom_value=True)
            uji_kata = gr.Textbox(label="Kata yang diuji (seperti tertulis di naskah)", value="Allah")
            uji_kualitas = gr.Radio(["Cepat", "Bagus"], value="Cepat", label="Kualitas")
        uji_arab = gr.Checkbox(value=True, label="Tulisan Arab dibaca dengan lafal Arab")
        uji_varian = gr.Textbox(label=f"Varian ejaan (satu per baris, maks. {MAKS_VARIAN}; boleh tulisan Arab atau [en]…[/en])", lines=5,
                                value="Alloh\nAllooh\nAl-looh\nاللّٰه")
        uji_kalimat = gr.Textbox(label="Kalimat uji (harus memuat kata di atas)",
                                 value="Dengan menyebut nama Allah, segala puji bagi Allah.")
        btn_uji = gr.Button("Buat semua versi", variant="primary")
        audio_uji = [gr.Audio(type="filepath", visible=False, interactive=False) for _ in range(MAKS_VARIAN)]
        pilih_ejaan = gr.Radio(label="Ejaan terbaik", choices=[], visible=False)
        btn_simpan_ejaan = gr.Button("Simpan ke kamus", variant="primary", visible=False)
        status_uji = gr.Markdown()

    with gr.Tab("Kamus"):
        gr.Markdown("Kata di kolom kiri diganti ejaan di kolom kanan sebelum dibacakan. Berlaku untuk kata utuh, huruf besar/kecil tidak dibedakan.")
        tabel = gr.Dataframe(headers=["Tulisan di naskah", "Dibaca sebagai"], datatype=["str", "str"],
                             column_count=(2, "fixed"), interactive=True)
        with gr.Row():
            btn_simpan_kamus = gr.Button("Simpan kamus", variant="primary")
            btn_pasang_istilah = gr.Button("Pasang kamus bawaan terbaru")
        status_kamus = gr.Markdown()

    # Event
    btn_pratinjau.click(pratinjau, [naskah, pakai_kamus, pakai_arab, pakai_angka], teks_dibaca)
    btn_buat.click(buat_vo, [naskah, profil, kecepatan, kualitas, pakai_kamus, pakai_arab, pakai_master,
                                    pakai_angka, pakai_tempo],
                   [audio_hasil, file_hasil, teks_dibaca, status_gen])
    btn_transkrip.click(transkrip_otomatis, rekaman, transkrip)
    btn_simpan.click(simpan_profil, [nama_profil, rekaman, transkrip, setuju], [status_klon, profil, profil_ada]).then(
        pilihan_profil, None, uji_profil)
    profil_ada.change(lihat_profil, profil_ada, [ref_audio, ref_teks])
    btn_hapus.click(hapus_profil, profil_ada, [status_klon, profil, profil_ada]).then(
        pilihan_profil, None, uji_profil)
    btn_simpan_kamus.click(simpan_tabel, tabel, [tabel, status_kamus])
    btn_pasang_istilah.click(pasang_istilah, None, [tabel, status_kamus])
    btn_uji.click(uji_ejaan, [uji_profil, uji_kata, uji_varian, uji_kalimat, uji_kualitas, uji_arab],
                  [*audio_uji, pilih_ejaan, btn_simpan_ejaan, status_uji])
    btn_simpan_ejaan.click(simpan_ejaan, [uji_kata, pilih_ejaan], [tabel, status_uji])
    demo.load(pilihan_profil, None, profil).then(pilihan_profil, None, profil_ada).then(
        pilihan_profil, None, uji_profil).then(muat_tabel, None, tabel).then(
        lihat_profil, profil_ada, [ref_audio, ref_teks])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Surya VO")
    ap.add_argument("--share", action="store_true", help="Buat link publik sementara (untuk Google Colab)")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--host", default="0.0.0.0" if DI_SPACES else "127.0.0.1")
    args = ap.parse_args()
    demo.queue(default_concurrency_limit=1).launch(
        server_name=args.host, server_port=args.port, share=args.share,
        allowed_paths=[str(FOLDER_DATA)], show_error=True,
    )
