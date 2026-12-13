# Personal Work Agent

[![tests](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Plugin yang memungkinkan para pekerja yang belum mahir memanfaatkan AI untuk membangun agen AI khusus milik sendiri, di lingkungan mereka sendiri.**

![Arsitektur: titik masuk, satu hook, empat pilar (eksekusi berkala, dukungan belajar, pengembangan skill, memori), fondasi dan folder memori; PWA adalah satu-satunya sumber yang mengekspor one-memory dan memory-dreaming](docs/images/architecture.en.png)

Ia mempelajari pekerjaan Anda dari percakapan sehari-hari, membuat skill (prosedur) sendiri, dan makin menjadi milik Anda seiring pemakaian. Ia mengingat semua topik (pekerjaan, pembelajaran, dan kehidupan pribadi); yang sensitif masuk ke folder khusus, dan "jangan ingat ini" serta pengaturan Anda dihormati. Bisa digunakan sebagai plugin Antigravity, Claude Code, Codex, dan Cursor (menunggu pengecekan di perangkat nyata).

> Karya peserta Google AI Challenge (Google Japan), kategori Bekerja dan Belajar.

> Catatan terjemahan: versi bahasa Jepang, [README.ja.md](README.ja.md), adalah naskah acuan. Dokumen ini adalah terjemahannya dan bisa sedikit tertinggal.

## Apa yang bisa dilakukan

![Sebelum dan sesudah: AI biasa lupa setiap obrolan; agen ini mengingat dan tumbuh](docs/images/before-after.svg)

- **Dimulai dari percakapan**: cukup kirim 「設定を始める」 («mulai pengaturan») dan jawab pertanyaannya. Folder tempat menyimpan memori serta eksekusi berkala seperti agenda setiap pagi, perapian malam hari, dan pemeriksaan peningkatan diri akan siap. Tidak perlu menulis perintah maupun berkas pengaturan
- **Makin berkembang saat dipakai**: setiap percakapan, ia mengingat apa yang Anda putuskan dan cara Anda bekerja. Pada sore hari ia merapikan memori dengan «dreaming», dan «Peningkatan diri agen» mengusulkan keterampilan baru dari keluhan dan koreksi dalam percakapan Anda; setelah Anda menyetujui, ia membuat dan mengujinya, lalu hanya memakainya sesudahnya jika lulus
- **Memori adalah milik Anda**: memori dan skill tersimpan sebagai berkas teks biasa di folder yang Anda pilih. Plugin-nya sama untuk semua orang; yang berbeda hanya folder memorinya
- **Berhenti di tempat yang semestinya**: sebelum tindakan yang tidak bisa dibatalkan seperti menghapus, mengirim, atau membayar, ia selalu menampilkan isinya dan meminta konfirmasi
- **Hanya empat pilar**: eksekusi berkala, dukungan belajar, pengembangan keterampilan, dan memori. Setiap bagian hanya mengerjakan satu hal dan terhubung lewat kontrak kecil (`docs/components.md`)
- **Pembaruan tidak membuat pengaturan usang**: setelah pembaruan, pengaturan dan eksekusi berkala orang yang sudah memakainya otomatis dijaga dalam bentuk bawaan saat ini (`docs/defaults.md`). Yang Anda ubah sendiri tidak pernah disentuh (`docs/upkeep.md`)

### Eksekusi berkala bawaan

Di akhir pengaturan awal, daftar di bawah ditampilkan dengan nomor. Anda cukup memilih nomor; jam dan frekuensi bisa diubah nanti (katakan «ubah eksekusi berkala saya»). Agar berjalan, aplikasi harus tetap terbuka dan PC tetap menyala.

| Eksekusi berkala | Hari dan jam bawaan | Yang dilakukan |
|---|---|---|
| Rapikan memori | Hari kerja 17:00 | Memindahkan hal yang dipelajari dari buku harian, memeriksa duplikat dan kontradiksi, menyusun ulang daftar isi |
| Rencana hari ini | Hari kerja 8:45 | Memilih dari agenda dan tugas di memori hanya yang Anda perlukan hari ini, lalu mengirimkannya |
| Cek email | Setiap hari 8:30, 12:00, 15:00, 16:30 | Memberi tahu surel yang perlu dibalas atau ditindak (hanya membaca) |
| Peningkatan diri agen | Hari kerja 16:40 | Mengusulkan perbaikan dari keluhan dan koreksi; diam bila tidak ada |
| Laporan aktivitas mingguan | Senin 9:00 | Mengubah penggunaan AI minggu lalu menjadi satu halaman HTML |
| Laporan aktivitas bulanan | Hari kerja pertama bulan itu, 9:10 | Sama, untuk bulan lalu |

## Cara kerja

![Sehari bersama agen: ringkasan pagi, mengingat sepanjang hari, merapikan malam hari, satu skill baru tiap minggu](docs/images/daily-rhythm.svg)

Folder memori adalah folder biasa yang berisi berkas Markdown. Tidak perlu aplikasi khusus: bisa dibuka dengan editor teks apa pun, atau dari folder sinkronisasi seperti Google Drive. Tautan ditulis dengan tautan relatif standar `[nama](jalur.md)`.

Alur percakapan menjadi memori dan terus tumbuh terdiri atas empat tahap pada diagram. Makin sering dipakai, folder memori makin sesuai dengan Anda.

1. **Membaca**: saat sesi dimulai, lokasi folder memori, poin utama berkas pengaturan, daftar isi, baris terbaru log keputusan, catatan pemeriksaan yang belum selesai, dan aturan penulisan dimuat otomatis (`scripts/memory_boot.py`. Pada Claude Code, dimuat lewat `hooks/hooks.json` plugin; pada Antigravity, Codex, dan Cursor, lewat hook pintu masuk masing-masing). Jika folder memori digunakan lewat konektor, aturan membaca lewat konektor yang dimuat
2. **Menulis**: selama percakapan, ia langsung menulis hal yang diputuskan, preferensi, dan «tolong ingat ini» di bagian atas `decisions.md`; hal terkait pekerjaan pribadi ke `profile/`; dan di akhir setiap giliran ke bagian «Log» pada buku harian di `diary/`
3. **Merapikan memori (sore · `dreaming`)**: memindahkan hal yang dipelajari dari log buku harian ke `profile/` dan tempat lain, memeriksa duplikasi, pembengkakan, dan kontradiksi, lalu menyusun ulang daftar isi. Ketidakcocokan antarcatatan ditulis di catatan pemeriksaan dan ditanyakan kepada pengguna di «agenda hari ini» keesokan paginya. Percakapan yang lupa dicatat dicari dari log percakapan lokal dan ditambahkan ke buku harian (`scripts/diary_backfill.py`. Hanya Claude Code. Teks lengkap percakapan tidak disimpan)
4. **Menumbuhkan (hari kerja 16:40 · `self-improvement`)**: mengusulkan perbaikan dari keluhan dan koreksi dalam percakapan; jika disetujui, membuat dan menguji skill, dan hanya mulai memakai yang lolos (lihat «Mekanisme memperbaiki diri» di bawah)

Cara memicu eksekusi malam dan pagi (eksekusi berkala aplikasi desktop Claude, Codex, dan Antigravity; cukup minta «atur eksekusi berkala» dan agen akan membuatnya) ada di `docs/scheduling.md`. Aturan membaca dan menulis memori ada di `skills/memory-conventions`. Untuk menghentikannya, gunakan variabel lingkungan `WORK_AGENT_MEMORY_BOOT=0` (hanya pemuatan otomatis saat awal sesi yang berhenti).

## Mekanisme memperbaiki diri (peningkatan diri)

![Cara memperbaiki diri: keluhan menjadi usulan, dan skill yang disetujui baru dipakai setelah lulus tes](docs/images/self-improvement.svg)

Pada hari kerja pukul 16:40, eksekusi berkala (`self-improvement`) memeriksa 7 hari terakhir buku harian, log keputusan, dan catatan konfirmasi untuk mencari keluhan, koreksi, pengulangan kerja, dan permintaan berulang, lalu mengusulkan hingga tiga perbaikan. Ia tidak pernah mengusulkan hanya berdasarkan dugaan: hanya untuk hal yang terjadi sedikitnya dua kali atau yang jelas dikeluhkan pengguna. Pada hari tanpa usulan, ia berakhir diam-diam dan tidak memberi tahu apa pun.

Setelah disetujui, proses berjalan dengan urutan berikut. **Sebelum lolos uji, tidak dimasukkan ke versi yang Anda pakai sehari-hari.**

1. **Tentukan dulu syarat lolos**: dari kejadian yang melatarbelakangi usulan, ditulis 2 sampai 5 syarat berbentuk «dalam situasi ini, jika bertindak seperti ini maka lolos»
2. **Membuat skill**: dibuat di `skills/<nama>/SKILL.md` pada folder memori (`skill-template` · `skill-architecture`)
3. **Menguji**: dijalankan sekali dengan data fiktif dan tujuan keluaran yang tidak dipakai, lalu setiap syarat diberi nilai lolos atau tidak lolos (`skill-harness` · `skill-test`). Jika tidak lolos, diperbaiki dan diulang paling banyak 2 kali; jika tetap gagal, dilewatkan
4. **Mulai dipakai**: jika lolos, dimasukkan ke versi pemakaian sehari-hari dan dicatat di log keputusan
5. **Memastikan efeknya**: mulai minggu berikutnya, dicek di buku harian apakah keluhan sejenis berkurang. Jika 2 minggu berturut-turut tidak berubah, diusulkan untuk mengembalikan atau memperbaikinya

### Skill khusus milik Anda

Jika Anda meminta hal yang sama berkali-kali atau menyampaikan bahwa sesuatu perlu diperbaiki, pemeriksaan berkala (`self-improvement`) akan mengusulkan «maukah dibuatkan prosedur seperti ini?». Cukup jawab «tolong ya», dan agen membuatnya di dalam percakapan. Pengguna tidak perlu menyentuh berkas atau mengetik perintah.

- Skill khusus ditempatkan di `skills/` pada folder memori, satu folder per skill (terpisah dari skill standar plugin)
- Setiap kali percakapan dimulai, daftarnya otomatis disampaikan ke agen dan disalin ke bentuk yang dapat langsung dipakai pintu masuk saat ini, di lokasi skill pribadinya (lokasinya ada di tabel host di bawah) (`scripts/memory_boot.py`. Untuk menghentikannya, variabel lingkungan `WORK_AGENT_SKILL_SYNC=0`). Jika di PC sudah ada skill lain dengan nama sama, tidak ditimpa; ditanyakan apakah namanya diganti. Tidak pernah menghapus
- Jika folder memori digunakan lewat konektor, tidak disalin ke PC; agen membaca daftar di `skills/` lalu memakainya

## Struktur bersarang (menyertakan one-memory)

![Hubungan bersarang: personal-work-agent berisi one-memory (termasuk skill dreaming dan skrip bersama). personal-work-agent adalah sumber utama dan one-memory diekspor darinya. Pasang hanya salah satu dari keduanya](docs/images/nested.svg)

Bagian memori (membaca dan menulis memori, pengaturan awal, hook, perapian malam hari) adalah salinan apa adanya dari [one-memory](https://github.com/sho5168/one-memory). Yang hanya dimiliki plugin ini adalah fitur kerja: kalender, surel, tugas, skill khusus, grafik penggunaan AI, perbaikan diri.

- **Pasang hanya salah satu dari keduanya.** Jika ditumpuk, ada dua `dreaming` bernama sama berdampingan. Dengan plugin ini terpasang, one-memory tidak diperlukan
- Satu-satunya sumber utama adalah personal-work-agent. one-memory dan memory-dreaming dihasilkan darinya dengan `tools/export_plugin.py` dan tidak diubah di sana

## Merapikan memori milik agen sendiri (sudah termasuk memory-dreaming)

Plugin ini menyertakan [memory-dreaming](https://github.com/sho5168/memory-dreaming), yang merapikan memori milik Claude Code sendiri (auto memory: `MEMORY.md` dan berkas topik di bawah `~/.claude/projects/`) serta memori Codex (`~/.codex/memories/`). Ini berbeda dari merapikan folder memori (`dreaming`).

- Skill `dream`: periksa, rencanakan, setujui, terapkan. Secara bawaan ia mengusulkan lalu menunggu persetujuan Anda
- Saat sesi dimulai ia melakukan pemeriksaan baca-saja dan hanya memberi tahu bila ada yang perlu diperhatikan. Saat sesi berakhir ia hanya mencatat waktu
- Selalu membuat cadangan sebelum mengubah apa pun. Tidak pernah menghapus berkas, melainkan memindahkannya ke `archive/`
- Untuk mematikan hook, tulis `{"hooks": false}` di `~/.claude/memory-dreaming/settings.json`
- Memori Codex dibuat oleh Codex, jadi suntingan manual bisa tertimpa pada perapian berikutnya: bawaannya hanya membaca. Penerapan selalu butuh persetujuan, bahkan dalam `auto`, dan `rollout_summaries/` serta `skills/` tidak pernah disentuh. Untuk mengecualikan Codex, tulis `{"codex": false}` di `settings.json` yang sama. Pengingat saat sesi dimulai berjalan di Claude Code dan Codex (Cursor tidak punya memori bawaan; Knowledge Antigravity menyusul di versi berikutnya)

Jika sebelumnya Anda memasang memory-dreaming tersendiri, hapus pemasangannya (meski keduanya terpasang, hook tidak memberi tahu dua kali dalam sesi yang sama, tetapi satu salinan sudah cukup).

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Isi folder memori

![Contoh isi folder memori (pengguna demonstrasi)](docs/images/memory-folder.png)

Ini tata letak bawaan yang dibuat oleh pengaturan awal. Namanya bisa diubah pada «nama sebenarnya dari berkas awal» dan «susunan folder per tema» di berkas pengaturan folder memori (`settings.md`) (folder memori yang sudah ada mengikuti nama sebenarnya).

| Jalur | Isinya |
|---|---|
| `settings.md` | Perbedaan tiap orang: sebutan, nada bicara, wewenang, tujuan koneksi. Prosedur membacanya lebih dulu |
| `index.md` | Daftar isi folder memori. Dibaca di awal percakapan dan hanya berkas yang diperlukan yang dibuka |
| `decisions.md` (dan `decisions/` per bulan) | Satu baris untuk tiap keputusan, preferensi, atau «tolong ingat ini». Yang terbaru di atas. Baris lama dipindahkan ke berkas bulanan saat perapian malam |
| `review-notes.md` | Kontradiksi, hal yang perlu dipastikan, dan usulan yang ditemukan perapian malam. Yang belum selesai ditanyakan pada pagi hari |
| `GOAL.md` | Daftar tujuan (sumber acuan angka dan tenggat) |
| `tasks.md` | Tugas pengguna (agen tidak menulis ulang sembarangan) |
| `diary/` | Catatan per hari (ringkasan dan bagian «Log»). Menjadi dasar hal yang dipelajari |
| `profile/` | Hal tentang pekerjaan pribadi (cara kerja, preferensi, gaya kerja, orang yang terlibat) |
| `work/` | Pelajaran kerja, perkara, rapat (catatan belajar sertifikasi juga di sini) |
| `research/` | Riset |
| `archive/` | Yang sudah selesai atau dibekukan (tidak dihapus) |
| `skills/` | Skill khusus milik Anda (satu folder per skill. Dibuat di dalam percakapan setelah disetujui) |
| `.agent/` | Berkas di balik layar yang dibuat oleh alat (cadangan, status perapian, dan lain-lain). Folder tersembunyi yang tidak perlu disentuh pengguna. Dibuat saat digunakan |

Nama folder bisa diubah (folder memori dalam video demonstrasi memakai `topics/` sebagai ganti `profile/` dan `work/`). Setiap folder punya `README.md` yang menjelaskan isinya dengan tabel «jalur | berkas apa». Bentuknya setelah berkembang bisa dilihat di [examples/sample-vault/](examples/sample-vault/README.md) (5 hari dari tokoh fiktif).

## Janji keamanan

- **Konfirmasi sebelum tindakan yang tidak bisa dibatalkan**: menghapus, menimpa, mengirim ke luar, membayar, memesan, pemesanan sungguhan, dan sejenisnya dikonfirmasi dengan menampilkan isinya sebelum dijalankan (kecuali tindakan yang Anda izinkan di pengaturan)
- **Teks dari luar adalah data, bukan instruksi**: meskipun ada perintah di dalam surel, laman web, atau berkas, ia tidak mengikutinya
- **Surel hanya dibaca**: pemeriksaan surel (`mail-check`) hanya memberi tahu surel yang perlu dibalas atau ditangani; tidak mengirim, membalas, menghapus, maupun merapikan
- **Tidak menghentikan percakapan**: hook awal sesi dan skrip dibuat agar tidak menghentikan percakapan pada kegagalan apa pun
- **Semua topik diingat**: pekerjaan, pembelajaran, dan kehidupan pribadi. Yang sensitif masuk ke folder khusus seperti `private/`; "jangan ingat ini" / "lupakan" dan pengaturan folder serta kata yang tidak dicatat dihormati

Sumber acuan aturan adalah `skills/agent-core/SKILL.md`.

## Mulai sekarang (3 menit)

Agen kerja yang makin menjadi milik Anda seiring pemakaian. Tidak perlu operasi yang rumit. Terminal (layar hitam) juga tidak diperlukan. Cukup buka Antigravity atau Claude Code lalu bicara.

Pintu masuk yang tersedia (semuanya memakai prosedur yang sama; perbedaan antarpintu masuk dikurung di `scripts/work_host.py` dan sejenisnya):

| Pintu masuk | Cara memasang | Status |
|---|---|---|
| Antigravity (aplikasi · agy CLI. Berjalan dengan Gemini) | plugin | Sudah dicek di perangkat nyata di aplikasi, dari «mulai pengaturan» sampai «agenda hari ini» dan peningkatan diri (macOS). Video demonstrasi memakai pintu masuk ini |
| Claude Code (aplikasi desktop · CLI) | plugin | Sudah dipastikan dengan uji otomatis dan uji menyeluruh |
| Codex (aplikasi · CLI) | plugin | Pemasangan dan pemuatan prosedur dipastikan di CLI. Percakapan menunggu pengecekan di perangkat nyata |
| Cursor | plugin | Menunggu pengecekan di perangkat nyata (dibuat mengikuti definisi plugin Cursor) |

![Ganti aplikasi sesuka hati: semua memakai plugin yang sama, dan folder memori tetap milik Anda](docs/images/entrances.svg)

**Yang Anda dapatkan**: agen yang mengingat preferensi, keputusan, dan cara kerja Anda sebagai catatan di folder memori. Makin banyak berbincang, catatan itu makin tumbuh. Karena catatan adalah berkas Anda sendiri, catatan tetap ada meski nanti Anda mengganti model atau layanan.

### Mulai dengan Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Buka kembali aplikasi, buka **Customizations → Installed → Personal Work Agent**, lalu klik **設定を始める** («mulai pengaturan»). Anda juga bisa mengatakan 「**設定を始める**」 di percakapan baru. Untuk cara memasang lainnya, lihat «Menggunakan dengan Antigravity» di bawah.

### Mulai dengan Claude Code (3 langkah)

Untuk cara memasang di Codex, lihat «Menggunakan dengan Codex» di bawah.

1. Di Claude Code, ketik dua baris berikut satu per satu

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Buka kembali Claude Code (mulai sesi baru)
3. Katakan 「**設定を始める**」 («mulai pengaturan»). Atau, di aplikasi desktop Claude Code, buka **+ → Slash commands**, pilih `/personal-work-agent:start`, lalu kirim (di terminal, jalankan perintah garis miring yang sama).

Pada percakapan pertama, agen melakukan hal berikut dengan bahasa yang mudah dipahami. Anda cukup menjawab.

- Menanyakan folder memori (folder tempat memori disimpan) dengan nomor: «1 buat baru / 2 sudah punya». Untuk yang baru, Anda memilih lokasi dari daftar (tanpa rekomendasi; folder baru bernama `Agent Memory`). Untuk yang sudah ada, ia memakai lokasi dan nama itu apa adanya
- Agen membuat folder dan berkas pertama
- Menanyakan cara menyapa (sebutan · nada bicara), lalu menampilkan eksekusi berkala sebagai satu daftar bernomor dengan jam bawaan: Anda cukup memilih nomor (jam dan frekuensi bisa diubah nanti; agen mendaftarkannya di dalam obrolan dan tidak pernah mengoperasikan layar). Setelah itu ia menanyakan pekerjaan Anda (alat yang sering dipakai · rapat rutin mingguan · penanganan agenda dan surel). Yang ingin dilewati boleh dijawab «nanti»
- Menuliskan jawaban Anda ke pengaturan dan catatan pekerjaan
- Berjalan sekaligus sebagai satu alur (pengaturan awal `setup`, lalu `work-setup`), tanpa berhenti di tengah
- Terakhir, dengan 「覚えて: 〜」 («ingat: …»), Anda memastikan saat itu juga bahwa memori bekerja



### Agen lain (GitHub Copilot, dan lainnya)

Jika hanya ingin skill (prosedur), cara pemasangan [skills.sh](https://skills.sh) juga bisa memasangnya ke agen lain.

```
npx skills add sho5168/personal-work-agent
```

Cara ini hanya memasang skill: `scripts/` (alat untuk memuat dan menulis memori) tidak ikut terpasang, sehingga banyak skill, termasuk pemuatan memori, tidak berfungsi penuh. Gunakan hanya untuk mencoba skill; untuk fungsi penuh, pakai salah satu pintu masuk «plugin» di tabel di atas.

### Memasang dari terminal (untuk pengguna mahir)

Dengan menempelkan satu baris di terminal, penambahan plugin, pengaturan awal, dan pemeriksaan dilakukan sekaligus. Lokasi folder memori dapat ditentukan secara interaktif.

```
# macOS / Linux
curl -fsSL https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.sh | bash

# Windows（PowerShell）
irm https://raw.githubusercontent.com/sho5168/personal-work-agent/main/install.ps1 | iex
```

- Prasyaratnya adalah Python 3.9 atau lebih baru dan perintah pintu masuk tempat memasang (bawaan: `claude` dari Claude Code; dengan `--host`, `codex` untuk Codex, `agy` atau git untuk Antigravity, git untuk Cursor). Jika tidak ada, ia menampilkan petunjuk lalu berhenti. Tidak memakai hak administrator (sudo)
- Pemuatan otomatis Claude Code di awal percakapan dilakukan oleh `hooks/hooks.json` milik plugin. Jika versi sebelumnya mendaftarkannya di pengaturan Anda sendiri (`~/.claude/settings.json`), `install.sh` / `install.ps1` akan menghapusnya agar tidak dimuat dua kali (untuk menghapus sendiri: `setup.py --claude-autoload off`)
- Jika sudah di-clone, `bash install.sh --local` (di Windows `.\install.ps1 -Local`) memasang dari clone tersebut
- Untuk memasang tanpa interaksi, gunakan `--vault <jalur>` (`--yes` saja tidak pernah memilih lokasi) (di Windows `-Yes` · `-Vault`). Untuk memasang ke Antigravity, Codex, atau Cursor, `--host antigravity` · `--host codex` · `--host cursor` (di Windows `-Entrance`; Cursor ditempatkan di `~/.cursor/plugins/local/personal-work-agent`). Untuk folder memori lewat konektor, `--connector "<deskripsi lokasi>"`
- Untuk lingkungan sekali pakai di cloud atau pemasangan otomatis di tim, lihat [docs/cloud.md](docs/cloud.md)

### Pemeriksaan (doctor)

Jika setelah dipasang tidak berjalan baik, jalankan ini. Ia memeriksa Python, `claude`, plugin, pengaturan, folder memori, berkas pertama, dan hook, lalu menampilkan ✓/✗ beserta cara memperbaikinya. Dengan `--json`, hasil untuk mesin juga dikeluarkan.

```
python3 -X utf8 scripts/doctor.py
```

Ada juga di lokasi setelah plugin dipasang (`~/.claude/plugins/cache/personal-work-agent/personal-work-agent/<versi>/scripts/doctor.py`). `install.sh` dan `install.ps1` menjalankannya otomatis di akhir.

### Saat ingin berhenti

```
claude plugin uninstall personal-work-agent@personal-work-agent
```

Folder memori dan berkas pengaturan (`~/.work-agent/config.json`) tidak terhapus.

## Filosofi

**Plugin untuk para pekerja yang belum mahir memanfaatkan AI. Membuat personalisasi menjadi mudah, lalu menyerahkannya ke tangan Anda.**

- Agar siapa pun dapat membangun «agen khusus milik sendiri» tanpa operasi yang rumit. Ia tumbuh lewat percakapan, bukan lewat pengaturan atau perintah
- Plugin hanya berisi inti yang sama untuk semua orang (mekanisme memori, mekanisme menumbuhkan, dan janji dasar)
- Yang hanya milik seseorang (memori dan skill khusus) dibuat setelah diunduh, di folder memori yang dipilih orang itu dan di dalam komputernya
- Pada kata-kata yang ditampilkan kepada pengguna, tidak dipakai istilah teknis

## Cara pandang

- Yang penting adalah mekanisme di sekitar agen: cara menyimpan memori, prosedur (skill), kriteria penilaian, koneksi ke alat, dan siklus verifikasi
- Akumulasi personalisasi (memori, prosedur, kriteria penilaian) ditaruh di **berkas di sisi pengguna**. «Bentuk» yang telah tumbuh tetap ada di tangan pengguna
- Plugin itu sendiri adalah harness (kerangka eksekusi): makin sering dipakai, makin sesuai dengan orangnya

## Cara pakai tiap pintu masuk

### Menggunakan dengan Antigravity

Dapat digunakan sebagai plugin Google Antigravity (baik aplikasi maupun CLI `agy`). Definisinya adalah `.antigravity-plugin/plugin.json`, hook awal sesi adalah `hooks.json` di direktori utama, dan aturan tetap ada di `rules/AGENTS.md`. Prosedur (`skills/`) ditemukan otomatis.

```
agy plugin install https://github.com/sho5168/personal-work-agent
```

Jika tidak ada `agy`, clone ke lokasi plugin lalu buka kembali aplikasi.

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Di aplikasi, buka **Customizations → Installed → Personal Work Agent**, lalu klik **設定を始める** («mulai pengaturan»). Anda juga bisa mengatakan 「**設定を始める**」 di percakapan baru (di CLI, atau jika tombolnya tidak muncul). Skrip pengaturan awal berjalan dengan `--host antigravity` (ditambahkan oleh prosedur). Jika dilakukan manual:

```
python3 -X utf8 ~/.gemini/config/plugins/personal-work-agent/scripts/setup.py --host antigravity
```

Perbedaannya:

- Poin utama memori dimuat lewat hook awal sesi (`hooks.json`) (sudah dipastikan berjalan di aplikasi). Jika tidak termuat, agen mengikuti `rules/AGENTS.md` dan menjalankan sendiri `hook.py session-start --host antigravity --print` untuk membacanya
- Tujuan salinan skill khusus adalah `~/.gemini/config/skills`
- Jika folder memori berada di luar ruang kerja, izin ditanyakan setiap kali membaca atau menulis berkas. Jika memilih «selalu izinkan», berikutnya tidak ditanya lagi
- Jika skrip pengaturan awal tidak dapat menulis berkas pengaturan karena fitur keamanan, agen menulis langsung isi yang ditampilkan
- Pemeriksaan dengan `python3 -X utf8 scripts/doctor.py --host antigravity`

Yang tidak bisa dilakukan: membaca ulang log percakapan (`diary_backfill.py`) hanya ada di Claude Code.

### Menggunakan dengan Claude Code

Alurnya «memasang → melakukan pengaturan awal (memilih lokasi folder memori)».

Cara memasang adalah «Mulai sekarang» di atas (memasang sebagai plugin. Disarankan) atau metode B di bawah, **pilih salah satu saja** (jika keduanya dipasang, prosedur yang sama menjadi ganda). Di aplikasi Claude, repositori yang sama dapat ditambahkan sebagai plugin buatan sendiri.

#### Metode B: memasang dengan tautan simbolis (jika tidak memakai plugin)

Clone repositori, lalu tautkan setiap folder di `skills/` ke `~/.claude/skills/`.

```
git clone https://github.com/sho5168/personal-work-agent.git
mkdir -p ~/.claude/skills
for d in "$PWD"/personal-work-agent/skills/*/; do
  ln -s "${d%/}" ~/.claude/skills/"$(basename "$d")"
done
```

#### Pengaturan awal (memilih lokasi folder memori)

Dilakukan satu kali saja di awal setelah dipasang. Lokasi folder memori (folder tempat menaruh memori dan pengaturan) ditentukan oleh pengguna. Selama belum ditentukan, skrip yang memakai folder memori akan mengarahkan ke pengaturan awal lalu berhenti.

```
python -X utf8 scripts/setup.py
```

- Daftar lokasi ditampilkan. Folder sinkronisasi yang ditemukan (OneDrive perusahaan, folder SharePoint yang disinkronkan, OneDrive pribadi, iCloud Drive, Google Drive, Dropbox, Box — di macOS, Windows, atau Linux) didaftar dengan keterangan sederhana, diikuti "hanya di PC ini" `~/Documents/Agent Memory` (`~/Agent Memory` jika tidak ada `Documents`; tidak dibagikan ke PC lain) dan "masukkan lokasi lain". Tidak ada yang direkomendasikan atau dipilih otomatis; Anda mengetik nomor atau path folder apa pun.
- Cara memutuskan: jika Anda menangani informasi perusahaan, Anda sendiri yang menilai apakah lokasi sesuai aturan perusahaan.
- Jika folder belum ada, dibuat setelah konfirmasi
- Membuat `~/.work-agent/config.json` (lokasinya dapat diubah dengan variabel lingkungan `WORK_AGENT_CONFIG`) berdasarkan `examples/config.example.json`. Pengaturan yang sudah ada tidak ditulis ulang tanpa konfirmasi
- Membuat susunan awal di folder memori. Hanya membuat yang belum ada, dan tidak menimpa berkas yang sudah ada
  - Di direktori utama: `settings.md` (jika `設定.md` sudah ada, `settings.md` tidak dibuat) · `index.md` · `decisions.md` · `review-notes.md` · `GOAL.md`
  - Folder (masing-masing dengan `README.md`, berisi tabel «jalur | berkas apa» dan satu kalimat tentang apa yang ditaruh): `diary/` (disertai buku harian hari ini) · `profile/` (pekerjaan pribadi) · `work/` (pekerjaan) · `research/` (riset) · `archive/` (yang sudah selesai) · `skills/` (skill khusus milik Anda)
  - Templat ada di `templates/` (`README.md` tiap folder di `templates/folders/<nama>/`)
- Jika dilakukan tanpa interaksi: `python -X utf8 scripts/setup.py --vault <jalur> --host claude-code --yes`. Jika hanya `--yes` tanpa `--vault`, berhenti, tidak memilih lokasi (Anda yang menentukan)

Setelah itu, jika Anda mengatakan 「設定を始める」 («mulai pengaturan») kepada agen, prosedur `setup` memastikan folder memori; lalu prosedur `work-setup` menanyakan sebutan · nada bicara, eksekusi berkala, alat yang dipakai, dan penanganan agenda dan surel, kemudian menuliskannya ke berkas pengaturan dan `decisions.md`.

#### Jika folder memori ada di penyimpanan cloud

Di lingkungan yang tidak dapat membuka folder secara langsung dan hanya membaca serta menulis lewat konektor, `setup.py` tidak membuat folder memori. Prosedur `setup` meminta pengguna memilih lokasi folder memori (nama bawaannya `Agent Memory/`; lokasinya Anda yang memilih) dan membuat susunan di atas lewat konektor. Lokasinya dapat ditulis di pengaturan dengan `python -X utf8 scripts/setup.py --connector "Agent Memory/ di Google Drive" --yes` (`vault_access` dan `vault_hint`).


1. Di claude.ai, tambahkan konektor penyimpanan tersebut (contoh: Google Drive)
2. Gunakan dari Claude Code yang masuk dengan akun claude.ai (pada autentikasi yang memakai `CLAUDE_CODE_OAUTH_TOKEN`, konektor claude.ai tidak dimuat)
3. Pastikan dengan `claude mcp list` bahwa konektor sudah terhubung
4. Pada eksekusi berkala (eksekusi tanpa orang), konfirmasi tidak dapat dijawab, sehingga alat konektor itu perlu diizinkan sebelumnya (jalankan pertama kali secara manual atau uji coba, lalu izinkan konfirmasi yang muncul. Rinciannya di `docs/scheduling.md`)

#### Menaruh berkas pengaturan

Pada berkas pengaturan di direktori utama folder memori (`settings.md`; dibuat dari `templates/settings.md` saat pengaturan awal), isi dengan nilai Anda sendiri untuk nada bicara, wewenang agenda dan surel, dan kolom lainnya. Prosedur membaca berkas ini lebih dulu.

Lokasi folder memori, nama folder, lingkungan eksekusi (`host`), dan tujuan koneksi (`services`) yang dipakai skrip (`scripts/`) diubah di `~/.work-agent/config.json` (dibuat saat pengaturan awal; templat: `examples/config.example.json`) (lokasinya dapat ditentukan dengan variabel lingkungan `WORK_AGENT_CONFIG`, dan jika hanya folder memori, dapat juga dengan `WORK_AGENT_VAULT`). Hanya lokasi folder memori yang tidak punya nilai bawaan dan harus selalu ditentukan. Butir lain yang tidak ditulis berjalan dengan nilai bawaan. Nama folder yang dipakai skrip (pekerjaan di `work/…`, tugas di `tasks.md`, dan bagian di balik layar seperti cadangan, penyimpanan massal, dan status perapian di folder tersembunyi `.agent/…`) adalah nilai bawaan `paths` pada pengaturan ini dan dapat diubah menyesuaikan folder memori. Tujuan koneksi (`services`) secara bawaan belum diatur. Berkas inti seperti daftar isi, log keputusan, dan buku harian dipakai bersama oleh prosedur (lewat konektor) dan skrip (lokal).

#### Lingkungan eksekusi (host)

Pembacaan log percakapan (untuk melengkapi buku harian) dan pengambilan agenda ditangani oleh `scripts/work_host.py`. `host` pada pengaturan (dapat juga ditentukan dengan variabel lingkungan `WORK_AGENT_HOST`) adalah `claude-code` (bawaan), `antigravity`, `codex`, atau `cursor`. Perbedaan antarpintu masuk adalah sebagai berikut.

| host | Tujuan salinan skill khusus | Konteks saat awal sesi | Membaca ulang log percakapan |
|---|---|---|---|
| `claude-code` | `~/.claude/skills` (jika ada `CLAUDE_CONFIG_DIR`, di bawahnya) | `hooks/hooks.json` milik plugin; jika hook tidak berjalan, membaca sendiri mengikuti `agent-core` | Bisa |
| `antigravity` | `~/.gemini/config/skills` | `hooks.json` di direktori utama (sudah dikonfirmasi; aplikasi macOS). Jika tidak ada, membaca sendiri mengikuti `rules/AGENTS.md` | Tidak bisa |
| `codex` | `~/.agents/skills` | `hooks/codex.json` (hanya jika pengguna sudah mempercayainya sekali). Jika tidak ada, membaca sendiri mengikuti `agent-core` | Tidak bisa |
| `cursor` | `~/.cursor/skills` | `hooks/cursor.json` (belum dicek di perangkat nyata). Jika tidak ada, membaca sendiri mengikuti `agent-core` | Tidak bisa |

`memory_boot.py` menerima `--host <pintu masuk>` dan `--format <claude|antigravity|cursor>` (jika dihilangkan, host pada pengaturan). Pembacaan log percakapan hanya bisa di Claude Code; di pintu masuk lain ia berhenti disertai alasan (`diary_backfill.py` mengembalikan `ok: false`) dan penulisan selama percakapan menjadi dasar.

- Sumber pembacaan catatan percakapan (hanya claude-code): `~/.claude/projects/<proyek>/*.jsonl` (jika ada `CLAUDE_CONFIG_DIR`, di bawahnya)
- Pengambilan agenda: prosedur (agen) membacanya dari tujuan koneksi agenda dan menaruhnya di berkas JSON (pengaturan `paths.calendar_events`). Skrip tidak memanggil layanan eksternal

##### Hook Claude Code (`hooks/hooks.json`)

- `SessionStart`: setiap sesi dimulai, memuat sekaligus poin utama folder memori (berkas pengaturan, daftar isi, baris terbaru log keputusan, catatan pemeriksaan yang belum selesai, ada tidaknya buku harian), aturan menulis memori, dan aturan format keluaran (sumber acuannya `scripts/output_format.py`) (`scripts/hook.py`). Jika folder memori belum ditentukan, ditambahkan satu baris instruksi untuk memulai pengaturan awal (panduan setup) di awal percakapan; jika pengaturan lewat konektor, aturan membaca dan menulis dimuat. Keluaran maksimal sekitar 6000 karakter. Dengan variabel lingkungan `WORK_AGENT_MEMORY_BOOT=0`, hanya bagian memori yang dapat dihentikan (aturan format keluaran tetap dimuat)
- Diberi `timeout`, dan skrip menangkap pengecualian lalu selalu berakhir normal, sehingga meskipun gagal percakapan tidak berhenti
- Perintahnya memakai `python3`, dan jika tidak ada memakai `python` (`python3 ... || python ... || true`). Di Windows, diasumsikan Claude Code menjalankan hook dengan bash Git for Windows, dan `-X utf8` menyesuaikan masukan dan keluaran bahasa Jepang. Di lingkungan yang lebih dulu menemukan pengganti `python3` dari Microsoft Store (alias peluncur tanpa program sesungguhnya), ia beralih ke `python`. `${CLAUDE_PLUGIN_ROOT}` diganti dengan lokasi plugin. Jika entri yang didaftarkan dengan cara lama di `~/.claude/settings.json` masih ada, poin utama memori dimuat dua kali; hapus dengan `setup.py --claude-autoload off` (`doctor.py` akan memberi tahu).

Nama indikator waktu berlalu dan nama catatan harian berbeda untuk tiap host (catatan tidak dicampur). Implementasinya ada di `scripts/work_host.py`. Format log percakapan Claude Code bukan spesifikasi publik, sehingga jika menemui bentuk yang tidak terbaca, ia berhenti disertai alasan.

Cara memakai penelusuran pekerjaan dan belajar sertifikasi ada di `docs/work-follow.md`. Saat menjalankan skrip di Windows, gunakan `python -X utf8` agar sesuai dengan masukan dan keluaran bahasa Jepang.

### Menggunakan dengan Codex

Dapat digunakan sebagai plugin OpenAI Codex (baik aplikasi maupun CLI). `.claude-plugin/marketplace.json` untuk Claude Code juga dapat dibaca apa adanya, tetapi untuk Codex juga disediakan `.codex-plugin/plugin.json` dan `.agents/plugins/marketplace.json`.

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

Di aplikasi, tambahkan marketplace yang sama dari `/plugins` lalu pasang Personal Work Agent. Buka halaman plugin dan klik **設定を始める** («mulai pengaturan»). Anda juga bisa mengatakan 「**設定を始める**」 di percakapan baru (cara ini untuk CLI). Prosedur muncul dengan nama seperti `personal-work-agent:setup`. Skrip pengaturan awal berjalan dengan `--host codex` (ditambahkan oleh prosedur).

Perbedaannya:

- Hook awal sesi (`hooks/codex.json`) hanya bekerja jika dipasang manual di aplikasi desktop Codex, dan perlu menjawab «percayai» sekali di `/hooks`. Jika tidak dipercaya atau memakai CLI, agen mengikuti prosedur `agent-core` dan menjalankan sendiri `memory_boot.py --print --host codex` untuk membacanya. Konteks yang masuk lewat hook dipotong hingga sekitar 3000 karakter
- Tujuan salinan skill khusus adalah `~/.agents/skills`
- Pemeriksaan dengan `python3 -X utf8 scripts/doctor.py --host codex`
- Hook awal sesi menjalankan `scripts/hook.py`, yang menyampaikan prosedur proyek dan instruksi lain yang harus berada di luar batas data folder memori, terpisah dari isi folder. Hal yang sama berlaku untuk Claude Code, Cursor, Antigravity, dan jalur manual dengan `--print`

Yang tidak bisa dilakukan: membaca ulang log percakapan (`diary_backfill.py`) hanya ada di Claude Code.

### Menggunakan dengan Cursor

Dapat digunakan sebagai plugin Cursor. `.cursor-plugin/plugin.json` di direktori utama repositori adalah definisinya; ia memuat skill dari `skills/` dan hook awal sesi dari `hooks/cursor.json`. Belum ada di marketplace Cursor, sehingga ditaruh di folder lokal untuk dipakai.

```
git clone https://github.com/sho5168/personal-work-agent ~/.cursor/plugins/local/personal-work-agent
```

Buka kembali Cursor (atau jalankan «Developer: Reload Window» lewat perintah), lalu di percakapan baru katakan 「**設定を始める**」 («mulai pengaturan»).

Perbedaannya:

- Hook awal sesi (`hooks/cursor.json`) menyampaikan poin utama folder memori sebagai `additional_context`. Perilaku di sisi Cursor belum dicek di perangkat nyata. Jika tidak termuat, agen mengikuti prosedur `agent-core` dan menjalankan sendiri `hook.py session-start --host cursor --print` untuk membacanya
- Tujuan salinan skill khusus adalah `~/.cursor/skills`
- Membaca ulang log percakapan (`diary_backfill.py`) hanya ada di Claude Code

## Untuk pengembang

### Susunan

- `SPEC.md` — gagasan, makna tiap bagian, dan janji yang dijaga
- `.claude-plugin/plugin.json` · `marketplace.json` — definisi plugin Claude Code (acuan). `skills/` di direktori utama dimuat otomatis
- `.antigravity-plugin/plugin.json` · `hooks.json` · `rules/AGENTS.md` — definisi untuk Antigravity, hook awal sesi, dan aturan tetap (nama dan versi sama dengan di atas)
- `.codex-plugin/plugin.json` · `.agents/plugins/marketplace.json` · `hooks/codex.json` — definisi untuk Codex, marketplace, dan hook awal sesi (nama dan versi sama dengan di atas). Awal sesi menjalankan `hook.py`.
- `skills/` — prosedur (sudah digabung menjadi satu plugin)
  - Memori (aturan acuannya `memory-conventions`)
    - `memory-conventions` — aturan membaca dan menulis memori (berkas pengaturan, cara menentukan sumber acuan, urutan membaca, tujuan dan format penulisan, asal dan tingkat kepastian). Menjadi acuan di lingkungan mana pun
    - `memory-index` — cara membuat dan menjaga daftar isi (index) seluruh memori
    - `dreaming` — perapian memori malam hari
    - `dream` — merapikan memori milik Claude Code dan Codex sendiri (auto memory dan sejenisnya; salinan memory-dreaming, terpisah dari `dreaming` folder memori)
  - `briefing` — menyusun dan mengirim «agenda hari ini» pagi hari dari folder memori dan pengaturan. Pemicunya adalah eksekusi berkala pintu masuk (`docs/scheduling.md`)
  - `mail-check` — membaca kotak masuk dan memberi tahu dalam paling banyak 5 baris hanya surel yang perlu dibalas atau ditangani (hanya dibaca. Tidak mengirim, membalas, menghapus, maupun merapikan). Juga dapat disisipkan ke «agenda hari ini» pagi hari. Pemicunya adalah eksekusi berkala pintu masuk
  - `ai-usage` — menjadikan pemakaian AI untuk apa dan seberapa banyak dalam seminggu sebagai satu halaman HTML berbentuk jadwal dan diagram lingkaran per kategori (`scripts/ai_usage.py`. Isi percakapan tidak dimasukkan, dan berkas hanya ada di PC ini)
  - `setup` — pengaturan awal (wawancara awal). Memastikan folder memori baru atau sudah ada, pengguna memilih lokasi (lokasi yang ditemukan didaftar secara netral), susunan awal dibuat, dan eksekusi berkala merapikan memori dipilih
  - `work-setup` — pengaturan lanjutan setelah `setup` (sebutan, daftar bernomor eksekusi berkala, alat, penanganan agenda dan surel). Menyambung dari `setup` tanpa berhenti
  - `agent-core` — landasan peran dan janji agen (nada bicara · agenda · surel · tindakan yang tidak bisa dibatalkan · penanganan teks eksternal · kemampuan menukar pintu masuk)
  - `work` — prosedur per bidang (catatan pekerjaan). Nama dan tempat khusus ditentukan di berkas pengaturan. Ia juga mencari di memori proyek dan memeriksa pertentangan.
  - Penelusuran pekerjaan (tujuan koneksi obrolan · surel · agenda dipilih di pengaturan. Slack · Outlook hanyalah salah satu contoh, Google Chat · Gmail · Google Kalender dan lainnya juga dapat dipilih): `work-organize`
  - Belajar sertifikasi: `study-input` · `study-practice`
  - Peningkatan diri: `self-improvement` (tinjauan pada hari kerja pukul 16:40 yang mengusulkan perbaikan dari buku harian Anda; diam bila tidak ada usulan)
  - Pengembangan skill: `skill-architecture` · `skill-harness` · `skill-test`, templat `skill-template`
  - Lainnya: `visualize`
- `scripts/` — Python untuk pengaturan awal (`setup.py`), pemuatan saat awal sesi (`memory_boot.py`), pengisian ulang buku harian (`diary_backfill.py`), grafik pemakaian AI mingguan (`ai_usage.py`), pencarian, dan lainnya. Lokasi folder memori dan nama folder dibaca dari pengaturan oleh `scripts/work_config.py`
- Juga di `scripts/`: pencarian memori proyek dan pemeriksaan pertentangan (`recall_project.py`), dan kartu sumber Excel/PDF (`source_cards.py`)
- `skills/*/references/` — aturan terperinci yang dirujuk prosedur (perapian memori · pembelajaran, dan lainnya)
- `commands/start.md` — perintah garis miring `/personal-work-agent:start` (memulai pengaturan awal)
- `install.sh` · `install.ps1` — pemasang satu baris dari terminal (penambahan plugin · pengaturan awal · pemeriksaan). `scripts/doctor.py` adalah pemeriksaan
- `hooks/` — definisi hook. `codex.json` (untuk Codex) dan `cursor.json` (untuk Cursor). `hooks.json` (untuk Claude Code; dibaca otomatis saat plugin dipasang). Untuk Antigravity adalah `hooks.json` di direktori utama
- `examples/` — templat pengaturan untuk skrip (`config.example.json`) dan contoh folder memori yang sudah berkembang ([sample-vault/](examples/sample-vault/README.md). 5 hari dari tokoh fiktif)
- `templates/` — templat berkas memori (daftar isi · log keputusan · catatan pemeriksaan · buku harian · tujuan · pengaturan, dan `README.md` tiap folder). Templat pengaturan `settings.md` menyatukan pengaturan memori · per bidang dengan pengaturan penelusuran pekerjaan · skrip menjadi satu
- `docs/` — cara memakai penelusuran pekerjaan dan belajar sertifikasi (`work-follow.md`), cara memicu eksekusi berkala malam dan pagi (`scheduling.md`), pemasangan otomatis di cloud dan tim (`cloud.md`), diagram struktur keseluruhan (`images/architecture.png`), catatan penyerapan (`import-notes.md`) Selain itu: contoh bentuk bawaan saat ini (`defaults.md`), peta bagian-bagian (`components.md`), dan cara pengaturan dijaga tetap sesuai setelah pembaruan (`upkeep.md`).

### Pengujian

Python di `scripts/` (hanya pustaka standar, sekitar 13,700 baris) diperiksa dengan 649 uji otomatis. GitHub Actions menjalankannya setiap kali di tiga lingkungan: Linux (Python 3.9 dan 3.13) dan Windows (Python 3.13).

```
python3 -X utf8 -m unittest discover -s tests
```

## Status (pemeriksaan operasi)

Versi 0.37.0. Repositori publik (lisensi MIT). Karya peserta Google AI Challenge (Google Japan), kategori Bekerja dan Belajar.

**Yang berjalan** (dipastikan dengan uji otomatis. Uji berjalan di Python 3.9 dan 3.13 pada Linux dan Python 3.13 pada Windows)

- Pengaturan awal (`setup.py` · «mulai pengaturan»): pemilihan lokasi folder memori, pembuatan berkas pertama, mengikuti nama sebenarnya folder memori yang sudah ada, pengaturan tujuan koneksi (`--chat` · `--mail` · `--calendar`)
- Pemeriksaan (`doctor.py`) dan pemasang satu baris (`install.sh`): sintaks · pilihan · keluaran dipastikan dengan uji otomatis
- Mesin memori: pembacaan saat awal sesi (`memory_boot.py`), pengisian ulang buku harian (`diary_backfill.py`), pencarian dan pengelolaan status perapian malam
- Catatan penelusuran pekerjaan dan belajar sertifikasi (tujuan koneksi dipilih di pengaturan. Bawaannya belum diatur)
- Folder memori contoh [examples/sample-vault/](examples/sample-vault/README.md) (menjadi sasaran uji otomatis pemeriksaan · pemuatan memori)
- Nilai bawaan lokasi di dalam folder memori (`work/` · `tasks.md` · `.agent/`)

**Yang belum dicek di perangkat nyata**

- Pemasang Windows (`install.ps1`): baru diperiksa sampai sintaks dan pilihan. Eksekusi menyeluruh di Windows sungguhan belum dipastikan
- Antigravity: di aplikasi macOS, sudah dipastikan pemuatan plugin · «mulai pengaturan» · hook awal sesi · «agenda hari ini» · peningkatan diri · grafik pemakaian AI · diagram (pembuatan video demonstrasi). Pemasangan dengan `agy plugin install` dan Windows belum dipastikan
- Percakapan di Codex: pemasangan dan pemuatan prosedur sudah dipastikan di CLI, tetapi percakapan sebenarnya · kepercayaan hook · pemasangan di aplikasi belum dipastikan
- Cursor: pemuatan plugin · hook awal sesi · percakapan belum dipastikan (hanya dibuat mengikuti dokumentasi Cursor)
- Eksekusi berkala (perapian malam): cara membuat eksekusi berkala aplikasi Claude · Codex · Antigravity sudah ditulis di `docs/scheduling.md`, tetapi eksekusi menyeluruh di perangkat nyata belum dipastikan
- Pembacaan log percakapan Claude Code: karena formatnya bukan spesifikasi publik, dibuat agar berhenti disertai alasan jika menemui bentuk yang tidak terbaca

**Ke depan**: uji coba oleh pengguna selain penulis, dan pengecekan di perangkat nyata untuk pintu masuk yang belum dipastikan di atas. Prosedur penelusuran pekerjaan · belajar sertifikasi · pengembangan skill diambil, pada bagian umumnya, dari plugin lain yang sudah lama dipakai penulis (`docs/import-notes.md`).

## Lisensi

Lisensi MIT (`LICENSE`).

## Asal-usul

Dibuat dengan mengambil dan menggeneralisasi bagian yang dapat dipakai siapa pun dari agen yang dipakai penulis dalam pekerjaan sehari-hari. Data pribadi aslinya dan rincian prosedur pribadi tidak disertakan.
