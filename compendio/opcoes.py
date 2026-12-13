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
import difflib, json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT.parent / "app"
PASTA = ROOT.parent   # onde ficam os PDFs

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
    {"code": "XGtE", "livro": "d-d5e-guia-de-xanathar-para-todas-as-coisas", "titulo": "Guia de Xanathar para Todas as Coisas",
     "curto": "Xanathar", "tipo": "suplemento", "edicao": "2014", "padrao": True,
     "arquivo": "D&D5e - Guia de Xanathar Para Todas As Coisas.pdf",
     "xgte": {"subclasses": (12, 63), "talentos": (76, 78), "magias": (153, 174)}},
    {"code": "Valda", "livro": "d-d5-5-valda-s-spire-of-secrets", "titulo": "Valda's Spire of Secrets (2024)", "curto": "Valda's Spire",
     "tipo": "terceiros", "edicao": "2024", "padrao": False,
     "magias": {"secao": "SPELL DESCRIPTIONS", "ate": "APPENDIX A: FAMILIARS"}},
    # a edição de 2014 do Valda: o que a de 2024 (acima) já trouxe com o mesmo nome fica com a versão nova
    {"code": "Valda5e", "livro": "d-d5e-valda-s-spire-of-secrets", "titulo": "Valda's Spire of Secrets (2014)", "curto": "Valda's Spire 2014",
     "tipo": "terceiros", "edicao": "2014", "padrao": False, "arquivo": "D&D5e - Valda_s Spire of Secrets.pdf",
     "valda5e": {"paginas_subclasses": (193, 270), "paginas_especies": (8, 21), "paginas_talentos": (283, 290),
                 "paginas_listas": (327, 329), "paginas_magias": (330, 359),
                 "anexos": {"Persona Masks"}, "nao_subclasse": {"New Pact Boons", "New Invocations"},
                 "especies": {"Bisque": "Geppettin (Bisque)", "Marionette": "Geppettin (Marionette)", "Plushie": "Geppettin (Plushie)",
                              "Mandrake": "Mandrake", "Mousefolk": "Mousefolk", "Spirithost": "Spirithost"}}},
]

