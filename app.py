"""Surya VO: web app voice over dengan suara kloning sendiri (gratis, OmniVoice).

Jalankan:  python app.py            -> buka http://127.0.0.1:7860
Di Colab:  python app.py --share    -> dapat link publik sementara
"""
import argparse

import gradio as gr

from surya_vo import bahasa, pelafalan
from surya_vo.mesin import FOLDER_DATA, Mesin

mesin = Mesin()

KUALITAS = {"Cepat (16 langkah)": 16, "Bagus (32 langkah)": 32, "Terbaik (48 langkah, lambat)": 48}


def pilihan_profil():
    daftar = mesin.daftar_profil()
    nilai = "surya-vo" if "surya-vo" in daftar else (daftar[0] if daftar else None)
    return gr.update(choices=daftar, value=nilai)


# ---------- Generate ----------
def pratinjau(teks, pakai, arab):
    teks = pelafalan.terapkan(teks or "") if pakai else (teks or "")
    segmen = bahasa.pecah(teks, arab)
    return Mesin.ringkas_segmen(segmen) if segmen else ""


def buat_vo(teks, profil, kecepatan, kualitas, pakai, arab, progress=gr.Progress()):
    if not profil:
        raise gr.Error("Belum ada profil suara. Buat dulu di tab Kloning.")
    progress(0.1, desc="Memuat model (pertama kali agak lama)…")
    try:
        mesin.muat()
        progress(0.3, desc="Membuat suara…")
        hasil = mesin.generate(teks, profil, kecepatan, KUALITAS[kualitas], pakai, deteksi_arab=arab)
    except ValueError as e:
        raise gr.Error(str(e))
    unduhan = [p for p in (hasil["mp3"], hasil["wav"]) if p]
    status = f"Selesai: {hasil['durasi']:.1f} detik audio · {mesin.keterangan_perangkat}"
    return hasil["wav"], unduhan, hasil["teks"], status


# ---------- Kloning ----------
def transkrip_otomatis(audio):
    if not audio:
        raise gr.Error("Unggah atau rekam suara dulu.")
    gr.Info("Mentranskrip… (pertama kali perlu mengunduh model Whisper)")
    return mesin.transkripsi(audio)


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
    aturan = pelafalan.simpan_aturan([{"dari": r[0], "ke": r[1]} for r in baris if len(r) >= 2])
    return [[a["dari"], a["ke"]] for a in aturan], f"Kamus tersimpan ({len(aturan)} aturan)."


# ---------- Uji ejaan ----------
MAKS_VARIAN = 6


def uji_ejaan(profil, kata, varian_teks, kalimat, kualitas, arab, progress=gr.Progress()):
    if not profil:
        raise gr.Error("Belum ada profil suara. Buat dulu di tab Kloning.")
    varian = [v.strip() for v in (varian_teks or "").splitlines() if v.strip()][:MAKS_VARIAN]
    progress(0.2, desc=f"Membuat {len(varian)} versi…")
    try:
        hasil = mesin.uji_ejaan(kalimat, kata, varian, profil, KUALITAS[kualitas], deteksi_arab=arab)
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

Tanda-tanda ini juga bisa dipasang di **Kamus**, misalnya *Allah* → `اللّٰه`, supaya terpasang otomatis.
Ketuk **Pratinjau teks** untuk melihat pembagian bahasanya sebelum generate.
"""


with gr.Blocks(title="Surya VO") as demo:
    gr.Markdown("# Surya VO\nVoice over dengan suara kloning sendiri. Gratis, tanpa API, berjalan di komputer Anda.")

    with gr.Tab("Generate"):
        naskah = gr.Textbox(label="Naskah", lines=8, placeholder="Tulis naskah voice over di sini…")
        with gr.Row():
            profil = gr.Dropdown(label="Suara", choices=mesin.daftar_profil(), interactive=True, allow_custom_value=True)
            kecepatan = gr.Slider(0.7, 1.3, value=1.0, step=0.05, label="Kecepatan bicara")
            kualitas = gr.Radio(list(KUALITAS), value="Bagus (32 langkah)", label="Kualitas")
        with gr.Row():
            pakai_kamus = gr.Checkbox(value=True, label="Terapkan kamus pelafalan")
            pakai_arab = gr.Checkbox(value=True, label="Tulisan Arab dibaca dengan lafal Arab")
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
            uji_kualitas = gr.Radio(list(KUALITAS), value="Cepat (16 langkah)", label="Kualitas")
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
        btn_simpan_kamus = gr.Button("Simpan kamus", variant="primary")
        status_kamus = gr.Markdown()

    # Event
    btn_pratinjau.click(pratinjau, [naskah, pakai_kamus, pakai_arab], teks_dibaca)
    btn_buat.click(buat_vo, [naskah, profil, kecepatan, kualitas, pakai_kamus, pakai_arab],
                   [audio_hasil, file_hasil, teks_dibaca, status_gen])
    btn_transkrip.click(transkrip_otomatis, rekaman, transkrip)
    btn_simpan.click(simpan_profil, [nama_profil, rekaman, transkrip, setuju], [status_klon, profil, profil_ada]).then(
        pilihan_profil, None, uji_profil)
    profil_ada.change(lihat_profil, profil_ada, [ref_audio, ref_teks])
    btn_hapus.click(hapus_profil, profil_ada, [status_klon, profil, profil_ada]).then(
        pilihan_profil, None, uji_profil)
    btn_simpan_kamus.click(simpan_tabel, tabel, [tabel, status_kamus])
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
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()
    demo.queue(default_concurrency_limit=1).launch(
        server_name=args.host, server_port=args.port, share=args.share,
        allowed_paths=[str(FOLDER_DATA)], show_error=True,
    )
