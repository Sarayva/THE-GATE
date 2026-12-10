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
        W, H = page.rect.width, page.rect.height
        pl = []
        for b in page.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                spans = [s for s in l["spans"] if s["text"].strip()]
                if not spans:
                    continue
                txt = "".join(s["text"] for s in l["spans"]).strip()
                tam = max(round(s["size"], 1) for s in spans)
                negrito = any("Bold" in s["font"] or (s["flags"] & 16) for s in spans)
                x0, y0, x1, y1 = l["bbox"]
                if len(txt) < 40 and (y0 > H * 0.935 or y1 < H * 0.04):
                    continue                           # pedaços de rodapé/cabeçalho decorativo na borda da página
                col = 0 if x0 < W * 0.47 else 1
                pl.append({"p": pn, "col": col, "y": y0, "h": y1 - y0, "x": x0, "x1": x1, "t": txt, "tam": tam, "neg": negrito, "n": len(txt)})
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
        if re.search(r"\.{4,}|…{2,}", t):
            return False                               # linha de sumário ("Capítulo 3 .......... 42")
        ws = palavras(t)
        if not ws:
            return False
        k = sum(w in conhecidas for w in ws)
        # a maioria das palavras é do livro, ou (título longo) alguma é e todas têm cara de palavra
        return k / len(ws) >= 0.6 or (len(ws) >= 2 and k >= 1 and all(re.search(r"[aeiouáéíóúâêôãõà]", w) for w in ws))

    # tamanhos de título: bem maiores que o corpo, em linhas curtas (sem as capitulares).
    # Os níveis 1-3 vêm dos tamanhos que se repetem; um tamanho raro herda o nível do maior abaixo dele.
    cand = Counter(l["tam"] for l in todas if grande(l) and titulo_valido(l["t"]))
    frequentes = sorted([t for t, c in cand.items() if c >= 2], reverse=True)
    nivel_de = {t: min(i + 1, 3) for i, t in enumerate(frequentes)}
    for t_ in cand:
        if t_ not in nivel_de:
            abaixo = [f for f in frequentes if f <= t_]
            nivel_de[t_] = nivel_de[abaixo[0]] if abaixo else 1

    # livro "limpo": o texto corrido usa sempre o mesmo tamanho (PDF digital). Aí uma fonte um pouco
    # diferente marca caixa lateral. Em PDF de OCR o tamanho oscila linha a linha e isso não vale.
    perto = sum(c for t, c in peso.items() if abs(t - corpo) <= 1.5)
    limpo = peso[corpo] / max(1, perto) >= 0.6

    def margens(pg):
        """Margem esquerda (a mais comum) e direita (quase a maior) do texto corrido em cada coluna da página."""
        m = {}
        for c in (0, 1):
            ls = [l for l in pg if l["col"] == c and abs(l["tam"] - corpo) <= (0.2 if limpo else 1.5) and l["n"] >= 25]
            if len(ls) >= 3:
                xs = sorted(l["x1"] for l in ls)
                m[c] = (Counter(round(l["x"]) for l in ls).most_common(1)[0][0], xs[int(len(xs) * 0.9)])
        return m

    def em_quadro(pg, M):
        """Linhas de caixa lateral (só em livro limpo): 1 = texto da caixa, 2 = título dela."""
        if not limpo:
            return [0] * len(pg)
        Q = [int(0.3 <= abs(l["tam"] - corpo) and l["tam"] < corpo + 2.4 and l["n"] >= 2) for l in pg]
        for i in range(len(pg) - 2, -1, -1):           # título da caixa: logo antes dela, alinhado, fora da margem do texto
            l, prox, mg = pg[i], pg[i + 1], M.get(pg[i]["col"])
            if not Q[i] and Q[i + 1] and abs(prox["x"] - l["x"]) < 2 and mg and abs(l["x"] - mg[0]) > 3 and l["n"] <= 60:
                Q[i] = 2
        return Q

    def lixo_curto(l):
        # restos de arte e de OCR ("k", "h/Z"): linha curtinha sem número e sem nenhuma palavra que o livro usa
        return l["n"] <= 8 and not re.search(r"\d", l["t"]) and not any(w in conhecidas for w in palavras(l["t"]))

    MARCADOR = "•●▪■◦"
    FIM = (".", "!", "?", ":", "”", '"', "…")

    class Fluxo:
        """Monta parágrafos a partir de linhas. Parágrafo novo quando a frase anterior terminou E (a linha
        anterior era curta OU esta tem recuo), num salto vertical grande, num item de lista ou num negrito abrindo bloco."""
        def __init__(s):
            s.par, s.ultima, s.curta, s.marc = [], None, False, False

        def fechar(s):
            if not s.par:
                return None
            txt = re.sub(r"(\w)- (\w)", r"\1\2", " ".join(s.par))      # desfaz hifenização de fim de linha
            s.par = []
            return re.sub(r"\s+", " ", txt).strip() or None

        def linha(s, l, mg):
            u = s.ultima
            fim = bool(s.par) and s.par[-1].rstrip().endswith(FIM)
            if s.marc or l["t"][:1] in MARCADOR:
                novo = True
            elif u is None or u["p"] != l["p"] or u["col"] != l["col"]:
                novo = fim and (s.curta or bool(mg and l["x"] > mg[0] + 3))   # começo de página ou de coluna
            else:
                novo = (l["y"] - u["y"] > u["h"] * 1.9
                        or (fim and (s.curta or l["x"] > u["x"] + 3))
                        # linha anterior curta e esta começa com maiúscula: item de tabela ou lista sem ponto final
                        or (s.curta and s.par and l["t"][:1].isupper() and not s.par[-1].rstrip().endswith((",", "-", "–", ";")))
                        or (fim and l["neg"] and l["tam"] <= corpo + .6))
            fechado = s.fechar() if (s.par and novo) else None
            t = ("• " if s.marc else "") + l["t"]
            s.marc = False
            if s.par and s.par[-1].endswith("-") and not s.par[-1].endswith(" -"):
                s.par[-1] = s.par[-1][:-1] + t
            else:
                s.par.append(t)
            s.curta = bool(mg) and l["x1"] < mg[1] - max(20, 0.12 * (mg[1] - mg[0]))
            s.ultima = l
            return fechado

    secoes, atual, ultima = [], None, None
    texto, caixa = Fluxo(), Fluxo()
    espera = []                                        # caixas que apareceram no meio de um parágrafo do texto

    def guardar(p):
        if p and atual is not None:
            atual["_p"].append(p)

    def guardar_caixa(p):
        if p:
            p = "▌" + p                                # marca de caixa lateral (a ficha mostra destacada)
            if texto.par: espera.append(p)             # o parágrafo do texto ainda não acabou: a caixa vem depois dele
            else: guardar(p)

    def fechar_caixa():
        guardar_caixa(caixa.fechar())

    def fechar_tudo():
        guardar(texto.fechar())
        for p in espera: guardar(p)
        espera.clear()
        fechar_caixa()

    def nova(titulo, nivel, pagina):
        nonlocal atual
        fechar_tudo()
        atual = {"titulo": titulo, "nivel": nivel, "pagina": pagina, "_p": []}
        secoes.append(atual)

    pendente = ""                                      # capitular esperando o resto da palavra
    for pg in paginas:
        ultima = None
        M = margens(pg)
        Q = em_quadro(pg, M)
        for l, na_caixa in zip(pg, Q):
            if l["t"] in MARCADOR:
                (caixa if na_caixa else texto).marc = True; continue
            if descartar(l):
                continue
            if capitular(l):
                pendente = l["t"].strip(); continue
            if pendente:
                l = dict(l, t=pendente + l["t"]); pendente = ""
            corrido = False
            if grande(l) and not titulo_valido(l["t"]):
                ws = palavras(l["t"])
                corrido = l["n"] >= 25 and bool(ws) and sum(w in conhecidas for w in ws) / len(ws) >= 0.5
                if not corrido:
                    continue                           # arte/mapa no tamanho de título: fora
                # senão é texto comum com o tamanho errado (acontece em PDF de OCR): segue como texto
            if not corrido and l["tam"] in nivel_de and 3 <= l["n"] <= 90:
                # título que quebrou em duas linhas: junta com o anterior se vier logo em seguida
                if atual is not None and not atual["_p"] and not texto.par and not caixa.par and atual["nivel"] == nivel_de[l["tam"]] and ultima and ultima.get("titulo") and abs(l["y"] - ultima["y"]) < l["h"] * 2.2:
                    atual["titulo"] += " " + l["t"]
                else:
                    nova(l["t"], nivel_de[l["tam"]], l["p"])
                ultima = dict(l, titulo=True)
                texto.ultima = caixa.ultima = None; texto.curta = caixa.curta = False
                continue
            if lixo_curto(l):
                continue
            if atual is None:
                nova("Início", 1, l["p"])
            if na_caixa == 2:                          # título da caixa: parágrafo próprio, marcado com "# "
                fechar_caixa(); guardar_caixa("# " + l["t"]); caixa.ultima = None
            elif na_caixa:
                guardar_caixa(caixa.linha(l, M.get(l["col"])))
            else:
                if caixa.par:
                    fechar_caixa()                     # a caixa acabou: o texto principal continua
                p = texto.linha(l, M.get(l["col"]))
                if p:
                    guardar(p)
                    for q in espera: guardar(q)
                    espera.clear()
            ultima = l
    fechar_tudo()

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
