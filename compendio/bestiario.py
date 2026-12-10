"""Bestiário do THE GATE: acha os blocos de estatística de criaturas em TODOS os PDFs da pasta.

Um bloco começa em "Classe de Armadura" (ou "Armor Class"); o nome e o tipo ficam logo acima.
O bloco é lido pela posição das palavras (os atributos FOR..CAR vêm numa tabela que o texto corrido
perde) e vai até a fonte mudar (o texto da aventura usa outra fonte) ou começar o próximo bloco.

Saída: acrescenta a chave "bestiario" ao compendio/compendio.json (uso LOCAL, nunca vai ao site).
Rode depois do biblioteca.py:   python -I compendio/bestiario.py
"""
import json, re, sys
from pathlib import Path
import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from biblioteca import PASTA, IGNORAR, ROOT, slug, info_livro

ANCORA = re.compile(r"^(Classe de Armadura|Armor Class)\s*\d", re.I)
# livro digitalizado (OCR): tamanhos de letra irregulares e uma fonte só; as tolerâncias ficam maiores
OCR = {"on": False}
def tol(normal, ocr):
    return ocr if OCR["on"] else normal
CABECALHOS = re.compile(
    r"^(A[çc][õo]es( Lend[áa]rias| B[ôo]nus| M[íi]ticas| de Covil)?|Rea[çc][õo]es|Caracter[íi]sticas|Tra[çc]os|"
    r"Informa[çc][õo]es de Interpreta[çc][ãa]o|Roleplaying Information|"
    r"Legendary Actions|Bonus Actions|Mythic Actions|Lair Actions|Actions|Reactions|Traits)$", re.I)
ATRIB = re.compile(r"(\d{1,2})\s*\(\s*([+\-−–]\s*[\dOo]+|0|O)\s*\)")
ROTULOS = [
    ("salvaguardas", r"Testes de Resist[êe]ncia|Salvaguardas|Saving Throws"),
    ("pericias", r"Per[íi]cias|Skills"),
    ("vulnerabilidades", r"Vulnerabilidades? a Danos?|Vulnerabilidades? de Danos?|Damage Vulnerabilities"),
    ("resistencias", r"Resist[êe]ncias? a Danos?|Resist[êe]ncias? de Danos?|Damage Resistances"),
    ("imunidades", r"Imunidades? a Danos?|Imunidades? de Danos?|Damage Immunities"),
    ("imunidadesCond", r"Imunidades? a Condi[çc][õo]es|Imunidades? de Condi[çc][õo]es|Imunidades? a Condi[çc][ãa]o|Condition Immunities"),
    ("sentidos", r"Sentidos|Senses"),
    ("idiomas", r"Idiomas|Languages"),
    ("nd", r"N[íi]vel de Desafio|Desafio|ND|Challenge|CR"),
    ("bp", r"B[ôo]nus de Profici[êe]ncia|Proficiency Bonus"),
]
FIM_CABECA = re.compile(r"(" + "|".join(r for _, r in ROTULOS) + r")\b")


def familia(fonte):
    """'ScalySans-BoldItalic' -> 'scalysans' (mesma família, estilo diferente)."""
    f = fonte.split("+")[-1]
    f = re.split(r"[-,]", f)[0]
    return re.sub(r"(bold|italic|regular|semibold|light|mt|ps)+$", "", f.lower())


