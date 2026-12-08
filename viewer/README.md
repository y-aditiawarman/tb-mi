# Viewer brief harian

Halaman tunggal untuk membaca brief `intel/YYYY/MM/YYYY-MM-DD-{pagi|sore}.md`:
pilih tanggal, tab Morning/Afternoon (pagi/sore), kolom kanan "Key points" (jumlah temuan, temuan dampak ≥4
dari `index/signals.jsonl`, Ringkasan Eksekutif dan Rekomendasi aksi). Default: brief terbaru.
Bahasa: judul dan semua teks antarmuka dalam bahasa Inggris; isi brief tetap Bahasa Indonesia (permintaan Yoshi).
Tautan langsung ke satu edisi: `#2026-12-08-pagi`.

Artifact: https://claude.ai/artifact/6RibDs5YVZs2q6zWznYbu4 (slug `2bf12caf-1dd0-4ab3-a030-877fddd2769b`)

## Kenapa brief di-embed
Halaman artifact tidak boleh mengambil data dari host lain (termasuk raw.githubusercontent.com),
jadi semua brief dimasukkan ke dalam HTML saat build.

## Memperbarui
1. `python3 tools/build_viewer.py` → menghasilkan `viewer/dist/index.html` (tidak di-commit).
2. Publikasikan ulang file itu ke artifact di atas (publish_files dengan slug tersebut dan
   base_version terbaru dari get_artifact; `as: index.html`).

Format brief mengikuti `templates/brief.md`. Viewer membaca `## Ringkasan Eksekutif` dan baris
`**Rekomendasi aksi ...:**` untuk kolom kanan, serta `Dampak N` untuk penanda dampak.
