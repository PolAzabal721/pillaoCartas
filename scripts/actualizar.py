"""Pillao Cartas: baja los precios de las tiendas a las que ya tenemos acceso y deja datos/productos.json.

Fuentes (sin pedir permiso a nadie):
  - Todo Consolas: feed de Awin (afiliados aprobados).           Secreto: AWIN_TODOCONSOLAS_FEED
  - MediaMarkt: feed de Tradedoubler.                              Secreto: TRADEDOUBLER_TOKEN
  - eBay España: API Browse (solo artículos nuevos, precio fijo).  Secretos: EBAY_CLIENT_ID, EBAY_CLIENT_SECRET

Solo producto sellado de juegos de cartas (sobres, blísters, ETB, latas, colecciones, barajas, cajas). Sin accesorios, manga ni películas.

Uso:  python3 scripts/actualizar.py                 (descarga y procesa)
      python3 scripts/actualizar.py --desde f.jsonl (procesa un volcado ya descargado)
"""
EBAY_FRENADO = []
EBAY_TOK = []   # token de eBay de esta ejecución (lo usan también Alemania y Francia)
import urllib.error
import base64, csv, io, json, os, re, statistics, sys, urllib.parse, urllib.request, zipfile, gzip
from datetime import datetime, timezone
EPN_CAMPID = (os.environ.get("EPN_CAMPID") or "").strip()  # afiliado de eBay Partner Network

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SALIDA = os.path.join(RAIZ, "datos", "productos.json")
TIENDAS = {"todoconsolas": {"nombre": "Todo Consolas", "afiliado": True}, "mediamarkt": {"nombre": "MediaMarkt", "afiliado": True}, "miravia": {"nombre": "Miravia", "afiliado": True}, "toysrus": {"nombre": "Toys\"R\"Us", "afiliado": True}, "ebay": {"nombre": "eBay", "afiliado": True},
           "game": {"nombre": "GAME", "afiliado": False}, "tcgacademy": {"nombre": "TCG Academy", "afiliado": False}, "dracotienda": {"nombre": "Draco Tienda", "afiliado": False},
           "todohits": {"nombre": "Todo Hits", "afiliado": False}, "cardzone": {"nombre": "CardZone", "afiliado": False},
           "pokemillon": {"nombre": "Pokemillon", "afiliado": False},
           "zacatrus": {"nombre": "Zacatrus", "afiliado": False},
           "juguetilandia": {"nombre": "Juguetilandia", "afiliado": False},
           "gatetogames": {"nombre": "Gate to the Games", "afiliado": False}, "ultrajeux": {"nombre": "UltraJeux", "afiliado": False}}
JUEGOS = [("Pokémon", r"pok[eé]mon"), ("One Piece", r"one piece"), ("Lorcana", r"lorcana"), ("Magic", r"magic:? the gathering|\bmtg\b"),
          ("Yu-Gi-Oh!", r"yu-?gi-?oh"), ("Dragon Ball", r"dragon ball"), ("Digimon", r"digimon")]
TIPOS = [("Colección", r"\bex box\b|premium collection|illustration box|gift set|illumineer'?s trove|collector chest|surprise box"),
         ("Elite Trainer Box", r"\b(etb|elite trainer)\b|entrenador [eé]lite|dresseur d.[ée]lite|top[- ]?trainer[- ]?box"), ("Caja de sobres", r"\b(caja|booster box|display)\b|\b(1\d|2\d|3[0-6]) sobres\b"), ("Blíster", r"\bbl[ií]ster\b"),
         ("Lata", r"\b(lata|latas|minilata|tins?|pok[eé]box)\b"), ("Bundle", r"\bbundle\b"), ("Colección", r"\bcolecci[oó]n\b|\bcollection\b|\bcoffret\b|\bkollektion\b"),
         ("Baraja", r"\b(baraja|mazo|deck|starter)\b"), ("Sobre en cartón", r"\bcart[oó]n\b|sleeved|blister booster"), ("Sobre", r"\bsobres?\b|\bbooster\b|double pack")]
FUERA = re.compile(r"manga|papeler|mochila|estuche escolar|dvd|blu-?ray|pel[ií]cula|steelbook|portafolio|portfolio|archivador|carpeta|fundas?|porta ?mazo|tapete|alfombrilla|"
                   r"rat[oó]n|auricular|figura|peluche|camiseta|taza|cromos|panini|pulsera|reacondicionado|abiert|doble|lote|\bpack de\b|\b\d+ ?x\b|&|opened|proxy|replica|r[eé]plica|custom|cartas? suelta|single|\bpsa\b|\bbgs\b|\bcgc\b|graded|gradead|\b\d{1,3}/\d{2,3}\b|full art|alt art|secret rare|\bholo\b|reverse|promo\b", re.I)
IDIOMA = [("ES", r"\(es\)|espa[nñ]ol|castellano|spanish|\bspa\b"), ("EN", r"\(en\)|ingl[eé]s|english|englisch|anglais|\beng?\b|importaci[oó]n uk"), ("JP", r"japon[eé]s|japonesa|japanese|\bjp\b|\bjap\b"),
          ("LAT", r"\(lat\)|latam"), ("IT", r"\bita\b|italiano"), ("FR", r"franc[eé]s|fran[çc]ais|french|\bfr\b"), ("DE", r"alem[aá]n|german|deutsch|\(de\)"),
          ("KO", r"coreano|korean|\bkor\b|\bkr\b"), ("ZH", r"chino|chinese|simplificado|tradicional|\bchn\b")]


