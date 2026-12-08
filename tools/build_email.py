#!/usr/bin/env python3
"""Bangun versi email compact dari satu brief harian.

Pemakaian:  python3 tools/build_email.py [path brief]   (default: brief terbaru di intel/)
Hasil:      email/dist/subject.txt, email/dist/body.txt
            body.txt berformat WhatsApp (*tebal*, _miring_, emoji, URL polos) agar isi email
            bisa langsung di-copy-paste ke WhatsApp. Kirim lewat Gmail, lihat langkah 10 di agents/PLAYBOOK.md.

Aturan compact:
- Ringkasan eksekutif: hanya kalimat utama (bagian tebal) tiap butir + rekomendasi aksi.
- Per temuan: judul, wilayah, dampak, tautan sumber, dan kalimat pertama "So what".
- Lensa, produk, atau bagian tanpa sinyal baru dihilangkan.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})-(pagi|sore)\.md$")
BRAND = "TB Daily Intelligence Brief"
VIEWER_URL = "https://claude.ai/artifact/6RibDs5YVZs2q6zWznYbu4"
REPO_URL = "https://github.com/y-aditiawarman/tb-mi/blob/main/"
PRODUCTS = ["Cash Management", "Trade Finance", "Supply Chain Financing", "Bank Guarantee"]
LENS = {"Competitive Intelligence": "CI", "Customer Understanding": "CU",
        "Product Intelligence": "PI", "Market Understanding": "MU"}
SIGNAL = re.compile(r"^- \*\*(?:\[[^\]]+\]\s*)?(.+?)\*\*\s*·\s*(\w+)\s*·\s*Dampak\s*(\d)")
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")



def latest_brief():
    briefs = sorted((p for p in (ROOT / "intel").rglob("*.md") if NAME.match(p.name)),
                    key=lambda p: (p.name[:10], p.name[11:] == "sore.md"))
    if not briefs:
        raise SystemExit("Tidak ada brief di intel/")
    return briefs[-1]


def first_sentence(text):
    m = re.match(r"(.+?[.!?])(\s|$)", text.strip())
    return m.group(1) if m else text.strip()


def plain(md):
    md = LINK.sub(lambda m: f"{m.group(1)} ({m.group(2)})", md)
    return md.replace("**", "").replace("*", "")


def sections(md):
    """{judul ## : [baris]}"""
    out, cur = {}, None
    for line in md.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            out[cur] = []
        elif cur:
            out[cur].append(line)
    return out


def parse_signals(lines):
    """Kembalikan [(kode lensa, [temuan])] hanya untuk lensa yang berisi temuan."""
    lenses, lens, sig = [], None, None
    for line in lines:
        if line.startswith("### "):
            lens = LENS.get(line[4:].strip(), line[4:].strip())
            lenses.append((lens, []))
            sig = None
            continue
        m = SIGNAL.match(line)
        if m and lenses:
            title = re.sub(r",?\s*update atas [\w-]+", ", update", m.group(1).strip()).replace("(, ", "(")
            sig = {"title": title, "region": m.group(2), "impact": int(m.group(3)),
                   "source": None, "sowhat": ""}
            lenses[-1][1].append(sig)
        elif sig and line.strip():
            body = line.strip()
            if body.startswith("*So what:*"):
                sig["sowhat"] = first_sentence(body[len("*So what:*"):])
            elif "Sumber:" in body and not sig["source"]:
                lm = LINK.search(body.split("Sumber:", 1)[1])
                if lm:
                    sig["source"] = (lm.group(1), lm.group(2))
    return [(k, s) for k, s in lenses if s]


def parse_exec(lines):
    items, recs, in_rec = [], [], False
    for line in lines:
        s = line.strip()
        if s.startswith("**Rekomendasi aksi"):
            in_rec = True
            continue
        if not in_rec and re.match(r"^\d+\.\s", s):
            m = re.search(r"\*\*(.+?)\*\*", s)
            items.append(m.group(1) if m else first_sentence(re.sub(r"^\d+\.\s", "", s)))
        elif in_rec and s.startswith("- "):
            m = re.match(r"- \*\*(.+?)\*\*\s*(.*)", s)
            recs.append((m.group(1), first_sentence(m.group(2))) if m else ("", first_sentence(s[2:])))
    return items, recs


def bullets(lines):
    return [l.strip()[2:] for l in lines if l.strip().startswith("- ")]


def bold(text):
    """Teks tebal WhatsApp; buang tanda * di dalamnya agar format tidak rusak."""
    return f"*{plain(text).strip()}*"


IMPACT_ICON = {5: "🔴", 4: "🔴", 3: "🟠", 2: "⚪", 1: "⚪"}


def build(path):
    md = path.read_text(encoding="utf-8")
    rel = path.relative_to(ROOT).as_posix()
    title = md.splitlines()[0].lstrip("# ").strip()
    m = re.match(r"Brief Intelijen (Pagi|Sore) — (\w+), (.+)", title)  # judul lama
    if m:
        title = f"{BRAND} — {m.group(1)}, {m.group(2)} {m.group(3)}"
    meta = next((l.lstrip("> ").strip() for l in md.splitlines() if l.startswith("> Periode")), "")
    sec = sections(md)
    items, recs = parse_exec(sec.get("Ringkasan Eksekutif", []))
    products = [(p, parse_signals(sec[p])) for p in PRODUCTS if p in sec]
    products = [(p, l) for p, l in products if l]
    watch = bullets(sec.get("Pantauan Lanjutan", []))
    n_sig = sum(len(s) for _, l in products for _, s in l)
    n_high = sum(1 for _, l in products for _, s in l for x in s if x["impact"] >= 4)
    subject = f"{title} · {n_sig} sinyal, {n_high} dampak tinggi"

    t = [f"📊 {bold(title)}", f"_WTD Market Intelligence Team_",
         f"{n_sig} sinyal · {n_high} dampak tinggi", ""]
    if items:
        t.append("📌 *RINGKASAN EKSEKUTIF*")
        t += [f"{i}. {plain(it)}" for i, it in enumerate(items, 1)]
        t.append("")
    if recs:
        t.append("✅ *REKOMENDASI AKSI*")
        t += [f"• {bold(k)} {plain(v)}" if k else f"• {plain(v)}" for k, v in recs]
        t.append("")
    for prod, lenses in products:
        t.append(f"▪️ *{prod.upper()}*")
        flat = sorted(((lens, s) for lens, sigs in lenses for s in sigs), key=lambda x: -x[1]["impact"])
        for lens, s in flat:
            t.append(f"{IMPACT_ICON.get(s['impact'], '⚪')} {bold(s['title'])}")
            t.append(f"_Dampak {s['impact']} · {lens} · {s['region']}_")
            if s["sowhat"]:
                t.append(f"→ {plain(s['sowhat'])}")
            if s["source"]:
                t.append(f"🔗 {s['source'][0]}: {s['source'][1]}")
            t.append("")
    if watch:
        t.append("👀 *PANTAUAN LANJUTAN*")
        t += [f"• {plain(w)}" for w in watch]
        t.append("")
    t.append(f"📖 Brief lengkap: {VIEWER_URL}")
    t.append("_Versi ringkas; bagian tanpa sinyal baru tidak ditampilkan._")

    out = ROOT / "email" / "dist"
    out.mkdir(parents=True, exist_ok=True)
    for old in ("body.html",):
        (out / old).unlink(missing_ok=True)
    (out / "subject.txt").write_text(subject, encoding="utf-8")
    (out / "body.txt").write_text("\n".join(t), encoding="utf-8")
    print(f"{rel} -> email/dist/ · {n_sig} sinyal di {len(products)} produk · subjek: {subject}")


if __name__ == "__main__":
    build(pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else latest_brief())
