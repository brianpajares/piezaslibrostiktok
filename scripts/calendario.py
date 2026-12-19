#!/usr/bin/env python3
"""Genera la PLANIFICACIÓN SEMANAL de piezas hasta fin de 2027: content/calendario.json (+ calendario.md).

  python3 scripts/calendario.py                    # genera todas las semanas (21 dic 2026 → 2 ene 2028)
  python3 scripts/calendario.py --desde 2027-03-01 # regenera desde esa semana y conserva las anteriores
                                                   # (úsalo cuando entren libros nuevos al catálogo)

Cada semana (lunes a domingo) reparte 35 piezas (5 por día) entre 8 libros:
  foco 8 · 2 secundarios 5 · 2 de apoyo 4 · 3 de rotación 3
  - semanas normales: secundarios = tier A (certificaciones e IA, demanda global), apoyo = tier B,
    rotación = 2 de minería (tier C) + 1 del libro que más tiempo lleva sin salir (cualquier tier).
  - semanas de minería (PDAC, PERUMIN…): secundarios = minería (en el idioma del evento), apoyo = tier A.
Reglas: sin repetir libro en la semana ni juntar dos ediciones del mismo libro (PMP EN + PMP ES);
los libros nuevos o que llevan más tiempo sin salir entran primero; ~60% piezas en inglés.
build_days.py reparte las piezas de cada semana día a día según estos pesos.
"""
import argparse, datetime as dt, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = json.load(open(os.path.join(ROOT, "engine", "catalog.json"), encoding="utf-8"))["books"]
OUT = os.path.join(ROOT, "content", "calendario.json")
START, END = dt.date(2026, 12, 21), dt.date(2027, 12, 27)  # lunes de la primera y la última semana
ROLES = [("foco", 8, 1), ("secundario", 5, 2), ("apoyo", 4, 2), ("rotacion", 3, 3)]
PAIRS = [("pmp-en", "pmp-es"), ("aws-en", "aws-es"), ("cfa-en", "cfa-es"), ("mba-en", "mba"),
         ("solarch-en", "solarch-es"), ("genai-en", "genai-es"), ("abcmin-en", "abcmin-es"),
         ("min40-en", "min40-es"), ("tecmin-en", "tecmin-es"), ("startups-en", "startups")]
SIB = {a: b for x, y in PAIRS for a, b in ((x, y), (y, x))}

