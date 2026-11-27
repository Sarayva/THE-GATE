"""Extrai o conteúdo do Livro do Jogador 2024 (PDF local) para JSON.

Gera dois arquivos:
  compendio.json  -> texto completo (USO LOCAL, não publicar)
  base.json       -> só nomes, números e páginas (vai para a ficha online)

Uso:  python -I compendio/extract.py
"""
import json, re, sys, unicodedata
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parent
PDF = ROOT.parent / "D&D5.5 - Livro do Jogador (2024) - Erratas Agosto.pdf"
BOOK = "LdJ24"
PAGE_OFFSET = 6  # página do PDF - 6 = página impressa


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def lines_of(doc, p0, p1):
    """Linhas (pdf_page, font, size, text, bold) das páginas p0..p1 (1-based, inclusivo)."""
    out = []
    for pn in range(p0, p1 + 1):
        page = doc[pn - 1]
        W = page.rect.width
        pl = []
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                spans = [s for s in l["spans"] if s["text"].strip()]
                if not spans:
                    continue
                f = spans[0]["font"]; sz = round(spans[0]["size"], 1)
                text = "".join(s["text"] for s in l["spans"]).strip()
                # pula cabeçalho/rodapé
                if f.startswith("MrsEavesOT-Bold") and sz in (9.0, 12.0):
                    continue
                if sz <= 6:  # créditos de ilustração
                    continue
                x0, y0 = l["bbox"][0], l["bbox"][1]
                col = 0 if x0 < W * 0.47 else 1
                pl.append((col, y0, x0, {"p": pn, "font": f, "size": sz, "text": text,
                            "spans": [(s["font"], s["text"]) for s in l["spans"]]}))
        pl.sort(key=lambda t: (t[0], round(t[1]), t[2]))
        out.extend(t[3] for t in pl)
    return out


def table_rows(doc, pn):
    """Linhas de tabela agrupadas por y: lista de [(x, texto), ...]."""
    rows = {}
    for b in doc[pn - 1].get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = " ".join(s["text"].strip() for s in l["spans"] if s["text"].strip())
            if t:
                rows.setdefault(round(l["bbox"][1]), []).append((round(l["bbox"][0]), t))
    return [sorted(rows[y]) for y in sorted(rows)]


def join_text(lines):
    """Junta linhas em parágrafos, desfazendo hifenização."""
    paras, cur = [], ""
    for ln in lines:
        t = ln["text"]
        first_font = ln["spans"][0][0]
        starts_new = ("Bold" in first_font) or t.startswith("•")
        if cur and starts_new:
            paras.append(cur.strip()); cur = ""
        if cur.endswith("-") and not cur.endswith(" -"):
            cur = cur[:-1] + t
        elif cur:
            cur += " " + t
        else:
            cur = t
        if re.search(r"[.:!?)]$", t) and not t.endswith("etc."):
            pass
    if cur:
        paras.append(cur.strip())
    # quebra parágrafos que terminam em ponto e a próxima linha começa com maiúscula seria arriscado; mantém
    return "\n\n".join(re.sub(r"\s+", " ", p) for p in paras)


# ----------------------------------------------------------------- MAGIAS
META_RE = re.compile(r"^(?:(\d)\s?[º°o]\s?Círculo, (\w+)|Truque de (\w+)) \((.+)\)$")
FIELD_RE = re.compile(r"^(Tempo de Conjuração|Alcance|Componentes|Duração):\s*(.*)$")


