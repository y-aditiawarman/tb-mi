#!/usr/bin/env python3
"""Bangun versi email compact dari satu brief harian.

Pemakaian:  python3 tools/build_email.py [path brief]   (default: brief terbaru di intel/)
Hasil:      email/dist/subject.txt, email/dist/body.html, email/dist/body.txt
            (lalu kirim lewat Gmail, lihat langkah 10 di agents/PLAYBOOK.md)

Aturan compact:
- Ringkasan eksekutif: hanya kalimat utama (bagian tebal) tiap butir + rekomendasi aksi.
- Per temuan: judul, wilayah, dampak, tautan sumber, dan kalimat pertama "So what".
- Lensa, produk, atau bagian tanpa sinyal baru dihilangkan.
"""
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})-(pagi|sore)\.md$")
VIEWER_URL = "https://claude.ai/artifact/6RibDs5YVZs2q6zWznYbu4"
REPO_URL = "https://github.com/y-aditiawarman/tb-mi/blob/main/"
PRODUCTS = ["Cash Management", "Trade Finance", "Supply Chain Financing", "Bank Guarantee"]
LENS = {"Competitive Intelligence": "CI", "Customer Understanding": "CU",
        "Product Intelligence": "PI", "Market Understanding": "MU"}
SIGNAL = re.compile(r"^- \*\*(?:\[[^\]]+\]\s*)?(.+?)\*\*\s*·\s*(\w+)\s*·\s*Dampak\s*(\d)")
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")

# warna
INK, MUTED, LINE, ACCENT = "#1f2937", "#6b7280", "#e5e7eb", "#0b5cad"
IMPACT_BG = {5: "#b91c1c", 4: "#dc2626", 3: "#d97706", 2: "#6b7280", 1: "#9ca3af"}


def latest_brief():
    briefs = sorted((p for p in (ROOT / "intel").rglob("*.md") if NAME.match(p.name)),
                    key=lambda p: (p.name[:10], p.name[11:] == "sore.md"))
    if not briefs:
        raise SystemExit("Tidak ada brief di intel/")
    return briefs[-1]


def first_sentence(text):
    m = re.match(r"(.+?[.!?])(\s|$)", text.strip())
    return m.group(1) if m else text.strip()


def inline(md):
    """Markdown inline -> HTML (tebal, miring, tautan)."""
    out, pos = [], 0
    for m in LINK.finditer(md):
        out.append(_fmt(html.escape(md[pos:m.start()])))
        out.append(f'<a href="{html.escape(m.group(2))}" style="color:{ACCENT}">{html.escape(m.group(1))}</a>')
        pos = m.end()
    out.append(_fmt(html.escape(md[pos:])))
    return "".join(out)


