"""Genera la versión web instalable y el EPUB del Atlas de estudio.

Uso: python herramientas/build.py ruta/al/index-original.html
Escribe en la raíz del repositorio: index.html, sw.js, manifest.webmanifest,
icons/, lt.json (si existe junto al original) y atlas-de-estudio.epub.
"""
import json, re, sys, shutil, random, zipfile, uuid, datetime, html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]).resolve()
src = SRC.read_text(encoding="utf8")
# versión pública: sin datos personales
src = src.replace("Sacaste 67 por la redacción, no por falta de conocimiento.", "Muchos puntos se pierden por la redacción, no por falta de conocimiento.")
VERSION = datetime.datetime.now().strftime("%Y%m%d%H%M")

# ---------- datos: literal JS -> JSON ----------
def js_to_json(s):
    out, i, n = [], 0, len(s)
    last = ""
    while i < n:
        c = s[i]
        if c == '"':
            j = i + 1
            while s[j] != '"':
                j += 2 if s[j] == "\\" else 1
            out.append(s[i:j + 1]); last = '"'; i = j + 1; continue
        if (c.isalpha() or c == "_") and last in "{,":
            m = re.match(r"[A-Za-z_]\w*\s*:", s[i:])
            if m:
                key = m.group(0).rstrip(": \t")
                out.append('"%s":' % key); last = ":"; i += len(m.group(0)); continue
        out.append(c)
        if not c.isspace():
            last = c
        i += 1
    return "".join(out)

m = re.search(r"const AREAS=(\[.*?\n\]);\nconst (?:BIB|HL)", src, re.S)
AREAS = json.loads(js_to_json(m.group(1)))
mb = re.search(r"const BIB=(\[.*?\]);\nconst HL", src, re.S)
BIB = json.loads(mb.group(1)) if mb else []
LT = None
if (SRC.parent / "lt.json").exists():
    shutil.copy(SRC.parent / "lt.json", ROOT / "lt.json")
    LT = json.loads((ROOT / "lt.json").read_text(encoding="utf8"))

# ---------- iconos ----------
from PIL import Image, ImageDraw
def icon(size, pad=0.0):
    im = Image.new("RGB", (size, size), "#ffffff")
    d = ImageDraw.Draw(im); s = size / 28; o = size * pad
    k = (size - 2 * o) / size
    P = lambda x, y: (o + x * s * k, o + y * s * k)
    d.polygon([P(3, 23), P(11, 8), P(16, 16), P(19, 12), P(25, 23)], fill="#ff5a36")
    pts = [P(2 + t * 24 / 40, 20 - 3 * __import__("math").sin(t / 40 * 3.1416 * 2) * 0.6 - t * 0.05) for t in range(41)]
    d.line(pts, fill="#1f6feb", width=max(2, int(size * 0.08)))
    return im
(ROOT / "icons").mkdir(exist_ok=True)
icon(192, .12).save(ROOT / "icons/icon-192.png")
icon(512, .12).save(ROOT / "icons/icon-512.png")
icon(180, .1).save(ROOT / "icons/apple-touch-icon.png")

# ---------- web ----------
head = ('<meta name="theme-color" content="#f0502e"><link rel="manifest" href="manifest.webmanifest">'
        '<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">'
        '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">')
web = src.replace('<meta name="viewport" content="width=device-width,initial-scale=1">',
                  '<meta name="viewport" content="width=device-width,initial-scale=1">' + head, 1)
web = web.replace("</style>", ".noclaude .ai,.noclaude #nav a[href=\"#tutor\"]{display:none!important}"
                  "#bk{border-top:1px solid var(--line)}#bk .wrap{display:flex;flex-wrap:wrap;gap:10px;align-items:center}</style>", 1)