def parse_spells(doc):
    L = lines_of(doc, 245, 349)
    spells, i = [], 0
    while i < len(L):
        ln = L[i]
        if ln["font"] == "MrsEavesOT-Roman" and ln["size"] == 12.5 and i + 1 < len(L):
            name = ln["text"]
            j = i + 1
            # nome quebrado em duas linhas
            while j < len(L) and L[j]["font"] == "MrsEavesOT-Roman" and L[j]["size"] == 12.5:
                name += " " + L[j]["text"]; j += 1
            meta = L[j]["text"]
            while not META_RE.match(meta) and j + 1 < len(L) and "Italic" in L[j + 1]["font"]:
                j += 1; meta += " " + L[j]["text"]
            m = META_RE.match(meta)
            if not m:
                print("  ! magia sem meta:", name, "|", meta, file=sys.stderr); i += 1; continue
            lvl = int(m.group(1)) if m.group(1) else 0
            school = m.group(2) or m.group(3)
            classes = [c.strip() for c in m.group(4).split(",")]
            fields, k = {}, j + 1
            last = None
            while k < len(L):
                fm = FIELD_RE.match(L[k]["text"])
                if fm:
                    last = fm.group(1); fields[last] = fm.group(2).strip()
                elif last and L[k]["font"].startswith("ScalaSans"):
                    fields[last] += " " + L[k]["text"]
                else:
                    break
                k += 1
            body = []
            while k < len(L) and not (L[k]["font"] == "MrsEavesOT-Roman" and L[k]["size"] == 12.5):
                body.append(L[k]); k += 1
            dur = fields.get("Duração", "")
            ct = fields.get("Tempo de Conjuração", "")
            spells.append({
                "id": slug(name), "name": name, "level": lvl, "school": school, "classes": classes,
                "time": ct, "range": fields.get("Alcance", ""), "components": fields.get("Componentes", ""),
                "duration": dur, "conc": dur.lower().startswith("concentração"), "ritual": "Ritual" in ct,
                "page": ln["p"] - PAGE_OFFSET, "book": BOOK, "text": join_text(body),
            })
            i = k
        else:
            i += 1
    return spells


# ----------------------------------------------------------------- SEÇÕES GENÉRICAS
LEVEL_RE = re.compile(r"^Nível (\d+):\s*(.+)$")


def is_heading(ln, sizes):
    return ln["font"] == "MrsEavesOT-Roman" and ln["size"] in sizes


def section(L, title, size, stop_sizes):
    """Linhas depois do título `title` (fonte `size`) até o próximo título em stop_sizes."""
    norm = lambda s: re.sub(r"\s+", " ", s).strip().lower()
    for i, ln in enumerate(L):
        if is_heading(ln, (size,)) and norm(ln["text"]) == norm(title):
            j = i + 1
            out = []
            while j < len(L) and not is_heading(L[j], stop_sizes):
                out.append(L[j]); j += 1
            return ln["p"], out
    return None, []


def split_features(lines):
    """Divide em características 'Nível N: Nome' (título 12.5). Retorna (intro, [features])."""
    intro, feats, cur = [], [], None
    for ln in lines:
        m = LEVEL_RE.match(ln["text"]) if is_heading(ln, (12.5,)) else None
        if m:
            cur = {"level": int(m.group(1)), "name": m.group(2).strip(), "page": ln["p"] - PAGE_OFFSET, "_l": []}
            feats.append(cur)
        elif cur is not None and not cur["_l"] and is_heading(ln, (12.5,)):
            cur["name"] += " " + ln["text"].strip()   # título quebrado em duas linhas
        elif cur is not None:
            # sub-títulos 12.5 que não são "Nível N:" (ex.: tabelas) entram no texto
            cur["_l"].append(ln)
        else:
            intro.append(ln)
    for f in feats:
        f["text"] = join_text([x for x in f.pop("_l") if not is_heading(x, (12.5,))])
    return join_text(intro), feats


def toc_classes(doc):
    toc = doc.get_toc()
    start = next(i for i, t in enumerate(toc) if t[1].startswith("Cap. 3"))
    end = next(i for i, t in enumerate(toc) if t[1].startswith("Cap. 4"))
    classes, cur = [], None
    for i in range(start + 1, end):
        lvl, title, page = toc[i]
        title = title.strip()
        nxt = toc[i + 1][2] if i + 1 < len(toc) else page
        if lvl == 2:
            cur = {"name": title, "page": page, "subs": [], "end": nxt}
            classes.append(cur)
        elif lvl == 3 and cur is not None:
            cur["end"] = max(cur["end"], nxt)
            if title.startswith("Lista de Magias") or title.startswith("Opções"):
                continue
            cur["subs"].append({"name": title, "page": page, "end": nxt})
    # fim de cada classe = início da próxima
    for a, b in zip(classes, classes[1:]):
        a["end"] = b["page"]
    classes[-1]["end"] = toc[end][2]
    return classes


