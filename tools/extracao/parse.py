"""Parse adversaries from the Land of Eem Bestiário PDF (PT-BR) into JSON."""
import fitz, json, re, sys, html

PDF, OUT = sys.argv[1], sys.argv[2]
FIRST, LAST = 11, 189  # pdf pages with adversaries
doc = fitz.open(PDF)

RED, GOLD, INK = 0xEF2700, 0xC68E32, 0x231F20
SECTIONS = {"habilidades", "vulnerabilidades", "social", "combate", "derrota",
            "vitória", "manufatura", "especial", "lacaios", "variantes"}
STAT_LABELS = {"Nível", "Classe", "Classes", "Negociar", "Domar", "Ataque", "Defesa",
               "Bloqueio", "Pavor", "Ações"}


def spans(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            for s in l["spans"]:
                t = s["text"]
                if not t.strip() or s["font"] == "Helvetica":
                    continue
                x0, y0, x1, y1 = s["bbox"]
                # page number / letter tab
                if s["font"] in ("ScarletWood-Bold",) or (s["font"] == "Blackriver-Bold" and round(s["size"]) == 26):
                    continue
                out.append(dict(t=t, font=s["font"], size=round(s["size"]), color=s["color"],
                                x0=x0, y0=y0, x1=x1, y1=y1, xc=(x0 + x1) / 2, yc=(y0 + y1) / 2))
    return out


def col(x):
    return 0 if x < 306 else 1


def is_name(s):
    return s["font"] == "Blackriver-Bold" and s["size"] == 36 and s["color"] == RED


def is_section(s):
    return s["font"] == "Blackriver-Bold" and s["size"] == 18


def clean(t):
    return t.replace(" ", " ").replace("­", "").strip()


monsters = []
cur = None
for pn in range(FIRST, LAST + 1):
    page = doc[pn - 1]
    ss = spans(page)
    # merge multi-line names (same column, stacked)
    raw = [s for s in ss if is_name(s)]
    names = []
    for s in raw:
        if names and col(names[-1]["x0"]) == col(s["x0"]) and 0 < s["y0"] - names[-1]["y0"] < 45:
            a = clean(names[-1]["t"])
            names[-1]["t"] = a + ("" if a.endswith("-") else " ") + clean(s["t"])
            names[-1]["y1"] = s["y1"]
            ss.remove(s)
        else:
            names.append(s)
    # stat-block region per monster: spans between name and first ink body text, same column
    stat_ids = set()
    page_monsters = []
    for n in names:
        c = col(n["x0"])
        region = [s for s in ss if col(s["x0"]) == c and n["y1"] - 5 < s["y0"] < n["y1"] + 100
                  and s["font"].startswith("NewAtten-ExtraBold") and s["size"] == 9]
        labels = [s for s in region if clean(s["t"]) in STAT_LABELS]
        stats = {}
        used = set()
        for lab in labels:
            key = clean(lab["t"])
            cands = [s for s in ss if id(s) not in used and s is not lab and 0 < s["y0"] - lab["y0"] < 22
                     and abs(s["xc"] - lab["xc"]) < 22 and col(s["x0"]) == c]
            cands.sort(key=lambda s: (s["y0"] - lab["y0"]) + abs(s["xc"] - lab["xc"]))
            if cands:
                v = cands[0]
                used.add(id(v))
                stats[key] = clean(v["t"])
                stat_ids.add(id(v))
            stat_ids.add(id(lab))
        kw = [s for s in region if s["color"] == RED and id(s) not in stat_ids]
        for s in kw:
            stat_ids.add(id(s))
        keywords = " ".join(clean(s["t"]) for s in sorted(kw, key=lambda s: s["y0"]))
        keywords = [k.strip() for k in keywords.split(",") if k.strip()]
        icon = None
        for b in page.get_text("dict")["blocks"]:
            pass
        page_monsters.append(dict(name=clean(n["t"]), page=pn, book_page=pn - 1, col=c,
                                  y=n["y0"], stats=stats, keywords=keywords, body=[]))
    stat_ids.update(id(n) for n in names)

    # stream body spans in content order; switch monster when we pass its name
    body = [s for s in ss if id(s) not in stat_ids or is_name(s)]
    for s in body:
        if is_name(s):
            cur = next(m for m in page_monsters if m["name"] == clean(s["t"]) and m["y"] == s["y0"])
            monsters.append(cur)
            continue
        if cur is None:
            continue
        cur["body"].append({k: s[k] for k in ("t", "font", "size", "color", "x0", "y0", "x1", "y1")} | {"page": pn})

json.dump(monsters, open(OUT, "w"), ensure_ascii=False, indent=1)
print(len(monsters), "monsters")
