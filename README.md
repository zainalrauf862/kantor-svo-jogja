# Dashboard Kantor Baru SVO Yogyakarta

Situs statis (GitHub Pages) berisi: ringkasan dana, skema iuran DE/JD, status pembayaran per orang,
RAB & pembayaran ke vendor (dokumen SPK/RAB, kwitansi, bukti transfer), pembelian di luar vendor, galeri desain (Render Interior III),
dan progres renovasi.

- Live: https://zainalrauf862.github.io/kantor-svo-jogja/  (publik tanpa password; tidak diindeks mesin pencari lewat meta `noindex` — robots.txt di subfolder Pages tidak dibaca crawler)
- Sumber awal data: "Dashboard Dana Kantor SVO Yogyakarta - 23 Oktober 2026.md",
  "Render Interior III - SVO Yogyakarta 19 Okt 2026.pdf", dan ekspor chat WA grup "PROJECT INTERIOR SVO"
  (kontraktor PT HWG Arsitek) untuk timeline renovasi: ekspor ke-1 s/d laporan 22 Okt 2026,
  ekspor ke-2 (23 Okt – 27 Nov 2026) s/d laporan 27 Nov 2026. Tab RAB Vendor: dokumen yang dikirim ulang
  Mas Heru (HWG) di chat pribadi 8 Des 2026 (ekspor "WhatsApp Chat - Heru wibowo HWG.zip").

## Struktur

| File | Isi |
|---|---|
| `template.html` | Tampilan + logika (HTML/CSS/JS, tanpa library) |
| `data/iuran.json` | Anggota (kewajiban & rinciannya) + **buku pembayaran** (`pembayaran`) |
| `data/desain.json` | Daftar area & gambar render |
| `data/renovasi.json` | Timeline progres (terbaru di atas) + foto |
| `data/rab.json` | Biaya kantor: sewa + kontrak vendor (`kontrak[]`: nilai, dokumen `dok[]`, pembayaran `bayar[]` + bukti TF) |
| `data/belanja.json` | Pembelian di luar vendor (tab Belanja Lain): `item[]` = barang, penjual, nilai, `foto[]`, `dok[]` (invoice), `bayar[]` + bukti TF |
| `dok/` | PDF asli RAB/SPK, kwitansi, invoice (ditautkan dari tab RAB Vendor dan Belanja Lain) |
| `build.py` | Cek konsistensi angka, lalu tulis `index.html` (data ditanam di dalamnya) |
| `alat/foto_progres.py` | Tambah entri progres + ubah foto ke WebP 640/1600 px |
| `alat/rab_dokumen.py` | Contoh skrip: salin PDF ke `dok/`, render tiap halaman PDF + bukti TF ke `img/rab/` |
| `img/desain/`, `img/progres/`, `img/rab/` | Gambar `<nama>-640.webp` dan `<nama>-1600.webp` |

Status (Lunas / Sebagian / Belum bayar), total dibayar, dan sisa **dihitung otomatis** dari
`pembayaran`. Jangan isi kolom dibayar/sisa secara manual.

## Cara update

1. **Pembayaran baru** — tambahkan baris di PALING BAWAH `data/iuran.json` → `pembayaran` (urut tanggal dicatat):
   `{"tanggal": "2026-10-24", "nama": "<nama persis seperti di anggota>", "nominal": 10000000, "keterangan": ""}`
   Ubah juga `posisi_data` ke tanggal terbaru. Dua pembayaran sama persis di hari yang sama → beri keterangan
   berbeda ("Pembayaran ke-1"/"ke-2"). Bayar lebih dari kewajiban → tambah `"lebih_ok": true`.
   Pembayaran berupa barang/jasa langsung (bukan uang ke kas) → `"langsung": true, "langsung_untuk": "..."`
   (muncul sebagai catatan di bawah angka terkumpul).
   **Setiap pembayaran anggota lain juga mengurangi nominal baris `"talangan": true` milik Zainal** (lihat no. 4).
2. **Subsidi kantor diterima** — isi `subsidi_kantor.diterima` (angka, ≤ nominal) dan `status` berupa frasa
   huruf kecil yang pas di kalimat "Subsidi kantor RpX <status>.", mis. "sudah diterima".
   Sejak 8 Des 2026 subsidi = 50% sewa kantor (`persen_sewa: 50`, dicek build.py); `nominal_lama` (Rp275 jt)
   dipakai untuk menjelaskan kenaikan target.
3. **Progres renovasi** — `data/renovasi.json`:
   - `entri` (terbaru di atas): `{"tanggal", "judul", "tahap", "isi"?, "poin": [..]?, "link": "<tab>"?, "foto": [..]}`
   - `kondisi.area[]` (status: selesai / berjalan / persiapan), `berikutnya[]`, `keputusan[]`.
   - Foto: sekali saja `python3 -m venv ~/.venv-svo && ~/.venv-svo/bin/pip install pillow`, lalu
     `~/.venv-svo/bin/python alat/foto_progres.py 2026-10-30 "Judul" foto1.jpg "foto2.jpg=Keterangan" --isi "..." --tahap "Sipil"`
   - Saring foto dari grup kontraktor: JANGAN pasang foto orang tunawisma/ODGJ di gerbang, wajah pekerja close-up,
     plat nomor, label harga, bukti transfer, screenshot chat, atau proyek klien lain. Info harga RAB / fee
     tidak ditampilkan di tab Renovasi (RAB, SPK, kwitansi & bukti TF ke vendor ada di tab RAB Vendor —
     atas permintaan pemilik 8 Des 2026, dipasang apa adanya tanpa sensor).