def parse_classes(doc):
    out_classes, out_subs = [], []
    for c in toc_classes(doc):
        L = lines_of(doc, c["page"], c["end"])
        # parte da classe: do título (18) até "Subclasses de ..."
        core = []
        started = False
        for ln in L:
            if is_heading(ln, (18.0,)) and ln["text"].startswith("Subclasses"):
                break
            if not started:
                if ln["size"] >= 18:
                    started = True
                continue
            core.append(ln)
        intro, feats = split_features(core)
        out_classes.append({"id": slug(c["name"]), "name": c["name"], "page": c["page"] - PAGE_OFFSET,
                            "book": BOOK, "features": feats})
        for s in c["subs"]:
            SL = lines_of(doc, s["page"], min(s["end"], c["end"]))
            p, body = section(SL, s["name"], 15.0, (15.0, 18.0))
            if not body:
                print("  ! subclasse não encontrada:", s["name"], file=sys.stderr); continue
            tagline = body[0]["text"] if "Italic" in body[0]["font"] else ""
            intro, feats = split_features(body[1:] if tagline else body)
            out_subs.append({"id": slug(s["name"]), "name": s["name"], "class": slug(c["name"]), "className": c["name"],
                             "tagline": tagline, "page": p - PAGE_OFFSET, "book": BOOK, "intro": intro, "features": feats})
    return out_classes, out_subs


# Colunas (depois de Nível, Proficiência, Características) que interessam em cada tabela de classe.
TABLE_COLS = {
    "bardo": {"cantrips": 1, "prepared": 2}, "bruxo": {"invocations": 0, "cantrips": 1, "prepared": 2},
    "clerigo": {"cantrips": 1, "prepared": 2}, "druida": {"cantrips": 1, "prepared": 2},
    "feiticeiro": {"cantrips": 1, "prepared": 2}, "guardiao": {"prepared": 1},
    "mago": {"cantrips": 0, "prepared": 1}, "paladino": {"prepared": 1},
}


def class_table(doc, p0, p1):
    """Linhas 1..20 da tabela de características da classe: lista de valores após a coluna de características."""
    for pn in range(p0, p1 + 1):
        cand = {}
        for r in table_rows(doc, pn):
            if len(r) >= 3 and re.fullmatch(r"\d{1,2}", r[0][1]) and re.fullmatch(r"\+?\d", r[1][1]):
                n = int(r[0][1])
                if 1 <= n <= 20:
                    cand.setdefault(n, []).append([t for _, t in r[3:]])
        if len(cand) == 20:
            from collections import Counter
            width = Counter(len(v) for vs in cand.values() for v in vs).most_common(1)[0][0]
            return [next((v for v in cand[n] if len(v) == width), cand[n][0]) for n in range(1, 21)]
    return None


def add_tables(doc, classes):
    for c in toc_classes(doc):
        cid = slug(c["name"]); cols = TABLE_COLS.get(cid)
        if not cols: continue
        rows = class_table(doc, c["page"], c["end"])
        if not rows:
            print("  ! tabela não encontrada:", c["name"], file=sys.stderr); continue
        rec = next(x for x in classes if x["id"] == cid)
        for key, i in cols.items():
            rec[key] = [int(r[i]) if i < len(r) and r[i].isdigit() else 0 for r in rows]


# ----------------------------------------------------------------- TALENTOS
ABK = {"Força": "for", "Destreza": "des", "Constituição": "con", "Inteligência": "int", "Sabedoria": "sab", "Carisma": "car"}


