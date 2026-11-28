"""Parse the random tables at the end of the Bestiário (pdf pages 191-200)."""
import fitz, json, re, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from render import fmt, join

PDF, OUT = sys.argv[1], sys.argv[2]
doc = fitz.open(PDF)
RANGE = re.compile(r"^\s*(\d+)\s*(?:[–-]\s*(\d+))?\s*\+?\s*$")
DICE = re.compile(r"^\d*d\d+$")



def assign(groups, pn):
    """Attach pending body spans to the row anchor with the nearest vertical centre."""
    for g in groups:
        rows = g.get("rows", [])
        touched = set()
        for s in g.pop("pending", []):
            if not rows:
                continue
            yc = (s["y0"] + s["y1"]) / 2
            r = min(rows, key=lambda r: abs(r["yc"] - yc))
            ci = max((k for k, c in enumerate(g["cols"]) if s["x0"] >= c["x0"] - 3), default=0)
            r.setdefault("spans", {}).setdefault(ci, []).append(s)
            touched.add(id(r))
        for r in rows:
            if "spans" in r:
                for ci, sp in r.pop("spans").items():
                    sp.sort(key=lambda s: (round(s["y0"]), s["x0"]))
                    cell, ly = "", None
                    for s in sp:
                        cell = (cell + fmt(s)) if ly is not None and abs(s["y0"] - ly) < 3 else join(cell, fmt(s))
                        ly = s["y0"]
                    r["cells"][ci] = cell
        g["rows"] = []

tables = []
cur = None  # current table
groups = []
title = None
intro = []

for pn in range(191, 201):
    page = doc[pn - 1]
    ss = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            for s in l["spans"]:
                if not s["text"].strip() or s["font"] in ("Helvetica", "ScarletWood-Bold"):
                    continue
                if s["font"] == "Blackriver-Bold" and round(s["size"]) == 26:
                    continue
                x0, y0, x1, y1 = s["bbox"]
                ss.append(dict(t=s["text"], font=s["font"], size=round(s["size"]), color=s["color"],
                               x0=x0, y0=y0, x1=x1, y1=y1, page=pn))
    ss.sort(key=lambda s: (round(s["y0"]), s["x0"]))
    for g in groups:
        g["rows"] = []
    i = 0
    while i < len(ss):
        s = ss[i]
        t = s["t"].replace(" ", " ").strip()
        if s["font"].startswith("BuenaPark") or (s["font"] == "Blackriver-Bold" and s["size"] == 18):
            if s["font"].startswith("BuenaPark") and t.startswith("Tabelas de Terreno"):
                parent = "Terreno"
                i += 1
                continue
            assign(groups, pn)
            groups = []
            title = t
            intro = []
            cur = None
            i += 1
            continue
        if s["font"] == "Blackriver-Bold" and s["size"] == 11 and s["color"] == 0xFFFFFF:
            # header row: collect all header spans on this line
            hdr = [h for h in ss if h["font"] == "Blackriver-Bold" and h["size"] == 11 and abs(h["y0"] - s["y0"]) < 3]
            hdr.sort(key=lambda h: h["x0"])
            assign(groups, pn)
            groups = []
            for h in hdr:
                ht = h["t"].strip()
                if DICE.match(ht):
                    groups.append(dict(dice=ht, x0=h["x0"], cols=[]))
                else:
                    groups[-1]["cols"].append(dict(name=ht, x0=h["x0"]))
            if cur is None or cur["title"] != title:
                cur = dict(title=title, formula=groups[0]["dice"], columns=[c["name"] for c in groups[0]["cols"]],
                           intro=" ".join(intro), rows=[], page=pn)
                tables.append(cur)
            for g in groups:
                g["row"] = None
            i += len(hdr)
            continue
        if not groups:
            intro.append(t)
            i += 1
            continue
        # body span: which group?
        g = max((g for g in groups if s["x0"] >= g["x0"] - 10), key=lambda g: g["x0"], default=groups[0])
        first_col_x = g["cols"][0]["x0"] if g["cols"] else g["x0"] + 30
        if s["x0"] < first_col_x - 3:
            m = RANGE.match(t)
            if m:
                lo = int(m.group(1)); hi = int(m.group(2) or m.group(1))
                if lo == 0 and hi == 0:
                    lo = hi = 100
                if hi < lo:  # '00' or 100
                    hi = 100
                g["row"] = dict(range=[lo, hi], cells=[""] * len(g["cols"]), yc=(s["y0"] + s["y1"]) / 2, page=pn, gx=g["x0"])
                cur["rows"].append(g["row"])
                g.setdefault("rows", []).append(g["row"])
            i += 1
            continue
        g.setdefault("pending", []).append(s)
        i += 1
    assign(groups, pn)

for t in tables:
    t["rows"].sort(key=lambda r: r["range"][0])
    for r in t["rows"]:
        [r.pop(k, None) for k in ("yc", "page", "gx")]
        r["cells"] = [re.sub(r"\s+", " ", c).strip() for c in r["cells"]]
json.dump(tables, open(OUT, "w"), ensure_ascii=False, indent=1)
for t in tables:
    rs = t["rows"]
    cover = sum(r["range"][1] - r["range"][0] + 1 for r in rs)
    print(t["title"], t["formula"], t["columns"], len(rs), "cover", cover, rs[0]["range"], rs[-1]["range"])
