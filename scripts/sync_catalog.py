#!/usr/bin/env python3
"""Sincroniza engine/catalog.json con la BASE DE LIBROS PUBLICADOS de Drive.

Fuente de verdad (carpeta privada de Drive "Libros publicados"; los ids están en el prompt de la tarea programada,
nunca en este repositorio público):
  - Base_de_Libros_Publicados_CTI_Vitae.xlsm: título, subtítulo, idioma, ASIN, fecha y descripción de cada edición;
    hoja "Ediciones impresas" con tapa blanda/dura.
  - Indice_Extractos_Libros.xlsx: enlace al PDF de extracto (portada, índice e introducción) de cada libro.

Uso:
  python3 scripts/sync_catalog.py                       # usa la copia guardada content/libros_db.json
  python3 scripts/sync_catalog.py --db BASE.xlsm [--indice INDICE.xlsx]   # relee los Excel descargados de Drive

Qué hace:
  1. (con --db) convierte los Excel a content/libros_db.json.
  2. Para cada edición con ASIN: busca el libro en el catálogo por ASIN; si no existe lo crea
     (clave/cat/tags/tier de NEW o deducidos) y lo marca "review": true para revisarlo.
  3. Completa full_title, author, amazon_kindle, amazon_paperback, hardcover, tier, desc, pub_date y
     tiene_extracto. Los ids de Drive de los extractos se guardan SOLO en content/.extractos_privado.json
     (ignorado por git): el repo es público y no debe contener enlaces a la carpeta de libros.
  4. Lista las ediciones sin ASIN (no entran en la rotación hasta tener link).
Nunca inventa ASIN: solo usa los de la base.
"""
import argparse, json, os, re, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT_F = os.path.join(ROOT, "engine", "catalog.json")
DB_F = os.path.join(ROOT, "content", "libros_db.json")
PRIV_F = os.path.join(ROOT, "content", ".extractos_privado.json")

# Libros nuevos conocidos: título de la base -> (clave, cat, tier, tags)
NEW = {
    "AI and Generative AI on AWS": ("aif", "cert", "A", "#AWS #AIPractitioner #AIFC01 #AWSCertified #GenerativeAI"),
    "Cosmic Frequencies": ("cosmic", "cien", "B", "#frecuencias #ciencia #fisica #espiritualidad #divulgacion"),
    "Quantum AI": ("quantum", "ia", "B", "#IAcuantica #computacioncuantica #inteligenciaartificial #quantum #tecnologia"),
    "Security Decisions on AWS": ("awssec", "cert", "A", "#AWS #AWSSecurity #SCSC03 #cloudsecurity #AWSCertified"),
    "AWS Certified Machine Learning Engineer – Associate MLA-C02": ("awsmla", "cert", "A", "#AWS #MachineLearning #MLAC02 #AWSCertified #MLOps"),
    "Cybersecurity Foundations That Connect": ("cybercc", "cert", "A", "#cybersecurity #ISC2 #CertifiedInCybersecurity #infosec #careerchange"),
    "Physical AI / IA Física": ("physai", "ia", "B", "#IAfisica #robotica #PhysicalAI #inteligenciaartificial #robots"),
    "The Critical Minerals Race": ("critmin", "min", "B", "#criticalminerals #copper #lithium #rareearths #mining"),
    "AI for Project Managers": ("aipm", "ia", "A", "#projectmanagement #AI #PMP #PMI #AIforPM"),
    "AWS Generative AI Developer Professional": ("awsaip", "cert", "A", "#AWS #GenerativeAI #AmazonBedrock #AWSCertified #AIPC01"),
}
# Prioridad comercial (A = demanda global alta: certificaciones e IA; B = IA/negocios/divulgación; C = minería nicho)
TIER = {
    "A": "pmp-en pmp-es aws-en aws-es cfa-en cfa-es azure gcp vibe genai-en growthos wealth caio ingia "
         "aif awssec awsmla cybercc aipm awsaip",
    "B": "mba-en mba solarch-en solarch-es genai-es d2d loop iacrec ceo mlops arqcloud awsblue arqera "
         "startups startups-en quantum physai critmin cosmic",
}
# Ediciones sin extracto propio: usan el de su edición hermana
SIBLING = {"pmp-en": "pmp-es", "cfa-en": "cfa-es", "abcmin-en": "abcmin-es", "min40-en": "min40-es",
           "startups-en": "startups", "pmp-es": "pmp-en", "cfa-es": "cfa-en"}