extra = r"""<footer class="band" id="bk"><div class="wrap"><span class="mut">Tu avance se guarda en este dispositivo. Para pasarlo a otro:</span>
<button class="btn sm ghost" id="bkx">Exportar respaldo</button><label class="btn sm ghost" for="bki">Importar respaldo</label><input type="file" id="bki" accept="application/json" hidden></div></footer>
<script>
{
 if(typeof claude==="undefined")document.body.classList.add("noclaude");
 if("serviceWorker" in navigator&&location.protocol==="https:")navigator.serviceWorker.register("sw.js").catch(()=>{});
 const K="atlas-estudio-v1";
 document.getElementById("bkx").onclick=()=>{const b=new Blob([localStorage.getItem(K)||"{}"],{type:"application/json"});const a=document.createElement("a");a.href=URL.createObjectURL(b);a.download="atlas-respaldo-"+new Date().toLocaleDateString("es-MX").replace(/\//g,"-")+".json";a.click()};
 document.getElementById("bki").onchange=async e=>{const f=e.target.files[0];if(!f)return;try{const t=await f.text();JSON.parse(t);localStorage.setItem(K,t);location.reload()}catch(err){alert("Ese archivo no es un respaldo válido.")}};
}
</script>
</body>"""
web = web.replace("</body>", extra, 1)
(ROOT / "index.html").write_text(web, encoding="utf8")
(ROOT / "manifest.webmanifest").write_text(json.dumps({
    "name": "Atlas de estudio", "short_name": "Atlas", "start_url": "./", "scope": "./",
    "display": "standalone", "background_color": "#ffffff", "theme_color": "#f0502e", "lang": "es",
    "icons": [{"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
              {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]
}, ensure_ascii=False, indent=1), encoding="utf8")
(ROOT / "sw.js").write_text("""const C="atlas-%s";
const SHELL=["./","index.html","lt.json","manifest.webmanifest","icons/icon-192.png","icons/icon-512.png"];
self.addEventListener("install",e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(SHELL)));self.skipWaiting()});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))));self.clients.claim()});
self.addEventListener("fetch",e=>{if(e.request.method!=="GET")return;
 e.respondWith(fetch(e.request).then(r=>{const cp=r.clone();caches.open(C).then(c=>c.put(e.request,cp));return r}).catch(()=>caches.match(e.request,{ignoreSearch:true})))});
""" % VERSION, encoding="utf8")

# ---------- EPUB ----------
E = lambda t: html.escape(str(t), quote=True)
def paras(t): return "".join("<p>%s</p>" % E(p) for p in str(t).split("\n") if p.strip())
L = "abcd"
def chapter(a, idx):
    b, ans = [], []
    b.append('<h1 id="top">%s</h1><p class="intro">%s</p>' % (E(a["n"]), E(a["i"])))
    b.append("<h2>Lecciones</h2><ul class=\"toc\">%s</ul>" % "".join(
        '<li><a href="#c%d">%s</a></li>' % (i, E(c["t"])) for i, c in enumerate(a["cs"])))
    for i, c in enumerate(a["cs"]):
        b.append('<h3 id="c%d">%s</h3>%s' % (i, E(c["t"]), paras(c["d"])))
        if c.get("k"): b.append('<div class="box k"><b>La clave.</b> %s</div>' % E(c["k"]))
        if c.get("e"): b.append('<div class="box e"><b>Error común.</b> %s</div>' % E(c["e"]))
        if c.get("ap"): b.append('<div class="box w"><b>En tu trabajo.</b> %s</div>' % E(c["ap"]))
        if c.get("f"): b.append('<pre>%s</pre>' % E(c["f"]))
    b.append('<h2 id="tar">Tarjetas</h2><p>Explica cada concepto en voz alta antes de ver la clave.</p><ol>')
    for i, c in enumerate(a["cs"]):
        b.append('<li id="t%d">%s · <a href="#tr%d">ver clave</a></li>' % (i, E(c["t"]), i))
        ans.append('<p id="tr%d"><b>%s.</b> %s <a href="#t%d">volver</a></p>' % (i, E(c["t"]), E(c.get("k") or c["d"].split("\n")[0]), i))
    b.append("</ol>")
    b.append('<h2 id="eje">Ejercicios</h2><p>Toca una opción para ver si acertaste.</p>')
    for q, it in enumerate(a["qz"]):
        b.append('<div class="q" id="q%d"><p><b>%d.</b> %s</p><ul class="op">%s</ul></div>' % (
            q, q + 1, E(it["q"]), "".join('<li><a href="#r%d_%d">%s) %s</a></li>' % (q, j, L[j], E(o)) for j, o in enumerate(it["o"]))))
        for j, o in enumerate(it["o"]):
            ok = j == it["a"]
            ans.append('<div class="r" id="r%d_%d"><p><b>%d%s · %s</b> %s</p><p>%s</p><p><a href="#q%d">volver a la pregunta</a> · <a href="#q%d">siguiente</a></p></div>' % (
                q, j, q + 1, L[j], "Correcto." if ok else "No.", "" if ok else "La respuesta es %s) %s." % (L[it["a"]], E(it["o"][it["a"]])),
                E(it.get("w", "")), q, min(q + 1, len(a["qz"]) - 1)))
    b.append('<h2 id="resp">Respuestas</h2>' + "".join(ans))
    return page(a["n"], "".join(b))

def page(title, body):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="es" xml:lang="es">'
            '<head><meta charset="utf-8"/><title>%s</title><link rel="stylesheet" href="style.css"/></head><body>%s</body></html>') % (E(title), body)

chapters = []
intro = ('<h1>Atlas de estudio</h1><p>Versión para leer en Kindle. Cada capítulo es una montaña: lecciones, tarjetas y ejercicios. '
         'En los ejercicios toca la opción que elijas: el enlace te lleva a la respuesta con su explicación y un enlace para volver.</p>'
         '<p>El Kindle no ejecuta programas, así que aquí no hay cronómetro, guardado de avance ni Claude. Para eso usa la versión web.</p>'
         '<h2>Cómo estudiar para que sí se quede</h2><ol><li>Lee el concepto.</li><li>Escríbelo con tus palabras sin verlo.</li><li>Haz las tarjetas en voz alta.</li><li>Resuelve los ejercicios.</li><li>Repite en tres días.</li></ol>')
chapters.append(("inicio", "Cómo usar este libro", page("Cómo usar este libro", intro)))
for k, a in enumerate(AREAS):
    chapters.append(("a%02d" % k, a["n"], chapter(a, k)))

# Letra de la ley: 60 preguntas fijas
if LT:
    rnd = random.Random(7); qs = []
    pool = LT["T"][:]; rnd.shuffle(pool)
    for x in pool:
        hits = []
        for g in LT["G"]:
            for w in g:
                for mm in re.finditer(r"(?<![a-záéíóúñü])(%s)(?![a-záéíóúñü])" % w, x["t"], re.I):
                    hits.append((g, w, mm.start(), mm.group(1)))
        if not hits: continue
        g, w, i, orig = rnd.choice(hits)
        cap = (lambda s: s[0].upper() + s[1:]) if orig[0].isupper() else (lambda s: s)
        o = [cap(z) for z in g]; rnd.shuffle(o)
        qs.append({"q": "«" + x["t"][:i] + "_____" + x["t"][i + len(orig):] + "»", "o": o, "a": o.index(cap(w)),
                   "w": "%s, %s: «%s»" % (LT["laws"][x["l"]], x["a"], x["t"])})
        if len(qs) == 60: break
    chapters.append(("ley", "Letra de la ley", chapter({"n": "Letra de la ley", "i": "60 fragmentos literales de las leyes de tu bibliografía. Completa con la palabra exacta: en el examen gana la opción que copia la ley, no la que suena mejor.",
        "cs": [], "qz": qs}, 99)))

# Método
mm = re.search(r"const METODO=(\[.*?\]);\nfunction vMetodo", src, re.S)
if mm:
    MET = json.loads(js_to_json(mm.group(1)))
    body = ['<h1>Cómo estudiar: el método</h1><p class="intro">Cada regla de tu ruta sale de investigación sobre cómo aprende la gente, incluyendo TDAH, ánimo, ciclo menstrual y tiempo de las mujeres. Las fuentes están en el capítulo Biblioteca, en «Aprender a aprender».</p>']
    for x in MET:
        body.append('<h2>%s</h2><p>%s</p><div class="box k"><b>En tu Atlas.</b> %s</div>' % (E(x["t"]), E(x["s"]), E(x["a"])))
    body.append('<p><i>Información para estudiar mejor, no un diagnóstico ni consejo médico.</i></p>')
    chapters.insert(1, ("metodo", "Cómo estudiar", page("Cómo estudiar", "".join(body))))

# Campamentos base
mb = re.search(r"const BASES=(\[.*?\]);\nconst PRE=(\{.*?\});", src, re.S)
if mb:
    BASES = json.loads(mb.group(1)); PRE = json.loads(mb.group(2)); BI = {b["id"]: b for b in BASES}
    body = ['<h1>Campamentos base</h1><p class="intro">Lo básico que cada montaña da por sabido. Si dudas en alguna pregunta, estudia ese campamento antes de la montaña.</p>']
    for a in AREAS:
        ids = PRE.get(a["id"], [])
        if ids:
            body.append('<p><b>%s:</b> %s</p>' % (E(a["n"]), " · ".join('<a href="#b-%s">%s</a>' % (i, E(BI[i]["t"])) for i in ids)))
    for b in BASES:
        body.append('<h2 id="b-%s">%s</h2><p>%s</p><div class="box k"><b>La clave.</b> %s</div><p><b>Pregúntate:</b> %s</p><ol type="a">%s</ol><p><i>Respuesta: %s. %s</i></p>' % (b["id"], E(b["t"]), E(b["d"]), E(b["k"]), E(b["q"]), "".join("<li>%s</li>" % E(o) for o in b["o"]), E(b["o"][b["a"]]), E(b["w"])))
    chapters.insert(2, ("bases", "Campamentos base", page("Campamentos base", "".join(body))))

# Biblioteca
if BIB:
    names = {a["id"]: a["n"] for a in AREAS}; names["agi"] = "Agilidad mental"; names["met"] = "Aprender a aprender"
    TY = {"paper": "Paper", "libro": "Libro o informe", "curso": "Curso o clase", "comunidad": "Comunidad"}
    order = ["met"] + [a["id"] for a in AREAS] + ["agi"]
    body = ['<h1>Biblioteca</h1><p class="intro">%d lecturas, cursos y comunidades verificadas. Citas según OpenAlex (diciembre de 2026). Los enlaces abren en el navegador del Kindle.</p><ul class="toc">' % len(BIB)]
    body.append("".join('<li><a href="#b_%s">%s</a></li>' % (i, E(names[i])) for i in order if any(b["a"] == i for b in BIB)) + "</ul>")
    for i in order:
        LL = sorted([b for b in BIB if b["a"] == i], key=lambda b: -(b.get("c") or 0))
        if not LL: continue
        body.append('<h2 id="b_%s">%s</h2>' % (i, E(names[i])))
        for b in LL:
            meta = " · ".join(x for x in [", ".join(b["au"]), str(b["y"]) if b.get("y") else "", b.get("j") or ""] if x)
            tags = [TY[b["ty"]]] + (["%s citas" % format(b["c"], ",").replace(",", " ")] if b.get("c") else []) + (["top 1 %% más citado"] if b.get("top") else []) + (["gratis"] if b.get("oa") else []) + (["en español"] if b.get("lang") == "es" else [])
            link = b.get("oa") or b.get("url")
            body.append('<h3>%s</h3><p class="au">%s</p><p><i>%s</i></p><p>%s</p>%s' % (E(b["t"]), E(meta), E(" · ".join(tags)), E(b["w"]), '<p><a href="%s">%s</a></p>' % (E(link), "Abrir" if b["ty"] != "paper" else ("Leer gratis" if b.get("oa") else "Ver en la revista")) if link else ""))
    chapters.append(("bib", "Biblioteca", page("Biblioteca", "".join(body))))

# Agilidad mental
agi = [("Si divides cualquier número distinto de 0 entre sí mismo, ¿qué obtienes?", ["0", "1", "El mismo número", "No se puede"], 1, "x ÷ x = 1. La trampa: 0 ÷ 0 no está definido."),
       ("Un bat y una pelota cuestan 110 pesos. El bat cuesta 100 más que la pelota. ¿Cuánto cuesta la pelota?", ["10", "5", "50", "100"], 1, "2x + 100 = 110, x = 5."),
       ("5 máquinas hacen 5 piezas en 5 minutos. ¿Cuánto tardan 100 máquinas en hacer 100 piezas?", ["100 min", "20 min", "5 min", "1 min"], 2, "Cada máquina hace una pieza en 5 minutos."),
       ("Un lirio duplica su área cada día y cubre la presa en 48 días. ¿Qué día cubría la mitad?", ["24", "47", "46", "12"], 1, "Un día antes."),
       ("Si un precio sube 50 % y luego baja 50 %, ¿qué queda?", ["100 %", "75 %", "50 %", "125 %"], 1, "1.5 × 0.5 = 0.75."),
       ("2, 6, 12, 20, 30… ¿qué sigue?", ["40", "42", "36", "44"], 1, "Las diferencias crecen de 2 en 2: +12."),
       ("2.5 m³/s, ¿cuántos L/s son?", ["250", "2,500", "25,000", "25"], 1, "1 m³/s = 1,000 L/s."),
       ("1 km², ¿cuántas hectáreas son?", ["10", "100", "1,000", "10,000"], 1, "1 km² = 100 ha."),
       ("1 cm en un mapa 1:50,000 son…", ["50 m", "500 m", "5 km", "5 m"], 1, "Quita dos ceros: cm a m."),
       ("15 % de 240", ["24", "36", "32", "30"], 1, "10 % = 24; 5 % = 12."),
       ("72 km/h en m/s", ["20", "7.2", "26", "36"], 0, "Divide entre 3.6."),
       ("¿Cuántos meses tienen 28 días?", ["1", "12", "4", "6"], 1, "Todos tienen al menos 28.")]
tips = ("<h2>Cuando te trabes</h2><ul><li><b>Repite la pregunta en voz alta.</b> Ganas tiempo y la entiendes mejor.</li>"
        "<li><b>Prueba con un número pequeño.</b> Si siempre sale igual, encontraste la regla.</li><li><b>Busca la trampa:</b> ceros, palabras ambiguas, la respuesta que salta primero.</li>"
        "<li><b>Estima antes de calcular.</b></li><li><b>Di qué no sabes.</b> «Depende de si incluimos el cero» muestra que piensas.</li></ul>")
ch = chapter({"n": "Agilidad mental", "i": "Preguntas rápidas con truco. Contesta en voz alta antes de tocar la opción.",
              "cs": [], "qz": [{"q": q, "o": o, "a": a, "w": w} for q, o, a, w in agi]}, 98)
chapters.append(("agi", "Agilidad mental", ch.replace('<h2>Lecciones</h2><ul class="toc"></ul>', tips).replace('<h2 id="tar">Tarjetas</h2><p>Explica cada concepto en voz alta antes de ver la clave.</p><ol></ol>', "")))
for i, (cid, t, x) in enumerate(chapters):
    if '<ul class="toc"></ul>' in x:
        chapters[i] = (cid, t, x.replace('<h2>Lecciones</h2><ul class="toc"></ul>', "").replace('<h2 id="tar">Tarjetas</h2><p>Explica cada concepto en voz alta antes de ver la clave.</p><ol></ol>', ""))

css = """body{font-family:serif;line-height:1.5}h1{font-size:1.6em;margin:0 0 .3em}h2{font-size:1.3em;margin-top:1.4em;border-bottom:1px solid #999}
h3{font-size:1.1em;margin-top:1.4em}.intro{font-style:italic}.box{border:1px solid #888;padding:.4em .6em;margin:.6em 0}.box.k{border-left:4px solid #000}
pre{white-space:pre-wrap;font-family:monospace;font-size:.9em;border:1px dashed #888;padding:.4em}.q{margin:1em 0}ul.op{list-style:none;padding-left:.5em}
ul.op li{margin:.35em 0}.r{margin:1.2em 0;padding-top:.6em;border-top:1px dotted #999;page-break-inside:avoid}"""

# portada
from PIL import ImageFont
cov = Image.new("RGB", (1600, 2560), "#ffffff"); d = ImageDraw.Draw(cov)
cov.paste(icon(900, .05), (350, 380))
try:
    f1 = ImageFont.truetype("arialbd.ttf", 170); f2 = ImageFont.truetype("arial.ttf", 64)
except OSError:
    f1 = f2 = ImageFont.load_default()
d.text((800, 1500), "Atlas", font=f1, fill="#0f2029", anchor="mm")
d.text((800, 1680), "de estudio", font=f1, fill="#0f2029", anchor="mm")
d.text((800, 1950), "%d montañas de conocimiento" % (len(AREAS) + 1), font=f2, fill="#566870", anchor="mm")
cover_path = ROOT / "herramientas" / "cover.jpg"
cov.save(cover_path, quality=88)

uid = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "atlas-de-estudio"))
mod = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
manifest = "".join('<item id="%s" href="%s.xhtml" media-type="application/xhtml+xml"/>' % (c, c) for c, _, _ in chapters)
spine = "".join('<itemref idref="%s"/>' % c for c, _, _ in chapters)
opf = ('<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="es">'
       '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">%s</dc:identifier><dc:title>Atlas de estudio</dc:title>'
       '<dc:language>es</dc:language><dc:creator>Atlas de estudio</dc:creator><meta property="dcterms:modified">%s</meta><meta name="cover" content="cover"/></metadata>'
       '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>'
       '<item id="css" href="style.css" media-type="text/css"/><item id="cover" href="cover.jpg" media-type="image/jpeg" properties="cover-image"/>%s</manifest>'
       '<spine toc="ncx">%s</spine></package>') % (uid, mod, manifest, spine)
