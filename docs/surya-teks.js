/**
 * Surya VO — penyiapan naskah sebelum dibacakan (port dari surya_vo/*.py).
 *  1. Kamus pelafalan: Allah -> Alloh, SWT, SAW, QS., WHO, salam lengkap -> tulisan Arab, dll.
 *  2. Angka -> kata bahasa Indonesia (2024, 70%, ke-11, 5-6, 2,5, Rp25.000).
 *  3. Pecah per bahasa: tulisan Arab -> 'arb', [en]..[/en] -> 'en', [ar]..[/ar] -> 'arb', selebihnya 'id'.
 */

export const KAMUS_BAWAAN = [
  {
    "dari": "Assalamu'alaikum warahmatullahi wabarakatuh",
    "ke": "اَلسَّلَامُ عَلَيْكُمْ وَرَحْمَةُ اللّٰهِ وَبَرَكَاتُهُ"
  },
  {
    "dari": "Wassalamu'alaikum warahmatullahi wabarakatuh",
    "ke": "وَالسَّلَامُ عَلَيْكُمْ وَرَحْمَةُ اللّٰهِ وَبَرَكَاتُهُ"
  },
  {
    "dari": "Assalamu’alaikum warahmatullahi wabarakatuh",
    "ke": "اَلسَّلَامُ عَلَيْكُمْ وَرَحْمَةُ اللّٰهِ وَبَرَكَاتُهُ"
  },
  {
    "dari": "Wassalamu’alaikum warahmatullahi wabarakatuh",
    "ke": "وَالسَّلَامُ عَلَيْكُمْ وَرَحْمَةُ اللّٰهِ وَبَرَكَاتُهُ"
  },
  {
    "dari": "Bismillahirrahmanirrahim",
    "ke": "بِسْمِ اللّٰهِ الرَّحْمٰنِ الرَّحِيْمِ"
  },
  {
    "dari": "Laa ilaaha illallah",
    "ke": "Laa ilaaha illalloh"
  },
  {
    "dari": "La ilaha illallah",
    "ke": "Laa ilaaha illalloh"
  },
  {
    "dari": "Allahu Akbar",
    "ke": "Allohu Akbar"
  },
  {
    "dari": "Insya Allah",
    "ke": "Insya Alloh"
  },
  {
    "dari": "In Syaa Allah",
    "ke": "Insya Alloh"
  },
  {
    "dari": "Insyaallah",
    "ke": "Insya Alloh"
  },
  {
    "dari": "InsyaAllah",
    "ke": "Insya Alloh"
  },
  {
    "dari": "Masya Allah",
    "ke": "Masya Alloh"
  },
  {
    "dari": "Masyaallah",
    "ke": "Masya Alloh"
  },
  {
    "dari": "MasyaAllah",
    "ke": "Masya Alloh"
  },
  {
    "dari": "Wallahu a'lam bishawab",
    "ke": "Wallohu a'lam bishshowab"
  },
  {
    "dari": "Wallahu a'lam",
    "ke": "Wallohu a'lam"
  },
  {
    "dari": "Jazakallah khairan",
    "ke": "Jazakalloh khoiron"
  },
  {
    "dari": "Barakallah",
    "ke": "Barokalloh"
  },
  {
    "dari": "Subhanallah",
    "ke": "Subhanalloh"
  },
  {
    "dari": "Astaghfirullah",
    "ke": "Astaghfirulloh"
  },
  {
    "dari": "Rasulullah",
    "ke": "Rasululloh"
  },
  {
    "dari": "SWT",
    "ke": "subhanahu wa ta'ala",
    "persis": true
  },
  {
    "dari": "SAW",
    "ke": "shollallohu 'alaihi wasallam",
    "persis": true
  },
  {
    "dari": "Allahu",
    "ke": "Allohu"
  },
  {
    "dari": "Allah",
    "ke": "Alloh"
  },
  {
    "dari": "Al-Insyirah",
    "ke": "Al-Insyiroh"
  },
  {
    "dari": "Insyirah",
    "ke": "Insyiroh"
  },
  {
    "dari": "QS.",
    "ke": "Quran surat",
    "persis": true
  },
  {
    "dari": "WHO",
    "ke": "we ha o",
    "persis": true
  },
  {
    "dari": "MUI",
    "ke": "em u i",
    "persis": true
  },
  {
    "dari": "PBB",
    "ke": "pe be be",
    "persis": true
  }
];

const KUNCI_KAMUS = 'suryaKamus';