def pedir(url, datos=None, cab=None, tiempo=600):
    req = urllib.request.Request(url, data=datos, headers={"User-Agent": "PillaoCartas/1.0", **(cab or {})})
    with urllib.request.urlopen(req, timeout=tiempo) as r:
        return r.read()



def pedir_compartido(nombre, carpeta, tiempo=60):
    """Archivo que deja Pillao Juegos: primero en img.pillaojuegos.com/compartido (Cloudflare, sigue funcionando con el repo privado),
    y si falla, la copia del repositorio de GitHub (solo mientras sea público)."""
    try:
        return pedir("https://img.pillaojuegos.com/compartido/" + nombre, tiempo=tiempo)
    except Exception as e:
        print(f"{nombre}: falla img.pillaojuegos.com ({e}); pruebo GitHub")
        return pedir(f"https://raw.githubusercontent.com/PolAzabal721/GameCheaper/main/{carpeta}/{nombre}", tiempo=tiempo)

def descomprimir(b):
    if b[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(b)); return z.read(z.namelist()[0])
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


def que(nombre, lista):
    return next((k for k, r in lista if re.search(r, nombre, re.I)), None)


def sellado(nombre):
    return bool(que(nombre, JUEGOS)) and bool(que(nombre, TIPOS)) and not FUERA.search(nombre)


# Tiendas de verdad (GAME, TCG Academy…): nombres limpios, así que el filtro es más suave que con eBay
# («Scarlet & Violet», «Pack de 3 sobres», «Manga Booster» o «Double Pack» son productos buenos)
FUERA_WEB = re.compile(r"papeler|mochila|estuche escolar|dvd|blu-?ray|pel[ií]cula|steelbook|portafolio|portfolio|archivador|carpeta|fundas?|porta ?mazo|tapete|playmat|alfombrilla|"
                       r"rat[oó]n|auricular|figura|funko|peluche|camiseta|taza|cromos|panini|pulsera|reacondicionado|abiert|lote|opened|proxy|r[eé]plica|custom|cartas? suelta|single|"
                       r"\bpsa\b|\bbgs\b|\bcgc\b|graded|binder|[aá]lbum|holder|dados|monopoly|c[oó]digo descargable|nintendo switch|\bswitch\b|expansion pass|puzzle|protector|metacrilato|embalaje da[nñ]ado|caja de mazo|deck ?box|gemischte|einzelkarte|sparset|prot[èe]ge|classeur|tapis|sleeves?|h[üu]llen?|spielmatte|ordner", re.I)
JUEGO_URL = [("Magic", r"magic"), ("Pokémon", r"pokemon"), ("Lorcana", r"lorcana"), ("One Piece", r"one-piece"), ("Dragon Ball", r"dragon-ball"),
             ("Yu-Gi-Oh!", r"yu-?gi-?oh"), ("Digimon", r"digimon")]


def sellado_web(x):
    """Producto sellado de una tienda web; si el nombre no dice el juego, se saca de la dirección (TCG Academy: /magic-the-gathering/…)."""
    n = x["nombre"]
    if not que(n, JUEGOS):
        j = que(urllib.parse.urlparse(x.get("url") or "").path.split("/")[1] if x.get("url") else "", JUEGO_URL)
        if not j: return False
        x["nombre"] = n = f"{n} {'Magic: The Gathering' if j == 'Magic' else j}"
    return bool(que(n, TIPOS)) and not FUERA_WEB.search(n)


def envio_gttg(tipo, pais):
    """Envío de Gate to the Games según el peso (su página de envíos): sobre suelto, cosas pequeñas o cajas grandes."""
    peq = tipo in ("Blíster", "Sobre en cartón", "Baraja", "Lata")
    if pais == "de": return 2.19 if tipo == "Sobre" else 3.79 if peq else 6.49
    return 2.89 if tipo == "Sobre" else 5.89 if peq else 14.90   # resto de la UE (España, Francia, Países Bajos…)


