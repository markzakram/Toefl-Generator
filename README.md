# Generator Soal TOEFL ITP

Generator paket soal TOEFL ITP untuk TOEFL Academy. Satu kali jalan menghasilkan beberapa paket
setara (default 5) dalam format Excel impor SiAdu. Acuan produk: PRD di Claude Docs. Acuan isi soal:
[docs/standar-toefl-itp.md](docs/standar-toefl-itp.md).

| Section | Status |
|---|---|
| Structure & Written Expression | Siap (template famili, tanpa API) |
| Reading | Siap secara kode, butuh Claude API; belum diuji dengan API sungguhan |
| Listening + audio | Naskah siap secara kode (butuh Claude API, belum diuji dengan API sungguhan); audio edge-tts sudah diuji nyata |

## Persiapan

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Membuat batch

```bash
.venv\Scripts\python -m toefl_gen generate --seed 2026
```

- `--paket N` mengganti jumlah paket (default dari `config/blueprint.yaml`).
- `--no-register` membuat batch uji tanpa mencatatnya ke registri.
- Seed yang sama dengan versi pustaka dan registri yang sama selalu menghasilkan batch yang sama.

Hasilnya ada di `output/seed-<seed>/`:

| File | Isi |
|---|---|
| `P1/P1_structure.xlsx` … `P5/...` | Sheet `SOAL` (format SiAdu) dan sheet `META` (famili, frame, fingerprint, status) |
| `P1/P1_structure_siadu.docx` … `P5/...` | Word format input SiAdu untuk tim input |
| `P1/audio/` | File mp3 Listening, satu per soal |
| `P1_paket_input.zip` | Word, Excel, audio, dan petunjuk input satu paket |
| `P1_audio.zip` | Hanya audio satu paket |
| `ringkasan_batch.xlsx` | Info batch, statistik per paket, daftar semua soal, hasil QC |
| `batch.json` | Arsip lengkap batch |

Batch yang lolos QC otomatis dicatat di `data/registry.json`. Soal yang sudah tercatat tidak akan
muncul lagi di batch dengan seed lain.

### Reading (lewat Claude API)

```bash
.venv\Scripts\python -m toefl_gen generate --seed 2026 --sections structure,reading
```

- Butuh `ANTHROPIC_API_KEY`. Isi di file `.env` di folder proyek (contoh di `.env.example`); file ini
  dibaca otomatis saat CLI berjalan dan sudah dikecualikan di `.gitignore`. Variabel yang sudah ada di
  environment tidak ditimpa.
- Model default `claude-opus-5-5` dengan effort `high`; bisa diganti dengan `--model` dan `--effort`.
  Fallback sisi server (`fallbacks: "default"`) aktif, jadi permintaan yang ditolak model otomatis
  dilanjutkan model lain dalam panggilan yang sama.
- Setiap teks divalidasi (jumlah kata, bukti kutipan ada di teks, kata yang ditanya ada di paragrafnya,
  NOT/EXCEPT kapital). Kalau gagal, Claude diminta menulis ulang dengan umpan balik, paling banyak 3 kali.
- Teks yang sudah jadi disimpan di `output/seed-<seed>/cache/reading/`. Kalau proses terhenti, jalankan
  perintah yang sama untuk melanjutkan tanpa biaya ulang.
- Perkiraan biaya dicetak di akhir dan dicatat di `ringkasan_batch.xlsx`.
- Tipe soal ada di `data/reading/question_types.yaml`, bank topik di `data/reading/topics.yaml`.

### Listening (naskah lewat Claude API, audio lewat edge-tts)

```bash
.venv\Scripts\python -m toefl_gen generate --seed 2026 --sections listening,structure,reading
```

- Part A (30 percakapan pendek) dibuat 10 per panggilan; Part B (2 percakapan) dan Part C (3 kuliah)
  satu panggilan per naskah. Validator menolak opsi yang menyalin kalimat naskah, pertanyaan yang tidak
  menyebut pembicara kedua, kutipan bukti yang tidak ada di naskah, dan panjang naskah di luar batas.
- Audio: satu file mp3 per soal di `output/seed-<seed>/P#/audio/`, nama `P1_L_A_001.mp3`. Nama file
  juga tercatat di kolom `file_audio` sheet `META`. `--no-audio` membuat naskah saja.
- `audio_mode` di blueprint: `first` (percakapan Part B/C hanya di file soal pertama tiap kelompok,
  seperti tes asli) atau `every` (diulang di setiap file soal).
