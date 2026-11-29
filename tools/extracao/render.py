"""Render parsed body spans of each adversary into HTML for system.description."""
import html, re

RED, GOLD = 0xEF2700, 0xC68E32


def esc(t):
    t = html.escape(t, quote=False)
    # [tag] -> system black keyword enricher
    return re.sub(r"\[([^\]]+)\]", r"#[\1]", t)


def fmt(s):
    t = s["t"].replace(" ", " ").replace("­", "")
    if s["font"] == "Land-of-Eem-Recipes" or s["font"].startswith("Wingdings") or s["font"].startswith("SegoeUI"):
        return ""
    e = esc(t)
    f = s["font"]
    if "ExtraBold" in f and s["size"] <= 8:
        return f"<strong>{e}</strong>"
    if f.endswith("Italic"):
        return f"<em>{e}</em>"
    if "Bold" in f and f.startswith("NewAtten"):
        return f"<strong>{e}</strong>"
    return e


def kind(s):
    f, z, c = s["font"], s["size"], s["color"]
    if f == "Blackriver-Bold" and z >= 17:
        return "section"
    if f == "Blackriver-Bold" and z in (12, 11) and c in (RED, 0xFFFFFF):
        return "rownum"
    if f.startswith("NewAtten-Bold") and z == 11 and c == GOLD:
        return "ability"
    if f.startswith("NewAtten-ExtraBold") and z in (11, 12) and c == GOLD:
        return "ability"
    return "text"


def join(a, b):
    if not a:
        return b
    raw_a = re.sub(r"<[^>]+>", "", a)
    raw_b = re.sub(r"<[^>]+>", "", b)
    if raw_a.endswith("-") and raw_b[:1].islower():
        # soft line-break hyphenation
        idx = a.rfind("-")
        return a[:idx] + a[idx + 1:] + b
    if raw_a.endswith("-"):
        return a + b
    if raw_a.endswith((" ", "—", "/")) or raw_b.startswith((" ", ".", ",", ")", ";", ":")):
        return a + b
    return a + " " + b


def render(body):
    out = []
    para = None  # current paragraph html
    table = None  # list of [num, text]
    last = None
    margin = None

    def flush():
        nonlocal para, table
        if para is not None and para.strip():
            out.append(f"<p>{para.strip()}</p>")
        para = None
        if table:
            rows = "".join(f"<tr><td><strong>{esc(n)}</strong></td><td>{t.strip()}</td></tr>" for n, t in table)
            out.append(f"<table class=\"eem-bestiario\"><tbody>{rows}</tbody></table>")
        table = None

    for s in body:
        k = kind(s)
        txt = fmt(s)
        if k == "section":
            flush()
            title = s["t"].strip()
            out.append(f"<h3>{esc(title.capitalize())}</h3>")
            last = s
            continue
        if k == "ability":
            # ability names can wrap onto 2 lines
            if para is not None and para.startswith("<strong class=\"ability\">") and para.endswith("</strong>") and last and kind(last) == "ability":
                para = para[:-9] + " " + esc(s["t"].strip()) + "</strong>"
            else:
                flush()
                para = f"<strong class=\"ability\">{esc(s['t'].strip())}</strong>"
            last = s
            continue
        if k == "rownum":
            if para is not None:
                out.append(f"<p>{para.strip()}</p>")
                para = None
            if table is None:
                table = []
            table.append([s["t"].strip(), ""])
            margin = s["x1"]
            last = s
            continue
        # text
        if table is not None:
            # still inside table if indented past the number column
            if s["x0"] > margin + 4 and (last is None or s["page"] == last["page"]):
                table[-1][1] = join(table[-1][1], txt)
                last = s
                continue
            flush()
        new_para = False
        if last is not None and kind(last) == "text" and s["page"] == last["page"]:
            same_col = abs(s["x0"] - last["x0"]) < 200
            gap = s["y0"] - last["y1"]
            if same_col and gap > 5:
                new_para = True
            if s["font"] == "NewAtten-Bold" and s["t"].strip().startswith("Nomes"):
                new_para = True
        if para is None:
            para = txt
        elif new_para:
            out.append(f"<p>{para.strip()}</p>")
            para = txt
        else:
            if last is not None and abs(s["y0"] - last["y0"]) < 3 and s["page"] == last["page"]:
                para = para + txt  # same line continuation
            else:
                para = join(para, txt)
        last = s
    flush()
    html_out = "\n".join(out)
    html_out = re.sub(r"\s+", " ", html_out).replace("> <", "><")
    html_out = html_out.replace("</strong><strong>", "").replace("- -", "-")
    return html_out
