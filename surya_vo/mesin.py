"""Mesin TTS: memuat OmniVoice, mengelola profil suara, dan membuat VO."""
import os
import re
import shutil
import threading
from datetime import datetime
from pathlib import Path

import json

import numpy as np
import soundfile as sf

from . import angka, bahasa, kualitas, pelafalan, penyimpanan

MODEL_ID = os.environ.get("SURYA_VO_MODEL", "k2-fsa/OmniVoice")
FOLDER_DATA = Path(os.environ.get("SURYA_VO_DATA", Path(__file__).resolve().parent.parent))
FOLDER_SUARA = FOLDER_DATA / "suara"
FOLDER_OUTPUT = FOLDER_DATA / "output"


def slug(nama):
    s = re.sub(r"[^a-z0-9]+", "-", nama.lower()).strip("-")
    return s or "suara"


def deteksi_perangkat():
    """Pilih perangkat tercepat yang tersedia: GPU NVIDIA, Apple Silicon, atau CPU."""
    import torch

    if torch.cuda.is_available():
        return "cuda:0", torch.float16, f"GPU NVIDIA ({torch.cuda.get_device_name(0)})"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps", torch.float32, "Apple Silicon (MPS)"
    return "cpu", torch.float32, "CPU (lebih lambat, tetap jalan)"