def fileiras(doc):
    """Linhas do livro na ordem de leitura, juntando pedaços na mesma altura da mesma coluna."""
    todas = []
    for pn, page in enumerate(doc, 1):
        W, H = page.rect.width, page.rect.height
        bruto = []
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                spans = [s for s in l["spans"] if s["text"].strip()]
                if not spans:
                    continue
                x0, y0, x1, y1 = l["bbox"]
                col = 0 if x0 < W * 0.47 else 1
                bruto.append({"p": pn, "col": col, "y": y0, "x": x0, "spans": spans})
        bruto.sort(key=lambda d: (d["col"], d["y"], d["x"]))
        pg = []
        for l in bruto:
            u = pg[-1] if pg else None
            if u and u["col"] == l["col"] and abs(u["y"] - l["y"]) < 3:
                u["spans"] += l["spans"]
                u["xs"].append(l["x"])
            else:
                pg.append({**l, "xs": [l["x"]], "spans": list(l["spans"])})
        for f in pg:
            ordem = sorted(zip(f["xs"], range(len(f["xs"]))))
            f["spans"].sort(key=lambda s: s["bbox"][0])
            txt = ""
            for s in f["spans"]:
                t = s["text"]
                if txt and not txt.endswith(" ") and not t.startswith(" ") and s["bbox"][0] - prev > 2:
                    txt += " "
                txt += t
                prev = s["bbox"][2]
            f["t"] = re.sub(r"\s+", " ", txt).strip()
            peso = {}
            for s in f["spans"]:
                peso[familia(s["font"])] = peso.get(familia(s["font"]), 0) + len(s["text"].strip())
            f["fam"] = max(peso, key=peso.get)
            f["tam"] = max(round(s["size"], 1) for s in f["spans"])
            s0 = f["spans"][0]
            f["neg0"] = bool("Bold" in s0["font"] or s0["flags"] & 16)
            f["ita0"] = bool("Italic" in s0["font"] or "Oblique" in s0["font"] or s0["flags"] & 2)
            f["s0"] = s0["text"].strip()
            if f["t"]:
                todas.append(f)
    return todas


def numero_pagina(t):
    return re.fullmatch(r"[\d\s|·•\-–]+", t) is not None


def achar_nome(rs, i, tam):
    """Volta a partir da âncora: tipo (itálico, 1-2 linhas) e nome (fonte maior)."""
    j = i - 1
    tipo = []
    while j >= 0 and len(tipo) < 2 and rs[j]["tam"] <= tam + tol(1.2, 1.8) and not numero_pagina(rs[j]["t"]):
        tipo.insert(0, rs[j]["t"])
        j -= 1
    if not tipo:
        return None
    nome = []
    while j >= 0 and len(nome) < 2 and rs[j]["tam"] > tam + tol(1.3, 2.5) and len(rs[j]["t"]) <= 60 and not numero_pagina(rs[j]["t"]):
        if rs[j]["t"] in OCR.get("repetidos", ()):     # cabeçalho de página ("Classes"), não é nome
            j -= 1
            continue
        if nome and abs(rs[j]["tam"] - rs[j + 1]["tam"]) > tol(0.6, 1.5):
            break
        nome.insert(0, rs[j]["t"])
        j -= 1
    if not nome:
        return None
    n = re.sub(r"^[^\w]+", "", " ".join(nome)).strip(" .:")
    if OCR["on"]:                                      # "jALESTER", "BrUxA": caixa trocada pelo OCR
        if any(len(w) > 2 and w.isupper() for w in n.split()) or any(re.search(r".[A-ZÀ-Ý]", w) and re.search(r"[a-zà-ý]", w) for w in n.split()):
            pequenas = ("de", "da", "do", "das", "dos", "e", "of", "the")
            n = " ".join(w.lower() if k and w.lower() in pequenas else w[:1].upper() + w[1:].lower() for k, w in enumerate(n.split()))
    if n.isupper():                                    # "RETRATO GUARDIÃO" -> "Retrato Guardião"
        n = " ".join(w if w.lower() in ("de", "da", "do", "das", "dos", "e", "of", "the") and k else w.capitalize()
                     for k, w in enumerate(n.lower().split()))
        n = " ".join(w.lower() if w.lower() in ("de", "da", "do", "das", "dos", "e", "of", "the") and k else w for k, w in enumerate(n.split()))
    if not re.search(r"[^\W\d_]", n) or len(n) < 2:
        return None
    return {"nome": n, "tipo": " ".join(tipo), "ini": j + 1}


def campos(cabeca):
    """Separa 'Perícias ... Sentidos ... Idiomas ...' (podem vir numa linha só)."""
    out = {}
    pos = [(m.start(), m.end(), m.group(1)) for m in FIM_CABECA.finditer(cabeca)]
    for k, (a, b, rot) in enumerate(pos):
        fim = pos[k + 1][0] if k + 1 < len(pos) else len(cabeca)
        chave = next(c for c, r in ROTULOS if re.fullmatch(r, rot))
        val = cabeca[b:fim].strip(" .:")
        if chave in out:
            continue
        out[chave] = val
    return out