def _fmt(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return re.sub(r"(?<!\*)\*(?!\*)(.+?)\*", r"<i>\1</i>", s)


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


def build(path):
    md = path.read_text(encoding="utf-8")
    rel = path.relative_to(ROOT).as_posix()
    title = md.splitlines()[0].lstrip("# ").strip()
    meta = next((l.lstrip("> ").strip() for l in md.splitlines() if l.startswith("> Periode")), "")
    sec = sections(md)
    items, recs = parse_exec(sec.get("Ringkasan Eksekutif", []))
    products = [(p, parse_signals(sec[p])) for p in PRODUCTS if p in sec]
    products = [(p, l) for p, l in products if l]
    watch = bullets(sec.get("Pantauan Lanjutan", []))
    n_sig = sum(len(s) for _, l in products for _, s in l)
    n_high = sum(1 for _, l in products for _, s in l for x in s if x["impact"] >= 4)
    subject = f"{title} · {n_sig} sinyal, {n_high} dampak tinggi"

    h = []  # HTML
    t = []  # teks biasa
    h2 = (f'<h2 style="font-size:15px;margin:20px 0 6px;padding-bottom:4px;'
          f'border-bottom:2px solid {ACCENT};color:{ACCENT}">')
    h.append(f'<div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.45;'
             f'color:{INK};max-width:640px">')
    h.append(f'<div style="font-size:18px;font-weight:bold">{html.escape(title)}</div>')
    h.append(f'<div style="color:{MUTED};font-size:12px;margin:2px 0 10px">WTD Market Intelligence Team · '
             f'{html.escape(meta)}</div>')
    h.append(f'<a href="{VIEWER_URL}" style="display:inline-block;background:{ACCENT};color:#fff;'
             f'text-decoration:none;padding:6px 12px;border-radius:4px;font-size:13px">Buka brief lengkap</a>')
    t += [title, f"WTD Market Intelligence Team · {meta}", f"Brief lengkap: {VIEWER_URL}", ""]

    if items or recs:
        h.append(h2 + "Ringkasan Eksekutif</h2><ol style='margin:0;padding-left:20px'>")
        t.append("RINGKASAN EKSEKUTIF")
        for i, it in enumerate(items, 1):
            h.append(f'<li style="margin-bottom:4px">{inline(it)}</li>')
            t.append(f"{i}. {plain(it)}")
        h.append("</ol>")
        if recs:
            h.append('<div style="margin-top:8px;font-weight:bold">Rekomendasi aksi</div>'
                     '<ul style="margin:2px 0 0;padding-left:20px">')
            t.append("Rekomendasi aksi:")
            for k, v in recs:
                lab = f"<b>{html.escape(k)}</b> " if k else ""
                h.append(f'<li style="margin-bottom:3px">{lab}{inline(v)}</li>')
                t.append(f"- {k} {plain(v)}".replace("-  ", "- "))
            h.append("</ul>")
        t.append("")

    for prod, lenses in products:
        h.append(h2 + html.escape(prod) + "</h2>")
        t.append(prod.upper())
        flat = sorted(((lens, s) for lens, sigs in lenses for s in sigs), key=lambda x: -x[1]["impact"])
        if True:
            for lens, s in flat:
                badge = (f'<span style="background:{IMPACT_BG.get(s["impact"], MUTED)};color:#fff;'
                         f'font-size:11px;padding:1px 6px;border-radius:3px">D{s["impact"]}</span>')
                tag = f'<span style="color:{MUTED};font-size:11px">{lens} · {s["region"]}</span>'
                src = ""
                if s["source"]:
                    src = (f' · <a href="{html.escape(s["source"][1])}" style="color:{ACCENT};'
                           f'font-size:12px">{html.escape(s["source"][0])}</a>')
                h.append(f'<div style="margin:8px 0 0">{badge} {tag}{src}<br>'
                         f'<b>{inline(s["title"])}</b>')
                if s["sowhat"]:
                    h.append(f'<br><span style="color:#374151">→ {inline(s["sowhat"])}</span>')
                h.append("</div>")
                t.append(f"[Dampak {s['impact']} · {lens} · {s['region']}] {plain(s['title'])}")
                if s["sowhat"]:
                    t.append(f"  -> {plain(s['sowhat'])}")
                if s["source"]:
                    t.append(f"  {s['source'][0]}: {s['source'][1]}")
        t.append("")

    if watch:
        h.append(h2 + "Pantauan Lanjutan</h2><ul style='margin:0;padding-left:20px'>")
        t.append("PANTAUAN LANJUTAN")
        for w in watch:
            h.append(f'<li style="margin-bottom:3px">{inline(w)}</li>')
            t.append(f"- {plain(w)}")
        h.append("</ul>")
        t.append("")

    h.append(f'<div style="margin-top:20px;padding-top:8px;border-top:1px solid {LINE};color:{MUTED};'
             f'font-size:11px">Versi compact; bagian tanpa sinyal baru tidak ditampilkan. '
             f'<a href="{VIEWER_URL}" style="color:{MUTED}">Viewer</a> · '
             f'<a href="{REPO_URL}{rel}" style="color:{MUTED}">Markdown di GitHub</a></div></div>')
    t.append("Versi compact; bagian tanpa sinyal baru tidak ditampilkan.")
    t.append(f"Markdown: {REPO_URL}{rel}")

    out = ROOT / "email" / "dist"
    out.mkdir(parents=True, exist_ok=True)
    (out / "subject.txt").write_text(subject, encoding="utf-8")
    (out / "body.html").write_text("\n".join(h), encoding="utf-8")
    (out / "body.txt").write_text("\n".join(t), encoding="utf-8")
    print(f"{rel} -> email/dist/ · {n_sig} sinyal di {len(products)} produk · subjek: {subject}")


if __name__ == "__main__":
    build(pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else latest_brief())