class Mesin:
    def __init__(self):
        self.model = None
        self.asr = None
        self.perangkat = None
        self.keterangan_perangkat = ""
        self._kunci = threading.Lock()
        self._cache_prompt = {}

    # ---------- Model ----------
    def muat(self):
        with self._kunci:
            if self.model is None:
                from omnivoice import OmniVoice

                self.perangkat, dtype, self.keterangan_perangkat = deteksi_perangkat()
                print(f"Memuat OmniVoice di {self.keterangan_perangkat} ...")
                self.model = OmniVoice.from_pretrained(MODEL_ID, device_map=self.perangkat, dtype=dtype)
        return self.model

    # ---------- Profil suara ----------
    def daftar_profil(self):
        if not FOLDER_SUARA.exists():
            return []
        return sorted(
            p.name for p in FOLDER_SUARA.iterdir() if (p / "prompt.pt").exists()
        )

    def info_profil(self, nama):
        folder = FOLDER_SUARA / nama
        transkrip = (folder / "transkrip.txt").read_text(encoding="utf-8") if (folder / "transkrip.txt").exists() else ""
        ref = folder / "ref.wav"
        return (str(ref) if ref.exists() else None), transkrip

    def _muat_asr(self, model_asr=None):
        """Whisper untuk transkripsi & penilaian kandidat. Diunduh saat pertama dipakai."""
        from transformers import pipeline
        import torch

        with self._kunci:
            if self.asr is None:
                gpu = torch.cuda.is_available()
                nama = model_asr or ("openai/whisper-large-v3-turbo" if gpu else "openai/whisper-small")
                print(f"Memuat Whisper {nama} ...")
                self.asr = pipeline(
                    "automatic-speech-recognition", model=nama,
                    device="cuda:0" if gpu else "cpu",
                    dtype=torch.float16 if gpu else torch.float32,
                    chunk_length_s=30,
                )
        return self.asr

    def transkripsi(self, path_audio, model_asr=None):
        """Transkrip otomatis rekaman (Whisper)."""
        asr = self._muat_asr(model_asr)
        audio, sr = self._baca_audio(path_audio)
        hasil = asr({"array": audio, "sampling_rate": sr}, generate_kwargs={"language": "indonesian"})
        return hasil["text"].strip()

    def _transkrip_banyak(self, audios, kode_bahasa, sr):
        """Transkrip beberapa audio sekaligus, masing-masing dengan bahasanya."""
        import librosa

        asr = self._muat_asr()
        hasil = []
        for audio, kode in zip(audios, kode_bahasa):
            a16 = librosa.resample(np.asarray(audio, dtype=np.float32), orig_sr=sr, target_sr=16000)
            r = asr({"array": a16, "sampling_rate": 16000},
                    generate_kwargs={"language": kualitas.NAMA_WHISPER[kode]})
            hasil.append(r["text"].strip())
        return hasil

    def simpan_profil(self, nama, path_audio, transkrip):
        """Buat profil suara (kloning) dari satu rekaman + transkripnya."""
        if not nama or not nama.strip():
            raise ValueError("Nama profil wajib diisi.")
        if not path_audio:
            raise ValueError("Unggah atau rekam suara dulu.")
        if not transkrip or not transkrip.strip():
            raise ValueError("Transkrip wajib diisi (ketik persis yang diucapkan, atau klik Transkrip otomatis).")

        model = self.muat()
        folder = FOLDER_SUARA / slug(nama)
        folder.mkdir(parents=True, exist_ok=True)

        audio, sr = self._baca_audio(path_audio)
        durasi = len(audio) / sr
        sf.write(folder / "ref.wav", audio, sr)
        (folder / "transkrip.txt").write_text(transkrip.strip() + "\n", encoding="utf-8")

        prompt = model.create_voice_clone_prompt(ref_audio=str(folder / "ref.wav"), ref_text=transkrip.strip())
        prompt.save(str(folder / "prompt.pt"))
        (folder / "info.json").unlink(missing_ok=True)
        self._cache_prompt.pop(folder.name, None)
        self.laju_profil(folder.name)  # hitung & simpan laju bicara rekaman acuan
        penyimpanan.simpan(FOLDER_DATA, f"suara/{folder.name}", pesan=f"Profil suara {folder.name}")
        return folder.name, durasi

    LAJU_TARGET = 13.0  # huruf/detik, tempo narasi yang wajar

    def laju_profil(self, nama):
        """Laju bicara rekaman acuan (huruf per detik, hanya bagian bersuara). Disimpan di info.json."""
        folder = FOLDER_SUARA / nama
        info = folder / "info.json"
        if info.exists():
            try:
                return json.loads(info.read_text(encoding="utf-8"))["laju"]
            except Exception:
                pass
        ref, transkrip = folder / "ref.wav", folder / "transkrip.txt"
        if not (ref.exists() and transkrip.exists()):
            return None
        import librosa

        audio, sr = librosa.load(str(ref), sr=16000)
        bersuara = sum(b - a for a, b in librosa.effects.split(audio, top_db=35)) / sr
        huruf = len(kualitas.normalisasi(transkrip.read_text(encoding="utf-8"), "id").replace(" ", ""))
        laju = round(huruf / bersuara, 2) if bersuara > 0 else None
        if laju:
            info.write_text(json.dumps({"laju": laju}), encoding="utf-8")
        return laju

    def faktor_tempo(self, nama):
        """Percepat otomatis bila rekaman acuan dibaca pelan (maks. 1,35x). Tidak pernah memperlambat."""
        laju = self.laju_profil(nama)
        if not laju:
            return 1.0
        return float(min(1.35, max(1.0, self.LAJU_TARGET / laju)))

    def hapus_profil(self, nama):
        folder = FOLDER_SUARA / nama
        if folder.exists() and folder.parent == FOLDER_SUARA:
            shutil.rmtree(folder)
            penyimpanan.hapus(f"suara/{nama}")
        self._cache_prompt.pop(nama, None)

    def _prompt(self, nama):
        if nama not in self._cache_prompt:
            from omnivoice.models.omnivoice import VoiceClonePrompt

            path = FOLDER_SUARA / nama / "prompt.pt"
            if not path.exists():
                raise ValueError(f"Profil suara '{nama}' belum ada. Buat dulu di tab Kloning.")
            self._cache_prompt[nama] = VoiceClonePrompt.load(str(path))
        return self._cache_prompt[nama]

    @staticmethod
    def _baca_audio(path):
        import librosa

        audio, sr = librosa.load(path, sr=24000, mono=True)
        return audio.astype(np.float32), sr

    # ---------- Generate ----------
    # ---------- Sintesis multibahasa ----------
    def _sintesis(self, daftar_teks, profil, kecepatan=1.0, langkah=32, deteksi_arab=True, kandidat=1,
                  laporan=None, tempo_otomatis=True):
        """Ubah beberapa teks menjadi audio.

        Tiap teks dipecah per bahasa (Indonesia/Arab/Inggris). Bila kandidat > 1 (mode Studio),
        tiap kalimat dibuat beberapa kali dan Whisper memilih yang paling tepat ucapannya.
        """
        model = self.muat()
        prompt = self._prompt(profil)
        if tempo_otomatis:
            kecepatan = kecepatan * self.faktor_tempo(profil)
        speed = None if abs(kecepatan - 1.0) < 1e-3 else float(kecepatan)
        sr = model.sampling_rate

        rencana = []
        for teks in daftar_teks:
            segmen = bahasa.pecah(teks, deteksi_arab)
            if kandidat > 1:  # mode Studio: per kalimat agar tiap kalimat dipilih yang terbaik
                segmen = [(k, kal) for k, t in segmen for kal in bahasa.pecah_kalimat(t)]
            if not segmen:
                raise ValueError("Naskah tidak berisi kata yang bisa dibacakan.")
            rencana.append(segmen)

        # Satu potongan saja: tanpa sambungan, intonasi paling utuh
        tunggal = [(i, 0) for i, sg in enumerate(rencana) if len(sg) == 1]
        jamak = [(i, j) for i, sg in enumerate(rencana) if len(sg) > 1 for j in range(len(sg))]
        audio_seg = {}

        def jalankan(kunci, pad):
            tugas = [(k, c) for k in kunci for c in range(kandidat)]
            calon = {}
            for awal in range(0, len(tugas), 8):  # batch 8 agar memori aman
                bagian = tugas[awal:awal + 8]
                teks = [rencana[i][j][1] for (i, j), _ in bagian]
                kode = [rencana[i][j][0] for (i, j), _ in bagian]
                hasil = model.generate(text=teks, language=kode, voice_clone_prompt=prompt,
                                       speed=speed, num_step=int(langkah), **pad)
                for (k, _), a in zip(bagian, hasil):
                    calon.setdefault(k, []).append(a)
            if kandidat == 1:
                audio_seg.update({k: v[0] for k, v in calon.items()})
                return
            # Nilai semua kandidat dengan Whisper, ambil skor terkecil
            daftar = [(k, a) for k, v in calon.items() for a in v]
            transkrip = self._transkrip_banyak([a for _, a in daftar],
                                               [rencana[k[0]][k[1]][0] for k, _ in daftar], sr)
            terbaik = {}
            for (k, a), tr in zip(daftar, transkrip):
                kode, target = rencana[k[0]][k[1]]
                skor = kualitas.skor_kandidat(target, tr, kode, len(a) / sr)
                if k not in terbaik or skor < terbaik[k][0]:
                    terbaik[k] = (skor, a, tr)
            for k, (skor, a, tr) in terbaik.items():
                audio_seg[k] = a
                if laporan is not None:
                    laporan.append({"teks": rencana[k[0]][k[1]][1], "terdengar": tr, "skor": round(skor, 3)})

        if tunggal:
            jalankan(tunggal, {})
        if jamak:
            jalankan(jamak, {"pad_duration": 0.02, "fade_duration": 0.015})

        keluaran = []
        for i, segmen in enumerate(rencana):
            if len(segmen) == 1:
                keluaran.append(audio_seg[(i, 0)])
                continue
            potong = []
            for j, (_, t) in enumerate(segmen):
                potong.append(audio_seg[(i, j)])
                if j < len(segmen) - 1:
                    potong.append(np.zeros(int(bahasa.jeda_setelah(t) * sr), dtype=np.float32))
            keluaran.append(np.concatenate(potong))
        return keluaran, rencana

    @staticmethod
    def ringkas_segmen(segmen):
        if len(segmen) == 1 and segmen[0][0] == "id":
            return segmen[0][1]
        return "\n".join(f"[{bahasa.NAMA[k]}] {t}" for k, t in segmen)

    # ---------- Generate ----------
    def siapkan_teks(self, teks, pakai_pelafalan=True, baca_angka=True):
        """Kamus dulu (mis. 'QS.' -> 'Quran surat'), lalu angka -> kata."""
        if pakai_pelafalan:
            teks = pelafalan.terapkan(teks)
        if baca_angka:
            teks = angka.normalisasi_angka(teks)
        return teks

    def generate(self, teks, profil, kecepatan=1.0, langkah=32, pakai_pelafalan=True, nama_file=None,
                 deteksi_arab=True, kandidat=1, master=True, baca_angka=True, tempo_otomatis=True):
        teks = (teks or "").strip()
        if not teks:
            raise ValueError("Naskah masih kosong.")
        teks = self.siapkan_teks(teks, pakai_pelafalan, baca_angka)

        laporan = []
        (audio,), (segmen,) = self._sintesis([teks], profil, kecepatan, langkah, deteksi_arab, kandidat, laporan,
                                             tempo_otomatis)
        sr = self.model.sampling_rate

        FOLDER_OUTPUT.mkdir(parents=True, exist_ok=True)
        dasar = nama_file or f"surya-vo_{datetime.now():%Y-%m-%d_%H-%M-%S}"
        path_wav = FOLDER_OUTPUT / f"{dasar}.wav"
        sf.write(path_wav, audio, sr)
        if master:
            mentah = FOLDER_OUTPUT / f"{dasar}_mentah.wav"
            os.replace(path_wav, mentah)
            if kualitas.mastering(mentah, path_wav):
                mentah.unlink()
            else:
                os.replace(mentah, path_wav)
        path_mp3 = self._ke_mp3(path_wav)
        return {"wav": str(path_wav), "mp3": str(path_mp3) if path_mp3 else None,
                "teks": self.ringkas_segmen(segmen), "durasi": len(audio) / sr, "laporan": laporan,
                "tempo": self.faktor_tempo(profil) if tempo_otomatis else 1.0}

    def uji_ejaan(self, kalimat, kata, varian, profil, langkah=16, deteksi_arab=True):
        """Buat satu audio per varian ejaan `kata` di dalam `kalimat`, sekaligus."""
        kalimat = (kalimat or "").strip()
        if not kalimat:
            raise ValueError("Kalimat uji masih kosong.")
        if not kata or not kata.strip():
            raise ValueError("Isi kata yang diuji.")
        if not varian:
            raise ValueError("Isi minimal satu varian ejaan.")
        if not re.search(r"(?<!\w)" + re.escape(kata.strip()) + r"(?!\w)", kalimat, re.IGNORECASE):
            raise ValueError(f"Kata '{kata}' tidak ada di kalimat uji.")

        # Kata lain di kalimat tetap memakai kamus; kata yang diuji diganti tiap varian
        aturan_lain = [a for a in pelafalan.baca_aturan() if a["dari"].lower() != kata.strip().lower()]
        teks = [angka.normalisasi_angka(pelafalan.terapkan(pelafalan.ganti_kata(kalimat, kata.strip(), v), aturan_lain))
                for v in varian]

        audios, rencana = self._sintesis(teks, profil, 1.0, langkah, deteksi_arab)
        folder = FOLDER_OUTPUT / "uji-ejaan"
        folder.mkdir(parents=True, exist_ok=True)
        hasil = []
        for i, (v, a, sg) in enumerate(zip(varian, audios, rencana), 1):
            path = folder / f"{slug(kata)}_{i}.wav"
            sf.write(path, a, self.model.sampling_rate)
            hasil.append({"varian": v, "teks": self.ringkas_segmen(sg).replace("\n", " · "), "wav": str(path)})
        return hasil

    @staticmethod
    def _ke_mp3(path_wav):
        if not shutil.which("ffmpeg"):
            return None
        from pydub import AudioSegment

        path_mp3 = Path(path_wav).with_suffix(".mp3")
        AudioSegment.from_wav(path_wav).export(path_mp3, format="mp3", bitrate="192k")
        return path_mp3
