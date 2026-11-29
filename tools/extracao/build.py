"""Build Foundry source JSON (packs/_source) + token art for the eem-bestiario-ptbr module."""
import json, re, sys, os, hashlib, shutil
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from render import render

RAW, TABLES, TOCTXT, ART, REPO = sys.argv[1:6]
MOD = "eem-bestiario-ptbr"
ROOT = f"modules/{MOD}"
mons = json.load(open(RAW))
tables = json.load(open(TABLES))

ALPH = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def fid(key):
    h = hashlib.sha256(key.encode()).digest()
    return "".join(ALPH[b % 62] for b in h[:16])


STATS = {
    "coreVersion": "14.369", "systemId": "land-of-eem-rpg", "systemVersion": "2.2.4",
    "createdTime": 1795875000000, "modifiedTime": 1795875000000, "lastModifiedBy": None,
    "compendiumSource": None, "duplicateSource": None, "exportSource": None,
}

# ---------- proper names from the table of contents ----------
toc_txt = open(TOCTXT).read()
toc_txt = toc_txt[toc_txt.index("BESTIÁRIO 10"):toc_txt.index("Licenciado", toc_txt.index("Quob"))]
toc = {}
for a, _ in re.findall(r"([A-ZÁÉÍÓÚÂÊÔÃÕÇ][^.\d]*?)\s*\.{2,}\s*(\d+)", toc_txt):
    toc[a.strip().lower()] = a.strip()

SMALL = {"de", "do", "da", "das", "dos", "e"}


def proper(n):
    for k, v in toc.items():
        if k == n:
            return v
    for k, v in toc.items():
        if k.endswith(" " + n) or (k.endswith(n) and len(k) - len(n) <= 2):
            return v[len(v) - len(n):]
    return " ".join(w if w in SMALL else w[:1].upper() + w[1:] for w in n.split(" "))


def tidy(h):
    h = h.replace("</strong><strong>", "").replace("- -", "-")
    h = re.sub(r"-\s+(?=[A-ZÀ-Ý])", "-", h)
    h = re.sub(r"\s+", " ", h)
    return h.strip()


CLASS = {"Cp": "goon", "B": "bruiser", "Cm": "champion"}
COURAGE = {"goon": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "bruiser": [0, 4, 7, 11, 14, 18, 21, 26, 28, 32, 35],
           "champion": [0, 7, 13, 20, 26, 33, 39, 46, 52, 59, 65]}
METTLE = {"goon": -2, "bruiser": 0, "champion": 2}
TYPE_LABEL = {"creature": "Criaturas", "critter": "Bichos", "creeper": "Rastejantes"}


def num(s, default=0):
    s = (s or "").replace("–", "-").replace("+", "").strip()
    m = re.match(r"-?\d+", s)
    return int(m.group()) if m else default


def token_size(kw):
    kws = " ".join(kw)
    first = re.split(r"[/,]", kws)[0] if kws else ""
    for k, s in (("Enorme", 3), ("Grande", 2), ("Minúsculo", 0.5), ("Pequeno", 1), ("Médio", 1)):
        if k in first:
            return s
    for k, s in (("Enorme", 3), ("Grande", 2)):
        if k in kws:
            return s
    return 1


os.makedirs(f"{REPO}/assets/art", exist_ok=True)
os.makedirs(f"{REPO}/assets/tokens", exist_ok=True)
src_a = f"{REPO}/packs/_source/adversarios"
src_t = f"{REPO}/packs/_source/tabelas"
for d in (src_a, src_t):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)

folders = {}
for t, label in TYPE_LABEL.items():
    _id = fid("folder-" + t)
    folders[t] = _id
    json.dump({"_id": _id, "name": label, "type": "Actor", "folder": None, "sorting": "a", "sort": 0,
               "color": None, "description": "", "flags": {}, "_stats": STATS, "_key": f"!folders!{_id}"},
              open(f"{src_a}/_folder_{t}.json", "w"), ensure_ascii=False, indent=1)