def montar(livro, rs, a, prox_ini):
    anc = rs[a]
    tam, fam = anc["tam"], anc["fam"]
    cab = achar_nome(rs, a, tam)
    if not cab:
        return None
    corpo = []
    k = a
    while k < prox_ini and len(corpo) < 160:
        r = rs[k]
        ok = (r["fam"] == fam and abs(r["tam"] - tam) <= 1.6) if not OCR["on"] else (tam - 2.5 <= r["tam"] <= tam + 4)
        if r["t"].isupper() and FIM_CABECA.match(r["t"].title()):
            r["t"] = r["t"].title()                    # "CHALLENGE" -> "Challenge"
        if not ok and not OCR["on"] and (re.match(r"(FOR|STR)\b", r["t"]) or FIM_CABECA.match(r["t"])) and abs(r["tam"] - tam) <= 2.5:
            ok = True                                  # rótulos (STR DEX.., CHALLENGE) às vezes em outra fonte
        cabecalho = CABECALHOS.match(r["t"].strip(" .")) and r["tam"] <= tam + 8
        if ok or cabecalho:
            corpo.append((r, bool(cabecalho)))
        elif len(r["t"]) <= 3 or numero_pagina(r["t"]):
            pass                                        # número de página, traço solto
        else:
            # o bloco pode continuar na próxima coluna depois de um trecho da aventura (outra fonte)
            u = corpo[-1][0] if corpo else anc
            if (r["p"], r["col"]) != (u["p"], u["col"]):
                volta = next((j for j in range(k + 1, min(prox_ini, k + 60))
                              if not OCR["on"] and rs[j]["fam"] == fam and abs(rs[j]["tam"] - tam) <= 1.3
                              and (rs[j]["p"], rs[j]["col"]) == (r["p"], r["col"])), None)
                if volta is not None and not ANCORA.match(rs[volta]["t"]):
                    k = volta
                    continue
            break
        k += 1

    # cabeça (CA .. ND) até a primeira característica em negrito-itálico ou cabeçalho
    cabeca, resto = [], []
    viu_fim = False
    for r, h in corpo:
        if re.match(r"(N[íi]vel de Desafio|Desafio|Challenge)\b" if OCR["on"] else r"(Idiomas|Languages|N[íi]vel de Desafio|Desafio|Challenge|Sentidos|Senses)\b", r["t"]):
            viu_fim = True
            if OCR["on"]:
                cabeca.append(r["t"])
                continue
        caracteristica = ((r["neg0"] or OCR["on"]) and (r["ita0"] or viu_fim) and cabeca and re.match(r"^[^\W\d_][^.]{0,60}\.", r["t"])
                          and not FIM_CABECA.match(r["t"]))
        if resto or h or caracteristica:
            resto.append((r, h))
        else:
            cabeca.append(r["t"])
    texto = " ".join(cabeca)
    m = re.search(r"(?:Classe de Armadura|Armor Class)\s*(\d+)\s*(\([^)]*\))?", texto, re.I)
    if not m:
        return None
    ca, ca_nota = int(m.group(1)), (m.group(2) or "").strip("() ")
    m = re.search(r"(?:Pontos de Vida|Hit Points)\s*(\d+)\s*(?:\(([^)]*)\))?", texto, re.I)
    pv, pv_dados = (int(m.group(1)), re.sub(r"\s+", "", (m.group(2) or "")).replace("−", "-").replace("±", "+")) if m else (None, "")
    if OCR["on"]:
        pv_dados = re.sub(r"[lI|]", "1", pv_dados).replace("S", "5").replace("O", "0").replace("o", "0")
    d_ = re.match(r"\d+d\d+(?:[+-]\d+)?", pv_dados)
    pv_dados = d_.group(0) if d_ else ""
    m = re.search(r"(?:Deslocamento|Speed)\s*(.+?)(?=\s*\b(?:FOR|STR)\b)", texto)
    desl = m.group(1).strip(" .") if m else ""
    atr, depois = [], texto
    m = re.search(r"\b(FOR|STR)\b", texto)
    if m:
        for v in ATRIB.finditer(texto, m.end()):
            atr.append(int(v.group(1)))
            if not 1 <= atr[-1] <= 30:
                atr.pop()
                continue
            if len(atr) == 6:
                depois = texto[v.end():]
                break
    props = campos(depois)
    nd, xp = "", None
    if "nd" in props:
        m = re.match(r"([\d/]+)\s*(?:\(([\d.,\s]+)\s*XP)?", props["nd"])
        if m:
            nd = m.group(1)
            xp = int(re.sub(r"\D", "", m.group(2))) if m.group(2) and re.sub(r"\D", "", m.group(2)) else None
    # características e ações: cada item começa com "Nome." em negrito/itálico
    secoes = [{"titulo": "", "itens": []}]
    for r, h in resto:
        t = r["t"]
        if h:
            tt = t.strip(" .")
            secoes.append({"titulo": tt[:1].upper() + tt[1:].lower() if tt.isupper() or OCR["on"] else tt, "itens": []})
            continue
        itens = secoes[-1]["itens"]
        m = re.match(r"^([^\W\d_][^.:]{0,70}?(?:\([^)]*\))?)[.:]\s*(.*)$", t)
        novo = (r["neg0"] or r["ita0"]) and len(r["s0"]) >= 2 and t.startswith(r["s0"][:2])
        if OCR["on"]:
            novo = m and m.group(1)[:1].isupper() and len(m.group(1).split()) <= 5 and not re.search(r"\d", m.group(1))
        if m and novo:
            itens.append({"nome": m.group(1).strip(), "texto": m.group(2)})
        elif itens:
            a_ = itens[-1]["texto"]
            itens[-1]["texto"] = (a_[:-1] + t) if a_.endswith("-") and not a_.endswith(" -") else (a_ + " " + t).strip()
        else:
            itens.append({"nome": "", "texto": t})
    secoes = [s for s in secoes if s["itens"]]
    if pv is None or (len(atr) < 6 and not OCR["on"]):
        return None
    if len(atr) < 6:
        atr = []                                       # OCR ilegível: melhor sem atributos do que errados
    return {
        "livro": livro["id"], "livroTitulo": livro["titulo"], "pagina": anc["p"],
        "nome": cab["nome"], "tipo": cab["tipo"], "ca": ca, "caNota": ca_nota, "pv": pv, "pvDados": pv_dados,
        "desl": desl, "atr": atr, "props": {k: v for k, v in props.items() if k != "nd" and v},
        "nd": nd, "xp": xp, "secoes": secoes,
    }


