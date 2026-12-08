"""Buat VO dari terminal tanpa membuka web app.

Contoh:
  python vo.py "Sesungguhnya bersama kesulitan ada kemudahan."
  python vo.py -f naskah.txt -o adegan-1
  python vo.py --klon rekaman.wav --transkrip "Kalimat yang diucapkan di rekaman."
"""
import argparse
from pathlib import Path

from surya_vo.mesin import Mesin

ap = argparse.ArgumentParser(description="Surya VO (CLI)")
ap.add_argument("teks", nargs="?", help="Naskah yang dibacakan")
ap.add_argument("-f", "--file", help="Ambil naskah dari file .txt")
ap.add_argument("-o", "--output", help="Nama file hasil (tanpa ekstensi), disimpan di folder output/")
ap.add_argument("-p", "--profil", default="surya-vo", help="Profil suara (default: surya-vo)")
ap.add_argument("-s", "--kecepatan", type=float, default=1.0)
ap.add_argument("-q", "--langkah", type=int, default=32, help="16 = cepat, 32 = bagus, 48 = terbaik")
ap.add_argument("--tanpa-kamus", action="store_true", help="Jangan terapkan kamus pelafalan")
ap.add_argument("--studio", action="store_true", help="Mode Studio: 3 kandidat per kalimat, dipilih otomatis")
ap.add_argument("--tanpa-mastering", action="store_true", help="Lewati mastering volume")
ap.add_argument("--klon", help="Buat/perbarui profil suara dari rekaman ini")
ap.add_argument("--transkrip", help="Transkrip rekaman untuk --klon (kosongkan untuk transkrip otomatis)")
ap.add_argument("--nama", default="Surya VO", help="Nama profil untuk --klon")
args = ap.parse_args()

mesin = Mesin()

if args.klon:
    transkrip = args.transkrip or mesin.transkripsi(args.klon)
    print(f"Transkrip: {transkrip}")
    nama, durasi = mesin.simpan_profil(args.nama, args.klon, transkrip)
    print(f"Profil '{nama}' tersimpan ({durasi:.1f} detik).")

teks = Path(args.file).read_text(encoding="utf-8") if args.file else args.teks
if teks:
    hasil = mesin.generate(teks, args.profil, args.kecepatan, 48 if args.studio else args.langkah,
                           not args.tanpa_kamus, args.output, kandidat=3 if args.studio else 1,
                           master=not args.tanpa_mastering)
    print(f"Dibacakan: {hasil['teks']}")
    print(f"Hasil ({hasil['durasi']:.1f} detik): {hasil['mp3'] or hasil['wav']}")
elif not args.klon:
    ap.print_help()