# Libro foco y tema de cada semana (estacionalidad 2027). modo "mineria" = semana de evento minero.
PINS = {
    "2026-12-21": ("wealth", "Navidad y cierre de año: crea ingresos digitales en 2027 (regala un Kindle)"),
    "2026-12-28": ("pmp-en", "Propósitos 2027: tu certificación #1 — PMP"),
    "2027-01-04": ("aws-en", "Enero de certificaciones: AWS Solutions Architect"),
    "2027-01-11": ("pmp-es", "Enero de certificaciones LATAM: PMP en español"),
    "2027-01-18": ("azure", "Certificaciones cloud: Azure AZ-104"),
    "2027-01-25": ("cfa-en", "Finanzas globales: CFA"),
    "2027-02-01": ("vibe", "Construye software con agentes de IA"),
    "2027-02-08": ("aif", "Tu primera certificación de IA: AWS AIF-C01"),
    "2027-02-15": ("ingia", "Carrera de ingeniero de IA: LLMs, RAG y agentes"),
    "2027-02-22": ("awsmla", "Machine Learning en AWS: MLA-C02"),
    "2027-03-01": ("critmin", "PDAC 2027 (Toronto, 7–10 mar): la carrera por los minerales críticos", "mineria", "en"),
    "2027-03-08": ("aiexplore", "PDAC 2027: IA en exploración minera", "mineria", "en"),
    "2027-03-15": ("awsaip", "IA generativa en producción: AWS AIP-C01"),
    "2027-03-22": ("aws-es", "Semana Santa: tiempo para estudiar AWS (LATAM)"),
    "2027-03-29": ("genai-en", "Data science + IA generativa"),
    "2027-04-05": ("growthos", "Arranque del Q2: crece con IA agéntica"),
    "2027-04-12": ("gcp", "Certificación Google Cloud ACE"),
    "2027-04-19": ("caio", "Liderazgo en IA: Chief AI Officer"),
    "2027-04-26": ("cybercc", "Ciberseguridad desde cero: ISC2 CC"),
    "2027-05-03": ("mba-en", "MBA: estrategias que funcionan hoy"),
    "2027-05-10": ("aipm", "IA para gestión de proyectos"),
    "2027-05-17": ("awssec", "Seguridad en AWS: SCS-C03"),
    "2027-05-24": ("cosmic", "Ciencia vs. mito: ondas y frecuencias"),
    "2027-05-31": ("solarch-en", "Arquitectura de soluciones para líderes"),
    "2027-06-07": ("d2d", "Datos que generan dinero"),
    "2027-06-14": ("twin", "Minería digital: el gemelo digital", "mineria", "en"),
    "2027-06-21": ("loop", "Agentes de IA que trabajan por ti"),
    "2027-06-28": ("cfa-es", "Mitad de año: CFA en español"),
    "2027-07-05": ("pmp-en", "2.º semestre: certifícate antes de fin de año — PMP"),
    "2027-07-12": ("quantum", "IA y computación cuántica sin humo"),
    "2027-07-19": ("aws-en", "AWS Solutions Architect: plan de repaso"),
    "2027-07-26": ("physai", "IA física: robots y modelos del mundo"),
    "2027-08-02": ("mlops", "MLOps: modelos de ML en producción"),
    "2027-08-09": ("aif", "Regreso a clases: tu primera certificación de IA"),
    "2027-08-16": ("ceo", "CEO Aumentado: estrategia con IA"),
    "2027-08-23": ("autonomous", "Minería: de la sala de control a la mina autónoma", "mineria", "en"),
    "2027-08-30": ("vibe", "Vibe coding profesional"),
    "2027-09-06": ("iamin", "Previa PERUMIN 38: arquitecturas de IA para minería", "mineria", "es"),
    "2027-09-13": ("cio-min", "Previa PERUMIN 38: centros integrados de operación", "mineria", "es"),
    "2027-09-20": ("tecmin-es", "PERUMIN 38 (Arequipa, 20–24 sep): tecnología minera en acción", "mineria", "es"),
    "2027-09-27": ("genaimin", "Post-PERUMIN: IA generativa en minería", "mineria", "en"),
    "2027-10-04": ("awsaip", "IA generativa en AWS: AIP-C01 (repaso)"),
    "2027-10-11": ("iacrec", "IA para ventas: prepara el Q4"),
    "2027-10-18": ("arqcloud", "El arquitecto cloud que decide"),
    "2027-10-25": ("genai-es", "IA generativa en español"),
    "2027-11-01": ("wealth", "Productos digitales con IA antes de Black Friday"),
    "2027-11-08": ("awsblue", "AWS Cloud Architect Blueprint"),
    "2027-11-15": ("mba", "MBA Rediseñado"),
    "2027-11-22": ("growthos", "Black Friday (26 nov): escala tu negocio con IA"),
    "2027-11-29": ("aws-es", "Cyber Monday y cierre de año: AWS en español"),
    "2027-12-06": ("solarch-es", "Arquitectura de soluciones para líderes (ES)"),
    "2027-12-13": ("arqera", "Arquitectura cloud: de requisitos a sistemas"),
    "2027-12-20": ("startups", "Navidad: emprende en 2028"),
    "2027-12-27": ("pmp-es", "Propósitos 2028: certifícate"),
}