CAT_EXTRA = {"cien": {"label": "CIENCIA", "color": [255, 99, 146]}}


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60]


def short(t, n=60):
    """Subtítulo corto para la portada generada (corta en palabra completa)."""
    t = t.split(":")[0].strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0]


def guess(title, lang):
    t = title.lower()
    if re.search(r"aws|azure|google cloud|certif|exam|pmp|cfa|isc2", t):
        return "cert", "A"
    if re.search(r"mining|miner|mine\b|mina|mineral", t):
        return "min", "C"
    if "start" in t:
        return "st", "B"
    return "ia", "B"


def link(v):
    if isinstance(v, str):
        m = re.search(r'HYPERLINK\("([^"]+)"', v)
        if m:
            return m.group(1)
    return v


def drive_id(url):
    m = re.search(r"/d/([^/?]+)", url or "")
    return m.group(1) if m else None


def read_excel(db_path, indice_path=None):
    import warnings
    import openpyxl
    warnings.filterwarnings("ignore")
    wb = openpyxl.load_workbook(db_path)
    ws = wb["Libros para CTI Vitae"]
    hdr_row = next(i for i, r in enumerate(ws.iter_rows(values_only=True), 1) if r and r[0] == "Título")
    hdr = [c.value for c in ws[hdr_row]]
    books = []
    for r in ws.iter_rows(min_row=hdr_row + 1, values_only=True):
        if not r or not r[0]:
            continue
        d = dict(zip(hdr, r))
        books.append({"title": str(d["Título"]).strip(), "subtitle": d.get("Subtítulo"),
                      "date": str(d["Fecha de publicación"])[:10] if d.get("Fecha de publicación") else None,
                      "format": d.get("Formato"), "lang": (d.get("Idioma") or "").lower(), "asin": d.get("ASIN Amazon"),
                      "desc": d.get("Descripción"), "manuscript": drive_id(link(d.get("Manuscrito final")))})
    prints = []
    if "Ediciones impresas" in wb.sheetnames:
        ws2 = wb["Ediciones impresas"]
        hdr_row = next(i for i, r in enumerate(ws2.iter_rows(values_only=True), 1) if r and r[0] == "Título")
        for r in ws2.iter_rows(min_row=hdr_row + 1, values_only=True):
            if r and r[0] and r[2]:
                prints.append({"title": str(r[0]).strip(), "format": r[1], "asin": r[2]})
    extracts = {}
    if indice_path:
        wi = openpyxl.load_workbook(indice_path).worksheets[0]
        for row in wi.iter_rows():
            v = [c.value for c in row]
            if not v or not v[0] or v[0] == "Libro":
                continue
            url = next((c.hyperlink.target if c.hyperlink else link(c.value) for c in row
                        if c.hyperlink or (isinstance(c.value, str) and "HYPERLINK" in c.value)), None)
            if url and "/file/d/" in url:
                extracts.setdefault(str(v[0]).strip(), []).append({"lang": v[1], "id": drive_id(url)})
    return {"books": books, "prints": prints, "extracts": extracts}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db"); ap.add_argument("--indice")
    a = ap.parse_args()
    if a.db:
        db = read_excel(a.db, a.indice)
        for e in db["books"]:
            e.pop("manuscript", None)  # el repo es público: no se publican ids de Drive
        ext = db.pop("extracts", {})  # los ids de extractos no se guardan en el repo
        json.dump(db, open(DB_F, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        db["extracts"] = ext
    else:
        db = json.load(open(DB_F, encoding="utf-8"))
    cat = json.load(open(CAT_F, encoding="utf-8"))
    cat["cats"].update({k: v for k, v in CAT_EXTRA.items() if k not in cat["cats"]})
    books = cat["books"]
    tier_of = {k: t for t, ks in TIER.items() for k in ks.split()}
    by_asin = {}
    for k, b in books.items():
        for f in ("kindle", "paper"):
            if b.get(f):
                by_asin[b[f]] = k
    paper = {}; hard = {}
    for p in db["prints"]:
        (hard if "dura" in (p["format"] or "").lower() else paper)[(p["title"].lower())] = p["asin"]
    added, no_asin = [], []
    for e in db["books"]:
        asin = e.get("asin")
        if not asin:
            no_asin.append(f"{e['title']} ({e['lang']})"); continue
        lang = "en" if e["lang"] == "en" else "es"
        key = by_asin.get(asin)
        if not key:
            if e["title"] in NEW:
                key, c, tier, tags = NEW[e["title"]]
            else:
                c, tier = guess(e["title"], lang); key = slug(e["title"])[:24]; tags = None
            if key in books:  # edición de otro idioma con el mismo título corto
                key = f"{key}-{lang}"
            is_paper = "tapa" in (e.get("format") or "").lower()
            books[key] = {"title": e["title"].split(" / ")[0] if lang == "en" else e["title"],
                          "sub": short(e.get("subtitle") or "Brian Pajares · Zone Digital"), "lang": lang, "cat": c,
                          "kindle": None if is_paper else asin, "page": slug(e["title"]),
                          "tags": tags or ("#libros #aprendizaje #zonedigital #LATAM #BrianPajares" if lang == "es"
                                           else "#books #learning #zonedigital #BookTok #BrianPajares"),
                          "tier": tier}
            if is_paper:
                books[key]["paper"] = asin
            if e["title"] not in NEW:
                books[key]["review"] = True  # clave/cat/tags deducidos: revisar
            by_asin[asin] = key; added.append(key)
        b = books[key]
        sub = (e.get("subtitle") or "").strip()
        full = b.get("full_title") or b["title"]
        if sub and ":" not in full:
            full = f"{e['title']}: {sub}"
        # Ediciones impresas (hoja "Ediciones impresas", por título). Si el mismo título existe en dos idiomas,
        # la impresa va con la edición que ya tiene esa tapa blanda registrada.
        t = e["title"].lower()
        unique = sum(1 for x in db["books"] if x["title"].lower() == t) == 1
        p_asin = b.get("paper") or (paper.get(t) if unique else None)
        h_asin = hard.get(t) if (unique or (b.get("paper") and b.get("paper") == paper.get(t))) else None
        b.update({"full_title": full, "author": "Brian Pajares", "lang": lang,
                  "tier": b.get("tier") or tier_of.get(key, "C"),
                  "desc": e.get("desc") or b.get("desc"), "pub_date": e.get("date") or b.get("pub_date")})
        if b.get("kindle"):
            b["amazon_kindle"] = f"https://www.amazon.com/dp/{b['kindle']}"
        else:
            b["amazon_kindle"] = None
        if p_asin and p_asin != b.get("kindle"):
            b["paper"] = p_asin; b["amazon_paperback"] = f"https://www.amazon.com/dp/{p_asin}"
        else:
            b.setdefault("amazon_paperback", None)
        if h_asin:
            b["hardcover"] = h_asin; b["amazon_hardcover"] = f"https://www.amazon.com/dp/{h_asin}"
        for x in db.get("extracts", {}).get(e["title"], []):
            if (x.get("lang") or "").lower().startswith("ingl" if lang == "en" else "esp") or len(db["extracts"][e["title"]]) == 1:
                b["extract_drive"] = x["id"]
    # extractos: ids SOLO en el archivo privado (gitignored); en el catálogo público queda tiene_extracto.
    priv = json.load(open(PRIV_F, encoding="utf-8")) if os.path.exists(PRIV_F) else {}
    for k, b in books.items():
        if b.get("extract_drive"):
            priv[k] = b["extract_drive"]
    for k, b in books.items():
        for f in ("extracto", "manuscript_drive", "extract_drive", "extracto_drive"):
            b.pop(f, None)
        sib = SIBLING.get(k)
        eid = priv.get(k) or (priv.get(sib) if sib else None)
        b["tiene_extracto"] = bool(eid)
        if eid:
            priv[k] = eid
    if priv:
        json.dump(priv, open(PRIV_F, "w", encoding="utf-8"), indent=1, sort_keys=True)
    json.dump(cat, open(CAT_F, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ok", len(books), "libros en catálogo; nuevos:", added or "ninguno")
    review = [k for k, b in books.items() if b.get("review")]
    if review:
        print("REVISAR clave/cat/tags de:", review)
    sin_kindle = [k for k, b in books.items() if not b.get("amazon_kindle")]
    if sin_kindle:
        print("Solo tapa blanda (sin ASIN Kindle en la base):", sin_kindle)
    if no_asin:
        print("Sin ASIN en la base (fuera de la rotación):", no_asin)


if __name__ == "__main__":
    main()
