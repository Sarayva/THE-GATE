"""Opções dos outros livros para a ficha do THE GATE: subclasses, espécies, talentos e magias.

Lê o texto que o biblioteca.py já extraiu (compendio.json, chave "biblioteca") e monta:
  app/extras.json        PUBLICADO com a ficha: só nomes, números e páginas (como o base.json)
  compendio.json "extras" LOCAL: o mesmo, com o texto dos livros (para o ⓘ de quem tem os livros)

O conteúdo de 2014 é adaptado às regras de 2024 (decisão do usuário):
  - subclasse sempre no nível 3 (os livros de 2024 já vêm assim);
  - espécie sem aumento de atributo (na regra de 2024 ele vem do antecedente);
  - talentos de 2014 viram Talentos Gerais (nível 4 ou superior);
  - o que já existe no Livro do Jogador 2024 (mesmo nome) fica de fora: vale a versão nova.

Cada livro é descrito à mão em LIVROS (o que extrair e de onde), porque cada PDF foi diagramado
de um jeito. Rode depois do biblioteca.py:   python -I compendio/opcoes.py
"""
import json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT.parent / "app"

CLASSES = {  # nome no livro → (id usado pela ficha, nome na ficha)
    "barbaro": ("barbaro", "Bárbaro"), "bardo": ("bardo", "Bardo"), "bruxo": ("bruxo", "Bruxo"),
    "clerigo": ("clerigo", "Clérigo"), "druida": ("druida", "Druida"), "feiticeiro": ("feiticeiro", "Feiticeiro"),
    "guerreiro": ("guerreiro", "Guerreiro"), "ladino": ("ladino", "Ladino"), "mago": ("mago", "Mago"),
    "monge": ("monge", "Monge"), "paladino": ("paladino", "Paladino"), "guardiao": ("guardiao", "Guardião"),
    "patrulheiro": ("guardiao", "Guardião"),
}
EN_CLASSES = {"bard": "Bardo", "cleric": "Clérigo", "druid": "Druida", "paladin": "Paladino", "ranger": "Guardião",
              "sorcerer": "Feiticeiro", "warlock": "Bruxo", "wizard": "Mago"}
EN_ESCOLAS = {"abjuration": "Abjuração", "conjuration": "Conjuração", "divination": "Adivinhação",
              "enchantment": "Encantamento", "evocation": "Evocação", "illusion": "Ilusão",
              "necromancy": "Necromancia", "transmutation": "Transmutação"}
ATRIB = {"forca": "for", "destreza": "des", "constituicao": "con", "inteligencia": "int", "sabedoria": "sab", "carisma": "car"}