def descargar():
    filas = []
    f = (os.environ.get("AWIN_TODOCONSOLAS_FEED") or "").strip()
    if f:
        txt = descomprimir(pedir(f)).decode("utf-8", "replace")
        for r in csv.DictReader(io.StringIO(txt)):
            n = r.get("product_name", "")
            if sellado(n):
                filas.append({"tienda": "todoconsolas", "nombre": n, "precio": r.get("search_price"), "url": (r.get("aw_deep_link") or "") + ("&clickref=cartas" if r.get("aw_deep_link") else ""),
                              "img": r.get("merchant_image_url") or r.get("aw_image_url"), "ean": r.get("ean"), "stock": r.get("in_stock"), "cat": r.get("merchant_category"), "envio": r.get("delivery_cost"),
                              "desc": " ".join(r.get(c) or "" for c in ("description", "product_short_description", "specifications", "merchant_product_category_path"))})
    # MediaMarkt (Tradedoubler): lo baja Pillao Juegos y deja los LEGO y las cartas en data/mediamarkt-otros.json
    # (Tradedoubler solo deja bajar el feed unas pocas veces al día; así no se pisan las tres webs)
    try:
        d = json.loads(pedir_compartido("mediamarkt-otros.json", "data", tiempo=120))
    except Exception as e:
        print("MediaMarkt (copia de Pillao Juegos) falla, sigo sin ella:", e); d = {}
    for p in d.get("productos", []):
        n = p.get("nombre", "")
        if not sellado(n): continue
        filas.append({"tienda": "mediamarkt", "nombre": n, "precio": p.get("precio"), "url": (p.get("url") or "") + "&epi=cartas", "envio": 0, "img": p.get("img"), "ean": p.get("ean"),
                      "stock": "InStock" if p.get("stock") else "0", "cat": p.get("cat", "")})
    print("MediaMarkt:", sum(1 for x in filas if x["tienda"] == "mediamarkt"), "productos")
    m = (os.environ.get("ADMITAD_MIRAVIA_FEED") or "").strip()
    if m:
        # Feed enorme (casi 900.000 productos): se baja a disco y se lee línea a línea; solo la categoría de cartas coleccionables y producto sellado
        try:
            import tempfile, shutil
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".csv")
            with urllib.request.urlopen(urllib.request.Request(m, headers={"User-Agent": "PillaoCartas/1.0"}), timeout=1200) as r: shutil.copyfileobj(r, tmp)
            tmp.close(); n0 = len(filas)
            with open(tmp.name, encoding="utf-8", errors="replace", newline="") as fh:
                d = csv.Sniffer().sniff(fh.read(5000)).delimiter; fh.seek(0)
                for x in csv.DictReader(fh, delimiter=d):
                    n, cat = (x.get("name") or "").replace("&apos;", "'"), x.get("category_name") or x.get("categoryId") or ""
                    if "Trading Card" not in cat or not sellado(n): continue
                    filas.append({"tienda": "miravia", "nombre": n, "precio": x.get("price"), "url": x.get("url"), "img": x.get("picture"), "envio": 0,
                                  "stock": "1" if (x.get("available") or "").lower() in ("available", "true", "1") else "0"})
            os.unlink(tmp.name)
            print("Miravia:", len(filas) - n0, "productos de cartas")
        except Exception as e:
            print("Miravia (Admitad) falla, sigo sin ella:", e)
    t = (os.environ.get("TD_TOYSRUS_FEED") or "").strip()
    if t:
        # Toys"R"Us España (Tradedoubler): CSV en zip; solo producto sellado de cartas. Envío según su feed («3.99 EUR»)
        try:
            b = pedir(t)
            if b[:2] == b"PK": z = zipfile.ZipFile(io.BytesIO(b)); b = z.read(z.namelist()[0])
            txt = b.decode("utf-8", "replace"); n0 = len(filas)
            if not txt.lstrip().startswith(("name", '"name')) and "productUrl" not in txt[:3000]: print('Toys"R"Us: el feed no trae CSV:', txt[:120].replace(t, "")); raise ValueError("sin CSV")
            print('Toys"R"Us: filas en el feed', txt.count("\n"))
            for x in csv.DictReader(io.StringIO(txt), delimiter=csv.Sniffer().sniff(txt[:5000]).delimiter):
                n = x.get("name") or ""
                if not sellado(n) or FUERA_WEB.search(n): continue
                try: env = float(re.sub(r"[^\d.]", "", (x.get("shippingCost") or "").replace(",", ".")) or 0)
                except ValueError: env = 0
                filas.append({"tienda": "toysrus", "nombre": n, "precio": x.get("price"), "url": x.get("productUrl"), "img": x.get("productImage"), "envio": env,
                              "stock": "1" if "in stock" in (x.get("availability") or "").lower() else "0"})
            print('Toys"R"Us:', len(filas) - n0, "productos de cartas")
        except Exception as e:
            print('Toys"R"Us (Tradedoubler) falla, sigo sin ella:', e)
    # GAME, TCG Academy y Draco Tienda: sin feed, se leen sus fichas públicas (sus robots.txt lo permiten)
    try:
        from tiendas_web import leer_todas
        CARTA = re.compile(r"pokemon|magic|lorcana|one-piece|dragon-ball|yu-?gi-?oh|digimon", re.I)
        TCG = {"pokemon", "magic-the-gathering", "lorcana", "one-piece", "dragon-ball", "yugioh", "digimon"}
        web = leer_todas([
            ("game", ["https://www.game.es/sitemap/sitemap_productos.xml"],
             lambda u: bool(re.search(r"(sobre|cartas|tcg|booster|caja-de-entrenador|baraja|lata)", u, re.I)) and bool(CARTA.search(u))),
            ("tcgacademy", ["https://www.tcgacademy.es/sitemap.xml"],
             lambda u: (lambda p: len(p) >= 3 and p[0] in TCG)(urllib.parse.urlparse(u).path.strip("/").split("/"))),
            ("dracotienda", ["https://dracotienda.com/1_index_sitemap.xml"],
             lambda u: u.endswith(".html") and bool(CARTA.search(u.rsplit("/", 1)[-1])) and not re.search(r"puzzle|funda|tapete|dados|portamazo|carpeta", u, re.I)),
            ("todohits", ["https://todohits.com/sitemap.xml"], lambda u: "/products/" in u and bool(CARTA.search(u))),
            ("cardzone", ["https://cardzone.es/sitemap.xml"], lambda u: "/products/" in u and bool(CARTA.search(u))),
            ("juguetilandia", ["https://www.juguetilandia.com/sitemap.xmls", "https://www.juguetilandia.com/sitemapES.xml"],
             lambda u: "juguetilandia.com/producto/" in u and bool(CARTA.search(u)) and bool(re.search(r"sobre|caja|lata|blister|baraja|booster|coleccion|etb", u, re.I))),
            ("pokemillon", ["https://www.pokemillon.com/sitemap.xml"],
             lambda u: "/products/" in u and bool(re.search(r"sobre|caja|lata|blister|etb|elite|booster|display|coleccion|bundle|tin", u, re.I))),
            # Alemania y Francia (sin afiliado): Gate to the Games desde su mapa (solo producto sellado, nada de cartas sueltas);
            # UltraJeux no tiene mapa: se recorren sus categorías de producto sellado (tiendas_web.urls_ultrajeux)
            ("gatetogames", ["https://www.gate-to-the-games.de/sitemap_index.xml"],
             lambda u: bool(re.search(r"pokemon|magic|lorcana|one-piece|yu-?gi-?oh|dragon-ball|digimon", u, re.I)) and not re.search(r"einzelkarte|-karte$|gemischte|sparset|huellen|sleeves|deck-?box|playmat|spielmatte|ordner|album", u, re.I)
                       and bool(re.search(r"display|booster|top-trainer|trainer-box|tin|blister|bundle|kollektion|collection|box|starter|deck", u, re.I))),
            ("ultrajeux", [], None),
            ("zacatrus", ["https://zacatrus.es/media/sitemap.xml"],
             lambda u: u.endswith(".html") and bool(CARTA.search(u)) and bool(re.search(r"sobre|booster|caja|display|baraja|mazo|deck|lata|blister|etb|bundle|coleccion", u, re.I))),
        ])
        n0 = len(filas); filas += [x for x in web if sellado_web(x)]
        for x in filas[n0:]:
            if x["tienda"] == "gatetogames": x["envio"] = envio_gttg(que(x["nombre"], TIPOS), "es")
        for t in ("todohits", "cardzone", "tcgacademy"):
            for x in [y for y in web if y["tienda"] == t][:5]: print("  muestra", t, "| stock", x["stock"], "|", x["nombre"][:60], "|", x["url"][-60:])
        # Para revisar el filtro: unos cuantos descartados de cada tienda y por qué
        vistos = {}
        for x in web:
            if sellado_web(x) or vistos.get(x["tienda"], 0) >= 25: continue
            vistos[x["tienda"]] = vistos.get(x["tienda"], 0) + 1
            n = x["nombre"]; fu = FUERA_WEB.search(n)
            print("  descartado", x["tienda"], "|", n[:90], "|", "sin juego" if not que(n, JUEGOS) else "sin tipo" if not que(n, TIPOS) else "fuera: " + (fu.group(0) if fu else "?"))
        print("Tiendas web:", len(filas) - n0, "productos de cartas (de", len(web), "fichas leídas)")
    except Exception as e:
        print("Tiendas web fallan, sigo sin ellas:", e)
    cid, sec = (os.environ.get("EBAY_CLIENT_ID") or "").strip(), (os.environ.get("EBAY_CLIENT_SECRET") or "").strip()
    if cid and sec:
        tok = json.loads(pedir("https://api.ebay.com/identity/v1/oauth2/token",
                               ("grant_type=client_credentials&scope=" + urllib.parse.quote("https://api.ebay.com/oauth/api_scope")).encode(),
                               {"Authorization": "Basic " + base64.b64encode(f"{cid}:{sec}".encode()).decode(), "Content-Type": "application/x-www-form-urlencoded"}))["access_token"]
        EBAY_TOK.append(tok)
        consultas = sorted({clave(x["nombre"])[1] for x in filas if x["tienda"] in ("todoconsolas", "mediamarkt")} |
                           {f"{j} {t}" for j in ("Pokemon", "One Piece", "Lorcana", "Magic the Gathering", "Yu-Gi-Oh", "Dragon Ball", "Digimon")
                            for t in ("sobre", "sobre carton", "elite trainer box", "caja sobres", "blister", "lata")})
        for q in consultas:
            u = "https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(
                {"q": q, "limit": "40", "filter": "conditions:{NEW},deliveryCountry:ES,buyingOptions:{FIXED_PRICE}"})
            try:
                r = json.loads(pedir(u, cab={"Authorization": "Bearer " + tok, "X-EBAY-C-MARKETPLACE-ID": "EBAY_ES", **({"X-EBAY-C-ENDUSERCTX": "affiliateCampaignId=" + EPN_CAMPID + ",affiliateReferenceId=cartas"} if EPN_CAMPID else {})}))
            except urllib.error.HTTPError as e:
                if e.code != 429: raise
                print("eBay nos frena (429): dejo sus ofertas de la última vez"); EBAY_FRENADO.append(1); filas[:] = [x for x in filas if x["tienda"] != "ebay"]; break
            for it in r.get("itemSummaries", []):
                filas.append({"tienda": "ebay", "nombre": it.get("title"), "precio": (it.get("price") or {}).get("value"), "url": it.get("itemAffiliateWebUrl") or it.get("itemWebUrl"),
                              "img": (it.get("image") or {}).get("imageUrl"), "stock": "1", "cat": "ebay: " + q,
                              "fotos": [i.get("imageUrl") for i in [it.get("image") or {}] + (it.get("additionalImages") or [])[:2] if i.get("imageUrl")],
                              "envio": ((it.get("shippingOptions") or [{}])[0].get("shippingCost") or {}).get("value")})
    return filas