- Suara memakai peran (male1/male2/female1/female2/narrator) yang dipetakan oleh mesin TTS di
  `toefl_gen/tts.py`. Mesin lain (misalnya Voicemaker) cukup ditambahkan sebagai kelas baru.
- Bahan ada di `data/listening/question_types.yaml` dan `data/listening/topics.yaml`.

## Paket untuk tim input

Kirim `P1_paket_input.zip`, atau minta tim mengunduhnya dari website di bawah. Isinya file Word, file Excel, folder
`audio/`, dan `CARA_INPUT.txt`. Word dan Excel hanya berisi teks, jadi audio tetap berupa file terpisah. Setiap soal Listening di Word menyebut nama file-nya di baris `File audio:`, dan nomor di nama
file sama dengan nomor soal. Contohnya, `Soal 1` memakai `P1_L_A_001.mp3`. Di Excel, nama file ada di kolom `file_audio`
pada sheet `META`.

Alur input satu soal Listening:

1. Masukkan teks soal, opsi, kunci, level, dan pembahasan.
2. Ubah tipe soal menjadi audio di form SiAdu, lalu unggah file yang namanya tertulis di soal itu.
3. Simpan.

Kalau memakai SiAdu Auto Input v2.7.1:

- Unggah file Excel, bukan Word. Pembaca Word di skrip itu hanya menerima opsi A–E atau A–F, sehingga Word TOEFL dengan
  opsi A–D ditolak. Mengisi lewat Word baru bisa kalau batas itu dilonggarkan.
- Skrip selalu mengisi tipe soal sebagai teks. Untuk Listening, pakai `Isi 1 Soal Tanpa Simpan`, lalu lanjutkan langkah 2
  dan 3 di atas secara manual. Antrean simpan otomatis akan menyimpan soal tanpa audio.

Metadata setiap soal di Word mengikuti pohon bank soal SiAdu: `Category: Bahasa Inggris`, lalu `Lesson` dan `Chapter`. Listening: Lesson Listening Comprehension, Chapter `Part A - Short Conversation`, `Part B - Long Conversation`, atau `Part C - Lecture`. Structure: Lesson Grammar and Vocabulary, Chapter `Structure` atau `Written Expression`. Reading: Lesson Reading Comprehension, Chapter `Paket N`; Word Reading yang diunduh dari website memakai nomor paket hasil generate. Batch lama bisa diperbarui ke format ini tanpa mengubah soal dengan `toefl_gen tulis-word --batch <folder batch>`.

## Website generator

**Dasbor** menampilkan kapasitas tryout tiga section, stok Listening, Structure, dan Reading, serta ketersediaan
audio. Setelah paket disusun, dasbor menampilkan batch terakhir dalam sesi ini dan progres input audionya.

**Buat tryout** menyusun paket dari bank soal berdasarkan seed, jumlah paket, dan section yang dipilih. Ringkasan
menampilkan jumlah soal dan durasi acuan per paket. Penyusunan berjalan di browser.

**Hasil paket** langsung terbuka setelah paket selesai disusun. Di **Unduh dan audio**, tim bisa mengunduh ZIP paket,
ZIP audio, HTML tryout, Word, Excel, atau MP3 per soal. Daftar audio menyediakan pemutar, saringan, dan centang
"sudah diinput" yang disimpan di browser masing-masing. Di **Lihat soal**, tim bisa membuka audio atau bacaan,
melihat pembahasan, dan mengganti antara Dengan kunci dan Tampilan peserta. Tombol J dan K memindahkan soal.

**Set latihan** memberi akses ke paket latihan per bagian, misalnya Listening Part C.

Tombol bulan/matahari di kanan atas mengganti mode terang atau gelap, dan Ciutkan menu di bawah sidebar menyempitkan
menu menjadi ikon. Kedua pilihan itu tersimpan di browser masing-masing. File HTML tryout punya tombol tema yang sama.

**Cara kerja bank.** Setiap section dari setiap paket di batch menjadi satu "bentuk", misalnya `Listening 2`. Seed memilih
kombinasi bentuk, dan seed yang sama selalu menghasilkan susunan yang sama selama isi bank tidak berubah. Ganti seed
hanya mengubah kombinasi. Soal baru hanya bertambah kalau bank ditambah. Satu generate paling banyak sejumlah bentuk
tersedikit di section yang dipilih, supaya soal antarpaket tidak berulang. Batch berlabel, seperti `part-c`, tampil sebagai
set latihan dan tidak ikut kombinasi.