nav = page("Índice", '<nav epub:type="toc" id="toc"><h1>Índice</h1><ol>%s</ol></nav>' % "".join(
    '<li><a href="%s.xhtml">%s</a></li>' % (c, E(t)) for c, t, _ in chapters))
ncx = ('<?xml version="1.0" encoding="utf-8"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="%s"/></head>'
       '<docTitle><text>Atlas de estudio</text></docTitle><navMap>%s</navMap></ncx>') % (uid, "".join(
    '<navPoint id="n%d" playOrder="%d"><navLabel><text>%s</text></navLabel><content src="%s.xhtml"/></navPoint>' % (i, i + 1, E(t), c)
    for i, (c, t, _) in enumerate(chapters)))
epub = ROOT / "atlas-de-estudio.epub"
with zipfile.ZipFile(epub, "w") as z:
    z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
    z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>', compress_type=zipfile.ZIP_DEFLATED)
    z.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
    z.writestr("OEBPS/nav.xhtml", nav, compress_type=zipfile.ZIP_DEFLATED)
    z.writestr("OEBPS/toc.ncx", ncx, compress_type=zipfile.ZIP_DEFLATED)
    z.writestr("OEBPS/style.css", css, compress_type=zipfile.ZIP_DEFLATED)
    z.write(cover_path, "OEBPS/cover.jpg", compress_type=zipfile.ZIP_DEFLATED)
    for c, _, x in chapters:
        z.writestr("OEBPS/%s.xhtml" % c, x, compress_type=zipfile.ZIP_DEFLATED)
print("áreas", len(AREAS), "capítulos", len(chapters), "epub", epub.stat().st_size, "bytes")
