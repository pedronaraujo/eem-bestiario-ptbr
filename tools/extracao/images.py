"""Extract adversary art and assign to adversaries by page/column."""
import fitz, json, sys, os, unicodedata, re
from PIL import Image
import io

PDF, RAW, OUTDIR = sys.argv[1:4]
doc = fitz.open(PDF)
mons = json.load(open(RAW))
os.makedirs(OUTDIR, exist_ok=True)


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


by_page = {}
for i, m in enumerate(mons):
    by_page.setdefault(m["page"], []).append(i)

last = None
assign = {}  # monster idx -> list of (area, xref, smask, bbox, page)
for pn in range(11, 190):
    page = doc[pn - 1]
    ms = by_page.get(pn, [])
    smasks = {im[0]: im[1] for im in page.get_images(full=True)}
    for info in page.get_image_info(xrefs=True):
        x0, y0, x1, y1 = info["bbox"]
        w, h = x1 - x0, y1 - y0
        xref = info["xref"]
        if not xref or w < 90 or h < 90 or (w > 580 and h > 760):
            continue
        if info["width"] < 150 or info["height"] < 150:
            continue
        # thin decorative strips
        if info["width"] / max(info["height"], 1) > 6 or info["height"] / max(info["width"], 1) > 6:
            continue
        xc = (x0 + x1) / 2
        yc = (y0 + y1) / 2
        pos = (0 if xc < 306 else 1, yc)
        before = [i for i in ms if (mons[i]["col"], mons[i]["y"]) <= pos]
        if before:
            target = before[-1]
        elif last is not None and not assign.get(last):
            target = last  # continuation page, previous adversary still without art
        else:
            target = ms[0] if ms else last
        if target is None:
            continue
        assign.setdefault(target, []).append((w * h, xref, smasks.get(xref, 0), [round(v) for v in info["bbox"]], pn))
    if ms:
        last = ms[-1]


def save(xref, smask, path):
    # Máscara aplicada pelo PIL: fitz.Pixmap(pix, mask) devolvia alfa zerado em alguns JPEG com SMask (ex.: Afundoca).
    img = Image.open(io.BytesIO(doc.extract_image(xref)["image"])).convert("RGB")
    if smask:
        mask = Image.open(io.BytesIO(fitz.Pixmap(doc, smask).tobytes("png"))).convert("L").resize(img.size)
        if mask.getextrema()[1] == 0:
            return  # imagem invisível no PDF (só decoração)
        img.putalpha(mask)
    img.save(path, "WEBP", quality=85, method=4)


jobs = []
report = []
for i, m in enumerate(mons):
    m["slug"] = slug(m["name"])
    imgs = sorted(assign.get(i, []), reverse=True)
    m["art"] = []
    for k, (area, xref, smask, bbox, pn) in enumerate(imgs):
        fn = f"{m['slug']}.webp" if k == 0 else f"{m['slug']}-{k+1}.webp"
        jobs.append((xref, smask, os.path.join(OUTDIR, fn)))
        m["art"].append(dict(file=fn, page=pn, bbox=bbox))
    report.append((m["name"], [a["file"] for a in m["art"]]))

def work(j):
    if not os.path.exists(j[2]):
        save(*j)

from multiprocessing import Pool
with Pool(os.cpu_count()) as pool:
    pool.map(work, jobs, chunksize=1)

json.dump(mons, open(RAW.replace(".json", "_art.json"), "w"), ensure_ascii=False, indent=1)
for r in report:
    if len(r[1]) != 1:
        print(r)
print("no art:", sum(1 for r in report if not r[1]), "multi:", sum(1 for r in report if len(r[1]) > 1))