# ---------------------------------------------------------------- utilidades
def fold(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", str(s)) if unicodedata.category(ch) != "Mn").lower()

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-")

MINUSCULAS = {"de", "do", "da", "dos", "das", "e", "o", "a", "os", "as", "em", "com", "pela", "pelo", "que", "of", "the", "to",
              "and", "an", "in", "on", "for", "with", "from"}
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

# ---------------------------------------------------------------- Xanathar (PDF escaneado: lido direto do PDF, linha a linha)
# O texto do biblioteca.py vem com as seções embaralhadas pelo OCR; aqui as linhas são lidas na ordem das
# colunas e os títulos são achados por semelhança (o OCR troca letras: "GoLPE DO ARco", "ÜBRAPRIMA").
# Subclasses de 2014 adaptadas a 2024: a 1ª característica vai para o nível 3 (as outras ficam onde estavam).
# Ficam de fora as que o Livro do Jogador 2024 já traz: Fanático, Glamour, Celestial, Perseguidor Obscuro.
XGTE_SUBCLASSES = [  # (classe, nome no livro, nome na ficha, [(nível, característica)]); na ordem do livro
    ("barbaro", "Caminho do Guardião Ancestral", "Trilha do Guardião Ancestral",
     [(3, "Protetor Ancestral"), (6, "Escudo Espiritual"), (10, "Consultar os Espíritos"), (14, "Ancestrais Vingativos")]),
    ("barbaro", "Caminho do Arauto da Tempestade", "Trilha do Arauto da Tempestade",
     [(3, "Aura da Tempestade"), (6, "Alma da Tempestade"), (10, "Tempestade Protetora"), (14, "Tempestade Furiosa")]),
    (None, "Caminho do Fanático", None, []),
    (None, "Colégio do Glamour", None, []),
    ("bardo", "Colégio das Espadas", "Colégio das Espadas",
     [(3, "Proficiência Bônus"), (3, "Estilo de Luta"), (3, "Floreio de Lâminas"), (6, "Ataque Extra"), (14, "Floreio do Mestre")]),
    ("bardo", "Colégio dos Sussurros", "Colégio dos Sussurros",
     [(3, "Lâminas Psíquicas"), (3, "Palavras de Terror"), (6, "Manto dos Sussurros"), (14, "Conhecimento das Sombras")]),
    (None, "O Celestial", None, []),
    ("bruxo", "A Lâmina Maldita", "Patrono Lâmina Maldita",
     [(3, "Lista de Magias Expandida"), (3, "Maldição da Lâmina Maldita"), (3, "Guerreiro Maldito"), (6, "Espectro Amaldiçoado"),
      (10, "Armadura de Maldições"), (14, "Mestre das Maldições")]),
    ("clerigo", "Domínio da Forja", "Domínio da Forja",
     [(3, "Magias de Domínio"), (3, "Proficiência Bônus"), (3, "Benção da Forja"), (3, "Canalizar Divindade: Benção do Artesão"),
      (6, "Alma da Forja"), (8, "Impacto Divino"), (17, "Santo da Forja e Fogo")]),
    ("clerigo", "Domínio da Sepultura", "Domínio da Sepultura",
     [(3, "Magias de Domínio"), (3, "Círculo da Mortalidade"), (3, "Olhos da Sepultura"), (3, "Canalizar Divindade: Caminho da Sepultura"),
      (6, "Sentinela na Porta da Morte"), (8, "Conjuração Potente"), (17, "Guardião das Almas")]),
    ("druida", "Círculo dos Sonhos", "Círculo dos Sonhos",
     [(3, "Bálsamo da Corte de Verão"), (6, "Lareira de Sombra e Luar"), (10, "Caminhos Ocultos"), (14, "Caminhante dos Sonhos")]),
    ("druida", "Círculo do Pastor", "Círculo do Pastor",
     [(3, "Voz da Natureza"), (3, "Espírito Totêmico"), (6, "Invocador Poderoso"), (10, "Espírito Guardião"), (14, "Chamado de Fidelidade")]),
    ("feiticeiro", "Alma Favorecida", "Alma Favorecida",
     [(3, "Magia Divina"), (3, "Favorecido pelos Deuses"), (6, "Cura Fortalecida"), (14, "Asas Transcendentais"), (18, "Recuperação Sublime")]),
    ("feiticeiro", "Adepto das Sombras", "Adepto das Sombras",
     [(3, "Olhos da Escuridão"), (3, "Força do Túmulo"), (6, "Cão do Mal Presságio"), (14, "Caminhar nas Sombras"), (18, "Forma Umbral")]),
    ("feiticeiro", "Feiticeiro da Tempestade", "Feitiçaria da Tempestade",
     [(3, "Orador do Vento"), (3, "Magia Tempestuosa"), (6, "Coração da Tempestade"), (6, "Guia da Tempestade"), (14, "Fúria da Tempestade"),
      (18, "Alma do Vento")]),
    ("guerreiro", "Arqueiro Arcano", "Arqueiro Arcano",
     [(3, "Tradição do Arqueiro Arcano"), (3, "Disparo Arcano"), (7, "Flecha Mágica"), (7, "Tiro Curvado"), (15, "Disparo Sempre Pronto"),
      (3, "Opções de Disparo Arcano")]),
    ("guerreiro", "Cavaleiro", "Cavaleiro",
     [(3, "Bônus de Proficiência"), (3, "Nascido para a Sela"), (3, "Marca Inabalável"), (7, "Manobra de Proteção"),
      (10, "Mantenha a Formação"), (15, "Investida Feroz"), (18, "Defensor Vigilante")]),
    ("guerreiro", "Samurai", "Samurai",
     [(3, "Bônus de Proficiência"), (3, "Espírito Guerreiro"), (7, "Cortesão Elegante"), (10, "Espírito Incansável"), (15, "Golpe Rápido"),
      (18, "Força Diante da Morte")]),
    ("ladino", "Inquiridor", "Inquiridor",
     [(3, "Ouvir do Enganador"), (3, "Olhar do Detalhe"), (3, "Combatente Perspicaz"), (9, "Olhar Constante"), (13, "Olhar Inflexível"),
      (17, "Olhar da Fraqueza")]),
    ("ladino", "Mentor", "Mentor",
     [(3, "Mestre da Intriga"), (3, "Mestre de Tática"), (9, "Manipulador Perspicaz"), (13, "Redirecionar"), (17, "Alma do Enganador")]),
    ("ladino", "Batedor", "Batedor",
     [(3, "Escaramuça"), (3, "Sobrevivente"), (9, "Mobilidade Superior"), (13, "Mestre de Emboscada"), (17, "Golpe Súbito")]),
    ("ladino", "Espadachim", "Espadachim",
     [(3, "Passos Elegantes"), (3, "Audácia Devassa"), (9, "Penachar"), (13, "Manobra Elegante"), (17, "Mestre Duelista")]),
    ("mago", "Mago de Guerra", "Mago de Guerra",
     [(3, "Deflexão Arcana"), (3, "Astúcia Tática"), (6, "Surto de Poder"), (10, "Magia Duradoura"), (14, "Blindagem Defletora")]),
    ("monge", "Estilo do Mestre Bêbado", "Combatente do Mestre Bêbado",
     [(3, "Proficiências Bônus"), (3, "Técnica Bêbada"), (6, "Balanço Bêbado"), (11, "Sorte do Bêbado"), (17, "Frenesi do Bêbado")]),
    ("monge", "Estilo do Kensei", "Combatente Kensei",
     [(3, "Caminho do Kensei"), (6, "Uno com a Lâmina"), (11, "Aguçar a Lâmina"), (17, "Precisão Infalível")]),
    ("monge", "Estilo da Alma Solar", "Combatente da Alma Solar",
     [(3, "Raio Solar Radiante"), (6, "Golpe do Arco Abrasador"), (11, "Explosão Calcinante"), (17, "Escudo Solar")]),
    ("paladino", "Juramento da Conquista", "Juramento da Conquista",
     [(3, "Magias de Juramento"), (3, "Canalizar Divindade"), (7, "Aura da Conquista"), (15, "Repreensão Arrogante"), (20, "Conquistador Invencível")]),
    ("paladino", "Juramento da Redenção", "Juramento da Redenção",
     [(3, "Magias de Juramento"), (3, "Canalizar Divindade"), (7, "Aura do Guardião"), (15, "Espírito Protetor"), (20, "Emissário da Redenção")]),
    (None, "Perseguidor Obscuro", None, []),
    ("guardiao", "Andarilho do Horizonte", "Andarilho do Horizonte",
     [(3, "Magia do Andarilho do Horizonte"), (3, "Detectar Portais"), (3, "Guerreiro Planar"), (7, "Passo Etéreo"), (11, "Ataque Distante"),
      (15, "Defesa Espectral")]),
    ("guardiao", "Exterminador de Monstros", "Exterminador de Monstros",
     [(3, "Magia do Exterminador de Monstros"), (3, "Sentido do Caçador"), (3, "Exterminador de Presas"), (7, "Defesa Sobrenatural"),
      (11, "Nêmeses do Conjurador"), (15, "Contra-ataque do Exterminador")]),
]

# Magias: o nível e a escola vêm do texto; as classes, desta tabela (a lista de classes do livro é ilegível no OCR).
# B bardo, K bruxo, C clérigo, D druida, F feiticeiro, M mago, P paladino, G guardião. None: já está no LdJ 2024.
XGTE_MAGIAS = {
    "Abraço Terrestre de Maximilian": "FM", "Absorver Elementos": "DGFM", "Agarrão da Terra": "DFKM", "Arma Sagrada": "CP",
    "Ataque do Vento de Aço": None, "Aurora": "CM", "Bafo de Dragão": None, "Bosque de Druida": "D", "Catapulta": "FM",
    "Causar Medo": "KM", "Cerimônia": "CP", "Chamado Infernal": "KM", "Chuva de Bolas de Neve de Snilloc": "FM",
    "Controlar Chamas": "DFM", "Controlar os Ventos": "DFM", "Coroa de Estrelas": "FKM", "Criar Fogueira": "DFKM",
    "Criar Homúnculo": "M", "Dança Macabra": "KM", "Destruição Elemental": "DKM", "Diabo da Poeira": "DFM", "Dispersão": "FKM",
    "Dragão Ilusório": "M", "Encontrar Montaria Maior": "P", "Enervação": "FKM", "Erupção de Terra": "DFM",
    "Escrita Celeste": "BDM", "Escuridão Enlouquecedora": "KM", "Esfera Aquosa": "DFM", "Esfera Cáustica": None,
    "Esfera Tempestuosa": "FM", "Espinho Mental": None, "Espírito Curativo": "DG", "Estática Sináptica": None,
    "Evaporação de Abi-Dalzim": "FM", "Faca de Gelo": None, "Flechas Flamejantes": "DGFM", "Fortalecimento de Perícia": "BFM",
    "Fortaleza Poderosa": "M", "Gaiola na Alma": "KM", "Golpe de Zephyr": "G", "Golpe Trovejante": None, "Grito Psíquico": "BFKM",
    "Guardião da Natureza": "DG", "Imolação": "FM", "Infestação": "DFKM", "Infestar de Inimigos": "BFKM",
    "Inundação de Energia Negativa": "KM", "Invocar Demônio Maior": "KM", "Invocar Demônios Menores": "KM",
    "Invulnerabilidade": "M", "Ira da Natureza": "DG", "Lâmina Sombria": "FKM", "Lufada": "DFM", "Manto de Chamas": "DFKM",
    "Manto de Gelo": "DFKM", "Manto de Pedra": "DFKM", "Manto de Vento": "DFKM", "Maremoto": "DFM", "Metamorfose em Massa": "BFM",
    "Meteoros Momentâneos de Melf": "FM", "Moldar Água": "DFM", "Moldar Terra": "DFM", "Muralha de Água": "DFM",
    "Muralha de Areia": "M", "Parede de Luz": "FKM", "Ossos da Terra": "D", "Laço": "DGM", "Encantar Monstro": None,
    "Soar os Mortos": None, "Palavra de Poder Dor": "FKM", "Palavra do Esplendor": None, "Passo Distante": "FKM",
    "Passo Trovejante": "FKM", "Pedra Encantada": "DK", "Pequeno Servo": "M", "Picada Congelante": "DFKM", "Pirotecnia": "BFM",
    "Prisão Mental": "FKM", "Proteção Primordial": "D", "Queimadura de Aganazzar": "FM", "Raio de Caos": "F", "Redemoinho": "D",
    "Resplendor Enjoativo": "FKM", "Selvageria Primitiva": "D", "Sombra de Transtorno": "K", "Soneca": "BFM",
    "Templo dos Deuses": "C", "Transferência de Vida": "CM", "Transformação de Tenser": "M", "Transmutar Pedra": "DM",
    "Tremor de Terra": "BDFM", "Vendaval": "DFM", "Vento Protetor": "BDFM", "Vínculo com a Besta": "DG",
}
LETRA_CLASSE = {"B": "Bardo", "K": "Bruxo", "C": "Clérigo", "D": "Druida", "F": "Feiticeiro", "M": "Mago", "P": "Paladino", "G": "Guardião"}
PT_ESCOLAS = {"abjuracao": "Abjuração", "conjuracao": "Conjuração", "invocacao": "Conjuração", "adivinhacao": "Adivinhação",
              "encantamento": "Encantamento", "evocacao": "Evocação", "ilusao": "Ilusão", "necromancia": "Necromancia",
              "transmutacao": "Transmutação"}

def letras(s):
    return re.sub(r"[^a-z]", "", fold(s).replace("ü", "o"))

def parecido(a, b):
    return difflib.SequenceMatcher(None, letras(a), letras(b)).ratio()

RODAPE = re.compile(r"^(CAP[ÍI]TULO \d+ I|AP[ÊE]NDICE [A-Z] I|\d{1,3}$)")

def linhas_pdf(arquivo, p0, p1):
    """Linhas das páginas p0..p1, coluna esquerda e depois a direita, sem cabeçalho nem número de página."""
    import pymupdf
    d = pymupdf.open(PASTA / arquivo)
    out = []
    for pn in range(p0 - 1, p1):
        pg, ls = d[pn], []
        meio = pg.rect.width / 2
        for b in pg.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                sp = [s for s in l["spans"] if s["text"].strip()]
                if not sp:
                    continue
                t = re.sub(r"\s+", " ", " ".join(s["text"].strip() for s in sp)).strip()
                if RODAPE.match(t):
                    continue
                ls.append({"p": pn + 1, "col": 0 if l["bbox"][0] < meio - 10 else 1, "y": l["bbox"][1], "t": t,
                           "tam": max(s["size"] for s in sp)})
        ls.sort(key=lambda x: (x["col"], x["y"]))
        out += ls
    return out

def maiusc(t):
    l = re.sub(r"[^A-Za-zÀ-ÿ]", "", t)
    return len(l) >= 4 and sum(c.isupper() for c in l) / len(l) > 0.6

def corrido(ls):
    """Linhas → texto corrido; parágrafo novo onde há espaço vertical maior ou um marcador."""
    out, ant = "", None
    for l in ls:
        t = l["t"]
        novo = ant is None or (l["col"] == ant["col"] and l["p"] == ant["p"] and l["y"] - ant["y"] > 13.5) or t.startswith("•")
        if not out:
            out = t
        elif novo:
            out += "\n\n" + t
        elif out.endswith("-") and t[:1].islower():
            out = out[:-1] + t
        else:
            out += " " + t
        ant = l
    out = re.sub(r" ([,.;:!?)])", r"\1", out)
    out = re.sub(r"\btumo(s?)\b", r"turno\1", out)     # erro comum do OCR ("rn" → "m")
    return out.strip()

def acha(ls, nome, ini, fim, tam_min=7.8, corte=0.78):
    """Índice da linha-título mais parecida com nome em ls[ini:fim] (tenta também juntar com a linha seguinte)."""
    melhor, k = corte, None
    for i in range(ini, min(fim, len(ls))):
        l = ls[i]
        if l["tam"] < tam_min or not maiusc(l["t"]):
            continue
        cand = [l["t"]]
        if i + 1 < len(ls) and maiusc(ls[i + 1]["t"]):
            cand.append(l["t"] + " " + ls[i + 1]["t"])
        for c in cand:
            r = parecido(c, nome)
            if r > melhor:
                melhor, k = r, i
        if melhor > 0.97:
            break
    return k

def xgte_subclasses(L, ls):
    # 1º acha o início de cada subclasse (na ordem do livro); depois as características dentro de cada uma
    inicios, pos = [], 0
    for cls, nome_livro, nome, feats in XGTE_SUBCLASSES:
        k = acha(ls, nome_livro, pos, len(ls), tam_min=9.0, corte=0.8)
        if k is None and feats:   # título perdido no OCR: começa na 1ª característica
            k = acha(ls, feats[0][1], pos, len(ls))
            k = k - 1 if k else k
        if k is None:
            print(f"   ! subclasse não achada: {nome_livro}")
        inicios.append(k)
        if k is not None:
            pos = k + 1
    out = []
    for j, (cls, nome_livro, nome, feats) in enumerate(XGTE_SUBCLASSES):
        ini = inicios[j]
        if not cls or ini is None:
            continue
        fim = next((x for x in inicios[j + 1:] if x is not None), len(ls))
        achados, p = [], ini + 1
        for lv, fn in feats:
            k = acha(ls, fn, p, fim)
            achados.append(k)
            if k is not None:
                p = k + 1
            else:
                print(f"   (sem o título de {fn} em {nome}: fica sem texto)")
        fs, ks = [], [k for k in achados if k is not None]
        for (lv, fn), k in zip(feats, achados):
            texto = ""
            if k is not None:
                prox = next((x for x in ks if x > k), None)
                if prox is None:   # a última vai até o próximo título grande (quadro lateral, outra subclasse)
                    prox = next((i for i in range(k + 1, fim) if ls[i]["tam"] >= 9.3 and maiusc(ls[i]["t"])), fim)
                texto = corrido(ls[k + 1: prox])
            fs.append({"level": lv, "name": fn, "page": ls[k]["p"] if k is not None else ls[ini]["p"], "_text": texto})
        if fs and fs[-1]["name"].startswith("Opções de"):   # opções da característica anterior: vão para o texto dela
            op = fs.pop()
            alvo = next((f for f in fs if f["name"] == "Disparo Arcano"), fs[-1])
            alvo["_text"] += f"\n\n{op['name']}\n\n{op['_text']}"
        primeiro = next((k for k in achados if k is not None), fim)
        c = CLASSES[cls]
        out.append({"t": "subclass", "id": slug(L["code"] + " " + nome), "name": nome, "class": c[0], "className": c[1],
                    "page": ls[ini]["p"], "book": L["code"], "features": sorted(fs, key=lambda f: f["level"]),
                    "_intro": corrido(ls[ini + 1: primeiro])})
    return out

XGTE_ASI = {"Constituição Infernal": ["con"], "Temor Dracônico": ["for", "con", "car"]}   # o OCR comeu a frase

def xgte_talentos(L, ls, base_nomes):
    """Talentos raciais: título, depois 'Pré-Requisito: Raça'."""
    pre = [i for i, l in enumerate(ls) if re.match(r"^Pr[ée]-?requisito", l["t"], re.I)]
    out = []
    for n, i in enumerate(pre):
        nome = titulo(ls[i - 1]["t"].upper().replace("Ü", "O"))
        fim = pre[n + 1] - 1 if n + 1 < len(pre) else next((j for j in range(i + 1, len(ls)) if ls[j]["tam"] >= 12), len(ls))
        raca = re.sub(r"^Pr[ée]-?requisitos?:\s*", "", ls[i]["t"], flags=re.I).strip().replace("Meio-Ore", "Meio-Orc")
        texto = corrido(ls[i + 1: fim])
        if fold(nome) in base_nomes:
            continue
        out.append({"t": "feat", "id": slug(L["code"] + " " + nome), "name": nome, "kind": "geral",
                    "prereq": f"Nível 4 ou superior; {raca}", "asi": XGTE_ASI.get(nome) or asi_de(texto), "asiMax": 20,
                    "page": ls[i]["p"], "book": L["code"], "_text": texto})
    return out

NIVEL_PT = re.compile(r"^(?:(\d)\s*[°ºo]?\s*n[íi]vel de ([a-zçãõáéíóúâê]+)|Truqu ?e de ([a-zçãõáéíóúâê]+))(.*)$", re.I)
TEMPO_PT = re.compile(r"^1?[rT]empo de Conjura")
# magias cujo título ou linha de nível o OCR perdeu (ficaram dentro de uma ilustração)
XGTE_NOME_PERDIDO = {(6, "Necromancia"): "Gaiola na Alma"}
XGTE_SEM_CAMPOS = {  # nome: (nível, escola, tempo, alcance, componentes, duração), como no livro
    "Ira da Natureza": (5, "Evocação", "Ação", "36 metros", "V, S", "Concentração, até 1 minuto"),
    "Vendaval": (7, "Evocação", "Ação", "90 metros", "V, M (um pedaço de palha)", "Concentração, até 1 minuto"),
}
CAMPOS_PT = ["Tempo de Conjuração", "Alcance", "Componentes", "Duração"]

def xgte_magias(L, ls, base_nomes):
    for l in ls:
        l["t"] = TEMPO_PT.sub("Tempo de Conjura", l["t"])
    niveis = [i for i, l in enumerate(ls) if NIVEL_PT.match(l["t"]) and i + 1 < len(ls) and ls[i + 1]["t"].startswith("Tempo")]
    tabela = {fold(k): (k, v) for k, v in XGTE_MAGIAS.items()}
    out = []
    for n, i in enumerate(niveis):
        bruto = ls[i - 1]["t"]
        nome, classes = None, None
        for k, (canon, cl) in tabela.items():
            if parecido(bruto, canon) > 0.85:
                nome, classes = canon, cl
                break
        m = NIVEL_PT.match(ls[i]["t"])
        if nome is None:
            nome = XGTE_NOME_PERDIDO.get((int(m.group(1) or 0), PT_ESCOLAS.get(fold(m.group(2) or m.group(3)))))
            classes = XGTE_MAGIAS.get(nome)
        if nome is None:
            print(f"   ! magia fora da tabela: {bruto}")
            continue
        if classes is None or fold(nome) in base_nomes:
            continue
        nivel = int(m.group(1)) if m.group(1) else 0
        escola = PT_ESCOLAS.get(fold(m.group(2) or m.group(3)))
        fim = niveis[n + 1] - 1 if n + 1 < len(niveis) else next((j for j in range(i + 1, len(ls)) if ls[j]["tam"] >= 13), len(ls))
        # campos: cada um pode quebrar em duas linhas
        campos, j, atual = {}, i + 1, None
        while j < fim:
            t = ls[j]["t"]
            rot = t.split(":", 1)[0] if ":" in t[:26] else ""
            r = next((c for c in CAMPOS_PT if rot and parecido(rot, c) > 0.75), None)   # "J>uração:" também
            if r:
                atual = r; campos[r] = t.split(":", 1)[1].strip()
            elif atual == "Componentes" and "(" in campos[r or atual] and ")" not in campos[atual]:
                campos[atual] += " " + t
            elif atual == "Tempo de Conjuração" and campos[atual].endswith(("quando", ",")):
                campos[atual] += " " + t
            else:
                break                       # fim dos campos: começa a descrição
            j += 1
        def limpo(s):
            s = re.sub(r"\s+,", ",", re.sub(r"\s+", " ", s or "")).strip()
            for a, b in [("Instantãnea", "Instantânea"), ("metroas", "metros"), ("con s ome", "consome"), ("co:rdão", "cordão"),
                         (r"^1 minutos", "1 minuto"), (r"^1 horas", "1 hora"), (r"^(\d+)$", r"\1 metros")]:
                s = re.sub(a, b, s)
            return s[:1].upper() + s[1:]
        tempo, alcance, comp, dur = (limpo(campos.get(c)) for c in CAMPOS_PT)
        texto = corrido(ls[j: fim])
        out.append({"t": "spell", "id": slug(L["code"] + " " + nome), "name": nome, "level": nivel, "school": escola or "Evocação",
                    "classes": sorted(LETRA_CLASSE[c] for c in classes),
                    "time": re.sub(r"^1 ação bônus", "Ação Bônus", re.sub(r"^1 reação.*", "Reação", re.sub(r"^1 ação$", "Ação", tempo or "1 ação"))),
                    "range": alcance or "Pessoal", "components": re.sub(r"V S", "V, S", comp or "V, S"),
                    "duration": dur or "Instantânea", "conc": fold(dur).startswith("concentracao"),
                    "ritual": "ritual" in fold(m.group(4) or ""), "page": ls[i]["p"], "book": L["code"], "_text": texto})
    for nome, (nivel, escola, tempo, alcance, comp, dur) in XGTE_SEM_CAMPOS.items():
        k = acha(ls, nome, 0, len(ls), corte=0.9)
        if k is None:
            print(f"   ! magia não achada: {nome}")
            continue
        fim = next((i - 1 for i in niveis if i > k), len(ls))
        fim = next((j for j in range(k + 1, fim) if ls[j]["tam"] >= 13), fim)
        out.append({"t": "spell", "id": slug(L["code"] + " " + nome), "name": nome, "level": nivel, "school": escola,
                    "classes": sorted(LETRA_CLASSE[c] for c in XGTE_MAGIAS[nome]), "time": tempo, "range": alcance,
                    "components": comp, "duration": dur, "conc": True, "ritual": False, "page": ls[k]["p"], "book": L["code"],
                    "_text": corrido(ls[k + 1: fim])})
    return sorted(out, key=lambda x: fold(x["name"]))

def xanathar(L, nomes_base):
    cfg = L["xgte"]
    subs = [s for s in xgte_subclasses(L, linhas_pdf(L["arquivo"], *cfg["subclasses"])) if fold(s["name"]) not in nomes_base["subclass"]]
    tal = xgte_talentos(L, linhas_pdf(L["arquivo"], *cfg["talentos"]), nomes_base["feat"])
    mag = xgte_magias(L, linhas_pdf(L["arquivo"], *cfg["magias"]), nomes_base["spell"])
    return subs + tal + mag

# ---------------------------------------------------------------- Valda 5e (PDF digital, em inglês: lido direto pelas fontes)
# BoucherieFlared 22 = capítulo/classe, 15 = subclasse/raça/talento; Shrimp 10.5 = característica;
# Calibri-Bold no começo da linha = traço ("Darkvision.  You can…"); MinionPro-It = pré-requisito.
# Quadros laterais (Avenir), notas à mão da Valda (AdobeHandwriting) e cabeçalhos (AXIS) ficam de fora.
EN_CLASSES_PL = {"barbarians": "barbaro", "bards": "bardo", "clerics": "clerigo", "druids": "druida", "fighters": "guerreiro",
                 "monks": "monge", "paladins": "paladino", "rangers": "guardiao", "rogues": "ladino", "sorcerers": "feiticeiro",
                 "warlocks": "bruxo", "wizards": "mago"}

def linhas_digitais(arquivo, p0, p1, com_avenir=False, tres_colunas=False):
    import pymupdf
    d = pymupdf.open(PASTA / arquivo)
    out = []
    for pn in range(p0 - 1, p1):
        pg, ls = d[pn], []
        meio = pg.rect.width / 2
        for b in pg.get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                sp = [s for s in l["spans"] if s["text"].strip()]
                if not sp:
                    continue
                f, tam = sp[0]["font"], sp[0]["size"]
                if f.startswith(("AXIS", "AdobeHandwriting")) or (f.startswith("Avenir") and not com_avenir) or (f.startswith("Shrimp") and abs(tam - 10.5) > 0.3):
                    continue
                tipo = ("H22" if tam > 18 else "H15") if f.startswith("Boucherie") else "H10" if f.startswith("Shrimp") else \
                       "TR" if f.startswith("Calibri") else "AV" if f.startswith("Avenir") else "IT" if f.endswith("-It") and len(sp) == 1 else "T"
                t = re.sub(r"\s+", " ", "".join(s["text"] for s in sp)).strip()
                x = l["bbox"][0]
                col = (0 if x < 200 else 1 if x < 380 else 2) if tres_colunas else (0 if x < meio - 10 else 1)
                ls.append({"p": pn + 1, "col": col, "y": l["bbox"][1], "t": t, "tipo": tipo, "tam": tam})
        ls.sort(key=lambda x: (x["col"], x["y"]))
        out += ls
    return out

def corrido_dig(ls):
    out, ant = "", None
    for l in ls:
        t = l["t"]
        novo = ant is None or l["tipo"] in ("TR", "H10") or t.startswith("•") or \
               (l["col"] == ant["col"] and l["p"] == ant["p"] and l["y"] - ant["y"] > 16)
        if l["tipo"] == "H10":
            t = titulo(t) + "."
        if not out:
            out = t
        elif novo:
            out += "\n\n" + t
        elif out.endswith("-") and t[:1].islower():
            out = out[:-1] + t
        else:
            out += " " + t
        ant = l
    return out.strip()

NIVEL_EN = re.compile(r"\b(\d+)(?:st|nd|rd|th)[ -]level\b|\blevel (\d+)\b", re.I)

def valda5e_subclasses(L, ls):
    cfg = L["valda5e"]
    out, cls, atual, anexo = [], None, None, False
    def fecha():
        if atual and atual["features"]:
            nivel = 3
            for f in atual["features"]:
                f["_text"] = corrido_dig(f.pop("_ls"))
                m = NIVEL_EN.search(f["_text"][:300])
                if m:
                    nivel = max(3, int(m.group(1) or m.group(2)))
                f["level"] = nivel
            atual["features"] = sorted([f for f in atual["features"] if f["_text"].strip()], key=lambda f: f["level"])
            atual["_intro"] = corrido_dig(atual.pop("_ls"))
            out.append(atual)
    for l in ls:
        if l["tipo"] == "H22":
            fecha(); atual = None
            cls = EN_CLASSES_PL.get(l["t"].lower())
        elif l["tipo"] == "H15":
            if l["t"] in cfg["anexos"]:          # opções da subclasse anterior (ex.: Persona Masks)
                anexo = True
                if atual and atual["features"]:
                    atual["features"][-1]["_ls"].append({**l, "tipo": "H10"})
                continue
            fecha(); atual, anexo = None, False
            if l["t"] in cfg["nao_subclasse"] or not cls:
                continue
            c = CLASSES[cls]
            atual = {"t": "subclass", "id": slug(L["code"] + " " + l["t"]), "name": l["t"], "class": c[0], "className": c[1],
                     "page": l["p"], "book": L["code"], "features": [], "_ls": []}
        elif atual is None:
            continue
        elif l["tipo"] == "H10" and not anexo:
            atual["features"].append({"name": titulo(l["t"]), "page": l["p"], "_ls": []})
        elif atual["features"]:
            atual["features"][-1]["_ls"].append(l)
        else:
            atual["_ls"].append(l)
    fecha()
    return out

NAO_TRACO_EN = {"ability score increase", "creature type", "size", "speed", "age", "alignment", "languages", "language",
                "ability score increases", "recommended"}

def valda5e_especies(L, ls, base_nomes):
    out, atual = [], None
    for l in ls + [{"tipo": "H15", "t": "", "p": 0}]:
        if l["tipo"] in ("H15", "H22"):
            if atual:
                out.append(atual)
            atual = None
            m = re.match(r"^(.+?) Traits$", l["t"])
            if m and m.group(1) in L["valda5e"]["especies"]:
                atual = {"nome": L["valda5e"]["especies"][m.group(1)], "p": l["p"], "tracos": [], "tudo": ""}
            continue
        if not atual:
            continue
        atual["tudo"] += " " + l["t"]
        if l["tipo"] == "TR":
            nome = l["t"].split(".", 1)[0].strip()
            atual["tracos"].append({"name": nome, "_ls": [l], "fora": nome.lower() in NAO_TRACO_EN})
        elif atual["tracos"] and l["tipo"] != "IT":
            atual["tracos"][-1]["_ls"].append(l)
    res = []
    for e in out:
        tr = [{"name": t["name"], "text": corrido_dig(t["_ls"])} for t in e["tracos"] if not t["fora"]]
        tudo = e["tudo"]
        pes = re.search(r"walking speed is (\d+) feet", tudo)
        so_peq = re.search(r"You are Small\.", tudo)
        if fold(e["nome"]) in base_nomes:
            continue
        res.append({"t": "species", "id": slug(L["code"] + " " + e["nome"]), "name": e["nome"], "page": e["p"], "book": L["code"],
                    "type": "Constructo" if "Construct" in tudo[:400] and "Humanoid" not in tudo[:400] else "Humanoide",
                    "size": "Pequeno" if so_peq else "Médio", "speed": round(int(pes.group(1)) * 0.3, 1) if pes else 9.0,
                    "traits": [{"name": t["name"]} for t in tr], "_traits": tr, "_text": ""})
    return res

EN_ATRIB = {"strength": "for", "dexterity": "des", "constitution": "con", "intelligence": "int", "wisdom": "sab", "charisma": "car"}
def asi_en(texto):
    f = re.sub(r"\s+", " ", texto[:900].lower())
    if re.search(r"increase one ability score of your choice by 1", f):
        return ["any"]
    m = re.search(r"increase your ((?:strength|dexterity|constitution|intelligence|wisdom|charisma)(?:(?:, |,? or )(?:strength|dexterity|constitution|intelligence|wisdom|charisma))*) score by 1", f)
    return [EN_ATRIB[a] for a in re.findall(r"strength|dexterity|constitution|intelligence|wisdom|charisma", m.group(1))] if m else []

def valda5e_talentos(L, ls, base_nomes):
    out, atual, kind = [], None, "geral"
    def fecha():
        if atual:
            texto = corrido_dig(atual["_ls"])
            pre = re.sub(r"^Prerequisites?:\s*", "", " ".join(atual["pre"])).strip()
            pre_t = ["Nível 4 ou superior"] if atual["kind"] == "geral" else []
            if fold(atual["name"]) not in base_nomes:
                out.append({"t": "feat", "id": slug(L["code"] + " " + atual["name"]), "name": atual["name"], "kind": atual["kind"],
                            "prereq": "; ".join(pre_t + ([pre] if pre else [])), "asi": asi_en(texto),
                            "asiMax": 20 if atual["kind"] == "geral" else None, "page": atual["p"], "book": L["code"], "_text": texto})
    for l in ls:
        if l["tipo"] == "H22":
            fecha(); atual = None
            kind = "origem" if "STARTER" in l["t"].upper() else "geral"   # Starter Feats: só no 1º nível (como os de Origem)
        elif l["tipo"] == "H15":
            fecha()
            atual = {"name": l["t"].strip(), "p": l["p"], "kind": kind, "pre": [], "_ls": []}
        elif atual is None:
            continue
        elif l["tipo"] == "IT" and (atual["pre"] or l["t"].startswith("Prerequisite")) and not atual["_ls"]:
            atual["pre"].append(l["t"])
        else:
            atual["_ls"].append(l)
    fecha()
    return out

EN_CLASSE_LISTA = {"bard": "Bardo", "cleric": "Clérigo", "druid": "Druida", "paladin": "Paladino", "ranger": "Guardião",
                   "sorcerer": "Feiticeiro", "warlock": "Bruxo", "wizard": "Mago"}
NIVEL_EN_MAGIA = re.compile(r"^(?:(\d)\w\w-level (\w+)|(\w+) cantrip)(.*)$", re.I)

def chave_magia(s):
    return re.sub(r"[^a-z0-9]", "", fold(s.replace("’", "'")))

def valda5e_magias(L, base_nomes):
    cfg, arq = L["valda5e"], L["arquivo"]
    # listas "NEW BARD SPELLS"… (só as classes do Livro do Jogador; as classes novas do livro ficam de fora)
    classes, cls = {}, None
    for l in linhas_digitais(arq, *cfg["paginas_listas"], com_avenir=True, tres_colunas=True):
        m = re.match(r"^NEW (\w+) SPELLS$", l["t"])
        if l["tipo"] == "H10":
            cls = EN_CLASSE_LISTA.get(m.group(1).lower()) if m else None
        elif cls and l["tipo"] == "AV" and not l["t"].endswith(".") and not l["t"].startswith(("The following", "added to")):
            classes.setdefault(chave_magia(l["t"].split("|")[0]), set()).add(cls)
    ls = linhas_digitais(arq, *cfg["paginas_magias"])
    out, sem_classe, atual = [], 0, None
    def fecha():
        nonlocal sem_classe
        if not atual:
            return
        cl = classes.get(chave_magia(atual["nome"]))
        if not cl:
            sem_classe += 1
            return
        m = NIVEL_EN_MAGIA.match(atual["nivel"])
        if not m:
            return
        escola = EN_ESCOLAS.get((m.group(2) or m.group(3)).lower())
        cp = {k: re.sub(r"\s+", " ", v).strip() for k, v in atual["campos"].items()}
        tempo = cp.get("Casting Time", "1 action")
        ritual = "ritual" in (m.group(4) or "").lower()
        tempo = re.sub(r"^1 bonus action", "Bonus Action", re.sub(r"^1 reaction.*", "Reaction", re.sub(r"^1 action$", "Action", tempo)))
        dur = cp.get("Duration", "Instantaneous")
        nome = titulo(atual["nome"].upper())
        if fold(nome) in base_nomes:
            return
        out.append({"t": "spell", "id": slug(L["code"] + " " + nome), "name": nome, "level": int(m.group(1) or 0), "school": escola or "Evocação",
                    "classes": sorted(cl), "time": traduz(tempo), "range": traduz(cp.get("Range", "Self")),
                    "components": cp.get("Components", "V, S"), "duration": traduz(dur), "conc": dur.lower().startswith("concentration"),
                    "ritual": ritual, "page": atual["p"], "book": L["code"], "_text": corrido_dig(atual["_ls"])})
    for l in ls:
        if l["tipo"] == "H10":
            fecha()
            atual = {"nome": l["t"], "p": l["p"], "nivel": "", "campos": {}, "campo": None, "fim_campos": False, "_ls": []}
        elif atual is None or l["tipo"] in ("H15", "H22"):
            continue
        elif l["tipo"] == "IT" and not atual["nivel"]:
            atual["nivel"] = l["t"]
        elif l["tipo"] == "TR" and not atual["fim_campos"] and re.match(r"^(Casting Time|Range|Components|Duration):", l["t"]):
            k, v = l["t"].split(":", 1)
            atual["campos"][k] = v; atual["campo"] = k
            if k == "Duration":
                atual["fim_campos"] = True
        elif atual["campo"] and not atual["fim_campos"] and l["tipo"] == "T":
            atual["campos"][atual["campo"]] += " " + l["t"]
        else:
            atual["fim_campos"] = True
            atual["_ls"].append(l)
    fecha()
    if sem_classe:
        print(f"   ({sem_classe} magias só das classes novas do livro ficaram de fora)")
    return out

def valda5e(L, nomes_base):
    cfg = L["valda5e"]
    arq = L["arquivo"]
    return (valda5e_subclasses(L, linhas_digitais(arq, *cfg["paginas_subclasses"]))
            + valda5e_especies(L, linhas_digitais(arq, *cfg["paginas_especies"]), nomes_base["species"])
            + valda5e_talentos(L, linhas_digitais(arq, *cfg["paginas_talentos"]), nomes_base["feat"])
            + valda5e_magias(L, nomes_base["spell"]))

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
    itens, publicados, ja_vistos = [], [], {}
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
        if "xgte" in L:
            novos += xanathar(L, nomes_base)
        if "valda5e" in L:
            novos += valda5e(L, nomes_base)
        # o que um livro anterior da lista já trouxe (mesmo nome) fica com a versão dele
        novos = [x for x in novos if fold(x["name"]) not in ja_vistos.setdefault(x["t"], set())]
        for x in novos:
            ja_vistos[x["t"]].add(fold(x["name"]))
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
