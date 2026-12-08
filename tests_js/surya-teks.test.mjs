import { test } from 'node:test';
import assert from 'node:assert/strict';
// localStorage tiruan untuk Node
globalThis.localStorage = {
  _d: {}, getItem(k) { return this._d[k] ?? null; }, setItem(k, v) { this._d[k] = String(v); }, removeItem(k) { delete this._d[k]; },
};
const T = await import('../docs/surya-teks.js');

test('kamus: Allah -> Alloh, singkatan persis, salam lengkap Arab', () => {
  assert.equal(T.terapkanKamus('Allah SWT dan Nabi SAW, menurut WHO'),
    "Alloh subhanahu wa ta'ala dan Nabi shollallohu 'alaihi wasallam, menurut we ha o");
  assert.equal(T.terapkanKamus('Insya Allah, masya Allah, In Syaa Allah'), 'Insya Alloh, masya Alloh, Insya Alloh');
  assert.equal(T.terapkanKamus('Rasulullah bersabda'), 'Rasululloh bersabda');
  assert.equal(T.terapkanKamus('[en]I saw the who[/en]'), '[en]I saw the who[/en]');
  assert.equal(T.terapkanKamus("Assalamu'alaikum warahmatullahi wabarakatuh."), 'اَلسَّلَامُ عَلَيْكُمْ وَرَحْمَةُ اللّٰهِ وَبَرَكَاتُهُ.');
  assert.equal(T.terapkanKamus('QS. Al-Insyirah ayat 5'), 'Quran surat Al-Insyiroh ayat 5');
});

test('angka -> kata', () => {
  assert.equal(T.terbilang(2024), 'dua ribu dua puluh empat');
  assert.equal(T.terbilang(286), 'dua ratus delapan puluh enam');
  assert.equal(T.terbilang(1500000), 'satu juta lima ratus ribu');
  assert.equal(T.angkaKeKata('Pada tahun 2024, lebih dari 70% anak muda'), 'Pada tahun dua ribu dua puluh empat, lebih dari tujuh puluh persen anak muda');
  assert.equal(T.angkaKeKata('sejak abad ke-11, juara ke-1'), 'sejak abad kesebelas, juara pertama');
  assert.equal(T.angkaKeKata('ayat 5–6'), 'ayat lima sampai enam');
  assert.equal(T.angkaKeKata('naik 2,5% menjadi Rp1.500.000'), 'naik dua koma lima persen menjadi satu juta lima ratus ribu rupiah');
  assert.equal(T.angkaKeKata('Ada [en]top 10 tips[/en] dan 3 hal'), 'Ada [en]top 10 tips[/en] dan tiga hal');
});

test('pecah bahasa', () => {
  assert.deepEqual(T.pecahBahasa('Alloh berfirman: فَإِنَّ مَعَ الْعُسْرِ يُسْرًا. Artinya, bersama kesulitan ada kemudahan.'), [
    { lang: 'id', text: 'Alloh berfirman:' },
    { lang: 'arb', text: 'فَإِنَّ مَعَ الْعُسْرِ يُسْرًا.' },
    { lang: 'id', text: 'Artinya, bersama kesulitan ada kemudahan.' },
  ]);
  assert.deepEqual(T.pecahBahasa('Ini soal [en]growth mindset[/en], dan [ar]Allah[/ar] Maha Tahu.'), [
    { lang: 'id', text: 'Ini soal' }, { lang: 'en', text: 'growth mindset,' }, { lang: 'id', text: 'dan' },
    { lang: 'arb', text: 'Allah' }, { lang: 'id', text: 'Maha Tahu.' },
  ]);
  assert.deepEqual(T.pecahBahasa('Nama اللّٰه', false), [{ lang: 'id', text: 'Nama اللّٰه' }]);
});

test('siapkan naskah lengkap', () => {
  const s = T.siapkanNaskah("Assalamu'alaikum warahmatullahi wabarakatuh. Pada tahun 2024, Allah SWT berfirman dalam QS. Ar-Ra'd ayat 28: أَلَا بِذِكْرِ اللّٰهِ تَطْمَئِنُّ الْقُلُوْبُ. In Syaa Allah!");
  assert.deepEqual(s.map(x => x.lang), ['arb', 'id', 'arb', 'id']);
  assert.match(s[1].text, /dua ribu dua puluh empat, Alloh subhanahu wa ta'ala berfirman dalam Quran surat Ar-Ra'd ayat dua puluh delapan:/);
  assert.equal(s[3].text, 'Insya Alloh!');
});

test('kamus teks <-> aturan, simpan & pulihkan', () => {
  const teks = 'Allah = Allooh\nWHO = we ha o !';
  const k = T.teksKeKamus(teks);
  assert.deepEqual(k, [{ dari: 'Allah', ke: 'Allooh' }, { dari: 'WHO', ke: 'we ha o', persis: true }]);
  assert.equal(T.kamusKeTeks(k), teks);
  T.simpanKamus(k);
  assert.equal(T.terapkanKamus('Allah'), 'Allooh');
  T.pulihkanKamus();
  assert.equal(T.terapkanKamus('Allah'), 'Alloh');
});