RUIDO_COL = re.compile(r"\[bf\]|[-–—|]\s*(originales|nuevo precintado|sellado)\b.*$|\bnuevo precintado\b.*$|\(importaci[oó]n[^)]*\)?|\bimportaci[oó]n\b.*$|"
                       r"\(varios modelos\)|\ben (espa[nñ]ol|ingl[eé]s|japon[eé]s)\b|[-–]?\s*\b(japon[eé]s|japanese|espa[nñ]ol|ingl[eé]s|originales|sellado|chn|kr|lat)\b|"
                       r"\bbooster( box| pack)?\b|\bdisplay\b|\bpack\b|\bexpansion\b|\b(10|18|20|24|30|36)\b(?!\w)|[—|]", re.I)
PREFIJO_COL = re.compile(r"^(megaevoluci[oó]n|mega evolution|escarlata y p[uú]rpura|scarlet (&|and) violet|sv)\b\s*", re.I)
CODIGO_COL = re.compile(r"\b(op|eb|st|prb)-?(\d{2})\b|\(((?:sv|s|m)\d{1,2}[a-z]?)\)", re.I)


def coleccion(nombre):
    """El nombre de la colección: lo que queda al quitar el tipo, el juego, el idioma y el ruido de cada tienda
    («Sobre Corona Astral Pokemon TCG (ES)» → «Corona Astral»; «Corona Astral 36 - Originales» → «Corona Astral»)."""
    s = re.sub(r"\((es|en|lat|sp|jp|de|it|fr)\)", " ", nombre, flags=re.I)
    s = re.sub(r"\b(pok[eé]mon|tcg|jcc|trading card game|one piece|card game|disney|lorcana|magic the gathering|yu-?gi-?oh!?|dragon ball( super)?( fusion world)?|digimon)\b", " ", s, flags=re.I)
    s = re.sub(r"\b(sobres?|bl[ií]ster|etb|elite trainer box|entrenador [eé]lite|lata|minilata|bundle|colecci[oó]n|baraja de combate|baraja|mazo( de commander)?|caja|cart[oó]n|cartas|premium|de|del|con|en)\b", " ", s, flags=re.I)
    for _ in range(2):
        s = RUIDO_COL.sub(" ", s); s = re.sub(r"\s+", " ", s).strip(" -–:,.()")
        s = PREFIJO_COL.sub("", s).strip(" -–:,.()")
    return s