# ---------------------------------------------------------------- livros
# code: prefixo dos ids e rótulo curto; padrao: começa ligado na mesa (homebrew e terceiros começam desligados)
LIVROS = [
    {"code": "UAarc", "livro": "d-d5-5-unearthed-arcana-subclasses-arcanas", "titulo": "Unearthed Arcana: Subclasses Arcanas",
     "curto": "UA Arcanas", "tipo": "playtest", "edicao": "2024", "padrao": True,
     "subclasses": {"modo": "ua2024"}},
    {"code": "UAhor", "livro": "d-d5-5-unearthed-arcana-subclasses-de-horror", "titulo": "Unearthed Arcana: Subclasses de Horror",
     "curto": "UA Horror", "tipo": "playtest", "edicao": "2024", "padrao": True,
     "subclasses": {"modo": "ua2024", "nomes_perdidos": {26: (3, "Manifestação do Lâminabreu"), 58: (11, "Apodrecimento e Violência")}}},
    {"code": "UAvil", "livro": "d-d5-5-unearthed-arcana-opcoes-vilanescas", "titulo": "Unearthed Arcana: Opções Vilanescas",
     "curto": "UA Vilanescas", "tipo": "playtest", "edicao": "2024", "padrao": True,
     "subclasses": {"modo": "ua2024", "parar_em": "Trilhas de Vilania"}},
    {"code": "RT", "livro": "d-d5e-racas-e-talentos", "titulo": "Raças e Talentos", "curto": "Raças e Talentos",
     "tipo": "suplemento", "edicao": "2014", "padrao": True,
     # (seção da raça, seção-mãe cujos traços também valem, nome na ficha)
     "especies": [
        ("AARAKOCRA", None, "Aarakocra"), ("ANÃO CINZENTO (DUERGAR)", "ANÃO", "Duergar (Anão Cinzento)"),
        ("ANÃO DE KALADESH", None, "Anão de Kaladesh"), ("ELFO DE KALADESH", None, "Elfo de Kaladesh"),
        ("ELFO DE ZENDIKAR", None, "Elfo de Zendikar"), ("FIRBOLG", None, "Firbolg"),
        ("GENASI DA ÁGUA", "GENASI", "Genasi da Água"), ("GENASI DA TERRA", "GENASI", "Genasi da Terra"),
        ("GENASI DO AR", "GENASI", "Genasi do Ar"), ("GENASI DO FOGO", "GENASI", "Genasi do Fogo"),
        ("GNOMO DAS PROFUNDEZAS", "GNOMO", "Gnomo das Profundezas (Svirfneblin)"), ("GOBLIN", None, "Goblin"),
        ("GOBLIN DE ZENDIKAR", None, "Goblin de Zendikar"), ("HALFLING FANTASMA", "HALFLING", "Halfling Fantasma"),
        ("HOBGOBLIN", None, "Hobgoblin"), ("HOMEM-LAGARTO", None, "Homem-Lagarto"),
        ("HUMANO DE INNISTRAD", None, "Humano de Innistrad"), ("KENKU", None, "Kenku"), ("KHENRA", None, "Khenra"),
        ("KOBOLD", None, "Kobold"), ("KOR", None, "Kor"), ("MEIO-ELFO", None, "Meio-Elfo"), ("MEIO-ORC", None, "Meio-Orc"),
        ("MINOTAURO DE AMONKHET", None, "Minotauro de Amonkhet"), ("NAGA", None, "Naga"), ("TABAXI", None, "Tabaxi"),
        ("TRITÃO", None, "Tritão"), ("TRITÃO DE ZENDIKAR", None, "Tritão de Zendikar"), ("VAMPIRO", None, "Vampiro"),
        ("VEDALKEN", None, "Vedalken"), ("YUAN-TI PURO-SANGUE", None, "Yuan-ti Puro-Sangue"),
     ],
     # traços de outra raça que o PDF em duas colunas grudou no texto desta
     "tirar": {"Firbolg": ["Couraça Composta", "Construto Vivo"]},
     # atributo do talento quando o texto de outro talento grudou antes do dele
     "asi": {"Perito": ["any"], "Mestre do Mimetismo": ["sab", "des"]},
     "talentos": {"depois_de": "TALENTOS"}},
    {"code": "UAebr", "livro": "ua-racas-de-eberron", "titulo": "Unearthed Arcana: Raças de Eberron", "curto": "UA Eberron",
     "tipo": "playtest", "edicao": "2014", "padrao": True,
     "especies": [
        ("Traços dos Replicantes", None, "Replicante"), ("Traços dos Kalashtar", None, "Kalashtar"),
        ("Pele de Besta", "Traços dos Ferais", "Feral: Pele de Besta"), ("Dente Longo", "Traços dos Ferais", "Feral: Dente Longo"),
        ("Passo Largo", "Traços dos Ferais", "Feral: Passo Largo"), ("Caçada Selvagem", "Traços dos Ferais", "Feral: Caçada Selvagem"),
        ("Traços dos Forjados", None, "Forjado Bélico"),
     ]},
    {"code": "UAelf", "livro": "ua-sub-racas-elficas", "titulo": "Unearthed Arcana: Sub-raças Élficas", "curto": "UA Sub-raças Élficas",
     "tipo": "playtest", "edicao": "2014", "padrao": True,
     "especies": [("Grugach", None, "Elfo Grugach"), ("Elfo do Mar", None, "Elfo do Mar")],
     "base_elfo": True,
     # o texto do Elfo do Mar continua com o Shadar-kai (o título se perdeu no PDF)
     "cortes": {"Elfo do Mar": ("Jurados ao serviço da Rainha Corvo", "Shadar-kai")}},
    {"code": "Valda", "livro": "d-d5-5-valda-s-spire-of-secrets", "titulo": "Valda's Spire of Secrets (2024)", "curto": "Valda's Spire",
     "tipo": "terceiros", "edicao": "2024", "padrao": False,
     "magias": {"secao": "SPELL DESCRIPTIONS", "ate": "APPENDIX A: FAMILIARS"}},
]

