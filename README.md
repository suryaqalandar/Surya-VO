# Surya VO

Voice over dengan **suara kloning sendiri**: gratis, tanpa API, tanpa langganan. Berjalan di komputer Anda sendiri atau di Google Colab.

Mesinnya memakai model open-source [OmniVoice](https://github.com/k2-fsa/OmniVoice) (k2-fsa), yang mendukung bahasa Indonesia dan bisa meniru suara dari rekaman 5–15 detik.

## Fitur

- **Generate VO**: tulis naskah lalu dengarkan hasilnya, dan unduh dalam format MP3/WAV. Naskah panjang otomatis dipotong per kalimat lalu disambung.
- **Kloning suara**: rekam langsung dari mikrofon atau unggah file, lalu isi transkripnya (atau pakai transkrip otomatis Whisper). Profil suara disimpan untuk dipakai berulang.
- **3 bahasa: Indonesia, Arab, Inggris**: tulisan Arab (huruf hijaiyah) otomatis dibaca dengan lafal Arab, dan istilah Inggris ditandai `[en]…[/en]`. Naskah dipecah per bahasa, lalu disambung dengan jeda alami.
- **Kamus pelafalan**: mengubah ejaan sebelum dibacakan, misalnya *Allah → Alloh* dan *Al-Insyirah → Al-Insyiroh*. Kamus bisa diedit dari web app.
- **Uji ejaan**: bandingkan beberapa ejaan untuk satu kata (mis. *Alloh*, *Allooh*, *Al-looh*) dalam sekali klik, lalu simpan yang terbaik ke kamus.
- **Mode Studio**: tiap kalimat dibuat 3 kali, lalu Whisper memilih versi yang ucapannya paling tepat dengan tempo wajar. Kalimat yang salah ucap, terpotong, terlalu cepat, atau terlalu pelan otomatis tersingkir.
- **Istilah Islami otomatis**: Allah, Rasulullah, Insya Allah, SWT, SAW, dll. cukup ditulis Latin; kamus mengubah ejaannya (Allah → Alloh) tanpa memotong kalimat. Salam pembuka/penutup lengkap dibaca dengan lafal Arab.
- **Angka otomatis**: 2024, 70%, ke-11, 5–6, 2,5, Rp25.000 dibaca sebagai kata.
- **Tempo otomatis**: bila rekaman acuan dibaca pelan, hasil dipercepat ke tempo narasi wajar (maks. 1,35×).
- **Mastering**: volume diseragamkan ke standar YouTube/podcast (-16 LUFS), dengung rendah dibuang, dinamika dihaluskan.
- **Kecepatan & kualitas**: atur kecepatan bicara, dan pilih Cepat, Bagus, atau Studio.

## Cara 1: Google Colab (tanpa GPU di komputer)

1. Buka notebook: [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/suryaqalandar/Surya-VO/blob/main/colab/Surya_VO_Colab.ipynb)
2. Ikuti petunjuk di dalam notebook (ganti runtime ke **T4 GPU**, lalu jalankan sel dari atas).
3. Klik link `…gradio.live` yang muncul.

Profil suara dan hasil VO tersimpan di Google Drive (`MyDrive/Surya-VO`).

## Cara 1A: Langsung di browser HP (paling mudah, tanpa server)

Buka **https://suryaqalandar.github.io/Surya-VO/** di Chrome (Android, Chrome 121+). Model suara berjalan di HP Anda sendiri
(WebGPU), tanpa Colab, tanpa Hugging Face Spaces, tanpa kuota. Unduhan model sekali sekitar 2,7 GB (dengan kloning suara),
lalu bisa dipakai offline. Kode ada di folder `docs/`, dikembangkan dari [VocoLoco](https://github.com/Magkino/vocoloco_tts) (Apache 2.0).

## Cara 3: Langsung di web (Hugging Face Spaces), tanpa Colab

Surya VO bisa punya alamat web tetap, misalnya `huggingface.co/spaces/NAMA_ANDA/surya-vo`, yang langsung dibuka dari HP.
Space-nya privat (hanya Anda), memakai **ZeroGPU**, dan profil suara serta kamus tersimpan permanen di dataset privat `NAMA_ANDA/surya-vo-data`.

- **Syarat gratis:** akun Hugging Face dengan email terverifikasi dan berumur **lebih dari 30 hari**. Kuota GPU akun gratis kecil (sekitar 5 menit per hari, cukup untuk belasan VO pendek). Alternatifnya, langganan PRO $9 per bulan untuk 40 menit GPU per hari.
- **Cara pasang:** jalankan sel 5 di notebook Colab (profil dan kamus dari Drive ikut tersalin), atau dari komputer:
  ```bash
  python pasang_hf.py --token hf_xxx --data /folder/data/Surya-VO
  ```

## Cara 2: Di komputer sendiri

Butuh **Python 3.10–3.12** dan ruang disk sekitar **5 GB** (model diunduh otomatis saat pertama dijalankan).

```bash
git clone https://github.com/suryaqalandar/Surya-VO.git
cd Surya-VO
python -m venv .venv
# Windows: .venv\Scripts\activate      Mac/Linux: source .venv/bin/activate
```

Pasang PyTorch sesuai perangkat:

| Perangkat | Perintah |
|---|---|
| GPU NVIDIA | `pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128` |
| Mac Apple Silicon (M1–M4) | `pip install torch torchaudio` |
| Tanpa GPU (CPU) | `pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu` |

Lalu:

```bash
pip install -r requirements.txt
python app.py
```

Buka <http://127.0.0.1:7860>. Perangkat tercepat (NVIDIA, Apple Silicon, atau CPU) dipilih otomatis.

Agar bisa menyimpan MP3 dan memakai mastering, pasang [ffmpeg](https://ffmpeg.org/download.html). Tanpa ffmpeg, hasil tetap tersedia dalam format WAV.

**Perkiraan kecepatan** untuk 10 detik VO: GPU NVIDIA sekitar 1–2 detik, Apple Silicon sekitar 10–20 detik, CPU sekitar 1 menit.

## Langkah pertama: buat profil "Surya VO"

1. Buka tab **Kloning**.
2. Rekam 5–15 detik suara Anda di ruangan tenang, dengan gaya bicara seperti saat membuat VO.
3. Tulis transkripnya **persis** seperti yang diucapkan, atau klik *Transkrip otomatis* lalu periksa hasilnya.
4. Beri nama profil `Surya VO`, centang pernyataan persetujuan, lalu klik **Simpan profil suara**.

Profil `surya-vo` otomatis menjadi suara default.

**Tips supaya suara mirip:** gunakan satu rekaman yang bersih tanpa musik, gema, atau suara orang lain. Kalau hasilnya kurang pas, coba rekaman lain. Rekaman pendek yang jernih biasanya lebih baik daripada rekaman panjang.

## Naskah 3 bahasa

| Tulis | Dibaca |
|---|---|
| `فَإِنَّ مَعَ الْعُسْرِ يُسْرًا` (huruf Arab, sebaiknya berharakat) | lafal Arab, otomatis |
| `[en]growth mindset[/en]` | lafal Inggris |
| `[ar]…[/ar]` / `[id]…[/id]` | paksa lafal Arab / Indonesia |
| selain itu | bahasa Indonesia |

Untuk ayat dan doa, **pakai tulisan Arab berharakat**. Hasil uji: ayat yang ditulis Latin (*fa inna ma'al 'usri yusro*) kehilangan huruf 'ain dan sebagian kata, sedangkan tulisan Arab terbaca tepat. Contoh lengkap ada di `contoh/naskah-3-bahasa.txt`.

## Dari terminal (tanpa web app)

```bash
python vo.py "Sesungguhnya bersama kesulitan ada kemudahan."
python vo.py -f naskah.txt -o adegan-1 --studio
python vo.py --klon rekaman.wav --transkrip "Kalimat yang diucapkan."
```

Hasil tersimpan di folder `output/`.

## Struktur

```
app.py                     web app (Gradio)
vo.py                      perintah terminal
pasang_hf.py               pasang ke Hugging Face Spaces (ZeroGPU)
surya_vo/mesin.py          memuat model, profil suara, generate
surya_vo/pelafalan.py      kamus pelafalan
surya_vo/bahasa.py         pemecah naskah per bahasa (Indonesia/Arab/Inggris)
surya_vo/kualitas.py       penilaian kandidat (mode Studio) dan mastering
surya_vo/angka.py          angka -> kata bahasa Indonesia
surya_vo/penyimpanan.py    sinkron profil & kamus ke dataset HF (khusus Spaces)
contoh/                    contoh naskah
data/pelafalan.json        daftar aturan pelafalan
colab/Surya_VO_Colab.ipynb notebook Google Colab
tests/                     tes (python -m pytest tests)
```

Folder `suara/` (rekaman dan profil) dan `output/` **tidak ikut** ke GitHub.

## Lisensi & penggunaan

- Kode proyek ini milik pribadi.
- Bobot model OmniVoice berlisensi **CC-BY-NC** (non-komersial) karena data latihnya. Gunakan untuk konten dakwah atau non-komersial. Untuk penggunaan komersial (video dimonetisasi, jasa berbayar), periksa ulang lisensi model.
- Hanya kloning suara sendiri, atau suara orang yang sudah memberi izin.