**Tampilan.** Website dan file HTML tryout memakai gaya yang sama. Tata letaknya mengikuti SKD Generator: sidebar atau
bilah atas berlogo, panel putih, huruf jawaban berbentuk kotak, serta font Manrope dan DM Sans. Warnanya dari logo
TOEFL Academy. Di mode terang, navy `#262364` dipakai untuk tombol dan judul. Di mode gelap, latarnya navy sangat gelap,
tombolnya navy yang dicerahkan (`#5753D1`), dan judulnya putih kebiruan. Merah `#ED2B2D` menjadi aksen di kedua mode.
Logo dan font ada di `toefl_gen/assets` (`branding.py`) dan disematkan saat build, jadi halaman tidak memuat apa pun
dari luar dan file tryout tetap utuh tanpa internet. Untuk mengganti logo, timpa `assets/logo.png` dan
`assets/logo-mark.png`, lalu bangun ulang website dan file tryout.

**Menambah bank.** Buat batch baru, lalu sertakan folder batch-nya saat membangun website. Structure bisa ditambah tanpa
biaya API dengan `generate --sections structure`. Reading dan Listening memakai Claude API.

Isi website dienkripsi dengan kata sandi, jadi aman ditaruh di host statis mana pun, termasuk yang bisa dibuka publik.

1. Isi `SITUS_PASSWORD` di `.env`, minimal 6 karakter. Sandi pendek seperti 6 angka hanya menahan pengunjung biasa: file terenkripsi bisa
   diunduh siapa saja yang tahu alamatnya lalu ditebak di komputer sendiri. Pakai sandi panjang kalau kunci jawaban harus benar-benar aman.
2. Bangun website ke `output/situs`. `--batch` diulang untuk setiap batch di bank. Setelah selesai, perintah ini langsung
   menjalankan pemeriksaan sebelum deploy:

```bash
.venv\Scripts\python -m toefl_gen site --batch output/tryout-3/seed-2028 --batch output/tryout-10/seed-2030
```

Batch tryout terakhir di daftar `--batch` menjadi Hasil paket bawaan. Set latihan Part C (`output/part-c-120/part-c-2029`)
sengaja tidak dimasukkan agar website tetap di bawah batas unggah Vercel Hobby (100 MB); tambahkan `--batch`-nya
kalau memakai Vercel Pro.

3. Coba di komputer sendiri. Halaman harus dibuka lewat server, bukan dengan klik dua kali:

```bash
.venv\Scripts\python -m http.server 8000 --directory output/situs
```

4. Commit dan push, lalu Vercel deploy otomatis (lihat Deploy ke Vercel di bawah). Alamatnya harus `https`, karena browser hanya membuka enkripsi lewat `https` atau
   `localhost`. Vercel selalu memakai `https`.

Untuk melihat website di komputer sendiri tanpa kata sandi, tambahkan `--tanpa-sandi`. Hasilnya masuk ke folder
terpisah, `output/situs-lokal`:

```bash
.venv\Scripts\python -m toefl_gen site --batch output/tryout-3/seed-2028 --tanpa-sandi
```

Versi ini tidak terenkripsi, memuat kunci jawaban, dan menampilkan peringatan di bagian atas halaman. Jangan diunggah ke
internet. Ada dua pengaman. Foldernya berisi `.vercelignore` yang mengabaikan semua file, dan `--tanpa-sandi` menolak
menulis ke folder yang sudah disiapkan untuk Vercel (ada `vercel.json` atau `.vercel`).

Setiap kali ada batch baru atau kata sandi berubah, bangun ulang dan deploy ulang. Satu kata sandi berlaku untuk semua
orang, jadi kalau ada anggota yang keluar dari tim, kata sandinya perlu diganti.

### Deploy ke Vercel

Website di-deploy dari GitHub, sama seperti SKD Generator. Folder `output/situs` (versi terenkripsi) ikut masuk repo,
sedangkan isi `output/` lainnya tetap diabaikan `.gitignore`, termasuk batch, kunci jawaban, Word, audio, file tryout,
dan versi tanpa sandi. Vercel cukup menyajikan folder itu apa adanya, tanpa build command dan tanpa environment variable.
Kata sandi tidak pernah dikirim ke GitHub maupun Vercel.

**Paket Vercel.** Menurut ketentuan layanan Vercel (bagian 4), paket gratis Hobby hanya untuk pemakaian pribadi atau
non-komersial. Website ini alat kerja tim, jadi sebaiknya pakai tim Vercel kantor dengan paket Pro. Bank sekarang
memakai 44 MB: Listening sekitar 6 MB per bentuk, set latihan Part C 120 soal sekitar 23 MB, Structure dan Reading kecil.