export function bacaKamus() {
  try {
    const s = localStorage.getItem(KUNCI_KAMUS);
    if (s) return validasi(JSON.parse(s));
  } catch { /* localStorage tidak tersedia / rusak */ }
  return KAMUS_BAWAAN.map(a => ({ ...a }));
}

export function simpanKamus(aturan) {
  const bersih = validasi(aturan);
  try { localStorage.setItem(KUNCI_KAMUS, JSON.stringify(bersih)); } catch { /* abaikan */ }
  return bersih;
}

export function pulihkanKamus() {
  try { localStorage.removeItem(KUNCI_KAMUS); } catch { /* abaikan */ }
  return bacaKamus();
}

export function validasi(aturan) {
  return (Array.isArray(aturan) ? aturan : [])
    .map(a => ({ dari: String(a?.dari ?? '').trim(), ke: String(a?.ke ?? '').trim(), persis: !!a?.persis }))
    .filter(a => a.dari && a.ke)
    .map(a => (a.persis ? a : { dari: a.dari, ke: a.ke }));
}

// Kamus <-> teks baris "dari = ke" (tambahkan " !" di akhir untuk huruf besar/kecil persis)
export function kamusKeTeks(aturan) {
  return aturan.map(a => `${a.dari} = ${a.ke}${a.persis ? ' !' : ''}`).join('\n');
}
export function teksKeKamus(teks) {
  return validasi(String(teks).split('\n').map(baris => {
    const i = baris.indexOf('=');
    if (i < 0) return null;
    let ke = baris.slice(i + 1).trim();
    const persis = /\s!$/.test(ke);
    if (persis) ke = ke.replace(/\s!$/, '').trim();
    return { dari: baris.slice(0, i).trim(), ke, persis };
  }));
}

const escapeRe = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

function sesuaikanKapital(asli, pengganti) {
  if (asli === asli.toUpperCase() && asli !== asli.toLowerCase()) return pengganti.toUpperCase();
  if (asli[0] === asli[0].toLowerCase()) return pengganti[0].toLowerCase() + pengganti.slice(1);
  return pengganti[0].toUpperCase() + pengganti.slice(1);
}

export function terapkanKamus(teks, aturan = bacaKamus()) {
  const urut = [...aturan].sort((a, b) => b.dari.length - a.dari.length);
  for (const a of urut) {
    const pola = new RegExp(`(?<![\\p{L}\\p{N}_])${escapeRe(a.dari)}(?![\\p{L}\\p{N}_])`, a.persis ? 'gu' : 'giu');
    teks = teks.replace(pola, m => (a.persis ? a.ke : sesuaikanKapital(m, a.ke)));
  }
  return teks;
}

// ─── Angka -> kata ───────────────────────────────────────────────────────────
const SATUAN = ['', 'satu', 'dua', 'tiga', 'empat', 'lima', 'enam', 'tujuh', 'delapan', 'sembilan', 'sepuluh', 'sebelas'];

export function terbilang(n) {
  n = Number(n);
  if (!Number.isFinite(n)) return String(n);
  if (n < 0) return 'minus ' + terbilang(-n);
  if (n < 12) return n ? SATUAN[n] : 'nol';
  if (n < 20) return SATUAN[n - 10] + ' belas';
  if (n < 100) { const s = n % 10; return SATUAN[Math.floor(n / 10)] + ' puluh' + (s ? ' ' + SATUAN[s] : ''); }
  if (n < 200) return 'seratus' + (n > 100 ? ' ' + terbilang(n - 100) : '');
  if (n < 1000) { const s = n % 100; return SATUAN[Math.floor(n / 100)] + ' ratus' + (s ? ' ' + terbilang(s) : ''); }
  if (n < 2000) return 'seribu' + (n > 1000 ? ' ' + terbilang(n - 1000) : '');
  for (const [besar, nama] of [[1e12, 'triliun'], [1e9, 'miliar'], [1e6, 'juta'], [1e3, 'ribu']]) {
    if (n >= besar) { const s = n % besar; return terbilang(Math.floor(n / besar)) + ' ' + nama + (s ? ' ' + terbilang(s) : ''); }
  }
  return String(n);
}

function desimal(utuh, pecahan) {
  return terbilang(Number(utuh.replace(/\./g, ''))) + ' koma ' + [...pecahan].map(d => (d === '0' ? 'nol' : terbilang(Number(d)))).join(' ');
}