def parse_feats(doc):
    toc = doc.get_toc()
    p0 = next(t[2] for t in toc if t[1].startswith("Descrições dos Talentos"))
    p1 = next(t[2] for t in toc if t[1].startswith("Cap. 6")) - 1
    L = lines_of(doc, p0, p1)
    feats, i = [], 0
    while i < len(L):
        ln = L[i]
        if is_heading(ln, (12.5,)) and i + 1 < len(L) and L[i + 1]["text"].startswith("Talento"):
            j = i + 1; cat = L[j]["text"]
            while not cat.rstrip().endswith((")", "Origem")) and "Italic" in L[j + 1]["font"] and not L[j+1]["font"].endswith("BoldItalic"):
                j += 1; cat = (cat[:-1] if cat.endswith("-") else cat + " ") + L[j]["text"]
            k = j + 1; body = []
            while k < len(L) and not (is_heading(L[k], (12.5,)) and k + 1 < len(L) and L[k + 1]["text"].startswith("Talento")) and not is_heading(L[k], (15.0, 18.0)):
                body.append(L[k]); k += 1
            m = re.match(r"Talento (de Origem|Geral|de Estilo de Luta|de Dádiva Épica)\s*(?:\((.*)\))?", cat)
            kind = {"de Origem": "origem", "Geral": "geral", "de Estilo de Luta": "estilo", "de Dádiva Épica": "epico"}.get(m.group(1) if m else "", "outro")
            pre = (m.group(2) or "") if m else ""
            pre = re.sub(r"^Pré-requisito:\s*", "", pre)
            text = join_text(body)
            asi, asi_max = [], None
            am = re.search(r"Aumente (seu valor de (.+?)|um valor de atributo à sua escolha) em 1, até no máximo (\d+)", text)
            if am:
                asi_max = int(am.group(3))
                asi = ["any"] if am.group(2) is None else [ABK[a] for a in ABK if a in am.group(2)]
            feats.append({"id": slug(ln["text"]), "name": ln["text"], "kind": kind, "prereq": pre,
                          "asi": asi, "asiMax": asi_max,
                          "page": ln["p"] - PAGE_OFFSET, "book": BOOK, "text": text})
            i = k
        else:
            i += 1
    return feats


# ----------------------------------------------------------------- ANTECEDENTES
BG_FIELDS = {"Valores de Atributo": "abilities", "Talento": "feat", "Proficiências em Perícias": "skills",
             "Proficiência com Ferramentas": "tool", "Equipamento": "equipment"}


def parse_backgrounds(doc):
    toc = doc.get_toc()
    i0 = next(i for i, t in enumerate(toc) if t[1].startswith("Descrições dos Antecedentes"))
    names = []
    for t in toc[i0 + 1:]:
        if t[1].startswith("Descrições das Espécies"): break
        names.append((t[1].strip(), t[2]))
    L = lines_of(doc, names[0][1], toc[next(i for i, t in enumerate(toc) if t[1].startswith("Descrições das Espécies"))][2])
    out = []
    for name, _ in names:
        p, body = section(L, name, 18.0, (18.0, 15.0))
        if not body:
            print("  ! antecedente não encontrado:", name, file=sys.stderr); continue
        head, rest = "", []
        for ln in body:
            if ln["font"].startswith("ScalaSans") and not rest:
                head = (head[:-1] if head.endswith("-") else head + " ") + ln["text"]
            else:
                rest.append(ln)
        fields = {}
        parts = re.split(r"(Valores de Atributo|Talento|Proficiências? em Perícias?|Proficiência com Ferramentas|Equipamento):", head)
        for lab, val in zip(parts[1::2], parts[2::2]):
            key = "skills" if lab.startswith("Proficiência") and "Perícia" in lab else BG_FIELDS.get(lab)
            if key: fields[key] = val.strip()
        out.append({"id": slug(name), "name": name, "page": p - PAGE_OFFSET, "book": BOOK,
                    "abilities": [a.strip() for a in fields.get("abilities", "").split(",") if a.strip()],
                    "feat": re.sub(r"\s*\(veja o capítulo \d+\)", "", fields.get("feat", "")).strip(),
                    "skills": [a.strip() for a in fields.get("skills", "").split(",") if a.strip()],
                    "tool": fields.get("tool", "").strip(), "equipment": fields.get("equipment", "").strip(),
                    "text": join_text(rest)})
    return out


