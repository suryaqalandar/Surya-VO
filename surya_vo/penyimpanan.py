"""Penyimpanan permanen untuk Hugging Face Spaces.

Disk Space tidak permanen (hilang saat restart), jadi profil suara dan kamus disimpan di
repo dataset privat, mis. "suryaqalandar/surya-vo-data". Aktif hanya bila variabel
lingkungan HF_DATASET dan HF_TOKEN diatur (di Space: Settings -> Variables and secrets).
Di Colab/komputer sendiri modul ini tidak melakukan apa-apa.
"""
import os
import threading
from pathlib import Path

_kunci = threading.Lock()


def aktif():
    return bool(os.environ.get("HF_DATASET") and os.environ.get("HF_TOKEN"))


def _api():
    from huggingface_hub import HfApi

    return HfApi(token=os.environ["HF_TOKEN"])


def unduh_semua(folder_data):
    """Saat aplikasi mulai: ambil profil & kamus dari repo dataset ke folder data."""
    if not aktif():
        return False
    from huggingface_hub import snapshot_download

    repo = os.environ["HF_DATASET"]
    _api().create_repo(repo, repo_type="dataset", private=True, exist_ok=True)
    snapshot_download(repo, repo_type="dataset", local_dir=str(folder_data),
                      token=os.environ["HF_TOKEN"], allow_patterns=["suara/**", "pelafalan.json"])
    return True


def simpan(folder_data, *path_relatif, pesan="Perbarui data Surya VO"):
    """Unggah file/folder (relatif terhadap folder data) ke repo dataset, di latar belakang."""
    if not aktif():
        return

    def kerja():
        with _kunci:
            api = _api()
            for rel in path_relatif:
                lokal = Path(folder_data) / rel
                if lokal.is_dir():
                    api.upload_folder(folder_path=str(lokal), path_in_repo=rel,
                                      repo_id=os.environ["HF_DATASET"], repo_type="dataset", commit_message=pesan)
                elif lokal.exists():
                    api.upload_file(path_or_fileobj=str(lokal), path_in_repo=rel,
                                    repo_id=os.environ["HF_DATASET"], repo_type="dataset", commit_message=pesan)

    threading.Thread(target=kerja, daemon=True).start()


def hapus(path_relatif, pesan="Hapus data Surya VO"):
    if not aktif():
        return

    def kerja():
        with _kunci:
            try:
                _api().delete_folder(path_in_repo=path_relatif, repo_id=os.environ["HF_DATASET"],
                                     repo_type="dataset", commit_message=pesan)
            except Exception as e:  # folder belum pernah diunggah
                print("Lewati hapus:", e)

    threading.Thread(target=kerja, daemon=True).start()
