"""Pasang Surya VO ke Hugging Face Spaces (ZeroGPU) dalam satu perintah.

Butuh token Hugging Face dengan izin *write* (huggingface.co/settings/tokens).
ZeroGPU gratis untuk akun yang emailnya terverifikasi dan berumur > 30 hari (atau akun PRO).

Contoh (di Colab, setelah sel 1 & 2):
  python pasang_hf.py --token hf_xxx --data /content/drive/MyDrive/Surya-VO

Yang dilakukan:
  1. Membuat Space privat  <user>/surya-vo       (Gradio, hardware ZeroGPU)
  2. Membuat dataset privat <user>/surya-vo-data  (profil suara + kamus, permanen)
  3. Menyalin profil suara & kamus dari --data ke dataset
  4. Mengunggah kode aplikasi ke Space
"""
import argparse
import shutil
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

AKAR = Path(__file__).resolve().parent
VERSI_GRADIO = "6.33.0"

README_SPACE = f"""---
title: Surya VO
emoji: 🎙️
colorFrom: green
colorTo: yellow
sdk: gradio
sdk_version: {VERSI_GRADIO}
python_version: "3.12"
app_file: app.py
pinned: false
---

Surya VO: voice over dengan suara kloning sendiri (OmniVoice). Kode: github.com/suryaqalandar/Surya-VO
"""

REQUIREMENTS_SPACE = """torch==2.8.0
torchaudio==2.8.0
omnivoice>=0.1.4
spaces
librosa
soundfile
pydub
huggingface_hub
"""

ap = argparse.ArgumentParser(description="Pasang Surya VO ke Hugging Face Spaces")
ap.add_argument("--token", required=True, help="Token Hugging Face (izin write)")
ap.add_argument("--data", help="Folder data berisi suara/ dan pelafalan.json (mis. folder Drive Surya-VO)")
ap.add_argument("--nama-space", default="surya-vo")
ap.add_argument("--publik", action="store_true", help="Jadikan Space publik (bawaan: privat)")
args = ap.parse_args()

api = HfApi(token=args.token)
user = api.whoami()["name"]
space_id = f"{user}/{args.nama_space}"
data_id = f"{user}/{args.nama_space}-data"
print(f"Akun: {user}\nSpace: {space_id}\nData : {data_id}")

# 1-2. Repo
api.create_repo(data_id, repo_type="dataset", private=True, exist_ok=True)
api.create_repo(space_id, repo_type="space", space_sdk="gradio", private=not args.publik, exist_ok=True)

# 3. Profil suara & kamus
if args.data:
    data = Path(args.data)
    if (data / "suara").is_dir():
        api.upload_folder(folder_path=str(data / "suara"), path_in_repo="suara", repo_id=data_id,
                          repo_type="dataset", commit_message="Profil suara dari Colab",
                          allow_patterns=["*/ref.wav", "*/transkrip.txt", "*/prompt.pt", "*/info.json"])
        print("Profil suara disalin:", ", ".join(p.name for p in (data / "suara").iterdir() if p.is_dir()))
    if (data / "pelafalan.json").exists():
        api.upload_file(path_or_fileobj=str(data / "pelafalan.json"), path_in_repo="pelafalan.json",
                        repo_id=data_id, repo_type="dataset", commit_message="Kamus dari Colab")
        print("Kamus disalin.")

# Rahasia & variabel Space (token dipakai Space untuk menyimpan profil/kamus ke dataset)
api.add_space_secret(space_id, "HF_TOKEN", args.token)
api.add_space_variable(space_id, "HF_DATASET", data_id)

# 4. Kode aplikasi
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    shutil.copy(AKAR / "app.py", tmp / "app.py")
    shutil.copytree(AKAR / "surya_vo", tmp / "surya_vo", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(AKAR / "data", tmp / "data")
    (tmp / "README.md").write_text(README_SPACE, encoding="utf-8")
    (tmp / "requirements.txt").write_text(REQUIREMENTS_SPACE, encoding="utf-8")
    (tmp / "packages.txt").write_text("ffmpeg\n", encoding="utf-8")
    api.upload_folder(folder_path=str(tmp), repo_id=space_id, repo_type="space",
                      commit_message="Pasang Surya VO")

try:
    api.request_space_hardware(space_id, "zero-a10g")
    print("Hardware: ZeroGPU")
except Exception as e:
    print("\n!! ZeroGPU belum bisa dipakai akun ini:", e)
    print("   Syarat gratis: email terverifikasi & akun berumur > 30 hari (atau langganan PRO).")
    print("   Setelah memenuhi syarat, jalankan perintah ini lagi.")

print(f"\nSelesai. Buka: https://huggingface.co/spaces/{space_id}")
print("Proses build pertama sekitar 5-10 menit. Simpan alamat itu di layar utama HP.")