**Repo sebaiknya private.** Isi `output/situs` terenkripsi, tetapi di repo publik siapa pun bisa mengunduhnya lalu
mencoba menebak kata sandi tanpa batas. Jadikan repo private di GitHub (Settings, Danger Zone, Change visibility).

**Membuat proyek Vercel (sekali saja).**

1. Add New, lalu Project, lalu impor repo `Toefl-Generator`.
2. Root Directory: klik Edit, pilih `output/situs`.
3. Framework Preset: Other. Build Command, Output Directory, dan Install Command dibiarkan kosong.
4. Deploy. Buka alamatnya, lalu masukkan kata sandi tim.

Root Directory harus `output/situs`. Kalau dibiarkan di root repo, Vercel menemukan `requirements.txt`, mengira repo ini
aplikasi server Python, dan build gagal dengan pesan `No python entrypoint found`.

**Setiap ada batch baru atau kata sandi berubah:** bangun ulang dengan perintah `site` (pemeriksaan `cek-situs` langsung
berjalan), lalu commit dan push. Vercel deploy otomatis. Build ulang dengan kata sandi yang sama memakai salt lama dan
nama file yang diturunkan dari isinya, jadi file yang tidak berubah tetap sama persis dan repo hanya bertambah sebesar
file yang baru. Kalau kata sandi diganti, semua file berubah sekali.

```bash
.venv/Scripts/python -m toefl_gen cek-situs
```

`cek-situs` memakai `SITUS_PASSWORD` dari `.env` untuk membuka setiap file. Pemeriksaan gagal kalau folder berisi versi
tanpa sandi, kata sandi tidak cocok dengan build, ada file lain yang ikut terbawa (misalnya Word yang tidak sengaja
disalin), ada file yang dirujuk tapi hilang atau tidak terenkripsi, atau ukurannya melewati batas Pro. Commit hanya
kalau hasilnya "Siap di-deploy".

**Yang dibuat otomatis.** Build terenkripsi menulis `output/situs/vercel.json` berisi header `noindex`, `no-referrer`,
`nosniff`, larangan dibingkai situs lain, dan cache panjang untuk `files/`. Proteksi bawaan Vercel tidak diperlukan,
karena gerbang kata sandinya sudah ada di halaman.

**Tanpa GitHub.** Folder yang sama juga bisa diunggah lewat Vercel CLI: `npx vercel login`, lalu
`npx vercel deploy --prod --cwd output/situs`.

## Set latihan Listening Part C

Untuk membuat Part C saja, tanpa paket utuh:

```bash
.venv\Scripts\python -m toefl_gen part-c --seed 2029 --soal 120 --simulate
```

Jumlah soal harus kelipatan 4, karena setiap kuliah berisi 4 soal, dan nomornya mulai dari 1. Hasilnya ada di
`output/part-c-<seed>/`, dengan susunan yang sama seperti paket biasa. Audio menyebut nomor soal, misalnya
"Questions 1 through 4". Kalau ada batch lain yang masih berjalan dan belum tercatat di registri, tambahkan
`--hindari SEED:PAKET` supaya topiknya tidak sama, dan `--no-register` supaya catatan registrinya tidak saling menimpa.

## File HTML per tryout

```bash
.venv\Scripts\python -m toefl_gen review-html --batch output/seed-2026 --paket 1
```

Hasilnya satu file `QC_P1.html` di folder batch, atau di lokasi pilihan lewat `--out`. Isinya soal, audio, Word, dan
Excel satu paket, sekitar 9 MB. File ini bisa dibuka tanpa internet dengan klik dua kali.

- **Mode Tim Input:** unduh paket lengkap, semua audio, Word, Excel, atau satu mp3. Ada juga daftar kerja audio dengan
  pemutar, centang "sudah diinput", dan saringan.
- **Mode Peserta:** mengerjakan per section dengan timer, audio, tandai ragu, lalu melihat skor mentah,
  kunci, dan pembahasan.
- **Mode Peninjau:** semua soal dengan kunci, pembahasan, dan jawaban simulasi. Tiap soal bisa diberi status,
  kategori masalah, dan catatan, lalu diunduh sebagai CSV atau JSON. Catatan beberapa peninjau digabung lewat
  Impor catatan JSON.