actor_ids = {}
index = []
for m in mons:
    st = m["stats"]
    name = proper(m["name"])
    if "Negociar" in st:
        atype, parley = "creature", st["Negociar"]
    elif "Domar" in st:
        atype, parley = "critter", st["Domar"]
    else:
        atype, parley = "creeper", ""
    classes = [c.strip() for c in (st.get("Classes") or st.get("Classe") or "").split(",") if c.strip()]
    cls = "bruiser" if "B" in classes else (CLASS.get(classes[0]) if classes else "")
    lv = st.get("Nível", "")
    lvmin = num(lv.split("–")[0].split("-")[0], 1) or 1
    courage = COURAGE[cls][lvmin] if cls else 0
    pavor = st.get("Pavor", "")
    dm = re.match(r"\s*\d*d(\d+)\s*([+-]\s*\d+)?", pavor)
    dread_die = f"d{dm.group(1)}" if dm else "d4"
    dread_mod = int(dm.group(2).replace(" ", "")) if dm and dm.group(2) else 0
    keywords = [re.sub(r"-\s+", "", k) for k in m["keywords"]]
    slug = m["slug"]
    _id = fid("actor-" + slug)
    actor_ids[m["name"].lower()] = (_id, name)

    # art
    art_main = m["art"][0]["file"] if m["art"] else None
    for a in m["art"]:
        shutil.copy(f"{ART}/{a['file']}", f"{REPO}/assets/art/{a['file']}")
    img = f"{ROOT}/assets/art/{art_main}" if art_main else "systems/land-of-eem-rpg/assets/tokens/adversary.webp"
    tok = img
    if art_main:
        im = Image.open(f"{ART}/{art_main}")
        im.thumbnail((512, 512))
        im.save(f"{REPO}/assets/tokens/{art_main}", "WEBP", quality=85, method=4)
        tok = f"{ROOT}/assets/tokens/{art_main}"

    head = []
    if lv or classes:
        cl = ", ".join(classes)
        head.append(f"<p><strong>Nível</strong> {lv} · <strong>Classes</strong> {cl}</p>" if lv else "")
    head.append(f"<p><em>Bestiário Vol. 1, pág. {m['book_page']}</em></p>")
    extra = "".join(f'<p><img src="{ROOT}/assets/art/{a["file"]}" /></p>' for a in m["art"][1:])
    desc = tidy("".join(head) + render(m["body"]) + extra)

    size = token_size(keywords)
    actor = {
        "_id": _id, "name": name, "type": "adversary", "img": img, "folder": folders[atype],
        "system": {
            "actions": num(st.get("Ações"), 1) if atype != "creeper" else 1,
            "attack": max(0, num(st.get("Ataque"))),
            "block": max(0, num(st.get("Bloqueio"))),
            "class": cls,
            "courage": {"max": courage, "value": courage},
            "defense": max(-3, num(st.get("Defesa"))),
            "description": desc,
            "dread": pavor,
            "dreadDie": dread_die,
            "dreadMod": dread_mod,
            "keywords": keywords,
            "level": lvmin,
            "parley": parley,
            "type": atype,
            "skills": {"mettle": METTLE.get(cls, 0)},
        },
        "prototypeToken": {
            "name": name, "displayName": 20, "actorLink": False, "disposition": -1,
            "width": size, "height": size,
            "texture": {"src": tok, "scaleX": 1, "scaleY": 1, "fit": "contain"},
            "ring": {"enabled": False},
            "bar1": {"attribute": "courage"}, "displayBars": 20,
            "lockRotation": True,
        },
        "items": [], "effects": [], "sort": 0, "ownership": {"default": 0},
        "flags": {MOD: {"levelRange": lv, "classes": classes, "page": m["book_page"]}},
        "_stats": STATS, "_key": f"!actors!{_id}",
    }
    json.dump(actor, open(f"{src_a}/{slug}.json", "w"), ensure_ascii=False, indent=1)
    index.append(dict(name=name, id=_id, type=atype, level=lv, classes=classes, page=m["book_page"], art=bool(art_main)))

# ---------- roll tables ----------
ALIASES = {"diabrete": "familiar diabrete"}
tfold = fid("folder-terreno")
json.dump({"_id": tfold, "name": "Tabelas de Terreno", "type": "RollTable", "folder": None, "sorting": "a", "sort": 0,
           "color": None, "description": "", "flags": {}, "_stats": STATS, "_key": f"!folders!{tfold}"},
          open(f"{src_t}/_folder_terreno.json", "w"), ensure_ascii=False, indent=1)
unmatched = []
for n, t in enumerate(tables):
    terrain = t["columns"] == ["adversários"]
    title = t["title"] if not terrain else t["title"][:1].upper() + t["title"][1:]
    _id = fid("table-" + title)
    results = []
    for k, r in enumerate(t["rows"]):
        rid = fid(f"result-{title}-{k}")
        cells = [tidy(c) for c in r["cells"]]
        base = {"_id": rid, "weight": 1, "range": r["range"], "drawn": False, "flags": {}, "_stats": STATS,
                "_key": f"!tables.results!{_id}.{rid}"}
        if terrain:
            nm = re.sub(r"<[^>]+>", "", cells[0]).strip()
            key = ALIASES.get(nm.lower(), nm.lower())
            if key in actor_ids:
                aid, aname = actor_ids[key]
                base.update(type="document", name=aname, description="",
                            documentUuid=f"Compendium.{MOD}.adversarios.Actor.{aid}",
                            img=next(f"{ROOT}/assets/tokens/{m['art'][0]['file']}" for m in mons if m["name"].lower() == key and m["art"]))
            else:
                unmatched.append(nm)
                base.update(type="text", name=nm, description="", img="icons/svg/d20-black.svg")
        elif len(cells) == 2:
            base.update(type="text", name=re.sub(r"<[^>]+>", "", cells[0]).strip(), description=cells[1],
                        img="icons/svg/d20-black.svg")
        else:
            base.update(type="text", name="", description=cells[0], img="icons/svg/d20-black.svg")
        results.append(base)
    desc = f"<p>{t['intro']}</p>" if t["intro"] else ""
    if terrain:
        desc += "<p>Adversários encontrados neste terreno (Bestiário Vol. 1).</p>"
    table = {"_id": _id, "name": title if not terrain else f"Terreno: {title}", "img": "systems/land-of-eem-rpg/assets/tokens/roll.webp",
             "description": desc, "results": results, "formula": t["formula"], "replacement": True, "displayRoll": True,
             "folder": tfold if terrain else None, "sort": n * 1000, "ownership": {"default": 0}, "flags": {},
             "_stats": STATS, "_key": f"!tables!{_id}"}
    json.dump(table, open(f"{src_t}/{fid('f'+title)}_{re.sub(r'[^a-z]+', '-', title.lower())}.json", "w"), ensure_ascii=False, indent=1)

json.dump(index, open(f"{REPO}/packs/_source/indice.json", "w"), ensure_ascii=False, indent=1)
print("actors", len(index), "tables", len(tables), "unmatched", unmatched)