# ----------------------------------------------------------------- ESPÉCIES
def parse_species(doc):
    toc = doc.get_toc()
    i0 = next(i for i, t in enumerate(toc) if t[1].startswith("Descrições das Espécies"))
    names = []
    for t in toc[i0 + 1:]:
        if t[0] < 3: break
        names.append((t[1].strip(), t[2]))
    end = next(t[2] for t in toc if t[1].startswith("Cap. 5")) - 1
    L = lines_of(doc, names[0][1], end)
    out = []
    for name, _ in names:
        p, body = section(L, name, 15.0, (15.0, 18.0))
        if not body:
            print("  ! espécie não encontrada:", name, file=sys.stderr); continue
        lore, traits_l, fields, in_traits = [], [], {}, False
        for ln in body:
            if is_heading(ln, (12.5,)) and ln["text"].startswith("Traços"):
                in_traits = True; continue
            if in_traits:
                fm = re.match(r"^(Tipo de Criatura|Tamanho|Deslocamento):\s*(.*)$", ln["text"]) if ln["font"].startswith("ScalaSans-Bold") else None
                if fm: fields[fm.group(1)] = fm.group(2); continue
                traits_l.append(ln)
            else:
                lore.append(ln)
        # traços: parágrafos iniciados em negrito-itálico
        traits, cur = [], None
        for ln in traits_l:
            if ln["spans"][0][0].endswith("BoldItalic"):
                nm = ln["spans"][0][1].strip().rstrip(".")
                cur = {"name": nm, "_l": [ln]}; traits.append(cur)
            elif cur: cur["_l"].append(ln)
        for t in traits:
            t["text"] = join_text(t.pop("_l"))
        sp = re.search(r"([\d,]+)\s*metros", fields.get("Deslocamento", ""))
        out.append({"id": slug(name), "name": name, "page": p - PAGE_OFFSET, "book": BOOK,
                    "type": fields.get("Tipo de Criatura", ""), "size": fields.get("Tamanho", ""),
                    "speed": float(sp.group(1).replace(",", ".")) if sp else 9,
                    "traits": traits, "text": join_text(lore)})
    return out


# ----------------------------------------------------------------- ARMAS E ARMADURAS
def parse_weapons(doc):
    toc = doc.get_toc()
    p0 = next(t[2] for t in toc if t[1].strip() == "Armas")
    out, cat = [], ""
    for pn in range(p0, p0 + 4):
        rows = table_rows(doc, pn)
        hdr = next((i for i, r in enumerate(rows) if any(t == "Maestria" for _, t in r)), None)
        if hdr is None: continue
        for r in rows[hdr + 1:]:
            cells = dict()
            for x, t in r:
                col = "name" if x < 150 else "dmg" if x < 230 else "props" if x < 430 else "mastery" if x < 500 else "wt" if x < 530 else "cost"
                cells[col] = (cells.get(col, "") + " " + t).strip()
            if set(cells) == {"name"} and not re.search(r"\d", cells["name"]):
                if cells["name"].startswith("Armas"): cat = cells["name"]; continue
                break
            if set(cells) == {"props"} and out:
                out[-1]["props"] = (out[-1]["props"] + " " + cells["props"]).strip(); continue
            if "name" not in cells: break
            nm = cells["name"]; dmg = cells.get("dmg", "")
            m = re.match(r"^(.*?)\s+(\d+d\d+ \w+)$", nm)
            if m and not dmg: nm, dmg = m.group(1), m.group(2)
            dm = re.match(r"^(\d+d\d+|\d+)\s+(\w+)", dmg.rstrip(","))
            props = cells.get("props", "").replace("—", "").strip().rstrip(",")
            out.append({"id": slug(nm), "name": nm, "category": cat,
                        "simple": "Simples" in cat, "ranged": "Distância" in cat,
                        "dice": dm.group(1) if dm else dmg, "dmgType": dm.group(2) if dm else "",
                        "props": props, "mastery": cells.get("mastery", ""),
                        "weight": cells.get("wt", "").replace("—", ""), "cost": cells.get("cost", ""),
                        "page": pn - PAGE_OFFSET, "book": BOOK})
        break
    return out