- Jawaban dan catatan tersimpan di browser masing-masing peninjau, bukan di dalam file. Jangan membuka file
  ini dari folder yang berbeda-beda kalau catatannya belum diunduh, karena browser bisa menganggapnya file lain.
- File ini memuat kunci jawaban, jadi hanya untuk tim peninjau, bukan untuk peserta sungguhan.

## Membuat soal tanpa Claude API (antrean)

Kalau saldo API tidak cukup, isi Listening dan Reading bisa ditulis oleh Claude di aplikasi Claude Code. Dengan
`--antrean`, setiap permintaan ke Claude disimpan sebagai file di `<antrean>/permintaan/` (berisi system, prompt, dan
schema JSON). Jawabannya ditulis ke `<antrean>/jawaban/<kunci>.json`. Jalankan perintah yang sama lagi: jawaban
divalidasi dengan aturan yang sama seperti hasil API. Jawaban yang gagal validasi memunculkan permintaan perbaikan
berisi daftar masalahnya.

```bash
.venv/Scripts/python -m toefl_gen generate --seed 2030 --paket 10 --sections listening,reading --antrean output/tryout-10/antrean --nomor 1 --out output/tryout-10
```

`--nomor` memproses satu paket saja, jadi setiap paket bisa dikerjakan terpisah, misalnya oleh satu subagen per
paket. Setelah semua paket selesai, jalankan tanpa `--nomor` untuk membuat audio, Word, Excel, dan ZIP, lalu
mendaftarkan batch ke registri. Biaya API-nya 0, dan model tercatat sebagai "Claude Code (tanpa API)".

**Structure dari bank.** Kalau frame Structure tidak cukup untuk bentuk baru, isi Structure sebuah batch dengan
bentuk Structure dari batch bank yang belum pernah dipakai di tryout. Bentuknya dipakai berurutan:

```bash
.venv/Scripts/python -m toefl_gen gabung-structure --batch output/tryout-10/seed-2030 --dari output/bank/seed-3001 --dari output/bank/seed-3002
```

**Audio Listening Part B dan C.** Bawaannya `audio_mode: first`: setiap soal punya file sendiri. Soal pertama tiap
kelompok (misalnya `P1_L_B_031.mp3`) berisi petunjuk bagian (hanya di kelompok pertama Part B dan Part C), instruksi
"Questions 31 through 34...", percakapan atau kuliah, lalu pertanyaannya. Soal 32, 33, dan 34 hanya berisi
pertanyaannya. Di Word, website, dan file tryout, soal Listening hanya bertuliskan "Listen to the audio carefully.";
pertanyaannya ada di transkrip pembahasan.

`audio_mode: group` masih bisa dipakai untuk satu file per kelompok (`P1_L_B_031-034.mp3`) dengan jeda menjawab
`answer_pause_ms`. Batch lama yang memakai mode itu bisa diubah ke satu file per nomor tanpa mengubah teks soal:

```bash
.venv/Scripts/python -m toefl_gen pisah-audio --batch output/tryout-10/seed-2030
```

## Menyusun ulang tanpa biaya API

Kalau hanya format hasil yang berubah, misalnya format pembahasan, susun ulang batch lama dari cache:

```bash
.venv\Scripts\python -m toefl_gen generate --seed 2026 --sections listening,structure,reading --simulate --cache-only --no-register
```

Teks, opsi, dan alasan tetap dari pembuatan awal, walau prompt sudah berubah. Kalau ada bagian yang belum ada di
cache, perintah ini berhenti dan tidak memanggil API. Teks `Cara cepat` dan kalimat konsep diambil dari file data,
jadi perubahannya langsung ikut.

## Mengecek pustaka famili

```bash
.venv\Scripts\python -m toefl_gen check-library
```

Perintah ini memvalidasi semua frame dan menghitung sisa kapasitas per part dan level.

## Menambah frame

Famili ada di `data/families/structure_we.yaml`. Format penanda:

- **Structure:** satu rumpang `___`, satu `correct`, minimal tiga `distractors` beserta alasannya.
- **Written Expression:** `[teks](m)` untuk bagian benar yang boleh ditandai, `[teks](e:bentuk benar)`
  untuk satu bagian yang salah.
- `{nama}` diisi dari `vars` frame. Usahakan setiap frame punya minimal 6 variasi, supaya satu slot
  bisa terisi di kelima paket.

Setelah mengubah file, jalankan `check-library` dan tes.

## Tes

```bash
.venv\Scripts\python -m pytest -q
```
