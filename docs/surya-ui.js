/**
 * Surya VO — panel pengaturan: sakelar, editor kamus, pratinjau naskah.
 * Nilai sakelar disimpan di localStorage dan dibaca app.js (suryaOpsi()).
 */
import { bacaKamus, simpanKamus, pulihkanKamus, kamusKeTeks, teksKeKamus, siapkanNaskah, ringkasSegmen } from './surya-teks.js?v=1';

const $ = (id) => document.getElementById(id);

const SAKELAR = {
  'surya-kamus-aktif': 'suryaKamusAktif',
  'surya-angka': 'suryaAngka',
  'surya-arab': 'suryaArab',
  'surya-master': 'suryaMaster',
};

function baca(kunci) {
  try { const v = localStorage.getItem(kunci); return v == null ? true : v === '1'; } catch { return true; }
}

function status(teks) {
  const el = $('surya-status');
  if (el) el.textContent = teks;
}

function mulai() {
  if (!$('surya-panel')) return;

  for (const [id, kunci] of Object.entries(SAKELAR)) {
    const el = $(id);
    el.checked = baca(kunci);
    el.addEventListener('change', () => {
      try { localStorage.setItem(kunci, el.checked ? '1' : '0'); } catch { /* abaikan */ }
    });
  }

  const kotak = $('surya-kamus');
  kotak.value = kamusKeTeks(bacaKamus());

  $('surya-kamus-simpan').addEventListener('click', () => {
    const aturan = simpanKamus(teksKeKamus(kotak.value));
    kotak.value = kamusKeTeks(aturan);
    status(`Kamus tersimpan (${aturan.length} aturan).`);
  });

  $('surya-kamus-pulihkan').addEventListener('click', () => {
    kotak.value = kamusKeTeks(pulihkanKamus());
    status('Kamus dikembalikan ke bawaan Surya VO.');
  });

  $('surya-pratinjau').addEventListener('click', () => {
    const naskah = ($('text-input')?.value || '').trim();
    const hasil = $('surya-hasil');
    if (!naskah) { status('Tulis naskah dulu di Studio.'); hasil.style.display = 'none'; return; }
    const opsi = { kamus: baca('suryaKamusAktif'), angka: baca('suryaAngka'), arab: baca('suryaArab') };
    hasil.textContent = ringkasSegmen(siapkanNaskah(naskah, opsi));
    hasil.style.display = 'block';
    status('Begini naskah akan dibacakan:');
  });
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mulai);
else mulai();
