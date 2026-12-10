"""Biblioteca do THE GATE: extrai o texto de TODOS os PDFs da pasta, separado em seções.

Diferente do extract.py (que entende o layout do Livro do Jogador 2024 e gera dados estruturados),
este extrator é genérico: detecta títulos pelo tamanho da fonte, descarta cabeçalhos/rodapés
repetidos e monta seções { livro, titulo, nivel, pagina, texto } para consulta e busca na ficha.

Saída: acrescenta a chave "biblioteca" ao compendio/compendio.json (uso LOCAL, nunca vai ao site).
Rode depois do extract.py:   python -I compendio/biblioteca.py
"""
import json, re, sys, unicodedata
from collections import Counter
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parent
PASTA = ROOT.parent
IGNORAR = {"Ficha D&D5.5 Editável.pdf"}           # formulário em branco, sem conteúdo


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def palavras(t):
    """Palavras de 3+ letras, em minúsculas (para comparar títulos com o texto corrido)."""
    return [w.lower() for w in re.findall(r"[^\W\d_]{3,}", t)]


def info_livro(nome):
    base = re.sub(r"\.(pdf|pdfd)$", "", nome, flags=re.I).strip()
    if base.startswith("Aventura D&D - ") or base.startswith("BG - "):
        tipo = "aventura"
    elif "Homebrew" in base:
        tipo = "homebrew"
    elif "Unearthed Arcana" in base or base.startswith("UA"):
        tipo = "playtest"
    elif "3.5" in base:
        tipo = "outro-sistema"
    else:
        tipo = "suplemento"
    titulo = re.sub(r"^(Aventura D&D - |BG - |D&D5\.5 - |D&D5e - |D&D 3E - |Materiais e Expansões - |Homebrew - )", "", base)
    titulo = re.sub(r"^(Homebrew - |Materiais e Expansões - )", "", titulo).replace("_", "'").replace("(1)", "").strip(" -")
    edicao = "5.5" if base.startswith("D&D5.5") else "5e" if base.startswith("D&D5e") else "3.5" if "3.5" in base else ""
    return {"id": slug(base), "titulo": titulo, "tipo": tipo, "edicao": edicao, "arquivo": nome}


def linhas(doc):
    """Todas as linhas do livro, por página, na ordem de leitura (coluna da esquerda, depois direita)."""
    paginas = []
    for pn, page in enumerate(doc, 1):
        W = page.rect.width
        pl = []
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                spans = [s for s in l["spans"] if s["text"].strip()]
                if not spans:
                    continue
                txt = "".join(s["text"] for s in l["spans"]).strip()
                tam = max(round(s["size"], 1) for s in spans)
                negrito = any("Bold" in s["font"] or (s["flags"] & 16) for s in spans)
                x0, y0, y1 = l["bbox"][0], l["bbox"][1], l["bbox"][3]
                col = 0 if x0 < W * 0.47 else 1
                pl.append({"p": pn, "col": col, "y": y0, "h": y1 - y0, "x": x0, "t": txt, "tam": tam, "neg": negrito, "n": len(txt)})
        pl.sort(key=lambda d: (d["col"], round(d["y"]), d["x"]))
        paginas.append(pl)
    return paginas


