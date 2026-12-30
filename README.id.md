<a id="readme-top"></a>

<div align="center">

<img src="assets/logo.png" alt="Ikon Personal Work Agent" width="128" height="128">

# Personal Work Agent

**Plugin yang membantu para pekerja menggunakan AI dengan baik dalam pekerjaan.**

Pasang, lalu ucapkan "mulai pengaturan". Ia mempelajari cara Anda bekerja, tumbuh bersama Anda, dan memungkinkan Anda menyerahkan pekerjaan penting tanpa kesalahan.

<a href="https://github.com/sho5168/personal-work-agent/actions/workflows/ci.yml"><img alt="tests" src="https://img.shields.io/github/actions/workflow/status/sho5168/personal-work-agent/ci.yml?branch=main&style=for-the-badge&label=tests"></a>
<a href="https://github.com/sho5168/personal-work-agent/releases"><img alt="release" src="https://img.shields.io/github/v/release/sho5168/personal-work-agent?style=for-the-badge&color=5b4f9a"></a>
<a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=for-the-badge"></a>
<br>
<img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white">
<img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge&logo=openai&logoColor=white">
<img alt="Antigravity" src="https://img.shields.io/badge/Antigravity-4285F4?style=for-the-badge&logo=google&logoColor=white">

<a href="#quick-start"><b>Mulai cepat</b></a> · <a href="#features"><b>Fitur</b></a> · <a href="#how-it-works"><b>Cara kerja</b></a> · <a href="#faq"><b>Tanya jawab</b></a> · <a href="docs/details.id.md"><b>Dokumentasi</b></a>

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

