# TB-MI — Transaction Banking Market Intelligence

Market intelligence harian untuk pengembangan **Bale Korpora by BTN**.

- **Produk (4 departemen):** Cash Management (CM), Trade Finance (TF), Supply Chain Financing (SCF), Bank Guarantee (BG)
- **Tim per departemen (4 lensa):** Competitive Intelligence (CI), Customer Understanding (CU), Product Intelligence (PI), Market Understanding (MU)
- **Cakupan:** Global → Asia → Indonesia (bobot terbesar di Indonesia)
- **Jadwal:** Pagi ±06:45 WIB dan sore ±15:45 WIB

## Struktur

```
agents/PLAYBOOK.md     instruksi lengkap yang dijalankan agen setiap sesi
agents/sources.md      daftar sumber dan kompetitor yang dipantau
templates/brief.md     format ringkasan
intel/YYYY/MM/YYYY-MM-DD-pagi.md   ringkasan eksekutif + 4 departemen
intel/YYYY/MM/YYYY-MM-DD-sore.md
index/signals.jsonl    satu baris per temuan (tanggal, produk, tim, wilayah, entitas, tag, url)
index/entities.md      daftar kompetitor/entitas dengan tautan ke temuan
```

## Cara mencari kembali
- Teks: `git grep -i "qlola" -- intel/`
- Terstruktur: `grep '"product":"SCF"' index/signals.jsonl | grep '"region":"ID"'`
- Setiap temuan punya ID `YYYYMMDD-{pagi|sore}-{PRODUK}-{TIM}-{n}` sehingga bisa dirujuk dari dokumen lain.
