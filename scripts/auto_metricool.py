#!/usr/bin/env python3
"""Prepara las publicaciones AUTOMÁTICAS de TikTok en Metricool (config.auto_metricool: 18:00, días 1–10).

  python3 scripts/auto_metricool.py --from 2027-01-01 --to 2027-01-14 [--render]

Para cada fecha/hora automática busca en content/pool.json la pieza con "auto_date": "<fecha>"
(pieza del LIBRO FOCO de esa semana, escrita por la tarea del domingo; no entra al paquete manual).
Con --render la diseña en build/<fecha>/auto_<hora>_<libro>.mp4 (publish_media.sh la sube a la rama media;
no entra al .zip manual). Imprime JSON [{date, time, piece, url, text, title}] para createScheduledPost.
"""
import argparse, datetime as dt, json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("ZP_OUT", os.path.join(ROOT, "build", "_render"))
sys.path.insert(0, os.path.join(ROOT, "engine")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render  # noqa: E402
from cal_lib import CFG, auto_times, week_of  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="a", required=True); ap.add_argument("--to", dest="b", required=True)
    ap.add_argument("--render", action="store_true")
    a = ap.parse_args()
    pool = json.load(open(os.path.join(ROOT, "content", "pool.json"), encoding="utf-8"))["pieces"]
    by_date = {p["auto_date"]: p for p in pool if p.get("auto_date")}
    d0, d1 = dt.date.fromisoformat(a.a), dt.date.fromisoformat(a.b)
    out, missing = [], []
    for k in range((d1 - d0).days + 1):
        date = str(d0 + dt.timedelta(days=k))
        for t in auto_times(date):
            p = by_date.get(date)
            if not p:
                w = week_of(date)
                missing.append(f"{date} {t} (libro foco: {w['foco'] if w else '?'})"); continue
            name = f"auto_{t.replace(':', 'h')}_{p['book']}.mp4"
            dst = os.path.join(ROOT, "build", date, name)
            if a.render and not os.path.exists(dst):
                q = dict(p, day=int(date.replace("-", "")[-4:]) * 10 + 9)
                src = render.render_reel(q) if p["fmt"] == "reel" else render.render_carousel_video(q)
                os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.move(src, dst)
            out.append({"date": date, "time": t, "piece": p["id"],
                        "url": f"https://raw.githubusercontent.com/{CFG['repo']}/media/dias/{date}/{name}",
                        "text": render.caption(p), "title": (p.get("hook") or p["slides"][0]["h"])[:150]})
    print(json.dumps(out, ensure_ascii=False, indent=1))
    for m in missing:
        print("!! falta pieza auto para", m, file=sys.stderr)


if __name__ == "__main__":
    main()
