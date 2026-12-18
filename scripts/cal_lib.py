"""Lógica compartida del calendario semanal (content/calendario.json) para build_days.py y semana.py."""
import datetime as dt, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "content", "config.json"), encoding="utf-8"))
CAL_F = os.path.join(ROOT, "content", "calendario.json")
CAL = json.load(open(CAL_F, encoding="utf-8")) if os.path.exists(CAL_F) else {"semanas": []}


def auto_times(date):
    for r in CFG["auto_metricool"]:
        if r["from"] <= date <= r["to"]:
            return r["times"]
    return []


def manual_times(date):
    auto = auto_times(date)
    return [t for t in CFG["manual_times"] if t not in auto][: CFG["daily_total"] - len(auto)]


def week_of(date):
    return next((w for w in CAL["semanas"] if w["del"] <= date <= w["al"]), None)


def week_dates(w):
    d0 = dt.date.fromisoformat(w["del"])
    return [str(d0 + dt.timedelta(days=k)) for k in range(7)]


def is_free(p, used):
    return p["id"] not in used and not p.get("auto_date")  # las piezas de Metricool (auto_date) no van al plan manual


def assign(date, pool, plan, log=None):
    """Elige las piezas manuales de `date` siguiendo los pesos de su semana en el calendario.
    Reparto proporcional: en cada hueco va el libro más atrasado respecto a su cuota de la semana."""
    if date in plan:
        return plan[date]
    used = {s["piece"] for day in plan.values() for s in day}
    times = manual_times(date)
    free = [p for p in pool if is_free(p, used)]
    chosen = [p for p in free if p.get("pref_date") == date][: len(times)]
    w = week_of(date)
    if w:
        quota = {x["book"]: x["piezas"] for x in w["libros"]}
        wd = week_dates(w)
        total = sum(len(plan[d]) if d in plan else len(manual_times(d)) for d in wd)
        scale = total / max(1, sum(quota.values()))
        done = {}
        elapsed = 0
        byid = {p["id"]: p for p in pool}
        for d in wd:
            if d >= date:
                break
            for s in plan.get(d, []):
                b = byid.get(s["piece"], {}).get("book")
                done[b] = done.get(b, 0) + 1
                elapsed += 1
        for p in chosen:
            done[p["book"]] = done.get(p["book"], 0) + 1
        while len(chosen) < len(times):
            j = elapsed + len(chosen) + 1
            today = {c["book"] for c in chosen}
            avail = {}
            for p in free:
                if p["book"] in quota and p not in chosen and p["book"] not in avail and not (p.get("pref_date") and p["pref_date"] > date):
                    avail[p["book"]] = p
            cands = [b for b in avail if b not in today] or list(avail)
            if not cands:
                break
            best = max(cands, key=lambda b: (quota[b] * scale * j / total - done.get(b, 0), quota[b]))
            chosen.append(avail[best]); done[best] = done.get(best, 0) + 1
    rest = [p for p in free if p not in chosen and (not p.get("pref_date") or p["pref_date"] < date)]
    for p in rest:  # fuera de calendario o sin piezas del calendario: comportamiento anterior
        if len(chosen) >= len(times):
            break
        if p["book"] not in {c["book"] for c in chosen}:
            chosen.append(p)
            if log is not None and w:
                log.append(f"{date}: pieza fuera de calendario ({p['book']})")
    if len(chosen) < len(times) and log is not None:
        log.append(f"{date}: faltan {len(times) - len(chosen)} piezas en content/pool.json")
    chosen = chosen[: len(times)]
    plan[date] = [{"time": t, "piece": p["id"]} for t, p in zip(times, chosen)]
    return plan[date]