# ---------------------------------------------------------------- utilidades
def fold(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", str(s)) if unicodedata.category(ch) != "Mn").lower()

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-")

MINUSCULAS = {"de", "do", "da", "dos", "das", "e", "o", "a", "os", "as", "em", "com", "pela", "pelo", "que", "of", "the", "to"}
def titulo(s):
    """'ARQUEIRO ARCANO' → 'Arqueiro Arcano'; 'DOMÍNIO DA PESTILÊNCIA' → 'Domínio da Pestilência'."""
    s = re.sub(r"\s+", " ", s.strip())
    s = re.sub(r"(\w)- (\w)", r"\1-\2", s)   # "MORTOS- VIVOS" (hífen de fim de linha)
    if s != s.upper():
        return " ".join(w if not i or w.lower() not in MINUSCULAS else w.lower() for i, w in enumerate(s.split(" ")))
    out = []
    for i, w in enumerate(s.lower().split(" ")):
        partes = [(p if (i and p in MINUSCULAS) else p[:1].upper() + p[1:]) for p in w.split("-")]
        out.append("-".join(partes))
    return " ".join(out)

def limpa(t):
    t = (t or "").replace("▌", "").strip()
    return re.sub(r"\n{3,}", "\n\n", t)

# ---------------------------------------------------------------- subclasses (formato dos livros de 2024)
NOMES_CLASSE = "|".join(["BÁRBARO", "BARDO", "BRUXO", "CLÉRIGO", "DRUIDA", "FEITICEIRO", "GUERREIRO", "LADINO", "MAGO",
                         "MONGE", "PALADINO", "GUARDIÃO", "PATRULHEIRO", "ARTÍFICE"])
CAB_PAR = re.compile(r"^(.+?)\s*\((" + NOMES_CLASSE + r")\)$", re.I)    # "Arqueiro Arcano (Guerreiro)"
CAB_DOIS = re.compile(r"^(" + NOMES_CLASSE + r"):\s*(.+)$", re.I)        # "BARDO: COLÉGIO DOS SUSSURROS"
NIVEL = re.compile(r"^N[ÍI]VEL\s+(\d+)\s*:\s*(.+)$", re.I)
PULAR = re.compile(r"^NOTAS DE DESIGN", re.I)

def subclasses_ua(livro, cfg, L):
    secoes, out, atual = livro["secoes"], [], None
    perdidos = cfg.get("nomes_perdidos", {})
    def fecha():
        if atual and atual["features"] and atual["class"]:
            out.append(atual)
    for i, s in enumerate(secoes):
        t = re.sub(r"\s+", " ", s["titulo"]).strip()
        if cfg.get("parar_em") and t == cfg["parar_em"]:
            break
        m1, m2 = CAB_PAR.match(t), CAB_DOIS.match(t)
        if m1 or m2:
            fecha()
            nome, cls = (m1.group(1), m1.group(2)) if m1 else (m2.group(2), m2.group(1))
            c = CLASSES.get(fold(cls))
            atual = {"t": "subclass", "id": slug(L["code"] + " " + titulo(nome)), "name": titulo(nome),
                     "class": c[0] if c else None, "className": c[1] if c else titulo(cls),
                     "page": s.get("pagina"), "book": L["code"], "features": [], "_intro": limpa(s.get("texto"))}
            continue
        if not atual:
            continue
        m = NIVEL.match(t)
        if i in perdidos:
            lv, nome = perdidos[i]
            texto = re.sub(r"^\s*\d+:\s*", "", limpa(s.get("texto")))
            atual["features"].append({"level": lv, "name": nome, "page": s.get("pagina"), "_text": texto})
        elif m:
            atual["features"].append({"level": int(m.group(1)), "name": titulo(m.group(2)), "page": s.get("pagina"),
                                      "_text": limpa(s.get("texto"))})
        elif PULAR.match(t):
            continue
        elif atual["features"]:   # tabelas e opções da característica anterior (ex.: "Opções de Disparo Arcano")
            f = atual["features"][-1]
            f["_text"] += f"\n\n{titulo(t)}\n\n" + limpa(s.get("texto"))
        else:                     # texto de apresentação antes da 1ª característica
            atual["_intro"] += "\n\n" + limpa(s.get("texto"))
    fecha()
    return out

# ---------------------------------------------------------------- espécies (formato 2014: "Nome do Traço. texto")
TRACO = re.compile(r"^([A-ZÀ-Ý][\wÀ-ÿ'’()\-]*(?: (?:[A-ZÀ-Ý][\wÀ-ÿ'’()\-]*|de|do|da|dos|das|e|com|no|na|nos|nas|em|a|à|ao|aos|o|os|as|para|contra|sem|pelo|pela)){0,5})\.\s*(.*)$", re.S)
NAO_TRACO = {"idade", "tendencia", "alinhamento", "tamanho", "deslocamento", "idiomas", "sub-raca", "sub-racas", "fonte",
             "aumento no valor de habilidade", "aumento de valor de atributo", "aumento no valor de atributo",
             "aprimoramento de atributo", "nomes", "personalidade", "comum", "idioma adicional"}
# nomes de traço que o PDF em duas colunas cortou ao meio
TRACO_CORTADO = {"escuro": "Visão no Escuro", "ferramentas": "Proficiência com Ferramentas", "solar": "Sensibilidade Solar",
                 "sol": "Sensibilidade à Luz Solar", "venenos": "Afinidade com Venenos"}

def tracos_de(texto):
    """Separa os traços ("Visão no Escuro. Você...") do texto de uma raça."""
    tracos, atual = [], None
    for par in re.split(r"\n\s*\n", texto or ""):
        par = par.strip()
        m = TRACO.match(par)
        nome = m and m.group(1).strip()
        idioma = nome and re.match(r"comum e ", fold(nome))   # "Comum e Goblin." é a linha de idiomas
        if m and len(nome) <= 45 and not idioma and fold(nome) not in NAO_TRACO and not fold(nome).startswith(("aumento", "o seu", "seu ", "sua ")):
            nome = TRACO_CORTADO.get(fold(nome), nome)
            atual = {"name": nome, "text": nome + "." + par[m.end(1) + 1:]}
            tracos.append(atual)
        elif m and (idioma or fold(nome) in NAO_TRACO) or fold(par).startswith(("aumento no valor", "o seu ", "seu valor")):
            atual = None   # Idade, Tamanho, aumento de atributo (fica de fora na regra de 2024)…
        elif atual and par:
            atual["text"] += "\n\n" + par
    return tracos

def deslocamento(texto):
    """'Seu deslocamento base de caminhada é 9 m' (sem achar, 9 m: o texto às vezes perdeu a frase)."""
    m = re.search(r"(?:deslocamento base(?: de caminhada)?|caminhada) (?:e|é|de|aumenta para) (?:de )?(\d+(?:,\d+)?)\s*(?:m\b|metros)", texto or "", re.I)
    return float(m.group(1).replace(",", ".")) if m else 9.0

def tamanho(texto):
    return "Pequeno" if re.search(r"seu tamanho [ée]\s+pequeno", fold(texto)) else "Médio"

def especies(livro, L, base_nomes):
    sec = {re.sub(r"\s+", " ", s["titulo"]).strip(): s for s in livro["secoes"]}
    out = []
    cortes = L.get("cortes", {})
    extras_cortados = []
    for titulo_sec, mae, nome in L["especies"]:
        s = sec.get(titulo_sec)
        if not s:
            print(f"   ! seção não achada: {titulo_sec}")
            continue
        texto = s.get("texto") or ""
        if titulo_sec in cortes:
            marca, outro = cortes[titulo_sec]
            k = texto.find(marca)
            if k > 0:
                extras_cortados.append((outro, texto[k:], s.get("pagina")))
                texto = texto[:k]
        out.append(_especie(L, nome, texto, (sec[mae].get("texto") or "") if mae else "", s.get("pagina")))
    for nome, texto, pag in extras_cortados:
        out.append(_especie(L, nome, texto, "", pag))
    return [e for e in out if fold(e["name"]) not in base_nomes]

def _especie(L, nome, texto, texto_mae, pagina):
    tracos = tracos_de(texto_mae) + tracos_de(texto)
    tirar = {fold(n) for n in L.get("tirar", {}).get(nome, [])}
    vistos, unicos = set(), []
    for t in tracos:
        if fold(t["name"]) not in vistos and fold(t["name"]) not in tirar:
            vistos.add(fold(t["name"])); unicos.append(t)
    if L.get("base_elfo"):
        unicos.append({"name": "Traços de Elfo", "text": "Traços de Elfo. Além destes traços, você tem os traços do Elfo "
                       "do Livro do Jogador (2024), exceto a Linhagem Élfica: esta sub-raça ocupa o lugar dela."})
    tudo = texto_mae + "\n\n" + texto
    return {"t": "species", "id": slug(L["code"] + " " + nome), "name": nome, "page": pagina, "book": L["code"],
            "type": "Humanoide", "size": tamanho(tudo), "speed": deslocamento(tudo),
            "traits": [{"name": t["name"]} for t in unicos],
            "_traits": [{"name": t["name"], "text": limpa(t["text"])} for t in unicos], "_text": ""}

# ---------------------------------------------------------------- talentos (formato 2014)
def talentos(livro, L, cfg, base_nomes):
    out, dentro = [], False
    for s in livro["secoes"]:
        t = re.sub(r"\s+", " ", s["titulo"]).strip()
        if t == cfg["depois_de"]:
            dentro = True
            continue
        if not dentro:
            continue
        nome = titulo(t)
        texto = limpa(s.get("texto"))
        m = re.match(r"^Pr[ée]-?requisitos?:\s*([^\n]+)\n*", texto, re.I)
        pre = m.group(1).strip() if m else ""
        if m:
            texto = texto[m.end():]
        if fold(nome) in base_nomes:
            continue
        out.append({"t": "feat", "id": slug(L["code"] + " " + nome), "name": nome, "kind": "geral",
                    "prereq": "; ".join(x for x in ["Nível 4 ou superior", pre] if x), "asi": L.get("asi", {}).get(nome) or asi_de(texto), "asiMax": 20,
                    "page": s.get("pagina"), "book": L["code"], "_text": texto})
    return out

def asi_de(texto):
    f = re.sub(r"\s+", " ", fold(texto[:700])).replace("sabedora", "sabedoria")
    if re.search(r"(aumente|aumenta)[^.]{0,40}valor de (habilidade|atributo) (a|à) sua escolha em 1", f):
        return ["any"]
    m = re.search(r"(?:aumente|aumenta|aumentar)[^.]{0,30}?(?:seu )?valor de ((?:forca|destreza|constituicao|inteligencia|sabedoria|carisma)(?:(?:, | ou )(?:forca|destreza|constituicao|inteligencia|sabedoria|carisma))*)[^.]{0,20}em 1", f)
    if not m:
        return []
    return [ATRIB[a] for a in re.findall(r"forca|destreza|constituicao|inteligencia|sabedoria|carisma", m.group(1))]

# ---------------------------------------------------------------- magias (formato do Valda, em inglês)
NOME_MAGIA = re.compile(r"^▌\s*([A-Z0-9][A-Z0-9’'/,:&\- ]{2,60})\s*$", re.M)
NIVEL_MAGIA = re.compile(r"(?:Level (\d+) (\w+)|(\w+) Cantrip)([^()\n]*)\(([^)]+)\)")

def pes_para_m(s):
    def f(m):
        v = float(m.group(1).replace(",", "")) * 0.3
        return (f"{v:g}".replace(".", ",")) + " metros"
    return re.sub(r"(\d[\d,]*)[\s-]+(?:feet|foot)\b", f, s)

TRAD = [(r"^Bonus Action", "Ação Bônus"), (r"^Action", "Ação"), (r"^Reaction", "Reação"), (r"^Self", "Pessoal"),
        (r"^Touch", "Toque"), (r"^Instantaneous", "Instantânea"), (r"^Concentration, up to", "Concentração, até"),
        (r"\bminutes\b", "minutos"), (r"\bminute\b", "minuto"), (r"\bhours\b", "horas"), (r"\bhour\b", "hora"),
        (r"\bdays\b", "dias"), (r"\bday\b", "dia"), (r"\bmiles\b", "milhas"), (r"\bmile\b", "milha"), (r" or Ritual$", " ou Ritual"),
        (r"^Until dispelled", "Até ser dissipada"), (r"^Sight", "Visão"), (r"^Special", "Especial")]
def traduz(s):
    s = pes_para_m(s.strip())
    for a, b in TRAD:
        s = re.sub(a, b, s)
    return s

def magias(livro, L, cfg, base_nomes):
    secs = livro["secoes"]
    i = next(k for k, s in enumerate(secs) if s["titulo"].strip() == cfg["secao"])
    texto, pags = "", []
    for s in secs[i:]:
        if s["titulo"].strip() == cfg.get("ate"):
            break
        pags.append((len(texto), s.get("pagina")))
        texto += "\n\n▌" + s["titulo"].strip() + "\n\n" + (s.get("texto") or "")
    nomes = list(NOME_MAGIA.finditer(texto))
    out, sem_classe = [], 0
    # Pelo layout em colunas, a linha "Level N Escola (classes)" às vezes fica logo ANTES do nome
    # (no fim do bloco anterior) em vez de logo depois. Ela é tirada do texto do bloco anterior.
    NIVEL_NO_FIM = re.compile(NIVEL_MAGIA.pattern + r"\s*$")
    def so_campos(t):   # só linhas "▌Campo: ..." e espaços, sem texto corrido?
        return not re.sub(r"^▌[^\n]*$", "", t, flags=re.M).strip()
    for k, m in enumerate(nomes):
        fim = nomes[k + 1].start() if k + 1 < len(nomes) else len(texto)
        bloco = texto[m.end(): fim]
        n = NIVEL_MAGIA.search(bloco[:400])
        if n and so_campos(bloco[:n.start()]):
            desc = bloco[n.end():]                      # nome, depois a linha de nível (o normal)
        else:
            inicio = nomes[k - 1].end() if k else 0
            n = NIVEL_NO_FIM.search(texto[inicio: m.start()])
            if not n:
                continue
            desc = bloco                                # a linha de nível veio antes do nome
        seguinte = NIVEL_NO_FIM.search(desc)
        if seguinte:
            desc = desc[:seguinte.start()]              # linha de nível da magia seguinte, grudada no fim
        nivel = int(n.group(1)) if n.group(1) else 0
        escola = EN_ESCOLAS.get((n.group(2) or n.group(3) or "").lower())
        if not escola:
            continue
        classes = [EN_CLASSES[c.strip().lower()] for c in n.group(5).split(",") if c.strip().lower() in EN_CLASSES]
        if not classes:
            sem_classe += 1
            continue
        def campo(rot):
            r = re.search(r"▌?\s*" + rot + r":\s*([^\n▌]+?)(?=\s*(?:▌|\n|Duration:|$))", desc)
            return r.group(1).strip() if r else ""
        tempo, alcance, comp, dur = campo("Casting Time"), campo("Range"), campo("Components"), campo("Duration")
        tempo = re.sub(r",\s*which you take.*$", "", tempo)   # "Reaction, which you take when…" → "Reação" (o detalhe fica no texto)
        nome = titulo(m.group(1))
        if fold(nome) in base_nomes:
            continue
        pagina = next((p for pos, p in reversed(pags) if pos <= m.start()), None)
        out.append({"t": "spell", "id": slug(L["code"] + " " + nome), "name": nome, "level": nivel, "school": escola,
                    "classes": classes, "time": traduz(tempo) if tempo else "Ação", "range": traduz(alcance) if alcance else "Pessoal",
                    "components": comp or "V, S", "duration": traduz(dur) if dur else "Instantânea",
                    "conc": dur.lower().startswith("concentration"), "ritual": "ritual" in (tempo + n.group(4)).lower(),
                    "page": pagina, "book": L["code"], "_text": limpa(desc)})
    if sem_classe:
        print(f"   ({sem_classe} magias só de classes do próprio livro ficaram de fora)")
    return out

# ---------------------------------------------------------------- principal
def main():
    sys.stdout.reconfigure(encoding="utf-8")
    comp_path = ROOT / "compendio.json"
    comp = json.loads(comp_path.read_text(encoding="utf-8"))
    base = json.loads((APP / "base.json").read_text(encoding="utf-8"))
    nomes_base = {t: {fold(x["name"]) for x in base if x["t"] == t} for t in ("feat", "species", "spell", "subclass")}
    # nomes de espécie do LdJ que aparecem com outro nome na ficha
    nomes_base["species"] |= {"halfling", "tiefling", "tiferino", "pequenino"}
    livros = {l["id"]: l for l in comp["biblioteca"]}
    itens, publicados = [], []
    for L in LIVROS:
        livro = livros.get(L["livro"])
        if not livro:
            print(f"!! livro não encontrado no compêndio: {L['livro']}")
            continue
        novos = []
        if "subclasses" in L:
            novos += [s for s in subclasses_ua(livro, L["subclasses"], L) if s["class"] and fold(s["name"]) not in nomes_base["subclass"]]
        if "especies" in L:
            novos += especies(livro, L, nomes_base["species"])
        if "talentos" in L:
            novos += talentos(livro, L, L["talentos"], nomes_base["feat"])
        if "magias" in L:
            novos += magias(livro, L, L["magias"], nomes_base["spell"])
        cont = {}
        for x in novos:
            cont[x["t"]] = cont.get(x["t"], 0) + 1
        print(f"{L['code']:6s} {L['titulo']}: " + ", ".join(f"{n} {t}" for t, n in cont.items()))
        itens += novos
        publicados.append({k: L[k] for k in ("code", "titulo", "curto", "tipo", "edicao", "padrao")})
    # ids repetidos (mesmo nome duas vezes no livro): fica o primeiro
    vistos, unicos = set(), []
    for x in itens:
        if (x["t"], x["id"]) not in vistos:
            vistos.add((x["t"], x["id"])); unicos.append(x)
    itens = unicos
    # publicado: sem texto; local: com texto
    def sem_texto(x):
        y = {k: v for k, v in x.items() if not k.startswith("_")}
        if "features" in y:
            y["features"] = [{k: v for k, v in f.items() if not k.startswith("_")} for f in y["features"]]
        return y
    def com_texto(x):
        y = sem_texto(x)
        if x["t"] == "subclass":
            y["intro"] = x["_intro"]; y["features"] = [{"level": f["level"], "name": f["name"], "page": f["page"], "text": f["_text"]} for f in x["features"]]
        elif x["t"] == "species":
            y["traits"] = x["_traits"]; y["text"] = x["_text"]
        else:
            y["text"] = x["_text"]
        return y
    (APP / "extras.json").write_text(json.dumps({"livros": publicados, "itens": [sem_texto(x) for x in itens]}, ensure_ascii=False), encoding="utf-8")
    comp["extras"] = [com_texto(x) for x in itens]
    comp_path.write_text(json.dumps(comp, ensure_ascii=False), encoding="utf-8")
    print(f"total: {len(itens)} opções · app/extras.json e compendio.json atualizados")


if __name__ == "__main__":
    main()
