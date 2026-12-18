#!/usr/bin/env python3
"""Arma los paquetes diarios de TikTok (videos + copys + zip) para un rango de fechas.

  python3 scripts/build_days.py --from 2026-10-29 --to 2026-11-04 [--jobs 4] [--publish] [--dry-run]

Qué hace:
  1. Decide cuántas piezas manuales tiene cada día: 5 menos las que publica Metricool solo (content/config.json).
  2. Asigna piezas de content/pool.json siguiendo content/calendario.json (pesos por libro de cada semana;
     primero las fechadas para ese día, sin repetir libro en el día). Ver scripts/cal_lib.py.
  3. Diseña cada pieza (reel o carrusel en video 9:16) con engine/render.py.
  4. Escribe dias/AAAA-MM-DD/README.md (orden, horas y copys) y build/AAAA-MM-DD/*.mp4 + .zip.
  5. Con --publish copia videos y zip a la rama `media` (solo ~14 días vigentes) y la sube (scripts/publish_media.sh).
"""
import argparse, datetime as dt, json, os, shutil, subprocess, sys, zipfile
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
os.environ.setdefault("ZP_OUT", os.path.join(BUILD, "_render"))
sys.path.insert(0, os.path.join(ROOT, "engine"))
import render  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cal_lib import assign, auto_times  # noqa: E402

CFG = json.load(open(os.path.join(ROOT, "content", "config.json"), encoding="utf-8"))
POOL_F = os.path.join(ROOT, "content", "pool.json")
PLAN_F = os.path.join(ROOT, "content", "plan.json")
DIAS_ES = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def jload(p, d):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d


def nice_date(date):
    d = dt.date.fromisoformat(date)
    return f"{DIAS_ES[d.weekday()]} {d.day} {MESES[d.month - 1]}"


def fname(i, slot, p):
    return f"{i:02d}_{slot['time'].replace(':', 'h')}_{p['book']}.mp4"


def render_one(args):
    date, i, slot, p = args
    q = dict(p, day=int(date.replace("-", "")[-4:]) * 10 + i)  # unique temp name
    src = render.render_reel(q) if p["fmt"] == "reel" else render.render_carousel_video(q)
    dst = os.path.join(BUILD, date, fname(i, slot, p))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.move(src, dst)
    return dst


def write_day(date, slots, byid):
    auto = auto_times(date)
    d = os.path.join(ROOT, "dias", date)
    os.makedirs(d, exist_ok=True)
    base = f"https://github.com/{CFG['repo']}/raw/media/dias/{date}"
    lines = [f"# {nice_date(date)} — {len(slots)} piezas para TikTok + Instagram", ""]
    if auto:
        lines += [f"> Metricool publica solo a las {', '.join(auto)}. Tú subes estas {len(slots)}.", ""]
    lines += [f"**Descarga todo junto:** [{date}.zip]({base}/{date}.zip)", "",
              "| # | Hora | Libro | Formato | Video |", "|---|---|---|---|---|"]
    for i, s in enumerate(slots, 1):
        p = byid[s["piece"]]; f = fname(i, s, p)
        lines.append(f"| {i} | {s['time']} | {render.CAT['books'][p['book']]['title']} | "
                     f"{'Reel' if p['fmt'] == 'reel' else 'Carrusel (video)'} | [{f}]({base}/{f}) |")
    lines += ["", "El **mismo video** va a TikTok y a Instagram Reels. Cada uno tiene su copy.", "",
              "## Copys (toca el botón de copiar de cada bloque)", ""]
    copies = []
    for i, s in enumerate(slots, 1):
        p = byid[s["piece"]]
        cap, ig = render.caption(p), render.caption_ig(p)
        base_name = fname(i, s, p).replace(".mp4", "")
        copies += [(base_name + "_tiktok.txt", cap), (base_name + "_instagram.txt", ig)]
        lines += [f"### {i}. {s['time']} — {render.CAT['books'][p['book']]['title']}", "",
                  "**TikTok**", "```", cap, "```", "**Instagram**", "```", ig, "```", ""]
    lines += ["## Cómo subir (≈1 min por pieza y red)",
              "1. Descarga el video en el celular.",
              "2. **TikTok** › **+** › Subir › video › pega el copy de TikTok › *Más opciones › Contenido comercial › Tu marca* › Publicar (o Programar).",
              "3. **Instagram** (@zone-digital25) › **+** › Reel › mismo video › pega el copy de Instagram › Compartir. "
              "Desde la computadora puedes programar Reels gratis en Meta Business Suite.",
              "4. Sube cada pieza a su hora (o prográmalas todas de una vez).", ""]
    open(os.path.join(d, "README.md"), "w", encoding="utf-8").write("\n".join(lines))
    for name, cap in copies:
        open(os.path.join(d, name), "w", encoding="utf-8").write(cap + "\n")
    return copies


def make_zip(date, copies):
    folder = os.path.join(BUILD, date)
    for name, cap in copies:
        open(os.path.join(folder, name), "w", encoding="utf-8").write(cap + "\n")
    zp = os.path.join(folder, f"{date}.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_STORED) as z:
        for f in sorted(os.listdir(folder)):
            if f.endswith((".mp4", ".txt")) and not f.startswith("auto_"):
                z.write(os.path.join(folder, f), f)
    return zp



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="a", required=True); ap.add_argument("--to", dest="b", required=True)
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="solo muestra la asignación, no guarda ni renderiza")
    a = ap.parse_args()
    pool = jload(POOL_F, {"pieces": []})["pieces"]; byid = {p["id"]: p for p in pool}
    plan = jload(PLAN_F, {})
    d0, d1 = dt.date.fromisoformat(a.a), dt.date.fromisoformat(a.b)
    dates = [str(d0 + dt.timedelta(days=k)) for k in range((d1 - d0).days + 1)]
    jobs = []; log = []
    for date in dates:
        for i, s in enumerate(assign(date, pool, plan, log), 1):
            jobs.append((date, i, s, byid[s["piece"]]))
    for m in log:
        print("!!", m, file=sys.stderr)
    if a.dry_run:
        for date in dates:
            print(date, " · ".join(f"{s['time']} {byid[s['piece']]['book']}" for s in plan[date]))
        return
    json.dump(plan, open(PLAN_F, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with Pool(min(a.jobs, max(1, len(jobs)))) as pl:
        for r in pl.imap_unordered(render_one, jobs):
            print("ok", os.path.relpath(r, ROOT), flush=True)
    for date in dates:
        copies = write_day(date, plan[date], byid)
        make_zip(date, copies)
    if a.publish:
        subprocess.run(["bash", os.path.join(ROOT, "scripts", "publish_media.sh")], check=True)


if __name__ == "__main__":
    main()
