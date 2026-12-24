#!/usr/bin/env python3
"""Gabungkan template.html + data/*.json -> index.html, sambil mengecek semua angka.

Pakai:  python3 build.py
Gagal (exit 1) kalau ada data yang tidak konsisten, supaya angka salah tidak ikut online.
"""
import datetime, json, os, re, sys
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.abspath(__file__))
D = lambda *p: os.path.join(ROOT, *p)
err = []


def load(name):
    with open(D("data", name), encoding="utf-8") as f:
        return json.load(f)


iu, ds, rv, rb, bl = load("iuran.json"), load("desain.json"), load("renovasi.json"), load("rab.json"), load("belanja.json")


def okdate(s):
    try:
        return isinstance(s, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) and datetime.date.fromisoformat(s)
    except ValueError:
        return False


def nonneg_int(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0

# ---------- cek data iuran ----------
names = [a["nama"] for a in iu["anggota"]]
if len(set(names)) != len(names):
    err.append("Ada nama anggota ganda.")
paid = {}
seen = set()
prev = ""
for p in iu["pembayaran"]:
    if p["nama"] not in names:
        err.append(f"Pembayaran atas nama '{p['nama']}' tidak ada di daftar anggota (cek ejaan).")
    if not nonneg_int(p["nominal"]) or p["nominal"] <= 0:
        err.append(f"Nominal pembayaran tidak valid: {p}")
    if not okdate(p["tanggal"]):
        err.append(f"Format tanggal harus YYYY-MM-DD: {p}")
    elif p["tanggal"] < prev:
        err.append(f"Pembayaran harus urut tanggal (baris baru di PALING BAWAH): {p}")
    else:
        prev = p["tanggal"]
    key = (p["tanggal"], p["nama"], p["nominal"], p.get("keterangan", ""))
    if key in seen and not p.get("duplikat_ok"):
        err.append(f"Baris pembayaran ganda (sama persis): {p}. Kalau memang 2x bayar, beri keterangan berbeda.")
    seen.add(key)
    paid[p["nama"]] = paid.get(p["nama"], 0) + p["nominal"]
if not okdate(iu.get("posisi_data")):
    err.append("posisi_data harus YYYY-MM-DD.")
elif prev and iu["posisi_data"] < prev:
    err.append(f"posisi_data ({iu['posisi_data']}) lebih lama dari pembayaran terakhir ({prev}).")
sk = iu["subsidi_kantor"]
if not nonneg_int(sk.get("diterima", 0)) or sk.get("diterima", 0) > sk["nominal"]:
    err.append("subsidi_kantor.diterima harus angka 0..nominal.")
if not nonneg_int(sk["nominal"]) or not nonneg_int(sk.get("nominal_lama", 0)):
    err.append("subsidi_kantor.nominal / nominal_lama harus angka >= 0.")

kg = iu.get("kenaikan_grup") or {}
if kg and (kg.get("grup") not in ("G1", "G2") or not nonneg_int(kg.get("persen")) or not okdate(kg.get("tanggal")) or not kg.get("untuk")):
    print("GAGAL — kenaikan_grup harus berisi grup G1/G2, persen, tanggal YYYY-MM-DD, dan untuk.")
    sys.exit(1)
NUM = ("staff", "jd_bawah", "de_bawah", "iuran_pribadi", "tarif_staff", "tarif_jd", "tanggungan", "komitmen_budget", "kewajiban")
for a in iu["anggota"]:
    if a["posisi"] not in ("Komitmen", "DE", "JD"):
        err.append(f"{a['nama']}: posisi harus Komitmen / DE / JD.")
    if a["grup"] not in ("G1", "G2", "-"):
        err.append(f"{a['nama']}: grup harus G1 / G2 / -.")
    bad = [k for k in NUM if not nonneg_int(a.get(k))] + [k for k in ("tambahan_rab", "tambahan_belanja", "kenaikan_grup") if not nonneg_int(a.get(k, 0))]
    if bad:
        err.append(f"{a['nama']}: field harus angka bulat >= 0: {bad}")
        continue
    if a["kewajiban"] <= 0:
        err.append(f"{a['nama']}: kewajiban harus > 0.")
    t = a["staff"] * a["tarif_staff"] + a["jd_bawah"] * a["tarif_jd"]
    if t != a["tanggungan"]:
        err.append(f"{a['nama']}: tanggungan {a['tanggungan']} != staff×tarif + JD×tarif ({t})")
    dasar = a["iuran_pribadi"] + a["tanggungan"] + a["komitmen_budget"]
    k = dasar + a.get("tambahan_rab", 0) + a.get("tambahan_belanja", 0) + a.get("kenaikan_grup", 0)
    if k != a["kewajiban"]:
        err.append(f"{a['nama']}: kewajiban {a['kewajiban']} != pribadi + tanggungan + komitmen + tambahan_rab + tambahan_belanja + kenaikan_grup ({k})")
    # kenaikan iuran satu grup (24 Des 2026: G2 naik 50%); "kenaikan_genap": true = nominalnya digenapkan manual
    naik = a.get("kenaikan_grup", 0)
    if a["grup"] != kg.get("grup"):
        if naik:
            err.append(f"{a['nama']}: kenaikan_grup hanya untuk grup {kg.get('grup')}.")
    elif naik * 100 != dasar * kg["persen"] and not (a.get("kenaikan_genap") and naik * 100 > dasar * kg["persen"]):
        err.append(f"{a['nama']}: kenaikan_grup {naik} != {kg['persen']}% x {dasar}.")
    if paid.get(a["nama"], 0) > a["kewajiban"]:
        if any(p.get("talangan") for p in iu["pembayaran"] if p["nama"] == a["nama"]):
            print(f"  catatan: kewajiban {a['nama']} di web = {paid[a['nama']]} (dasar {a['kewajiban']} + tambahan pembayaran {paid[a['nama']] - a['kewajiban']}).")
        elif any(p.get("lebih_ok") for p in iu["pembayaran"] if p["nama"] == a["nama"]):
            print(f"  catatan: {a['nama']} membayar lebih dari kewajiban (lebih_ok).")
        else:
            err.append(f"{a['nama']}: total bayar {paid[a['nama']]} > kewajiban {a['kewajiban']}. Cek baris ganda; kalau memang lebih, beri \"lebih_ok\": true.")

tot_kew = sum(a["kewajiban"] for a in iu["anggota"])

masuk = sum(p["nominal"] for p in iu["pembayaran"])
sisa = sum(max(0, a["kewajiban"] - paid.get(a["nama"], 0)) for a in iu["anggota"])
st = {"Lunas": 0, "Sebagian": 0, "Belum bayar": 0}
for a in iu["anggota"]:
    d = paid.get(a["nama"], 0)
    st["Lunas" if d >= a["kewajiban"] else "Sebagian" if d else "Belum bayar"] += 1

# ---------- cek RAB & pembayaran vendor ----------
# "di_luar_target": true (Coffeeshop) = tampil di web, tapi tidak masuk target dana kantor maupun talangan
rb_nilai = sum(k["nilai"] for k in rb["kontrak"] if not k.get("di_luar_target"))
rb_paid = 0
if not okdate(rb.get("per_tanggal")):
    err.append("rab.json: per_tanggal harus YYYY-MM-DD.")
naik_grup = sum(a.get("kenaikan_grup", 0) for a in iu["anggota"])  # kenaikan iuran grup (G2) = mengurangi bagian RAB yang ditanggung Zainal
rab_total = rb["sewa"]["nominal"] + rb_nilai
# pembelian di luar vendor (belanja.json) = menambah target dana, ditalangi Zainal dan masuk kewajibannya
# (tambahan_belanja); iuran anggota lain tidak naik. Bagian tanpa tambahan_belanja = "bersama" (belum ada penanggungnya)
bl_nilai = bl_paid = 0
bl_ids = set()
for it in bl["item"]:
    nm = f"belanja.json: {it.get('id')}"
    if not it.get("id") or it["id"] in bl_ids or not it.get("judul") or not it.get("penjual"):
        err.append(f"{nm}: id (unik), judul, dan penjual wajib diisi.")
    bl_ids.add(it.get("id"))
    if not nonneg_int(it.get("nilai")) or it["nilai"] <= 0 or not okdate(it.get("tanggal")):
        err.append(f"{nm}: nilai / tanggal tidak valid.")
        continue
    if "harga" in it and it.get("jumlah", 0) * it["harga"] != it["nilai"]:
        err.append(f"{nm}: jumlah x harga ({it.get('jumlah', 0) * it['harga']}) != nilai ({it['nilai']}).")
    prev_b, ip = "", 0
    for b in it["bayar"]:
        if not okdate(b.get("tanggal")) or not nonneg_int(b.get("nominal")) or b["nominal"] <= 0 or b["tanggal"] < prev_b:
            err.append(f"{nm}: pembayaran tidak valid / tidak urut: {b}")
            continue
        prev_b = b["tanggal"]
        ip += b["nominal"]
    if ip > it["nilai"]:
        err.append(f"{nm}: dibayar ({ip}) melebihi nilai ({it['nilai']}).")
    bl_nilai += it["nilai"]
    bl_paid += ip
    for f in [x["f"] for x in it.get("foto", [])] + [h["f"] for d in it.get("dok", []) for h in d["hal"]] + [b["bukti"]["f"] for b in it["bayar"] if b.get("bukti")]:
        for w in (640, 1600):
            if not os.path.exists(D("img", "rab", f"{f}-{w}.webp")):
                err.append(f"Gambar belanja hilang: img/rab/{f}-{w}.webp")
    for d in it.get("dok", []):
        if not os.path.exists(D(d["pdf"])) or not d["hal"]:
            err.append(f"PDF hilang / tanpa halaman: {d['pdf']}")
if rab_total + bl_nilai != iu["target"]:
    err.append(f"Target ({iu['target']}) harus = sewa ({rb['sewa']['nominal']}) + total nilai kontrak vendor ({rb_nilai}) + pembelian di luar vendor ({bl_nilai}) = {rab_total + bl_nilai}.")
tambahan_bl = sum(a.get("tambahan_belanja", 0) for a in iu["anggota"])
bl_bersama = bl_nilai - tambahan_bl
if bl_bersama < 0:
    err.append(f"Total tambahan_belanja anggota ({tambahan_bl}) melebihi total pembelian di luar vendor ({bl_nilai}).")
if tot_kew + sk["nominal"] + bl_bersama != iu["target"]:
    err.append(f"Total kewajiban {tot_kew} + subsidi {sk['nominal']} + pembelian bersama yang belum dibagi {bl_bersama} != target {iu['target']}")
tambahan = sum(a.get("tambahan_rab", 0) for a in iu["anggota"])
# kenaikan RAB = kenaikan subsidi kantor (mis. jadi 50% sewa) + total tambahan_rab anggota (ditanggung Zainal)
sk_lama = sk.get("nominal_lama", sk["nominal"])
subsidi_naik = sk["nominal"] - sk_lama if nonneg_int(sk["nominal"]) and nonneg_int(sk_lama) else 0
if rab_total - rb["target_lama"] != subsidi_naik + naik_grup + tambahan:
    err.append(f"Kenaikan RAB ({rab_total - rb['target_lama']}) harus = kenaikan subsidi ({subsidi_naik}) + kenaikan iuran grup ({naik_grup}) + total tambahan_rab anggota ({tambahan}).")
if "persen_sewa" in sk and (not nonneg_int(sk["persen_sewa"]) or sk["nominal"] * 100 != rb["sewa"]["nominal"] * sk["persen_sewa"]):
    err.append(f"subsidi_kantor.nominal ({sk['nominal']}) harus = {sk['persen_sewa']}% x sewa ({rb['sewa']['nominal']}).")
# pembayaran sewa (dari dana anggota); bagian subsidi (persen_sewa) tidak boleh ikut dicatat di sini
sewa_paid, prev_b = 0, ""
sewa_bayar = rb["sewa"].get("bayar", [])
if not isinstance(sewa_bayar, list):
    err.append("rab.json: sewa.bayar harus daftar [ ... ].")
    sewa_bayar = []
for b in sewa_bayar:
    if not isinstance(b, dict):
        err.append(f"rab.json: pembayaran sewa tidak valid: {b}")
    elif not okdate(b.get("tanggal")) or not nonneg_int(b.get("nominal")) or b["nominal"] <= 0 or b["tanggal"] < prev_b:
        err.append(f"rab.json: pembayaran sewa tidak valid / tidak urut: {b}")
    else:
        prev_b = b["tanggal"]
        sewa_paid += b["nominal"]
sewa_subsidi = sk["nominal"] if "persen_sewa" in sk and nonneg_int(sk["nominal"]) else 0
if nonneg_int(rb["sewa"].get("nominal")) and sewa_paid + sewa_subsidi > rb["sewa"]["nominal"]:
    err.append(f"rab.json: bayar sewa ({sewa_paid})" + (f" + subsidi sewa ({sewa_subsidi})" if sewa_subsidi else "") + f" melebihi nilai sewa ({rb['sewa']['nominal']}).")
ids = set()
for k in rb["kontrak"]:
    if k["id"] in ids:
        err.append(f"rab.json: id kontrak ganda {k['id']}")
    ids.add(k["id"])
    if not nonneg_int(k["nilai"]) or not nonneg_int(k.get("pph23", 0)) or not okdate(k.get("tanggal")):
        err.append(f"rab.json: nilai/pph23/tanggal kontrak {k['id']} tidak valid.")
    prev_b = ""
    for b in k["bayar"]:
        if not okdate(b["tanggal"]) or not nonneg_int(b["nominal"]) or b["nominal"] <= 0:
            err.append(f"rab.json: pembayaran vendor tidak valid: {b}")
        elif b["tanggal"] < prev_b:
            err.append(f"rab.json: pembayaran {k['id']} harus urut tanggal: {b}")
        else:
            prev_b = b["tanggal"]
        if b.get("bukti"):
            for w in (640, 1600):
                if not os.path.exists(D("img", "rab", f"{b['bukti']['f']}-{w}.webp")):
                    err.append(f"Bukti transfer hilang: img/rab/{b['bukti']['f']}-{w}.webp")
    kp = sum(b["nominal"] for b in k["bayar"])
    if not k.get("di_luar_target"):
        rb_paid += kp
    if kp > k["nilai"]:
        err.append(f"rab.json: pembayaran {k['id']} ({kp}) melebihi nilai kontrak ({k['nilai']}).")
    for dk in k["dok"]:
        if not os.path.exists(D(dk["pdf"])):
            err.append(f"PDF hilang: {dk['pdf']}")
        if not dk["hal"]:
            err.append(f"Dokumen {dk['id']} tanpa halaman.")
        for h in dk["hal"]:
            for w in (640, 1600):
                if not os.path.exists(D("img", "rab", f"{h['f']}-{w}.webp")):
                    err.append(f"Halaman dokumen hilang: img/rab/{h['f']}-{w}.webp")

# ---------- cek talangan Zainal (24 Des 2026) ----------
# talangan = transfer ke vendor + bayar sewa + bayar pembelian di luar vendor - semua pembayaran lain; iuran anggota lain yang masuk menguranginya
tl = [p for p in iu["pembayaran"] if p.get("talangan")]
if len(tl) != 1:
    err.append("iuran.json: harus ada tepat satu baris pembayaran \"talangan\": true (Zainal).")
elif nonneg_int(tl[0].get("nominal")):
    harus = rb_paid + sewa_paid + bl_paid - (masuk - tl[0]["nominal"])
    if tl[0]["nominal"] != harus:
        err.append(f"Baris talangan {tl[0]['nama']} ({tl[0]['nominal']}) harus {harus} (transfer ke vendor {rb_paid} + bayar sewa {sewa_paid} + pembelian di luar vendor {bl_paid} - pembayaran lain {masuk - tl[0]['nominal']})." + (" Kalau ini pembayaran baru yang ditalangi Zainal, tambahkan baris Zainal sendiri (langsung: true), jangan menaikkan baris talangan." if harus > tl[0]["nominal"] else "" if harus > 0 else " Hasilnya <= 0: kurangi baris langsung Zainal berikutnya (17 Des, Rp300 jt); tanyakan ke pemilik."))

# ---------- cek gambar ----------
for a in ds["area"]:
    for g in a["gambar"]:
        for w in (640, 1600):
            if not os.path.exists(D("img", "desain", f"{g['f']}-{w}.webp")):
                err.append(f"Gambar desain hilang: img/desain/{g['f']}-{w}.webp")
for e in rv["entri"]:
    for f in e.get("foto", []):
        for w in (640, 1600):
            if not os.path.exists(D("img", "progres", f"{f['f']}-{w}.webp")):
                err.append(f"Foto progres hilang: img/progres/{f['f']}-{w}.webp")
dates = [e["tanggal"] for e in rv["entri"]]
for d in dates + [ds.get("tanggal")] + [k["tanggal"] for k in rv.get("keputusan", [])] + ([rv["kondisi"]["per_tanggal"]] if rv.get("kondisi") else []):
    if not okdate(d):
        err.append(f"Tanggal tidak valid (harus YYYY-MM-DD): {d}")
if dates != sorted(dates, reverse=True):
    err.append("Entri renovasi harus urut dari tanggal terbaru ke terlama.")
for k in (rv.get("kondisi") or {}).get("area", []):
    if k.get("status") not in ("selesai", "berjalan", "persiapan"):
        err.append(f"Status kondisi area harus selesai/berjalan/persiapan: {k}")
for e in rv["entri"]:
    if e.get("link") and e["link"] not in ("ringkasan", "skema", "pembayaran", "rab", "belanja", "desain", "renovasi"):
        err.append(f"link entri renovasi tidak dikenal: {e['link']}")
for f in ("entrance-1", "workstation-3", "meeting-besar-3", "dapur-2"):
    if not os.path.exists(D("img", "desain", f"{f}-640.webp")):
        err.append(f"Gambar yang dipakai template hilang: img/desain/{f}-640.webp")

if err:
    print("GAGAL — data perlu diperbaiki dulu:")
    for e in err:
        print("  -", e)
    sys.exit(1)

# ---------- tulis index.html ----------
def rp(n):
    return "Rp" + f"{n:,}".replace(",", ".")


def rpk(n):
    for div, u, dp in ((10**9, " miliar", "0.001"), (10**6, " juta", "0.01")):
        if n >= div:
            v = (Decimal(n) / div).quantize(Decimal(dp), rounding=ROUND_HALF_UP)
            v = format(v, "f").rstrip("0").rstrip(".").replace(".", ",")
            return f"Rp{v}{u}"
    return rp(n)


BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]


