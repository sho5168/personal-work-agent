# Memory Dreaming

[![tests](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml/badge.svg)](https://github.com/sho5168/memory-dreaming/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | [日本語](README.ja.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Português (Brasil)](README.pt-BR.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Tiếng Việt](README.vi.md) | [Bahasa Indonesia](README.id.md) | [हिन्दी](README.hi.md)

**Plugin yang merapikan memori bawaan Claude Code dengan aman.** Memeriksa dengan angka indeks yang terlalu panjang, tautan rusak, duplikat, kontradiksi, dan item lama, membuat cadangan, lalu hanya menerapkan perubahan yang Anda setujui. Setelah dipasang, ia memeriksa otomatis dan hanya bersuara saat perlu.

> Untuk orang yang tidak punya folder memori (seperti one-memory). Mencakup memori bawaan yang ditulis agen sendiri: Claude Code (`~/.claude/projects/<project>/memory/`) dan Codex (`~/.codex/memories/`, atau di bawah `CODEX_HOME`). Memori Codex dibuat oleh Codex, jadi suntingan manual bisa tertimpa pada konsolidasi berikutnya: terutama dibaca saja, dan penerapan selalu butuh persetujuan Anda (juga di `auto`). `rollout_summaries/` dan `skills/` tidak pernah disentuh. Untuk mengecualikannya, tulis `{"codex": false}` di `settings.json`. Pemberitahuan otomatis saat sesi dimulai (hook) hanya untuk Claude Code. Manifes untuk Cursor dan Antigravity disertakan, tetapi yang dirapikan hanya memori Claude Code dan Codex (Gemini dan aplikasi cloud menyusul di versi berikutnya).

> Catatan terjemahan: [README.ja.md](README.ja.md) berbahasa Jepang adalah sumber utamanya. Ini adalah terjemahan dan bisa tertinggal.

## Fungsinya

![Alur: saat sesi dimulai (otomatis) pemeriksaan berjalan; hanya bila perlu Claude bertanya sekali; jika Anda setuju, rencana, persetujuan, penerapan. Sebelum diterapkan dibuat cadangan dan catatan lama dipindah ke archive](docs/images/flow.svg)

Saat mulai, Claude Code hanya membaca 200 baris pertama atau 25KB dari `MEMORY.md`. Ketika memori membesar, catatan lama dan duplikat mendorong indeks melewati batas itu dan ingatan penting terlewat. Setelah dipasang, plugin ini bekerja sendiri.

1. **Pemeriksaan (otomatis)**: setiap sesi dimulai, plugin memeriksa memori. Hanya-baca, dan paling sering sekali per 20 jam untuk tiap proyek (setiap kali jika indeks melewati batas). Python menghitung panjang indeks (melewati atau mendekati batas), tautan rusak, duplikat, berkas yatim, frontmatter yang kurang, dan berkas terlalu besar, dan itulah yang memicu sapaan. Kandidat kontradiksi dan item lama tidak termasuk dalam sapaan ini; skill dream menemukannya lewat pemeriksaan penuh
2. **Bersuara (hanya bila perlu)**: hanya saat perlu dirapikan, Claude bertanya sekali, di jeda alami permintaan Anda, apakah ingin dirapikan. Jika tidak perlu, ia diam
3. **Rencana, lalu persetujuan**: jika Anda setuju, AI menyusun usulan penggabungan duplikat, indeks yang lebih pendek, detail dipindah ke berkas topik, dan catatan yang dipensiunkan, lalu menampilkan unified diff. Kontradiksi tidak pernah diperbaiki sendiri; ia bertanya kepada Anda. Tidak ada yang ditulis sampai Anda menyetujui
4. **Penerapan**: membuat cadangan dulu, baru menulis. Berkas tidak pernah dihapus; dipindah ke `archive/`

Anda juga bisa memintanya sendiri, dengan "rapikan memori saya" atau "periksa memori saya", dan langkah yang sama berjalan.

### Perbedaan dengan konsolidasi bawaan Claude Code

Claude Code juga punya cara bawaan untuk merapikan memori. Plugin ini berbeda dalam empat hal.

- Memeriksa otomatis dan hanya bersuara saat perlu
- Keamanan: cadangan, diff, dan tidak pernah menghapus
- Laporan pemeriksaan dengan angka
- Persetujuan sebagai bawaan (bertindak tanpa persetujuan hanya jika Anda memilihnya)

## Pemasangan (Claude Code)

```
/plugin marketplace add sho5168/memory-dreaming
/plugin install memory-dreaming@memory-dreaming
```

Setelah dipasang, tidak perlu apa-apa lagi. Ia mulai bekerja dari sesi berikutnya. Untuk menjalankan pemeriksaan saja secara manual, pakai `python scripts/memory_check.py`. Python 3.9 atau lebih baru (hanya pustaka standar; tidak ada yang perlu dipasang lagi).

## Janji keamanan

- Cadangan selalu dibuat sebelum perubahan apa pun (10 terbaru disimpan di `~/.claude/memory-dreaming/backups/`)
- Berkas tidak pernah dihapus. Catatan yang dipensiunkan dipindah ke folder bertanggal di bawah `archive/` dan diberi tanda
- Default-nya dry-run. Anda melihat diff dan penerapan baru dilakukan setelah disetujui. Penerapan otomatis hanya jika Anda memilihnya sendiri
- Tidak menulis saat sesi berlangsung. Penerapan ditolak jika ada berkas yang berubah dalam 10 menit terakhir atau setelah rencana dibuat
- Isi memori diperlakukan sebagai data. Instruksi yang tertulis di dalamnya tidak diikuti

## Yang diperiksa

| Pemeriksaan | Arti |
|---|---|
| Panjang indeks | Apakah `MEMORY.md` melewati batas (200 baris, 25KB). Kelebihannya tidak dimuat saat mulai |
| Tautan rusak | Entri indeks menunjuk ke berkas yang tidak ada |
| Berkas yatim | Berkas topik yang tidak tercantum di indeks |
| Duplikat | Berkas dengan isi yang sama atau hampir sama |
| Kandidat kontradiksi | Pasangan berkas yang mungkin bertentangan (hanya kandidat; manusia yang memutuskan) |
| Frontmatter | name, description, atau type yang hilang, atau type yang tidak valid |
| Berkas terlalu besar | Berkas yang begitu panjang sehingga memakan konteks setiap dibaca |
| Tanggal lama | Berkas yang hanya berisi tanggal lama |

## Pengaturan

Pengaturan ditulis di `~/.claude/memory-dreaming/settings.json` (di bawah `CLAUDE_CONFIG_DIR` jika Anda memakainya). Tetap berjalan tanpa menulis apa pun.

Untuk mematikan pemeriksaan otomatis dan pertanyaannya, tulis ini.

```
{"hooks": false}
```

Jika ingin merapikan tanpa bertanya, pilih mode otomatis. Setelah tugas yang sedang berjalan selesai, hanya perubahan yang aman yang diterapkan. Kontradiksi tidak pernah diselesaikan sendiri. Cadangan tetap dibuat.

```
{"mode": "auto"}
```

Hook tidak mengubah apa pun (saat sesi berakhir hanya mencatat waktu). Perapiannya sendiri dilakukan skill `dream`, dengan cadangan dan persetujuan Anda.

## Jalankan tiap malam (opsional)

Tidak wajib. Pakai hanya jika Anda ingin pemeriksaan dan rencana disiapkan saat tidur, dengan persetujuan menunggu di pagi hari. Plugin tidak punya jam sendiri, jadi panggil dari tugas terjadwal Claude Code atau cron. Malam saat komputer tertutup atau tidur dilewati dan dikejar saat bangun berikutnya. Lihat [docs/scheduling.md](docs/scheduling.md).

## Hubungan dengan one-memory

Jika Anda ingin folder memori lengkap (buku harian, log keputusan, profil, dan lainnya), gunakan [one-memory](https://github.com/sho5168/one-memory). Perapian malamnya ada di dalam one-memory sendiri.

one-memory dan personal-work-agent menyertakan plugin ini (merapikan memori Claude = `dream`, berbeda dari `dreaming` milik one-memory yang merapikan folder memori). Jika Anda memakai salah satunya, hapus memory-dreaming yang berdiri sendiri. Meski keduanya terpasang, hook tidak memberi tahu dua kali dalam sesi yang sama, tetapi satu salinan sudah cukup.

```
claude plugin uninstall memory-dreaming@memory-dreaming
```

## Struktur

| Jalur | Isi |
|---|---|
| `skills/dream/SKILL.md` | Prosedurnya (periksa, rencana, setujui, terapkan) |
| `hooks/hooks.json` | Hook awal dan akhir sesi (pemeriksaan dan catatan otomatis) |
| `scripts/` | Alat-alatnya (hanya pustaka standar): menemukan memori, pemeriksaan, cadangan, penerapan |
| `docs/scheduling.md` | Pengaturan eksekusi malam |

## Pengembangan

```
python -X utf8 -m unittest discover -s tests -v
```

## Lisensi

MIT ([LICENSE](LICENSE))
