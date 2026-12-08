"""Contoh (dipakai 8 Des 2026): salin PDF ke dok/, render halaman PDF & bukti TF jadi WebP 640/1600 di img/rab/.
Daftar PDFS/TF di bawah = nama file di ekspor WA; ubah sesuai ekspor baru. Butuh poppler (pdftoppm) + Pillow.
Pakai: ~/.venv-svo/bin/python alat/rab_dokumen.py <folder_ekspor> <folder_repo>"""
import json, os, shutil, subprocess, sys, tempfile, glob
from PIL import Image

SRC, REPO = sys.argv[1], sys.argv[2]
PDFS = {  # id -> (file sumber, nama di dok/)
    "t1-rab": ("00000517-01.RAB TOILET (KONSTRUKSI - SEBAGIAN INTERIOR) .pdf", "tahap1-rab-spk-toilet.pdf"),
    "t1-kw": ("00000518--KWITANSI TERMIN 1 DAN TERMIN 2 (Project Toilet SVO .pdf", "tahap1-kwitansi-termin-1-2.pdf"),
    "t2-spk": ("00000525-SPK  SVO - Konstruksi Phase 2.pdf", "tahap2-spk-rab-wudu-makan-outdoor.pdf"),
    "t2-inv1": ("00000526-PROJECT KONSTRUKSI SVO - INVOCE TERMIN 1 TAHAP 2.pdf", "tahap2-invoice-termin-1.pdf"),
    "t2-inv2": ("00000531-PROJECT SVO - INVOICE TERMIN 2 TAHAP 2.pdf", "tahap2-invoice-termin-2.pdf"),
    "t2-inv3": ("00000535--PROJECT SV0 - INVOICE TERMIN 3 TAHAP 2.pdf", "tahap2-invoice-termin-3.pdf"),
    "t3-spk": ("00000539-SPK SVO TAHAP 3 - KOSNTRUKSI AREA KERJA.pdf", "tahap3-spk-rab-area-kerja.pdf"),
    "t3-kw1": ("00000540-E-KWITANSI TAHAP 3 -TERMIN 1.pdf", "tahap3-kwitansi-termin-1.pdf"),
    "t3-kw2": ("00000542-TERMIN 2- KONSTRUKSI  TAHAP 3.pdf", "tahap3-kwitansi-termin-2.pdf"),
    "t4-spk": ("00000551-4.SPK KONSTRUKSI TAHAP 4 (FACADE BAWAH + PERCEPATAN.pdf", "tahap4-spk-rab-fasad-bawah-percepatan.pdf"),
    "int-spk": ("00000555-SPK PRODUKSI INTERIOR - SVO.pdf", "interior-spk-rab-produksi.pdf"),
}
TF = {
    "tf-t1-a": "00000519-PHOTO-2026-12-08-16-39-35.jpg",
    "tf-t1-b": "00000520-PHOTO-2026-12-08-16-39-35.jpg",
    "tf-t1-c": "00000521-PHOTO-2026-12-08-16-39-45.jpg",
    "tf-t2-a": "00000527-PHOTO-2026-12-08-16-42-47.jpg",
    "tf-t2-b": "00000530-PHOTO-2026-12-08-16-43-04.jpg",
    "tf-t2-c": "00000534-PHOTO-2026-12-08-16-43-19.jpg",
    "tf-t3-a": "00000541-PHOTO-2026-12-08-16-50-41.jpg",
    "tf-t3-b": "00000543-PHOTO-2026-12-08-16-50-43.jpg",
    "tf-t3-c": "00000544-PHOTO-2026-12-08-16-50-43.jpg",
    "tf-t4-a": "00000550-PHOTO-2026-12-08-16-52-57.jpg",
    "tf-t4-b": "00000549-PHOTO-2026-12-08-16-52-57.jpg",
    "tf-t4-c": "00000548-PHOTO-2026-12-08-16-52-56.jpg",
}
out_img = os.path.join(REPO, "img", "rab"); os.makedirs(out_img, exist_ok=True)
out_dok = os.path.join(REPO, "dok"); os.makedirs(out_dok, exist_ok=True)
meta = {}

def save(im, name):
    im = im.convert("RGB")
    for w in (640, 1600):
        x = im if im.width <= w else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        x.save(os.path.join(out_img, f"{name}-{w}.webp"), "WEBP", quality=80 if w == 1600 else 72, method=6)
    return {"w": min(im.width, 1600), "h": round(im.height * min(im.width, 1600) / im.width)}

for pid, (src, dst) in PDFS.items():
    shutil.copyfile(os.path.join(SRC, src), os.path.join(out_dok, dst))
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["pdftoppm", "-scale-to-x", "1600", "-scale-to-y", "-1", "-png", os.path.join(SRC, src), os.path.join(td, "p")], check=True)
        pages = sorted(glob.glob(os.path.join(td, "p-*.png")))
        hal = []
        for i, p in enumerate(pages, 1):
            name = f"{pid}-p{i:02d}"
            hal.append(dict(f=name, **save(Image.open(p), name)))
    meta[pid] = {"pdf": "dok/" + dst, "kb": round(os.path.getsize(os.path.join(out_dok, dst)) / 1024), "hal": hal}
    print(pid, len(hal), "hal")
for tid, src in TF.items():
    meta[tid] = save(Image.open(os.path.join(SRC, src)), tid)
    print(tid, meta[tid])
json.dump(meta, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rab_meta.json"), "w"), indent=1)