def tgl_id(s):
    d = datetime.date.fromisoformat(s)
    return f"{d.day} {BULAN[d.month - 1]} {d.year}"


def js(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


terkumpul = masuk + iu["subsidi_kantor"].get("diterima", 0)
html = open(D("template.html"), encoding="utf-8").read()
for k, v in {
    "/*DATA_IURAN*/": js(iu),
    "/*DATA_DESAIN*/": js(ds),
    "/*DATA_RENOVASI*/": js(rv),
    "/*DATA_RAB*/": js(rb),
    "/*DATA_BELANJA*/": js(bl),
    "/*OG_TERKUMPUL*/": rpk(terkumpul),
    "/*OG_TANGGAL*/": tgl_id(iu["posisi_data"]),
    "/*OG_TARGET*/": rpk(iu["target"]),
}.items():
    assert html.count(k) == 1, k
    html = html.replace(k, v)
with open(D("index.html"), "w", encoding="utf-8") as f:
    f.write(html)

print("OK — index.html dibuat")
print(f"  posisi data      : {iu['posisi_data']}")
print(f"  target           : {rp(iu['target'])}")
print(f"  total kewajiban  : {rp(tot_kew)}  ({len(names)} nama)")
print(f"  sudah masuk      : {rp(terkumpul)}  ({terkumpul / iu['target'] * 100:.1f}% target)")
print(f"  sisa kewajiban   : {rp(sisa)}")
print(f"  belum masuk      : {rp(iu['target'] - terkumpul)}")
print(f"  status           : {st}")
print(f"  biaya (target)   : sewa {rp(rb['sewa']['nominal'])} + kontrak vendor {rp(rb_nilai)} + pembelian di luar vendor {rp(bl_nilai)}" + f"  (kenaikan RAB dari target lama: subsidi naik {rp(subsidi_naik)} + iuran grup naik {rp(naik_grup)} + ditanggung anggota {rp(tambahan)})")
print(f"  subsidi kantor   : {rp(sk['nominal'])}" + (f"  ({sk['dasar']})" if sk.get("dasar") else ""))
print(f"  bayar ke vendor  : {rp(rb_paid)} dari {rp(rb_nilai)}  (sisa {rp(rb_nilai - rb_paid)})")
for k in rb["kontrak"]:
    if k.get("di_luar_target"):
        print(f"  di luar target   : {k['judul']} {rp(k['nilai'])}, dibayar {rp(sum(b['nominal'] for b in k['bayar']))}")
print(f"  bayar sewa       : {rp(sewa_paid)} dari {rp(rb['sewa']['nominal'])}  (+ subsidi {rp(sk['nominal'])} {sk['status']})")
print(f"  di luar vendor   : {len(bl['item'])} pembelian, {rp(bl_paid)} dari {rp(bl_nilai)}  (sisa {rp(bl_nilai - bl_paid)}; masuk kewajiban anggota {rp(tambahan_bl)}, belum ada penanggungnya {rp(bl_bersama)})")
if masuk > rb_paid + sewa_paid + bl_paid:
    print(f"  iuran belum dipakai: {rp(masuk - rb_paid - sewa_paid - bl_paid)}  (iuran masuk {rp(masuk)} - transfer ke vendor - bayar sewa - pembelian)")
elif masuk < rb_paid + sewa_paid + bl_paid:
    print(f"  PERHATIAN        : total iuran tercatat {rp(masuk)} < transfer ke vendor {rp(rb_paid)} + bayar sewa {rp(sewa_paid)} + pembelian {rp(bl_paid)} (kurang {rp(rb_paid + sewa_paid + bl_paid - masuk)}).")
    print("                     Sesuaikan baris talangan Zainal.")
print(f"  render desain    : {sum(len(a['gambar']) for a in ds['area'])} gambar, {sum(1 for a in ds['area'] if a['gambar'])} area")
print(f"  entri renovasi   : {len(rv['entri'])} ({sum(len(e.get('foto', [])) for e in rv['entri'])} foto)")