def clave_col(nombre, col):
    """Lo que se compara para juntar: el código de la colección si lo trae (OP15, EB04, SV2a), y si no, el nombre sin tildes ni signos."""
    m = CODIGO_COL.search(nombre)
    if m:
        extra = " ".join(sorted({x.lower() for x in re.findall(r"double pack|dash pack|anniversary|aniversario|tournament|premium", nombre, re.I)}))
        return ((m.group(1) + m.group(2) if m.group(1) else m.group(3)).lower() + " " + extra).strip()
    import unicodedata
    t = unicodedata.normalize("NFKD", col.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def clave(nombre):
    juego, tipo, idioma = que(nombre, JUEGOS), que(nombre, TIPOS), que(nombre, IDIOMA) or "?"
    col = coleccion(nombre)
    q = f"{juego} {col} {tipo if tipo != 'Elite Trainer Box' else 'elite trainer box'}"
    return (juego, tipo, clave_col(nombre, col), idioma), q


FORMAS_RUTA = os.path.join(RAIZ, "datos", "formas.json")
try: FORMAS = json.load(open(FORMAS_RUTA))
except (OSError, ValueError): FORMAS = {}


def mejor_foto(urls):
    """De las fotos de un anuncio de eBay (hasta 3), la que mejor se ve: fondo limpio alrededor, buena luz y nítida."""
    urls = [re.sub(r"/s-l\d+\.", "/s-l500.", u) for u in urls if u][:3]
    if len(urls) < 2: return urls[0] if urls else None
    def nota(u):
        if u in FORMAS: return FORMAS[u]
        try:
            from PIL import Image, ImageFilter, ImageStat
            im = Image.open(io.BytesIO(pedir(u, cab={"User-Agent": "Mozilla/5.0"}, tiempo=30))).convert("L"); im.thumbnail((160, 160))
            w, h = im.size; px = im.load()
            borde = [px[x, y] for x in range(w) for y in (0, 1, h - 2, h - 1)] + [px[x, y] for y in range(h) for x in (0, 1, w - 2, w - 1)]
            limpio = sum(1 for v in borde if v > 225) / len(borde)          # fondo blanco = foto de producto
            luz = min(ImageStat.Stat(im).mean[0], 200) / 200               # nada de fotos oscuras
            nitidez = min(ImageStat.Stat(im.filter(ImageFilter.FIND_EDGES)).mean[0], 30) / 30
            r = round(limpio * 2 + luz + nitidez, 3)
        except Exception: r = 0
        FORMAS[u] = r
        return r
    return max(urls, key=nota)


def es_carton(img):
    """Mira la foto: el sobre en cartón tiene arriba la pestaña para colgarlo (más estrecha que el resto);
    el sobre suelto acaba arriba en el cierre, tan ancho como el sobre. Se guarda en datos/formas.json para no repetirlo."""
    if not img: return False
    if img in FORMAS: return FORMAS[img]
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(pedir(img, cab={"User-Agent": "Mozilla/5.0"}, tiempo=30))).convert("L"); im.thumbnail((200, 200))
        w, h = im.size; px = im.load()
        filas = []
        for y in range(h):
            xs = [x for x in range(w) if px[x, y] < 235]
            filas.append(max(xs) - min(xs) if xs else 0)
        ys = [y for y, a in enumerate(filas) if a]
        arriba, alto, ancho = ys[0], ys[-1] - ys[0], max(filas)
        a1, a3 = filas[arriba + int(alto * .01)] / ancho, filas[arriba + int(alto * .03)] / ancho
        r = .6 <= a1 <= .86 and a3 <= .87
    except Exception as e:
        print("No pude mirar la foto", img, e); return False
    FORMAS[img] = r
    return r