def extrair(arquivo):
    doc = pymupdf.open(PASTA / arquivo, filetype="pdf")
    rs = fileiras(doc)
    livro = info_livro(arquivo)
    from collections import Counter
    tams = Counter(round(r["tam"], 1) for r in rs)
    OCR["repetidos"] = {t for t, v in Counter(r["t"] for r in rs if r["tam"] >= 12).items() if v >= 5}
    OCR["on"] = sum(v for _, v in tams.most_common(8)) / max(1, len(rs)) < 0.85
    ancs = [i for i, r in enumerate(rs) if ANCORA.match(r["t"])]
    inis = []
    for i in ancs:
        c = achar_nome(rs, i, rs[i]["tam"])
        inis.append(c["ini"] if c else i)
    saida, falhas = [], []
    for n, i in enumerate(ancs):
        prox = inis[n + 1] if n + 1 < len(ancs) else len(rs)
        try:
            m = montar(livro, rs, i, prox)
        except Exception as e:                         # um bloco esquisito não derruba o livro
            m, _ = None, e
        if m:
            saida.append(m)
        else:
            falhas.append(rs[i]["p"])
    return saida, falhas


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    arquivos = sorted(p.name for p in PASTA.iterdir() if p.suffix.lower() in (".pdf", ".pdfd") and p.name not in IGNORAR)
    so = sys.argv[1:]
    todos = []
    for a in arquivos:
        if so and not any(s.lower() in a.lower() for s in so):
            continue
        bs, falhas = extrair(a)
        vistos = set()
        for b in bs:
            chave = slug(b["nome"])
            if chave in vistos:
                continue
            vistos.add(chave)
            b["id"] = b["livro"] + "--" + chave
            todos.append(b)
        if bs or falhas:
            print(f"{len(vistos):4d} criaturas  {len(falhas):3d} sem leitura  {'(OCR) ' if OCR['on'] else ''}{a}", flush=True)
    destino = ROOT / "compendio.json"
    dados = json.loads(destino.read_text(encoding="utf-8"))
    if so:
        ids = {b["livro"] for b in todos}
        todos = [b for b in dados.get("bestiario", []) if b["livro"] not in ids] + todos
    dados["bestiario"] = todos
    destino.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    print(f"total: {len(todos)} criaturas")


if __name__ == "__main__":
    main()