function ubahAngka(t) {
  t = t.replace(/\bke-?\s?1\b(?![\d,.])/gi, 'pertama');
  t = t.replace(/\bke-?\s?(\d+)\b/gi, (_, n) => 'ke' + terbilang(n));
  t = t.replace(/\bRp\.?\s?(\d{1,3}(?:\.\d{3})+|\d+)(?:,-)?/g, (_, n) => terbilang(n.replace(/\./g, '')) + ' rupiah');
  t = t.replace(/\b(\d+)\s?[-–—]\s?(\d+)\b/g, (_, a, b) => terbilang(a) + ' sampai ' + terbilang(b));
  t = t.replace(/(\d+(?:[.,]\d+)?)\s?%/g, (_, n) => ubahAngka(n) + ' persen');
  t = t.replace(/\b(\d+),(\d+)\b/g, (_, a, b) => desimal(a, b));
  t = t.replace(/\b\d{1,3}(?:\.\d{3})+\b/g, m => terbilang(m.replace(/\./g, '')));
  t = t.replace(/\b\d+\b/g, m => terbilang(m));
  return t;
}

// Angka di bagian [ar]/[en] tidak disentuh
export function angkaKeKata(teks) {
  return teks.split(/(\[(?:ar|en)\][\s\S]*?\[\/(?:ar|en)\])/i)
    .map(bagian => (/^\[(ar|en)\]/i.test(bagian) ? bagian : ubahAngka(bagian))).join('');
}

// ─── Pecah per bahasa ────────────────────────────────────────────────────────
const KODE = { id: 'id', ar: 'arb', en: 'en' };
export const NAMA_BAHASA = { id: 'Indonesia', arb: 'Arab', en: 'Inggris' };
const HURUF_ARAB = '\\u0600-\\u06FF\\u0750-\\u077F\\u08A0-\\u08FF\\uFB50-\\uFDFF\\uFE70-\\uFEFF';
const RUN_ARAB = new RegExp(`[${HURUF_ARAB}](?:[${HURUF_ARAB}\\s]*[${HURUF_ARAB}])?`, 'gu');
const ADA_HURUF = /[\p{L}\p{N}]/u;
const AWALAN_NON_HURUF = /^[^\p{L}\p{N}_[]*/u;

export function pecahBahasa(teks, deteksiArab = true) {
  const mentah = [];
  let pos = 0;
  for (const m of teks.matchAll(/\[(id|ar|en)\]([\s\S]*?)\[\/\1\]/gi)) {
    if (m.index > pos) mentah.push(['id', teks.slice(pos, m.index), false]);
    mentah.push([KODE[m[1].toLowerCase()], m[2], true]);
    pos = m.index + m[0].length;
  }
  if (pos < teks.length) mentah.push(['id', teks.slice(pos), false]);

  const potong = [];
  for (const [kode, isi, ditandai] of mentah) {
    if (!deteksiArab || ditandai) { potong.push([kode, isi]); continue; }
    let p = 0;
    for (const m of isi.matchAll(RUN_ARAB)) {
      if (m.index > p) potong.push([kode, isi.slice(p, m.index)]);
      potong.push(['arb', m[0]]);
      p = m.index + m[0].length;
    }
    if (p < isi.length) potong.push([kode, isi.slice(p)]);
  }

  // Tanda baca di awal potongan milik potongan sebelumnya
  const geser = [];
  for (let [kode, isi] of potong) {
    if (geser.length) {
      const awal = isi.match(AWALAN_NON_HURUF)[0];
      if (awal) { geser[geser.length - 1][1] += awal; isi = isi.slice(awal.length); }
    }
    geser.push([kode, isi]);
  }
  const rapi = [];
  for (const [kode, isi] of geser) {
    if (!ADA_HURUF.test(isi)) { if (rapi.length) rapi[rapi.length - 1][1] += isi; continue; }
    if (rapi.length && rapi[rapi.length - 1][0] === kode) rapi[rapi.length - 1][1] += isi;
    else rapi.push([kode, isi]);
  }
  return rapi.map(([lang, t]) => ({ lang, text: t.split(/\s+/).filter(Boolean).join(' ') })).filter(s => s.text);
}

/** Naskah -> daftar {lang, text} siap dibacakan. */
export function siapkanNaskah(teks, { kamus = true, angka = true, arab = true } = {}) {
  if (kamus) teks = terapkanKamus(teks);
  if (angka) teks = angkaKeKata(teks);
  return pecahBahasa(teks, arab);
}

export function ringkasSegmen(segmen) {
  if (segmen.length === 1 && segmen[0].lang === 'id') return segmen[0].text;
  return segmen.map(s => `[${NAMA_BAHASA[s.lang]}] ${s.text}`).join('\n');
}