def tier(k):
    return CAT[k].get("tier", "C")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--desde")
    a = ap.parse_args()
    keep = []
    if a.desde and os.path.exists(OUT):
        keep = [w for w in json.load(open(OUT, encoding="utf-8"))["semanas"] if w["al"] < a.desde]
    books = sorted(CAT)
    last = {k: -99 for k in books}; count = {k: 0 for k in books}
    en = es = 0
    for i, w in enumerate(keep):
        for x in w["libros"]:
            last[x["book"]] = i; count[x["book"]] += x["piezas"]
            if CAT.get(x["book"], {}).get("lang") == "en": en += x["piezas"]
            else: es += x["piezas"]
    weeks = list(keep)
    mon = START + dt.timedelta(days=7 * len(keep))
    while mon <= END:
        i = len(weeks)
        pin = PINS.get(str(mon))
        foco, tema = (pin[0], pin[1]) if pin and pin[0] in CAT else (None, None)
        modo = pin[2] if pin and len(pin) > 2 else "general"
        plang = pin[3] if pin and len(pin) > 3 else None
        chosen = []

        def ok(k):
            return k not in chosen and SIB.get(k) not in chosen

        wk = []  # (libro, piezas) ya elegidos esta semana

        def pick(cands, n, prefer_lang=None, wt=0):
            out = []
            for _ in range(n):
                cs = [k for k in cands if ok(k) and k not in out]
                if not cs:
                    break
                w_en = sum(p for k, p in wk if CAT[k]["lang"] == "en"); w_tot = sum(p for _, p in wk)
                need_en = (w_en / w_tot if w_tot else 0) < 0.62  # meta semanal ~60% inglés
                g_en = en / max(1, en + es) < 0.60               # corrección acumulada del año
                def score(k):
                    s = (i - last[k]) * 10 - count[k] / 50
                    lg = CAT[k]["lang"]
                    if prefer_lang:
                        s += 40 if lg == prefer_lang else 0
                    else:
                        s += 25 if (lg == "en") == need_en else 0
                        s += 5 if (lg == "en") == g_en else 0
                    return s
                best = max(cs, key=score); out.append(best); chosen.append(best); wk.append((best, wt))
            return out

        if not foco:  # semana sin pin: el libro A/B que más tiempo lleva sin ser foco
            foco = pick([k for k in books if tier(k) in "AB"], 1, wt=8)[0]; chosen.remove(foco); wk.clear()
            tema = f"Semana de {CAT[foco]['title']}"
        chosen.append(foco); wk.append((foco, 8))
        A = [k for k in books if tier(k) == "A"]; B = [k for k in books if tier(k) == "B"]
        C = [k for k in books if tier(k) == "C"]
        if modo == "mineria":
            sec = pick(C, 2, plang, 5); apo = pick(A, 2, None, 4); rot = pick(C, 2, plang, 3) + pick(books, 1, None, 3)
        else:
            sec = pick(A, 2, None, 5); apo = pick(B, 2, None, 4); rot = pick(C, 2, None, 3) + pick(books, 1, None, 3)
        libros = [{"book": foco, "rol": "foco", "piezas": 8}]
        libros += [{"book": k, "rol": "secundario", "piezas": 5} for k in sec]
        libros += [{"book": k, "rol": "apoyo", "piezas": 4} for k in apo]
        libros += [{"book": k, "rol": "rotacion", "piezas": 3} for k in rot]
        tot = sum(x["piezas"] for x in libros)
        if tot < 35:  # si faltó algún candidato, el foco absorbe el resto
            libros[0]["piezas"] += 35 - tot
        for x in libros:
            last[x["book"]] = i; count[x["book"]] += x["piezas"]
            if CAT[x["book"]]["lang"] == "en": en += x["piezas"]
            else: es += x["piezas"]
        wen = sum(x["piezas"] for x in libros if CAT[x["book"]]["lang"] == "en")
        weeks.append({"semana": i + 1, "del": str(mon), "al": str(mon + dt.timedelta(days=6)), "tema": tema,
                      "modo": modo, "foco": foco, "libros": libros, "pct_ingles": round(100 * wen / 35)})
        mon += dt.timedelta(days=7)
    data = {"generado": dt.date.today().isoformat(), "piezas_semana": 35,
            "reglas": "Pesos por libro y semana. build_days.py reparte las piezas manuales del día según estos pesos; "
                      "semana.py dice cuántas piezas escribir por libro. Fuente de enseñanzas: extracto en Drive (id en content/.extractos_privado.json, que crea sync_catalog.py).",
            "semanas": weeks}
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_md(data)
    seen = {x["book"] for w in weeks for x in w["libros"]}
    print(f"ok {len(weeks)} semanas ({weeks[0]['del']} → {weeks[-1]['al']}); libros cubiertos {len(seen)}/{len(CAT)}; "
          f"inglés {round(100 * en / max(1, en + es))}%")
    falt = sorted(set(CAT) - seen)
    if falt:
        print("SIN SEMANA:", falt)


def write_md(data):
    L = ["# Planificación semanal de piezas — dic 2026 a dic 2027", "",
         "5 piezas al día (35 por semana) en TikTok, Instagram y YouTube Shorts. Generado por `scripts/calendario.py`.", "",
         "| Sem | Fechas | Tema | Libro foco (8) | Secundarios (5) | Apoyo (4) | Rotación (3) | % EN |",
         "|---|---|---|---|---|---|---|---|"]
    t = lambda k: CAT[k]["title"]
    for w in data["semanas"]:
        r = {k: [x["book"] for x in w["libros"] if x["rol"] == k] for k in ("foco", "secundario", "apoyo", "rotacion")}
        L.append(f"| {w['semana']} | {w['del'][5:]} → {w['al'][5:]} | {w['tema']} | {t(r['foco'][0])} | "
                 f"{', '.join(map(t, r['secundario']))} | {', '.join(map(t, r['apoyo']))} | "
                 f"{', '.join(map(t, r['rotacion']))} | {w['pct_ingles']}% |")
    open(os.path.join(ROOT, "content", "calendario.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