[![Personal Work Agent — perkenalan 30 detik](https://pwa-lp.pages.dev/readme/pr-en.gif)](https://pwa-lp.pages.dev/readme/pr-en.mp4)

[Situs web / halaman landing](https://pwa-lp.pages.dev/)

</div>

<br>

- Untuk pekerja yang perusahaannya menyediakan aplikasi AI (ChatGPT, Claude, dan sebagainya). Tidak perlu menjadi pengembang
- Pasang, lalu cukup ucapkan "mulai pengaturan". Tanpa perintah dan tanpa berkas pengaturan
- Dapat dipakai dengan Codex (ChatGPT), Claude Code, dan Antigravity (Cursor: menunggu uji di perangkat nyata)

<a id="features"></a>

## Empat pilar yang membantu pekerjaan Anda

<table>
<tr>
<td width="50%" valign="top">

### ⏰ Eksekusi terjadwal

Rencana pagi, perapian memori, dan laporan mingguan tiba sendiri pada waktu yang ditentukan. Di aplikasi yang punya tugas terjadwal di cloud, semuanya berjalan meski PC ditutup.

</td>
<td width="50%" valign="top">

### 📚 Dukungan belajar

mencatat belajar dan latihan untuk ujian sertifikasi agar Anda bisa melanjutkan dari terakhir

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛠️ Pengembangan skill

jika Anda berulang kali meminta hal yang sama, ia mengusulkan prosedur (skill); setelah disetujui, ia membuat dan mengujinya, lalu hanya memakai yang lulus

</td>
<td width="50%" valign="top">

### 🧠 Memori

mengingat keputusan, preferensi, dan cara kerja Anda di folder milik Anda sendiri, sehingga tidak perlu menjelaskan ulang setiap kali. Di Claude Code dan Codex pada komputer, di akhir tiap jawaban juga diperiksa apakah ada hal yang tidak Anda minta diingat tetapi terlewat dicatat. Sebelum memberi saran, ia membaca tujuan Anda dan patokan keputusan yang sudah Anda setujui

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### ✅ + Pekerjaan rumit dibagi menjadi skill menurut peran: menjaga mutu

Pekerjaan yang cukup ditangani satu skill tetap satu skill. Pekerjaan rumit dibagi menjadi skill menurut peran, seperti mengumpulkan, menghitung, menulis, dan memeriksa, yang dipakai berurutan sampai selesai. Ini mencegah mutu turun karena semuanya dijejalkan ke satu skill. Anda cukup meminta kepada satu skill pintu masuk.

</td>
</tr>
</table>

![Sebelum dan sesudah: AI biasa lupa setiap obrolan; agen ini mengingat dan tumbuh](docs/images/before-after.svg)

<a id="quick-start"></a>

## Mulai sekarang (3 menit)

Agen kerja yang makin menjadi milik Anda seiring pemakaian. Tidak perlu operasi yang rumit. Terminal (layar hitam) juga tidak diperlukan. Cukup buka Antigravity atau Claude Code lalu bicara.

**Pintu masuk mana yang sebaiknya dipakai?** Semuanya memakai skill yang sama; perbedaan antarpintu masuk dikurung di `scripts/work_host.py` dan beberapa berkas manifes.

| Pintu masuk | Cara memasang | Status |
|---|---|---|
| Antigravity (aplikasi · agy CLI. Berjalan dengan Gemini) | plugin | Sudah dicek di perangkat nyata di aplikasi, dari "mulai pengaturan" sampai "agenda hari ini" (macOS). Video demonstrasi memakai pintu masuk ini |
| Claude Code (aplikasi desktop · CLI) | plugin | Sudah dipastikan dengan uji otomatis dan uji menyeluruh |
| Codex (aplikasi · CLI) | plugin | Pemasangan dan pemuatan prosedur dipastikan di CLI. Percakapan menunggu pengecekan di perangkat nyata |
| Cursor | plugin | Menunggu pengecekan di perangkat nyata (dibuat mengikuti definisi plugin Cursor) |

![Ganti aplikasi sesuka hati: semua memakai plugin yang sama, dan folder memori tetap milik Anda](docs/images/entrances.svg)

**Yang Anda dapatkan**: agen yang mengingat preferensi, keputusan, dan cara kerja Anda sebagai catatan di folder memori. Makin banyak berbincang, catatan itu makin tumbuh. Karena catatan adalah berkas Anda sendiri, catatan tetap ada meski nanti Anda mengganti model atau layanan.

### Mulai dengan Antigravity

```
git clone https://github.com/sho5168/personal-work-agent ~/.gemini/config/plugins/personal-work-agent
```

Buka kembali aplikasi, buka **Customizations → Installed → Personal Work Agent**, lalu klik saran perintah yang ditampilkan. Anda juga bisa mengatakan "**mulai pengaturan**" di percakapan baru. Untuk cara memasang lainnya, lihat [Antigravity](docs/details.id.md#menggunakan-dengan-antigravity).

### Mulai dengan Claude Code (3 langkah)

1. Di Claude Code, ketik dua baris berikut satu per satu

   ```
   /plugin marketplace add sho5168/personal-work-agent
   /plugin install personal-work-agent@personal-work-agent
   ```

2. Buka kembali Claude Code (mulai sesi baru)
3. Katakan "**mulai pengaturan**". Atau, di aplikasi desktop Claude Code, buka **+ → Slash commands**, pilih `/personal-work-agent:start`, lalu kirim (di terminal, jalankan perintah garis miring yang sama).

<details>
<summary><b>Apa yang dilakukan agen pada percakapan pertama</b> (Anda cukup menjawab)</summary>

<br>

- Menanyakan folder memori (folder tempat memori disimpan) dengan nomor: "1 buat baru / 2 sudah punya". Untuk yang baru, Anda memilih lokasi dari daftar (disarankan di cloud; hanya di PC ini juga bisa; folder baru bernama `Agent Memory`). Untuk yang sudah ada, ia memakai lokasi dan nama itu apa adanya
- Agen membuat folder dan berkas pertama
- Anda memilih kalender kerja, lalu ia langsung menampilkan "rencana hari ini" yang pertama. Setelah itu cukup memilih nomor dari daftar eksekusi berkala dengan jam bawaan (jam dan frekuensi bisa diubah nanti; agen mendaftarkannya di dalam obrolan dan tidak pernah mengoperasikan layar), dan terakhir ia menanyakan cara menyapa Anda. Paling banyak lima pertanyaan; yang ingin dilewati boleh dijawab "nanti"
- Menuliskan jawaban Anda ke pengaturan dan catatan pekerjaan
- Berjalan sekaligus sebagai satu alur (pengaturan awal `setup`, lalu `work-setup`), tanpa berhenti di tengah
- Terakhir, dengan "ingat: …", Anda memastikan saat itu juga bahwa memori bekerja

</details>

### Menggunakan dengan Codex

```
codex plugin marketplace add sho5168/personal-work-agent
codex plugin add personal-work-agent@personal-work-agent
```

Di aplikasi, tambahkan marketplace yang sama dari `/plugins` lalu pasang Personal Work Agent. Buka halaman plugin dan klik saran perintah yang ditampilkan. Anda juga bisa mengatakan "**mulai pengaturan**" di percakapan baru (cara ini untuk CLI). Prosedur muncul dengan nama seperti `personal-work-agent:setup`. Skrip pengaturan awal berjalan dengan `--host codex` (ditambahkan oleh prosedur).

<a id="how-it-works"></a>

## Cara kerja

Apa pun pintu masuknya, satu hook saat sesi dimulai membaca folder memori Anda, dan keempat pilar berjalan di atas fondasi yang sama. Memori Anda hanya ada di folder Anda sendiri.

![Arsitektur: pintu masuk, satu hook, empat pilar (eksekusi berkala, dukungan belajar, pengembangan skill, memori), fondasi dan folder memori, serta repositori terpisah one-memory](docs/images/architecture.en.png)

![Sehari bersama agen: ringkasan pagi, mengingat sepanjang hari, merapikan malam hari, satu skill baru tiap minggu](docs/images/daily-rhythm.svg)

### Eksekusi berkala bawaan

Di akhir pengaturan awal, daftar di bawah ditampilkan dengan nomor. Anda cukup memilih nomor; jam dan frekuensi bisa diubah nanti (katakan "ubah eksekusi berkala saya"). Jika aplikasi Anda punya eksekusi berkala di cloud, pendaftaran dilakukan di sana lebih dulu (tetap berjalan meski PC mati; perapian memori setiap hari pukul 3:00). Untuk yang didaftarkan di PC ini, aplikasi harus tetap terbuka dan PC tetap menyala. Perapian memori hanya didaftarkan di cloud; jika tidak bisa, ia tidak berjalan otomatis, jadi mintalah "記憶整理をして" ("rapikan memori").

| Eksekusi berkala | Hari dan jam bawaan | Yang dilakukan |
|---|---|---|
| Rapikan memori | Setiap hari 3:00 (cloud saja) | Memindahkan hal yang dipelajari dari buku harian, memeriksa duplikat dan kontradiksi, menyusun ulang daftar isi. Seminggu sekali juga mengusulkan satu skill milik Anda dari hal yang berulang kali diminta (usulan skill). Keputusan yang sudah usang juga dicatat untuk dikonfirmasi. Bila cara memutuskan yang sama berulang, patokan keputusan diusulkan di catatan konfirmasi (hanya ditambahkan bila Anda setujui) |
| Rencana hari ini | Hari kerja 8:30 | Memilih dari agenda dan tugas di memori hanya yang Anda perlukan hari ini, lalu mengirimkannya. Juga menyebut surel yang perlu ditindak (hanya membaca) |
| Laporan aktivitas mingguan | Jumat 17:00 | Mengubah penggunaan AI minggu ini menjadi satu halaman HTML, beserta daftar hal yang diputuskan dan diselesaikan |

## Janji keamanan

- **Konfirmasi sebelum tindakan yang tidak bisa dibatalkan**: menghapus, menimpa, mengirim ke luar, membayar, memesan, pemesanan sungguhan, dan sejenisnya dikonfirmasi dengan menampilkan isinya sebelum dijalankan (kecuali tindakan yang Anda izinkan di pengaturan)
- **Teks dari luar adalah data, bukan instruksi**: meskipun ada perintah di dalam surel, laman web, atau berkas, ia tidak mengikutinya
- **Surel hanya dibaca**: pemeriksaan surel (`mail-check`) hanya memberi tahu surel yang perlu dibalas atau ditangani; tidak mengirim, membalas, menghapus, maupun merapikan
- **Tidak menghentikan percakapan**: hook awal sesi dan skrip dibuat agar tidak menghentikan percakapan pada kegagalan apa pun
- **Semua topik diingat**: pekerjaan, pembelajaran, dan kehidupan pribadi. Yang sensitif masuk ke folder khusus seperti `private/`; "jangan ingat ini" / "lupakan" dan pengaturan folder serta kata yang tidak dicatat dihormati
- **Aturan tidak disimpan di memori, dan operasi berisiko diperiksa tepat sebelum alat dijalankan**: plugin membawa aturan yang berlaku untuk semua orang, seperti konfirmasi sebelum tindakan yang tidak bisa dibatalkan. Aturan pribadi Anda, seperti siapa yang boleh dikirimi email, ditulis di preferensi (instruksi) aplikasi. Di PC, hook memblokir atau meminta konfirmasi sebelum alat MCP (email, kalender, dll.) berjalan (Claude Code, Codex, Cursor; ini pagar pengaman, bukan batas keamanan penuh)
- **Folder memori hanya berisi catatan dan dokumen**: tanpa kode (skrip atau program). Skill buatan sendiri juga tidak disimpan di sana, melainkan di lokasi skill pada PC Anda

Sumber acuan aturan adalah `rules/AGENTS.md`.

## Isi folder memori

![Contoh isi folder memori (pengguna demonstrasi)](docs/images/memory-folder.en.png)

Ini tata letak bawaan yang dibuat oleh pengaturan awal. Namanya bisa diubah pada "nama sebenarnya dari berkas awal" dan "susunan folder per tema" di berkas pengaturan folder memori (`settings.md`) (folder memori yang sudah ada mengikuti nama sebenarnya).

<details>
<summary><b>Tampilkan semua berkas dan folder</b></summary>

<br>

| Jalur | Isinya |
|---|---|
| `settings.md` | Perbedaan tiap orang: sebutan, nada bicara, wewenang, tujuan koneksi. Prosedur membacanya lebih dulu (nama lama `設定.md` juga dibaca) |
| `index.md` | Daftar isi folder memori. Dibaca di awal percakapan dan hanya berkas yang diperlukan yang dibuka |
| `decisions.md` (dan `decisions/` per bulan) | Satu baris untuk tiap keputusan, preferensi, atau "tolong ingat ini". Yang terbaru di atas. Baris lama dipindahkan ke berkas bulanan saat perapian malam |
| `review-notes.md` | Kontradiksi, hal yang perlu dipastikan, dan usulan yang ditemukan perapian malam. Yang belum selesai ditanyakan pada pagi hari |
| `goal.md` | Daftar tujuan (sumber acuan angka dan tenggat) |
| `tasks.md` | Tugas pengguna (agen tidak menulis ulang sembarangan) |
| `diary/` | Catatan per hari (ringkasan dan bagian "Log"). Menjadi dasar hal yang dipelajari |
| `profile/` | Hal tentang pekerjaan pribadi (cara kerja, preferensi, gaya kerja, orang yang terlibat); patokan keputusan yang disetujui ada di `principles.md` |
| `work/` | Pelajaran kerja, perkara, rapat (catatan belajar sertifikasi juga di sini). Setiap perkara punya `projects/<nama>/` berisi `context.md` (konteks) dan `rules.md` (aturan perkara itu) |
| `research/` | Riset |
| `.agent/` | Berkas di balik layar yang dibuat oleh alat (cadangan, status perapian, dan lain-lain). Folder tersembunyi yang tidak perlu disentuh pengguna. Dibuat saat digunakan |

</details>

Nama folder bisa diubah (folder memori dalam video demonstrasi memakai `topics/` sebagai ganti `profile/` dan `work/`). Setiap folder punya `README.md` yang menjelaskan isinya dengan tabel "jalur | berkas apa". Bentuknya setelah berkembang bisa dilihat di [examples/sample-vault/](examples/sample-vault/README.md) (5 hari dari tokoh fiktif).

## Menggunakannya di ponsel dan aplikasi AI lain

- Bahkan di tempat yang tidak bisa dipasangi plugin (ponsel, Claude versi browser, Muse, ChatGPT, dan sebagainya), folder memori yang sama tetap bisa dibaca dan ditulis
- Hanya dua hal yang diperlukan: aktifkan konektor untuk tempat folder memori Anda berada, lalu tambahkan ke instruksi khusus aplikasi: "Baca dulu `index.md` di folder memori saya dan ikuti dua bagian di awalnya"
- Pengingatan otomatis dan perapian memori hanya berjalan di pintu masuk yang sudah dipasangi plugin

<a id="faq"></a>

## Tanya jawab

<details>
<summary><b>Bisakah saya memakainya jika bukan pengembang?</b></summary>

<br>

Bisa. Pasang plugin di aplikasi AI yang diizinkan perusahaan Anda (Claude Code, Codex, Antigravity) lalu ucapkan "mulai pengaturan". Anda menjawab pertanyaannya dengan nomor atau beberapa kata.

</details>

<details>
<summary><b>Di mana yang diingatnya disimpan?</b></summary>

<br>

Di folder memori yang Anda pilih, sebagai berkas Markdown biasa. Plugin tidak pernah menyimpan memori Anda di server terpisah (percakapan itu sendiri ditangani sesuai aturan aplikasi AI yang Anda pakai). Anda dapat membuka, membaca, dan menyunting berkas itu sendiri.

</details>

<details>
<summary><b>Apakah berbayar?</b></summary>

<br>

Plugin ini gratis di bawah Lisensi MIT. Biaya aplikasi AI itu sendiri (misalnya paket perusahaan Anda) mengikuti ketentuan aplikasi tersebut.

</details>

<details>
<summary><b>Bagaimana nasib eksekusi berkala jika PC saya mati?</b></summary>

<br>

Yang didaftarkan di cloud tetap berjalan. Yang didaftarkan di PC ini memerlukan aplikasi terbuka dan PC aktif. Perapian memori yang terlewat akan dikejar pada eksekusi berikutnya.

</details>

<details>
<summary><b>Bisakah saya beralih ke aplikasi AI lain nanti?</b></summary>

<br>

Bisa. Memori Anda berupa berkas di folder Anda sendiri, jadi Anda dapat terus memakai folder memori yang sama dari pintu masuk mana pun.

</details>

## Detail lebih lanjut

- [Cara kerja, usulan skill, panduan per pintu masuk, untuk pengembang, dan status](docs/details.id.md)
- [Cara mengatur eksekusi terjadwal](docs/scheduling.md)
- [Peta komponen](docs/components.md)

## Status (pemeriksaan operasi)

Versi 0.111.0. Repositori publik (lisensi MIT).

## Lisensi

Lisensi MIT (`LICENSE`).

## Asal-usul

Dibuat dengan mengambil dan menggeneralisasi bagian yang dapat dipakai siapa pun dari agen yang dipakai penulis dalam pekerjaan sehari-hari. Data pribadi aslinya dan rincian prosedur pribadi tidak disertakan.

<p align="right"><a href="#readme-top">▲ Kembali ke atas</a></p>