def extrair(arquivo):
    doc = pymupdf.open(PASTA / arquivo, filetype="pdf")
    paginas = linhas(doc)
    todas = [l for pg in paginas for l in pg]
    if sum(l["n"] for l in todas) < 200:
        return None                                    # escaneado (sem texto): precisa de OCR
    # tamanho do texto corrido = o tamanho com mais caracteres
    peso = Counter()
    for l in todas:
        peso[l["tam"]] += l["n"]
    corpo = peso.most_common(1)[0][0]
    # cabeçalhos e rodapés: textos curtos que se repetem em muitas páginas (ou só números)
    freq = Counter(re.sub(r"\d+", "#", l["t"]) for l in todas if l["n"] < 60)
    limite = max(4, len(paginas) * 0.12)
    lixo = {k for k, v in freq.items() if v >= limite}

    def descartar(l):
        return re.fullmatch(r"[\d\s|·•\-–]+", l["t"]) is not None or re.sub(r"\d+", "#", l["t"]) in lixo

    # letra capitular (a primeira letra enorme de um capítulo): volta para o começo do parágrafo
    capitular = lambda l: l["n"] <= 2 and l["t"].strip().isalpha() and l["tam"] >= corpo * 1.8
    grande = lambda l: l["tam"] >= corpo + 2.4 and 3 <= l["n"] <= 90 and not descartar(l) and not capitular(l)

    # vocabulário do texto corrido: um título de verdade usa palavras que o livro usa.
    # Texto de mapa, arte decorativa e fontes embaralhadas ("FtST NA", "~� .. ~") não passam.
    vocab = Counter(w for l in todas if abs(l["tam"] - corpo) <= 1 for w in palavras(l["t"]))
    conhecidas = {w for w, c in vocab.items() if c >= 2}

    def titulo_valido(t):
        sem_espaco = re.sub(r"\s", "", t)
        if not sem_espaco or sum(ch.isalpha() for ch in sem_espaco) / len(sem_espaco) < 0.75:
            return False
        if sem_espaco[0].islower() or re.search(r"\b[^\W\d_a-zà-ÿ]{2}[a-zà-ÿ]", t):
            return False                               # começa em minúscula (frase solta) ou "DOno"
        ws = palavras(t)
        return bool(ws) and sum(w in conhecidas for w in ws) / len(ws) >= 0.6

    # tamanhos de título: bem maiores que o corpo, em linhas curtas (sem as capitulares).
    # Os níveis 1-3 vêm dos tamanhos que se repetem; um tamanho raro herda o nível do maior abaixo dele.
    cand = Counter(l["tam"] for l in todas if grande(l) and titulo_valido(l["t"]))
    frequentes = sorted([t for t, c in cand.items() if c >= 2], reverse=True)
    nivel_de = {t: min(i + 1, 3) for i, t in enumerate(frequentes)}
    for t_ in cand:
        if t_ not in nivel_de:
            abaixo = [f for f in frequentes if f <= t_]
            nivel_de[t_] = nivel_de[abaixo[0]] if abaixo else 1

    secoes, atual, paragrafo, ultima = [], None, [], None

    def fechar_paragrafo():
        nonlocal paragrafo
        if paragrafo and atual is not None:
            txt = " ".join(paragrafo)
            txt = re.sub(r"(\w)- (\w)", r"\1\2", txt)          # desfaz hifenização de fim de linha
            atual["_p"].append(re.sub(r"\s+", " ", txt).strip())
        paragrafo = []

    def nova(titulo, nivel, pagina):
        nonlocal atual
        fechar_paragrafo()
        atual = {"titulo": titulo, "nivel": nivel, "pagina": pagina, "_p": []}
        secoes.append(atual)

    pendente = ""                                      # capitular esperando o resto da palavra
    for pg in paginas:
        ultima = None
        for l in pg:
            if descartar(l):
                continue
            if capitular(l):
                pendente = l["t"].strip(); continue
            if pendente:
                l = dict(l, t=pendente + l["t"]); pendente = ""
            if grande(l) and not titulo_valido(l["t"]):
                continue                               # arte/mapa no tamanho de título: fora
            if l["tam"] in nivel_de and 3 <= l["n"] <= 90:
                # título que quebrou em duas linhas: junta com o anterior se vier logo em seguida
                if atual is not None and not atual["_p"] and not paragrafo and atual["nivel"] == nivel_de[l["tam"]] and ultima and ultima.get("titulo") and abs(l["y"] - ultima["y"]) < l["h"] * 2.2:
                    atual["titulo"] += " " + l["t"]
                else:
                    nova(l["t"], nivel_de[l["tam"]], l["p"])
                ultima = dict(l, titulo=True)
                continue
            if atual is None:
                nova("Início", 1, l["p"])
            # parágrafo novo: linha em negrito que abre bloco, salto vertical grande ou mudança de coluna
            salto = ultima is not None and not ultima.get("titulo") and (l["col"] != ultima["col"] or l["y"] - ultima["y"] > ultima["h"] * 1.9)
            if paragrafo and (salto or (l["neg"] and l["tam"] <= corpo + .6 and paragrafo[-1].rstrip().endswith((".", ":", "!", "?")))):
                fechar_paragrafo()
            if paragrafo and paragrafo[-1].endswith("-") and not paragrafo[-1].endswith(" -"):
                paragrafo[-1] = paragrafo[-1][:-1] + l["t"]
            else:
                paragrafo.append(l["t"])
            ultima = l
    fechar_paragrafo()

    out = []
    for s in secoes:
        texto = "\n\n".join(p for p in s.pop("_p") if p)
        if not texto and out and s["nivel"] >= out[-1]["nivel"]:
            continue                                          # título solto sem conteúdo
        out.append({"titulo": s["titulo"][:140], "nivel": s["nivel"], "pagina": s["pagina"], "texto": texto})
    return out


def main():
    arquivos = sorted({p.name for p in PASTA.iterdir() if p.suffix.lower() in (".pdf", ".pdfd") and p.name not in IGNORAR})
    comp_path = ROOT / "compendio.json"
    comp = json.loads(comp_path.read_text(encoding="utf-8")) if comp_path.exists() else {}
    livros, sem_texto = [], []
    for a in arquivos:
        info = info_livro(a)
        try:
            secs = extrair(a)
        except Exception as e:
            print(f"  ! {a}: {e}", file=sys.stderr); continue
        if secs is None:
            sem_texto.append(a); print(f"  - sem texto (precisa de OCR): {a}"); continue
        chars = sum(len(s["texto"]) for s in secs)
        print(f"  ok {info['titulo'][:48]:48} {len(secs):5} seções {chars/1000:8.0f} mil caracteres")
        livros.append({**info, "secoes": secs})
    comp["biblioteca"] = livros
    comp["biblioteca_sem_texto"] = sem_texto
    comp_path.write_text(json.dumps(comp, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tam = comp_path.stat().st_size / 1e6
    print(f"livros: {len(livros)} | sem texto: {len(sem_texto)} | compendio.json: {tam:.1f} MB")


if __name__ == "__main__":
    main()
