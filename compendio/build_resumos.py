"""Junta os resumos escritos à mão (compendio/resumos/*.txt) num único resumos.json para a ficha.

Os resumos são paráfrases próprias (não é texto do livro), então podem ir para a ficha online.
Confere cada chave contra o compendio.json e lista o que ficou sem resumo.

Uso:  python -I compendio/build_resumos.py
"""
import json, re, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def read_entries():
    out = []
    for f in sorted((ROOT / "resumos").glob("*.txt")):
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if " :: " not in line:
                print(f"  ! {f.name}:{n} sem ' :: '")
                continue
            k, v = line.split(" :: ", 1)
            out.append((f.name, n, k.strip().split("|"), v.strip()))
    return out


def main():
    d = json.loads((ROOT / "compendio.json").read_text(encoding="utf-8"))
    res, used, problems = {}, set(), []
    cls = {c["id"]: c for c in d["classes"]}
    subs = {s["id"]: s for s in d["subclasses"]}
    spc = {s["id"]: s for s in d["species"]}
    feats = {f["id"] for f in d["feats"]}
    bgs = {b["id"] for b in d["backgrounds"]}
    generic = {}

    for fname, n, k, v in read_entries():
        kind, where = k[0], f"{fname}:{n}"
        if kind == "G":
            generic[slug(k[1])] = v; continue
        if kind == "C":
            c = cls.get(k[1]); f = c and next((f for f in c["features"] if str(f["level"]) == k[2] and slug(f["name"]) == slug(k[3])), None)
            if not f: problems.append(f"{where} característica não encontrada: {k}"); continue
            res[f"cfeat:{c['id']}|{f['level']}|{f['name']}"] = v
        elif kind == "S":
            s = subs.get(k[1]); f = s and next((f for f in s["features"] if str(f["level"]) == k[2] and slug(f["name"]) == slug(k[3])), None)
            if not f: problems.append(f"{where} característica de subclasse não encontrada: {k}"); continue
            res[f"sfeat:{s['id']}|{f['level']}|{f['name']}"] = v
        elif kind == "SO":
            if k[1] not in subs: problems.append(f"{where} subclasse não encontrada: {k}"); continue
            res[f"subclass:{k[1]}"] = v
        elif kind == "E":
            if k[1] not in spc: problems.append(f"{where} espécie não encontrada: {k}"); continue
            res[f"species:{k[1]}"] = v
        elif kind == "T":
            s = spc.get(k[1]); t = s and next((t for t in s["traits"] if slug(t["name"]) == slug(k[2])), None)
            if not t: problems.append(f"{where} traço não encontrado: {k}"); continue
            res[f"trait:{k[1]}|{t['name']}"] = v
        elif kind == "F":
            if k[1] not in feats: problems.append(f"{where} talento não encontrado: {k}"); continue
            res[f"feat:{k[1]}"] = v
        elif kind == "B":
            if k[1] not in bgs: problems.append(f"{where} antecedente não encontrado: {k}"); continue
            res[f"background:{k[1]}"] = v
        else:
            problems.append(f"{where} tipo desconhecido: {k[0]}")

    # preenchimentos automáticos
    sub_by_class = {}
    for s in d["subclasses"]:
        sub_by_class.setdefault(s["class"], []).append(s["name"])
    for c in d["classes"]:
        for f in c["features"]:
            key = f"cfeat:{c['id']}|{f['level']}|{f['name']}"
            if key in res: continue
            if f["name"].startswith("Subclasse de"):
                res[key] = f"No nível 3 você escolhe uma subclasse de {c['name']}, que dá características nos níveis seguintes. Opções no Livro do Jogador: {', '.join(sub_by_class.get(c['id'], []))}. Escolha no campo Subclasse da ficha."
            elif slug(f["name"]) in generic:
                res[key] = generic[slug(f["name"])]
    for s in d["subclasses"]:
        for f in s["features"]:
            key = f"sfeat:{s['id']}|{f['level']}|{f['name']}"
            if key in res: continue
            if f["name"].startswith("Magia"):
                res[key] = "Ao alcançar certos níveis da classe, você ganha magias da subclasse que ficam sempre preparadas e não contam no seu limite de magias preparadas. A lista por nível está no livro (abra o texto completo com o compêndio local)."
            elif slug(f["name"]) in generic:
                res[key] = generic[slug(f["name"])]

    # o que ficou sem resumo
    missing = []
    for c in d["classes"]:
        missing += [f"{c['id']} {f['level']} {f['name']}" for f in c["features"] if f"cfeat:{c['id']}|{f['level']}|{f['name']}" not in res]
    for s in d["subclasses"]:
        missing += [f"{s['id']} {f['level']} {f['name']}" for f in s["features"] if f"sfeat:{s['id']}|{f['level']}|{f['name']}" not in res]
        if f"subclass:{s['id']}" not in res: missing.append(f"visão geral {s['id']}")
    for s in d["species"]:
        missing += [f"{s['id']} traço {t['name']}" for t in s["traits"] if f"trait:{s['id']}|{t['name']}" not in res]
    missing += [f"talento {f}" for f in feats if f"feat:{f}" not in res]
    missing += [f"antecedente {b}" for b in bgs if f"background:{b}" not in res]

    for p in problems: print("  !", p)
    print(f"resumos: {len(res)} | sem resumo: {len(missing)}")
    for m in missing: print("   - falta:", m)
    (ROOT / "resumos.json").write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