def parse_armor(doc):
    toc = doc.get_toc()
    p0 = next(t[2] for t in toc if t[1].strip() == "Armaduras")
    out, cat = [], ""
    for pn in range(p0 - 1, p0 + 2):
        rows = table_rows(doc, pn)
        hdr = next((i for i, r in enumerate(rows) if any(t.startswith("Classe de Armadura") for _, t in r)), None)
        if hdr is None: continue
        for r in rows[hdr + 1:]:
            cells = {}
            for x, t in r:
                col = "name" if x < 170 else "ac" if x < 320 else "str" if x < 400 else "stealth" if x < 480 else "wt" if x < 520 else "cost"
                cells[col] = (cells.get(col, "") + " " + t).strip()
            if set(cells) == {"name"}:
                if cells["name"].startswith(("Armadura", "Escudo")): cat = cells["name"]; continue
                break
            if "ac" not in cells: break
            kind = "leve" if "Leve" in cat else "media" if "Média" in cat else "pesada" if "Pesada" in cat else "escudo"
            acm = re.match(r"^\+?(\d+)", cells["ac"])
            out.append({"id": slug(cells["name"]), "name": cells["name"], "kind": kind,
                        "acText": cells["ac"], "base": int(acm.group(1)) if acm else 0,
                        "dex": "Des" in cells["ac"], "dexMax": 2 if "máx. 2" in cells["ac"] else None,
                        "str": cells.get("str", "").replace("—", ""), "stealthDis": "Desvantagem" in cells.get("stealth", ""),
                        "weight": cells.get("wt", ""), "cost": cells.get("cost", ""),
                        "page": pn - PAGE_OFFSET, "book": BOOK})
        break
    return out


# ----------------------------------------------------------------- SAÍDA
def strip_text(obj):
    """Cópia sem textos longos (para a ficha online): mantém nomes, números e páginas."""
    if isinstance(obj, list):
        return [strip_text(x) for x in obj]
    if isinstance(obj, dict):
        return {k: strip_text(v) for k, v in obj.items() if k not in ("text", "intro", "equipment")}
    return obj


def main():
    doc = pymupdf.open(PDF)
    spells = parse_spells(doc)
    classes, subs = parse_classes(doc)
    add_tables(doc, classes)
    feats = parse_feats(doc)
    bgs = parse_backgrounds(doc)
    species = parse_species(doc)
    weapons = parse_weapons(doc)
    armor = parse_armor(doc)
    by_lvl = {}
    for s in spells: by_lvl[s["level"]] = by_lvl.get(s["level"], 0) + 1
    print("magias:", len(spells), dict(sorted(by_lvl.items())))
    print("classes:", len(classes), "| características:", sum(len(c["features"]) for c in classes))
    print("subclasses:", len(subs), "| características:", sum(len(s["features"]) for s in subs))
    print("talentos:", len(feats), "| antecedentes:", len(bgs), "| espécies:", len(species))
    print("armas:", len(weapons), "| armaduras:", len(armor))
    full = {"source": PDF.name, "book": BOOK, "spells": spells, "classes": classes, "subclasses": subs,
            "feats": feats, "backgrounds": bgs, "species": species, "weapons": weapons, "armor": armor}
    (ROOT / "compendio.json").write_text(json.dumps(full, ensure_ascii=False, indent=1), encoding="utf-8")
    # base.json: um registro por linha, sem textos longos -> publicado junto da ficha online
    recs = []
    for t, key in (("spell", "spells"), ("class", "classes"), ("subclass", "subclasses"), ("feat", "feats"),
                   ("background", "backgrounds"), ("species", "species"), ("weapon", "weapons"), ("armor", "armor")):
        for r in strip_text(full[key]):
            recs.append(json.dumps({"t": t, **r}, ensure_ascii=False, separators=(",", ":")))
    (ROOT / "base.json").write_text("[\n" + ",\n".join(recs) + "\n]\n", encoding="utf-8")
    print("base.json:", len(recs), "registros")


if __name__ == "__main__":
    main()