try: CORRECCIONES = json.load(open(os.path.join(RAIZ, "datos", "correcciones.json"), encoding="utf-8"))
except (OSError, ValueError): CORRECCIONES = {}


AGOTADOS, FUSION = {}, {}


def procesar(filas):
    fichas, ebay = {}, []
    for x in filas:
        try: precio = round(float(str(x.get("precio")).replace(",", ".")), 2)
        except (TypeError, ValueError): continue
        n = x.get("nombre") or ""
        if not precio or not (sellado_web(x) if x.get("cat") == "web" else sellado(n)): continue
        n = x.get("nombre") or n
        if x["tienda"] == "ebay": ebay.append((x, precio)); continue
        # Todo Consolas llama igual al sobre suelto y al sobre en cartón: lo distinguimos por su descripción
        if x.get("desc") and que(n, TIPOS) == "Sobre" and re.search(r"cart[oó]n|sleeved|blister|bl[ií]ster", x["desc"], re.I):
            n = re.sub(r"\bsobre\b", "Sobre Cartón", n, count=1, flags=re.I)
        # Productos que la tienda llama igual que otro: se corrigen a mano en datos/correcciones.json («id de Awin»: «nombre bueno»)
        pid = (re.search(r"[?&]p=(\d+)", x.get("url") or "") or [None, None])[1]
        if pid and pid in CORRECCIONES: n = CORRECCIONES[pid]
        elif que(n, TIPOS) == "Sobre" and es_carton(x.get("img")):
            n = re.sub(r"\bsobre\b", "Sobre Cartón", n, count=1, flags=re.I)
        # Agotado: no sale (vuelve solo cuando la tienda tenga stock otra vez)
        if str(x.get("stock")).lower() in ("0", "false", "out of stock", "outofstock"):
            AGOTADOS[x["tienda"]] = AGOTADOS.get(x["tienda"], 0) + 1; continue
        k, _ = clave(n)
        # Una sola oferta por tienda: la más barata con stock (si la nueva es mejor, sustituye a la que había)
        prev = next((o for o in fichas.get(k, {}).get("ofertas", []) if o["tienda"] == x["tienda"]), None)
        if prev:
            FUSION.setdefault(x["tienda"], []).append((n, prev.get("_n")))
            st = str(x.get("stock")) not in ("0", "False", "false")
            if (not st, precio) >= (not prev["stock"], prev["precio"]): continue
            fichas[k]["ofertas"].remove(prev)
        f = fichas.setdefault(k, {"juego": k[0], "tipo": k[1], "coleccion": coleccion(n), "idioma": k[3], "nombre": n, "img": x.get("img"), "ofertas": []})
        try: envio = round(float(str(x.get("envio")).replace(",", ".")), 2)
        except (TypeError, ValueError): envio = 2.95 if x["tienda"] == "todoconsolas" else 0  # envío normal de Todo Consolas; el resto, sin dato
        f["ofertas"].append({"tienda": x["tienda"], "precio": precio, "envio": envio, "total": round(precio + envio, 2), "url": x.get("url"),
                             "stock": str(x.get("stock")) not in ("0", "False", "false"), "titulo": None, "_n": n})
    # eBay: un anuncio va a la ficha de su mismo juego, tipo e idioma cuyo nombre de colección sale entero en el título
    for x, precio in ebay:
        t = x["nombre"]; jg, tp, idi = que(t, JUEGOS), que(t, TIPOS), que(t, IDIOMA)
        for k, f in fichas.items():
            if f["juego"] == jg and f["tipo"] == tp and (idi is None or idi == f["idioma"]) and f["coleccion"] and \
               all(w in re.sub(r"[^a-z0-9 ]", "", t.lower()) for w in re.sub(r"[^a-z0-9 ]", "", f["coleccion"].lower()).split()):
                envio = float(x.get("envio") or 0)
                f["ofertas"].append({"tienda": "ebay", "precio": precio, "envio": envio, "total": round(precio + envio, 2), "url": x.get("url"), "stock": True, "titulo": t})
                break
        else:
            # Sin ficha: si su colección es una que ya conocemos (de otro tipo o idioma), se le abre ficha propia
            limpio = re.sub(r"[^a-z0-9 ]", "", t.lower())
            cols = sorted({(f["juego"], f["coleccion"]) for f in fichas.values() if f["juego"] == jg and f["coleccion"] and len(f["coleccion"]) >= 4},
                          key=lambda c: -len(c[1]))
            col = next((c for j, c in cols if all(w in limpio for w in re.sub(r"[^a-z0-9 ]", "", c.lower()).split())), None)
            if jg and tp and col and idi:
                k = (jg, tp, col.lower(), idi); envio = float(x.get("envio") or 0)
                f = fichas.setdefault(k, {"juego": jg, "tipo": tp, "coleccion": col, "idioma": idi, "nombre": f"{tp} {col} {jg} ({idi})", "img": x.get("img"), "fotos": x.get("fotos"), "ofertas": []})
                f["ofertas"].append({"tienda": "ebay", "precio": precio, "envio": envio, "total": round(precio + envio, 2), "url": x.get("url"), "stock": True, "titulo": t})
    # Fotos: la de una tienda de verdad siempre gana a la de un anuncio de eBay (fotos caseras, lotes…):
    # misma colección y tipo en otro idioma, y si no, la de eBay en grande
    de_tienda = {}
    for f in fichas.values():
        if f["img"] and "ebayimg" not in f["img"]:
            de_tienda.setdefault((f["juego"], f["coleccion"].lower(), f["tipo"]), f["img"])
    for f in fichas.values():
        if not f["img"] or "ebayimg" in f["img"]:
            f["img"] = de_tienda.get((f["juego"], f["coleccion"].lower(), f["tipo"])) or mejor_foto(f.get("fotos") or [f["img"]])
    salida = []
    for k, f in fichas.items():
        tiendas = [o for o in f["ofertas"] if o["tienda"] != "ebay"]
        ref = statistics.median([o["total"] for o in tiendas]) if tiendas else 0
        eb = sorted([o for o in f["ofertas"] if o["tienda"] == "ebay" and o["total"] >= 0.5 * ref and (not ref or o["total"] <= 2.5 * ref)], key=lambda o: o["total"])[:3]
        ofertas = sorted(tiendas + eb, key=lambda o: (not o["stock"], o["total"]))
        m = re.search(r"(\d+)\s*sobres", f["nombre"], re.I)
        sobres = int(m.group(1)) if m else {"Sobre": 1, "Sobre en cartón": 1, "Elite Trainer Box": 9, "Caja de sobres": 36}.get(f["tipo"])
        salida.append({"id": "|".join(map(str, k)), "juego": f["juego"], "tipo": f["tipo"], "coleccion": f["coleccion"], "idioma": f["idioma"],
                       "nombre": f["nombre"], "img": f["img"], "sobres": sobres, "ofertas": ofertas})
    for p in salida:
        for o in p["ofertas"]: o.pop("_n", None)
    salida.sort(key=lambda p: (p["juego"] != "Pokémon", -len({o["tienda"] for o in p["ofertas"]}), p["nombre"]))
    return {"actualizado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "tiendas": TIENDAS, "productos": salida, "cupones": cupones()}


def cupones():
    """Cupones de Admitad de las tiendas de Cartas (Miravia): los baja cada día el workflow «Cupones de las tiendas» de Pillao Juegos."""
    try:
        todos = json.loads(pedir_compartido("cupones-auto.json", "config", tiempo=60))
    except Exception as e:
        print("Cupones: no se pudieron leer:", e); return []
    hoy, out = datetime.now(timezone.utc).date().isoformat(), []
    for c in todos:
        if c.get("t") not in TIENDAS or (c.get("hasta") and c["hasta"] < hoy): continue
        n = c.get("nombre") or ""
        m = re.search(r"€\s?(\d+(?:[.,]\d+)?)\s*discount[^€]*€\s?(\d+(?:[.,]\d+)?)", n, re.I)
        dto, minimo = (float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))) if m else (None, 0)
        out.append({"tienda": c["t"], "codigo": c["c"], "euros": dto, "minimo": minimo, "hasta": c.get("hasta"),
                    "txt": (f"{dto:g} € de descuento a partir de {minimo:g} €" if dto else "Descuento con código")})
    print(f"Cupones: {len(out)}")
    return out


