#!/usr/bin/env python3
"""Dice QUÉ PIEZAS ESCRIBIR para un rango de fechas según content/calendario.json.

  python3 scripts/semana.py --from 2026-12-24 --to 2026-12-30          # resumen legible
  python3 scripts/semana.py --from 2026-12-24 --to 2026-12-30 --json   # para scripts

Simula build_days.py (misma lógica de cal_lib.assign) con piezas virtuales y cuenta, por libro,
cuántas piezas nuevas hacen falta además de las libres que ya hay en content/pool.json.
También cuenta las publicaciones automáticas de Metricool (TikTok de config.auto_metricool) del rango:
esas piezas son del LIBRO FOCO de su semana y se marcan con "auto_date" (ver scripts/auto_metricool.py).
"""
import argparse, copy, datetime as dt, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cal_lib import ROOT, assign, auto_times, week_of  # noqa: E402

CAT = json.load(open(os.path.join(ROOT, "engine", "catalog.json"), encoding="utf-8"))["books"]
_PRIV = os.path.join(ROOT, "content", ".extractos_privado.json")
EXT = json.load(open(_PRIV, encoding="utf-8")) if os.path.exists(_PRIV) else {}  # ids de Drive (no van al repo)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="a", required=True); ap.add_argument("--to", dest="b", required=True)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    pool = json.load(open(os.path.join(ROOT, "content", "pool.json"), encoding="utf-8"))["pieces"]
    plan = copy.deepcopy(json.load(open(os.path.join(ROOT, "content", "plan.json"), encoding="utf-8")))
    d0, d1 = dt.date.fromisoformat(a.a), dt.date.fromisoformat(a.b)
    dates = [str(d0 + dt.timedelta(days=k)) for k in range((d1 - d0).days + 1)]
    weeks = {}
    for d in dates:
        w = week_of(d)
        if w:
            weeks[w["semana"]] = w
    virt = []
    for w in weeks.values():
        for x in w["libros"]:
            virt += [{"id": f"VIRT_{x['book']}_{n}", "book": x["book"], "fmt": "reel"} for n in range(40)]
    sim_pool = pool + virt
    need, real_used = {}, {}
    for d in dates:
        for s in assign(d, sim_pool, plan):
            b = s["piece"].split("_", 2)[1] if s["piece"].startswith("VIRT_") else None
            if b:
                need[b] = need.get(b, 0) + 1
    auto = {}
    existing_auto = {p["auto_date"] for p in pool if p.get("auto_date")}
    for d in dates:
        w = week_of(d)
        for t in auto_times(d):
            if d not in existing_auto and w:
                auto.setdefault(w["foco"], []).append(f"{d} {t}")
    out = {"rango": [a.a, a.b], "semanas": [], "escribir": [], "metricool_auto": []}
    for w in weeks.values():
        out["semanas"].append({"semana": w["semana"], "del": w["del"], "al": w["al"], "tema": w["tema"],
                               "foco": w["foco"], "libros": w["libros"]})
    for b, n in sorted(need.items(), key=lambda kv: -kv[1]):
        bk = CAT[b]
        out["escribir"].append({"book": b, "piezas": n, "reels": round(n * 2 / 3), "carruseles": n - round(n * 2 / 3),
                                "titulo": bk["full_title"], "lang": bk["lang"], "extracto_drive": EXT.get(b),
                                "desc": bk.get("desc")})
    for b, slots in auto.items():
        out["metricool_auto"].append({"book": b, "fechas": slots, "titulo": CAT[b]["full_title"]})
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1)); return
    print(f"Rango {a.a} → {a.b}")
    for w in out["semanas"]:
        print(f"\nSemana {w['semana']} ({w['del']} → {w['al']}) · {w['tema']}")
        print("  foco:", CAT[w["foco"]]["title"], "| pesos:", ", ".join(f"{x['book']}={x['piezas']}" for x in w["libros"]))
    print("\nESCRIBE estas piezas nuevas en content/pool.json (≈2 reels por carrusel).")
    print("Fuente: lee cada extracto con Google Drive read_file_content(fileId) — portada, índice e introducción del libro:")
    tot = 0
    for e in out["escribir"]:
        tot += e["piezas"]
        print(f"  - {e['book']:<12} {e['piezas']:>2} piezas ({e['reels']} reels + {e['carruseles']} carruseles) · "
              f"{e['lang'].upper()} · extracto Drive: {e['extracto_drive'] or ('— corre antes sync_catalog.py --db/--indice' if CAT[e['book']].get('tiene_extracto') else '— (usa desc del catálogo)')}")
    print(f"  Total: {tot}")
    if out["metricool_auto"]:
        print("\nMetricool automático (TikTok) — 1 pieza extra del libro foco por fecha, con \"auto_date\":")
        for m in out["metricool_auto"]:
            print(f"  - {m['book']}: {', '.join(m['fechas'])}")


if __name__ == "__main__":
    main()
