#!/usr/bin/env python3
"""Bangun viewer brief harian (satu file HTML) dari intel/ dan index/signals.jsonl.

Pemakaian:  python3 tools/build_viewer.py
Hasil:      viewer/dist/index.html  (lalu publikasikan ke artifact viewer, lihat viewer/README.md)
"""
import datetime as dt
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})-(pagi|sore)\.md$")


def main():
    briefs = []
    for p in sorted((ROOT / "intel").rglob("*.md")):
        m = NAME.match(p.name)
        if m:
            briefs.append({
                "date": m.group(1),
                "slot": m.group(2),
                "path": p.relative_to(ROOT).as_posix(),
                "md": p.read_text(encoding="utf-8"),
            })
    signals = []
    sig_file = ROOT / "index" / "signals.jsonl"
    if sig_file.exists():
        for line in sig_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                signals.append(json.loads(line))
    wib = dt.datetime.now(dt.timezone(dt.timedelta(hours=7)))
    data = {"built": wib.strftime("%d %b %Y %H:%M"), "briefs": briefs, "signals": signals}
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    tpl = (ROOT / "viewer" / "template.html").read_text(encoding="utf-8")
    marker = '/*__DATA__*/{"built":"","briefs":[],"signals":[]}'
    if marker not in tpl:
        raise SystemExit("Penanda data tidak ditemukan di viewer/template.html")
    out = ROOT / "viewer" / "dist" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(tpl.replace(marker, blob), encoding="utf-8")
    print(f"{out.relative_to(ROOT)}: {len(briefs)} brief, {len(signals)} sinyal")


if __name__ == "__main__":
    main()
