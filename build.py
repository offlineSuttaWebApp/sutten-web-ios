#!/usr/bin/env python3
"""Aufruf: python3 build.py <bilara-data> <Zielordner>"""
import hashlib, json, re, shutil, struct, sys, zlib
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
DIRS = {"pli": "root/pli/ms/sutta",
        "de": "translation/de/sabbamitta/sutta",
        "en": "translation/en/sujato/sutta"}
ORDER = ["dn", "mn", "sn", "an", "kn"]
files = {l: {p.name.split("_")[0]: p for p in (src / d).rglob("*.json")} for l, d in DIRS.items()}
for lang, found in files.items():
    print(lang, len(found), "Dateien")
    if not found:
        sys.exit(f"Keine Texte unter {DIRS[lang]} gefunden")

def group(uid):
    p = files["pli"][uid].relative_to(src / DIRS["pli"]).parts
    return f"kn-{p[1]}" if p[0] == "kn" and len(p) > 2 else p[0]

def order(uid):
    c = group(uid).split("-")[0]
    natural = [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", uid)]
    return (ORDER.index(c) if c in ORDER else 9, natural)

def title(d):
    if not d:
        return ""
    first = next(iter(d)).split(":")[0]
    heads = [v for k, v in d.items() if k.startswith(first + ":0.")]
    return heads[-1].strip() if heads else ""

def icon(size):
    raw, c = bytearray(), size / 2
    for y in range(size):
        raw.append(0)
        for x in range(size):
            r = ((x - c) ** 2 + (y - c) ** 2) ** 0.5 / size
            raw += b"\xff\xff\xff" if r < 0.07 or 0.24 < r < 0.31 else b"\x2f\x5d\x3a"
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    head = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b"")

dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
shutil.rmtree(out, ignore_errors=True)
shutil.copytree("web", out)
(out / "d").mkdir()
books, index = {}, []
for uid in sorted(files["pli"], key=order):
    d = {l: json.loads(f[uid].read_text("utf-8")) if uid in f else {} for l, f in files.items()}
    g = group(uid)
    books.setdefault(g, {})[uid] = [[int(":0." in k), v, d["de"].get(k, ""), d["en"].get(k, "")]
                                    for k, v in d["pli"].items()]
    index.append([uid, g, title(d["pli"]), title(d["de"]), title(d["en"])])
for g, data in books.items():
    (out / "d" / f"{g}.json").write_text(dump(data), "utf-8")
(out / "idx.json").write_text(dump(index), "utf-8")
for size in (180, 512):
    (out / f"icon-{size}.png").write_bytes(icon(size))
(out / "manifest.webmanifest").write_text(dump({
    "name": "Sutten offline", "short_name": "Sutten", "start_url": "./", "display": "standalone",
    "background_color": "#ffffff", "theme_color": "#2f5d3a",
    "icons": [{"src": f"icon-{s}.png", "sizes": f"{s}x{s}", "type": "image/png"} for s in (180, 512)]}), "utf-8")

paths = sorted(p for p in out.rglob("*") if p.is_file() and p.name != "sw.js")
digest = hashlib.sha256((out / "sw.js").read_bytes())
for p in paths:
    digest.update(p.read_bytes())
names = ["./"] + [p.relative_to(out).as_posix() for p in paths]
sw = (out / "sw.js").read_text("utf-8")
sw = sw.replace("__VERSION__", "sutten-" + digest.hexdigest()[:10]).replace("__FILES__", dump(names))
(out / "sw.js").write_text(sw, "utf-8")
print(len(index), "Texte,", round(sum(p.stat().st_size for p in paths) / 1e6), "MB")
