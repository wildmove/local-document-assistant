# Local document assistant

Asisten ini mencari kutipan dari dokumen Markdown di komputer sendiri. Contoh bawaan memakai data perpustakaan fiktif. Tanyakan target pengembalian buku tahun 2023, lalu ajukan pertanyaan yang sama untuk 2024. Periksa kode sumber di bawah jawaban untuk melihat pedoman yang dipakai.

## Menjalankan di Windows

Gunakan Windows x64 dengan Python 3.12. Pada pemasangan pertama, buka PowerShell di folder proyek dan jalankan:

    .\setup.ps1

Skrip memasang paket Python, memeriksa SHA-256 unduhan llama.cpp b13494 dan Qwen2.5-1.5B-Instruct Q4_K_M, lalu menyimpan multilingual-e5-small di cache pengguna. Siapkan koneksi internet dan ruang beberapa GB. Jika kebijakan komputer membatasi PowerShell, tinjau perintah di skrip bersama administrator.

Setelah pemasangan, gunakan akun Windows yang sama. Internet boleh diputus. Jalankan demo.cmd dan buat kunci sesi minimal 12 karakter ASCII tanpa spasi. Tunggu sampai Uvicorn siap, lalu buka http://127.0.0.1:18080. Coba kirim pertanyaan tanpa kunci untuk melihat respons 401, lalu masukkan kunci. Tekan Ctrl+C di terminal untuk berhenti.

## Memakai API

Buka PowerShell kedua. Contoh ini meminta kunci tanpa menyimpannya di riwayat perintah.

    $key = Read-Host 'API key' -AsSecureString
    $headers = @{'X-API-Key' = [System.Net.NetworkCredential]::new('', $key).Password}
    $base = 'http://127.0.0.1:18080'
    Invoke-RestMethod "$base/ask" -Method Post -Headers $headers -ContentType 'application/json' -Body '{"question":"Berapa target pengembalian buku?"}'
    Invoke-RestMethod "$base/indicators" -Headers $headers
    Remove-Variable headers,key

POST /ask mengembalikan kutipan, kode sumber dan durasi. POST /generate menerima bentuk input yang sama untuk pertanyaan umum tanpa pencarian dokumen. GET /indicators menghitung nilai dari CSV. Kedua server hanya menerima koneksi lokal. Layanan model di port 18081 memakai kunci terpisah.

## Mengganti koleksi

Salin struktur sample ke folder private yang dikecualikan dari Git. Nama berkas Markdown mengikuti pola KODE_judul.md. Baris pertama adalah judul. Setiap baris isi yang tidak kosong menjadi satu kandidat kutipan. Di config.json, editions memetakan tahun ke kode pedoman dan current memilih tahun bawaan. Dokumen di luar daftar edisi tersedia sepanjang waktu. include_titles menentukan judul yang ikut dicari.

Untuk setiap kode di indikator.csv, isi nama dan sumbernya di metrics. Target konfigurasi mengesampingkan target CSV. Untuk indikator yang belum memiliki rumus capaian, gunakan pending dan scale. Kunci pengiriman menggabungkan batch dan kode indikator. Ubah batch hanya untuk revisi yang memang baru. Modul indicators.py menyediakan contoh pengiriman ke layanan lokal terpisah di port 8099 yang menerima POST /hasil dan Idempotency-Key. Layanan penerima tidak diperlukan untuk demo web.

    $env:ASSISTANT_DATA = 'private'
    .\.venv\Scripts\python.exe server.py

Mulai ulang server setelah mengganti koleksi. Hapus variabel dengan Remove-Item Env:ASSISTANT_DATA untuk kembali ke contoh bawaan.

## Pengujian

Hentikan demo terlebih dahulu. Jalankan tes unit dengan koleksi bawaan.

    .\.venv\Scripts\python.exe -m pytest -q
    .\.venv\Scripts\python.exe evaluate.py

Evaluasi menggunakan model lokal dan pertanyaan di config.json untuk koleksi aktif. Setiap baris berisi pertanyaan, kode sumber yang diharapkan dan potongan jawaban. Gunakan null untuk sumber jika informasi tidak tersedia. Hasil ditulis ulang ke results.json. Baca jawabannya juga karena kecocokan frasa saja belum menjamin ketepatan makna.

## Batas penggunaan

BM25 dan E5 mengurutkan kutipan. Qwen menilai hingga tiga kandidat. Kecocokan kata yang kuat dapat mengesampingkan pilihan model. Ajukan satu pertanyaan per giliran karena sistem hanya memproses kalimat terakhir. Aturan topik menolak pertanyaan identitas dan biaya. Tinjau aturan tersebut di server.py jika cakupan koleksi berubah. Parafrasa bisa ditolak dan kutipan yang memuat istilah serupa bisa salah konteks.

Semua pengguna dengan kunci yang sama memiliki akses ke koleksi yang sama. Batasi akses ke folder runtime dan hasil uji. Jangan gunakan layanan ini sebagai server bersama tanpa mengatur izin akses per pengguna.

## Penggunaan AI

OpenAI Codex digunakan untuk merancang solusi, menghasilkan sebagian besar kode dan dokumentasi, serta menyusun dan menjalankan pengujian. Saat aplikasi berjalan, inferensi dan pencarian dokumen berlangsung di komputer lokal.
