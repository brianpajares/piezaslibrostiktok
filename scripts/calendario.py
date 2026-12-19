#!/usr/bin/env python3
"""Genera la PLANIFICACIÓN SEMANAL de piezas hasta fin de 2027: content/calendario.json (+ calendario.md).

  python3 scripts/calendario.py                    # genera todas las semanas (21 dic 2026 → 2 ene 2028)
  python3 scripts/calendario.py --desde 2027-03-01 # regenera desde esa semana y conserva las anteriores
                                                   # (úsalo cuando entren libros nuevos al catálogo)

Cada semana (lunes a domingo) reparte 35 piezas (5 por día) entre 8 libros:
  foco 8 · 2 secundarios 5 · 2 de apoyo 4 · 3 de rotación 3
  ENFOQUE (desde 28 dic 2026): libros técnicos ÚNICOS en su tipo (UNICOS), con poca competencia directa.
  - foco y secundarios = UNICOS; apoyo = tier A (certificaciones e IA, que traen tráfico);
    rotación = 1 UNICO + 1 de otro libro técnico/minero + 1 del libro que más tiempo lleva sin salir.
  - ~60% de las piezas de cada semana son de libros únicos.
  - semanas de evento minero (PDAC, PERUMIN…): igual, pero priorizando el idioma del evento.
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
# Libros técnicos únicos en su tipo: el centro de la estrategia desde el 28 dic 2026.
UNICOS = ["bev", "robots", "twin", "cvsafety", "genaimin", "aiexplore", "ugconnected", "autonomous",
          "openpit", "cio-min", "iamin", "mds", "space", "deepsea", "tecmin-en", "tecmin-es"]
UNICOS_DESDE = "2026-12-28"

# Libro foco y tema de cada semana (estacionalidad 2027). modo "mineria" = semana de evento minero.
PINS = {
    "2026-12-21": ("wealth", "Navidad y cierre de año: crea ingresos digitales en 2027 (regala un Kindle)"),
    "2026-12-28": ("twin", "2027, el año de la mina digital: el gemelo digital"),
    "2027-01-04": ("mds", "Propósito 2027: la carrera mejor pagada de mantenimiento (Maintenance Data Scientist)"),
    "2027-01-11": ("bev", "Minería sin diésel: equipos a batería en interior mina"),
    "2027-01-18": ("cvsafety", "Visión artificial para la seguridad minera"),
    "2027-01-25": ("robots", "Cómo se diseña un robot minero"),
    "2027-02-01": ("genaimin", "IA generativa aplicada a la minería"),
    "2027-02-08": ("iamin", "Arquitecturas de IA para minería (LATAM)", "mineria", "es"),
    "2027-02-15": ("ugconnected", "La mina subterránea conectada: IoT y 5G privado"),
    "2027-02-22": ("openpit", "Tajo abierto: satélites, drones, 5G y edge AI"),
    "2027-03-01": ("aiexplore", "PDAC 2027 (Toronto, 7–10 mar): IA en exploración minera", "mineria", "en"),
    "2027-03-08": ("critmin", "PDAC 2027: la carrera por los minerales críticos", "mineria", "en"),
    "2027-03-15": ("autonomous", "De la sala de control a la mina autónoma"),
    "2027-03-22": ("cio-min", "Centros integrados de operación (LATAM)", "mineria", "es"),
    "2027-03-29": ("space", "Minería espacial: Luna, asteroides y Marte"),
    "2027-04-05": ("deepsea", "Minería submarina 2030"),
    "2027-04-12": ("tecmin-en", "Mining technology in action: instalar y automatizar"),
    "2027-09-06": ("iamin", "Previa PERUMIN 38: arquitecturas de IA para minería", "mineria", "es"),
    "2027-09-13": ("cio-min", "Previa PERUMIN 38: centros integrados de operación", "mineria", "es"),
    "2027-09-20": ("tecmin-es", "PERUMIN 38 (Arequipa, 20–24 sep): tecnología minera en acción", "mineria", "es"),
    "2027-09-27": ("genaimin", "Post-PERUMIN: IA generativa en minería", "mineria", "en"),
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

        uni = str(mon) >= UNICOS_DESDE
        U = [k for k in UNICOS if k in CAT]
        if not foco:  # semana sin pin: el libro (único, desde dic 2026) que más tiempo lleva sin salir
            pool_f = U if uni else [k for k in books if tier(k) in "AB"]
            foco = pick(pool_f, 1, wt=8)[0]; chosen.remove(foco); wk.clear()
            tema = f"Semana de {CAT[foco]['title']}"
        chosen.append(foco); wk.append((foco, 8))
        A = [k for k in books if tier(k) == "A"]; B = [k for k in books if tier(k) == "B"]
        C = [k for k in books if tier(k) == "C"]
        if uni:
            otros = [k for k in books if k not in U and tier(k) in "BC"]
            sec = pick(U, 2, plang, 5); apo = pick(A, 2, None, 4)
            rot = pick(U, 1, plang, 3) + pick(otros, 1, None, 3) + pick(books, 1, None, 3)
        elif modo == "mineria":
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