4. **RAB / pembayaran vendor** — `data/rab.json`: pembayaran baru ke vendor → tambah baris di `kontrak[].bayar`
   (urut tanggal) `{"tanggal", "termin", "nominal", "dari", "bukti": {"f", "ket", "w", "h"}}`; kontrak baru → tambah
   di `kontrak[]`. **`target` di iuran.json harus = `sewa.nominal` + total `nilai` kontrak + total `nilai` di belanja.json**, dan `(sewa + kontrak) − target_lama` harus = (`subsidi_kantor.nominal − nominal_lama`) + total `tambahan_rab` anggota
   + total `kenaikan_grup` anggota
   (kenaikan RAB: ditutup subsidi 50% sewa dan kenaikan iuran G2, sisanya ditanggung Zainal).
   **Aturan pemilik (24 Des 2026): Zainal menalangi dulu.** Baris `"talangan": true` (tepat satu, atas nama
   Zainal) = transfer ke vendor s/d 8 Des 2026 (di luar yang `di_luar_target`) − iuran anggota lain; sewa Rp600 jt tetap baris terpisah. Tiap ada iuran anggota lain,
   nominal baris itu wajib diturunkan. Transfer vendor baru yang ditalangi Zainal = baris Zainal sendiri (`"langsung": true, "langsung_untuk":
   "pembayaran ke vendor HWG"`, contoh 17 Des 2026 Rp300 jt), baris talangan tidak berubah; build.py GAGAL dan menyebutkan angka yang benar kalau belum.
   **Kata "talangan" untuk Zainal tidak ditampilkan di web** (pemilik, 24 Des 2026): kalau pembayarannya melebihi `kewajiban` di data, selisihnya
   otomatis digabung ke kewajibannya di web ("Tambahan pembayaran untuk kantor") dan turun lagi saat iuran anggota lain masuk. `kewajiban` di data tetap angka dasar.
   **Pembelian di luar vendor** (`data/belanja.json`, sejak 24 Des 2026): barang baru = tambah `item[]`, naikkan `target`.
   **Ditalangi Zainal: naikkan `tambahan_belanja` + `kewajiban` Zainal sebesar nilainya; iuran anggota lain TIDAK naik** (pemilik, 24 Des 2026).
   Tiap pembayaran (DP/pelunasan) dicatat di `item[].bayar`
   DAN sebagai baris Zainal di `pembayaran` (`"langsung": true, "langsung_untuk": "pembelian di luar vendor"`, urut tanggal).
   Gambar (foto, halaman invoice, bukti TF) di `img/rab/` berawalan `beli-` / `tf-beli-`; foto dipotong supaya wajah orang tidak tampil.
   SPK Tahap 4 (Rp320.614.879) dipisah atas permintaan pemilik (24 Des 2026): `t4` Fasad Bawah + Percepatan Rp120.614.879 dan
   `t4-coffee` Coffeeshop Rp200.000.000. Coffeeshop diberi `"di_luar_target": true`: tetap tampil di tab RAB Vendor, tapi TIDAK dihitung
   di target dana kantor, total bayar vendor, PPh 23, maupun talangan Zainal. SPK dan bukti transfer Termin 2 dipakai bersama.
   PPh 23 (2%) dicatat per kontrak (`pph23`) tapi di luar target.
   **Sewa kantor** — pembayaran sewa dari anggota dicatat di `sewa.bayar` (`{"tanggal", "termin", "nominal", "dari",
   "tgl_dicatat"?}`) DAN sebagai baris pembayaran di iuran.json (`"langsung": true, "langsung_untuk": "sewa kantor"`).
   Bagian subsidi manajemen (50%) tidak dicatat di `sewa.bayar`, tapi lewat `subsidi_kantor.diterima`.
   8 Des 2026: Zainal bayar 50% sewa Rp600 jt.
5. Jalankan `python3 build.py` (GAGAL kalau nama salah ketik, tanggal bukan YYYY-MM-DD, baris ganda,
   bayar > kewajiban, atau angka tidak konsisten).
6. Commit & push ke `main` → GitHub Pages memperbarui dalam ±1 menit (cache browser ±10 menit).

Kalau ada perubahan kewajiban/anggota (simulasi baru), ubah `anggota` di `data/iuran.json`
(`posisi` persis Komitmen/DE/JD, `grup` G1/G2/-, field opsional: `panggilan`, `tarif_lama`, `luar_struktur`, `catatan`):
`kewajiban = iuran_pribadi + tanggungan + komitmen_budget + tambahan_rab + tambahan_belanja + kenaikan_grup` (tiga terakhir opsional) dan
`tanggungan = staff × tarif_staff + jd_bawah × tarif_jd` — `build.py` mengecek keduanya, dan
total kewajiban + subsidi + pembelian bersama yang belum dibagi harus sama dengan `target`.

**Kenaikan iuran G2 50% (keputusan pemilik, 24 Des 2026):** aturannya di `kenaikan_grup` (iuran.json: grup, persen, tanggal, untuk);
nominal per orang di `anggota[].kenaikan_grup` = 50% × (pribadi + tanggungan + komitmen). Kurnia Arridho (Rio) digenapkan
jadi Rp200 jt (`"kenaikan_genap": true`). Total Rp192 jt mengurangi `tambahan_rab` Zainal; `target` tidak berubah karena kenaikan ini.
Anggota G2 baru wajib diberi `kenaikan_grup` juga (dicek build.py).