def guardar_historial(datos, nombre="historial.json"):
    """Un punto al día por producto: [fecha, más barato, medio, más caro] entre las ofertas con stock. Alimenta el gráfico de la web."""
    ruta = os.path.join(RAIZ, "datos", nombre)
    try:
        h = json.load(open(ruta))
        if h.get("ejemplo"): h = {}
    except (OSError, ValueError): h = {}
    p = h.get("p", {})
    hoy = datetime.now(timezone.utc).date().isoformat()
    for prod in datos["productos"]:
        ofs = [o["total"] for o in prod["ofertas"] if o["stock"] and o["total"] > 0]
        if not ofs: continue
        clave = re.sub(r"[^a-z0-9]+", "-", re.sub(r"[\u0300-\u036f]", "", __import__("unicodedata").normalize("NFD", str(prod["id"])).lower())).strip("-")[:80].strip("-")
        pts = [q for q in p.get(clave, []) if q[0] != hoy]
        pts.append([hoy, min(ofs), round(sum(ofs) / len(ofs), 2), max(ofs)])
        p[clave] = pts[-400:]
    json.dump({"p": p}, open(ruta, "w"), separators=(",", ":"))


# Tipo de producto como lo escriben en eBay.de / eBay.fr (en inglés casi siempre, a veces en alemán o francés)
TIPO_EU = {"Caja de sobres": r"booster ?box|display|bo[iî]te de boosters", "Elite Trainer Box": r"elite trainer|\betb\b|top[- ]trainer|coffret dresseur", "Sobre": r"booster(?! ?box)|sobre",
           "Sobre en cartón": r"sleeved|blister booster", "Blíster": r"blister", "Lata": r"\btin\b|pok[eé] ?ball tin|bo[iî]te m[eé]tal", "Bundle": r"bundle",
           "Colección": r"collection|kollektion|coffret|collectie", "Baraja": r"deck|starter|theme deck"}
IDIOMA_EU = {"EN": r"englisch|english|anglais|\ben\b|\beng\b", "JP": r"japan|japonais|\bjp\b|\bjap\b", "DE": r"deutsch|german|allemand|\bde\b", "FR": r"franz|french|fran[cç]ais|\bfr\b", "NL": r"nederlands|dutch|\bnl\b"}


def paises_eu(datos):
    """Alemania y Francia: solo las tiendas que envían allí, con su envío, y eBay de cada país (anuncios en inglés y japonés, que se llaman igual en toda Europa)."""
    try:
        import paises
        norm = lambda t: re.sub(r"[^a-z0-9 ]", " ", (t or "").lower())
        cand = [p for p in datos["productos"] if p["idioma"] in ("EN", "JP") and p.get("coleccion") and len(p["coleccion"]) >= 4 and p["tipo"] in TIPO_EU]
        cand.sort(key=lambda p: -len({o["tienda"] for o in p["ofertas"]}))
        cand = cand[:150]
        consultas = {f'{"Magic the Gathering" if p["juego"] == "Magic" else p["juego"]} {p["coleccion"]} {re.sub(r"[^a-z ]", " ", TIPO_EU[p["tipo"]].split("|")[0]).strip()}': p for p in cand}
        for pais in paises.PAISES:
            def _buscar(pais=pais):
                eb = {}
                if EBAY_TOK:
                    for a in paises.ebay_buscar(pedir, EBAY_TOK[0], EPN_CAMPID, "cartas", pais, list(consultas), lambda q: q, limite=40):
                        p, t = consultas[a["q"]], a["titulo"]
                        if FUERA.search(t) or not re.search(TIPO_EU[p["tipo"]], t, re.I) or not re.search(IDIOMA_EU[p["idioma"]], t, re.I): continue
                        if que(t, JUEGOS) != p["juego"] or not all(w in norm(t).split() for w in norm(p["coleccion"]).split()): continue
                        try: pr, en = round(float(a["precio"]), 2), round(float(a["envio"] or 0), 2)
                        except (TypeError, ValueError): continue
                        eb.setdefault(p["id"], []).append({"tienda": "ebay", "precio": pr, "envio": en, "total": round(pr + en, 2), "url": a["url"], "stock": True, "titulo": t})
                return eb
            eb = paises.ebay_guardado(RAIZ, pais, _buscar)
            dp = paises.datos_pais(datos, pais, eb, paises.nombres_jl(RAIZ, pais, datos))
            if paises.guardar(RAIZ, pais, dp): guardar_historial(dp, f"historial-{pais}.json")   # gráfico de precios de ese país
    except Exception as e:
        print("Alemania/Francia fallan, sigo sin ellos:", e)


if __name__ == "__main__":
    if "--desde" in sys.argv:
        filas = [json.loads(l) for l in open(sys.argv[sys.argv.index("--desde") + 1]) if l.strip()]
    else:
        filas = descargar()
    datos = procesar(filas)
    # Si eBay nos ha frenado, se quedan sus ofertas de la última vez (no desaparecen de la web)
    if EBAY_FRENADO:
        try:
            ant = json.load(open(SALIDA, encoding="utf-8"))["productos"]
            viejo = {p["id"]: [o for o in p["ofertas"] if o["tienda"] == "ebay"] for p in ant}
            ids = set()
            for p in datos["productos"]:
                ids.add(p["id"])
                if not any(o["tienda"] == "ebay" for o in p["ofertas"]): p["ofertas"] += viejo.get(p["id"], [])
            for p in ant:   # los que solo tenían eBay
                if p["id"] not in ids and viejo.get(p["id"]) and not p.get("catalogo"):
                    p["ofertas"] = viejo[p["id"]]; datos["productos"].append(p)
        except Exception as e: print("No pude recuperar las ofertas de eBay:", e)
    # Seguro: si esta vez salen muchos menos productos que antes (una tienda o un secreto que falla), no se pisa la web
    try: antes = len(json.load(open(SALIDA, encoding="utf-8"))["productos"])
    except Exception: antes = 0
    if len(datos["productos"]) < max(1, antes // 2):
        sys.exit(f"Solo salen {len(datos['productos'])} productos (antes {antes}): no guardo nada para no vaciar la web.")
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    json.dump(datos, open(SALIDA, "w"), ensure_ascii=False, indent=1)
    guardar_historial(datos)
    paises_eu(datos)
    json.dump(FORMAS, open(FORMAS_RUTA, "w"), separators=(",", ":"))
    print("Agotados (no salen):", AGOTADOS)
    print("Juntados con otro producto de la misma tienda:", {t: len(v) for t, v in FUSION.items()})
    for t, v in FUSION.items():
        for a, b in v[:6]: print("  junto", t, "|", a[:70], "<->", (b or "")[:70])
    print(f"{len(datos['productos'])} productos ·", {t: sum(1 for p in datos['productos'] for o in p['ofertas'] if o['tienda'] == t) for t in TIENDAS})
