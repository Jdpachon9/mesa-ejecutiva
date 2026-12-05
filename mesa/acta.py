"""El acta de cada sesión, en tres formas: JSON (los datos), Markdown (para el repositorio y el issue) y la página web.

Todo texto que viene del modelo o de las noticias se escapa antes de entrar a la página, y los enlaces solo salen de
la lista de fuentes. Las páginas se vuelven a generar en cada sesión, para que las actas viejas muestren lo que
decidiste después.
"""
import html
import json
import shutil
from datetime import date

from .texto import con_punto, de, dolares, fecha_corta, fecha_larga, mayuscula, numero, plural, una_linea
from .vps import POR_ID, VPS, nombre_tema

ESTADOS = {"pendiente": "Sin decisión todavía", "aprobada": "Aprobada", "descartada": "Descartada",
           "bloqueada": "Bloqueada por Gobernanza", "sin_decision": "Se cerró sin decisión"}


def e(texto):
    return html.escape(str(texto or ""), quote=True)


def enlace_seguro(url):
    url = str(url or "")
    return url if url.startswith("https://") else ""


def nombres(acta):
    """(corto, chat, es_chat) del producto de un acta. Las actas de PriceX no traen 'corto' ni 'chat'."""
    pr = acta.get("producto") or {}
    nombre = pr.get("nombre") or "el producto"
    return pr.get("corto") or nombre, pr.get("chat") or nombre, (acta.get("version") or 2) >= 3


def como_probarla(p):
    exp = p["experimento"]
    meta = f"Meta: {con_punto(exp['criterio_exito'])}" if exp["criterio_exito"] else "Sin meta numérica."
    return f"{con_punto(exp['prueba'])} {meta} Plazo: {exp['dias']} días. Métrica: {con_punto(p['metrica'])}"


def texto_dato(p, corto="el producto"):
    if not p["dato_interno"]:
        return ""
    if p["dato_verificado"]:
        return f"«{p['dato_interno']}» (copiada tal cual del repositorio {de(corto)} o de las mediciones del día)"
    return (f"«{p['dato_interno']}» (no está tal cual en el repositorio {de(corto)} ni en las mediciones, así que no "
            "cuenta)")


def en_orden(acta):
    """Las propuestas para decidir hoy, en el orden del puntaje."""
    por_id = {p["id"]: p for p in acta["propuestas"]}
    return [por_id[i] for i in acta["para_hoy"] if i in por_id]


def md_seguro(texto):
    """Texto del modelo dentro de Markdown de GitHub: sin menciones que avisen a nadie y en una sola línea."""
    return " ".join(str(texto or "").split()).replace("@", "@​")


# ------------------------------------------------------------------ Markdown y issue

def texto_respaldo(p, corto="el producto", chat="el producto"):
    articulos = sum(e["verificada"] for e in p["evidencia"] if e.get("tipo") != "uso")
    uso = sum(e["verificada"] for e in p["evidencia"] if e.get("tipo") == "uso")
    partes = []
    if articulos:
        partes.append("1 cita comprobada en un artículo" if articulos == 1 else f"{articulos} citas comprobadas en artículos")
    if uso:
        partes.append(f"1 cita comprobada en su uso {de(chat)}" if uso == 1 else
                      f"{uso} citas comprobadas en su uso {de(chat)}")
    if p["dato_verificado"]:
        partes.append(f"1 cifra {de(corto)} comprobada")
    if not partes:
        return "sin respaldo verificable"
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " y " + partes[-1]


def markdown(acta, estados=None):
    estados = estados or {}
    corto, chat, nueva = nombres(acta)
    fecha = date.fromisoformat(acta["fecha"])
    l = [f"# Acta n.º {acta['numero']} de la mesa ejecutiva", "",
         f"{fecha_larga(fecha, con_dia=True).capitalize()}, {acta['hora']}. Asesora a {acta['producto']['nombre']}.",
         "", acta["resumen"], ""]
    hoy = en_orden(acta)
    if hoy:
        l += ["## Para decidir hoy", ""]
        for i, p in enumerate(hoy, 1):
            l.append(f"{i}. **{p['id']}: {md_seguro(p['titulo'])}** ({p['vp_corto']}, ICE {p['ice']['total']})")
        l.append("")
    l += ["## Propuestas de cada vicepresidencia", ""]
    for p in acta["propuestas"]:
        estado = estados.get(p["id"], {}).get("estado", p["estado"])
        l += [f"### {p['id']}: {md_seguro(p['titulo'])}", "",
              f"{p['vp_nombre']}. Tema: {p['tema_nombre']}. ICE {p['ice']['total']} de 125: "
              f"{p['ice']['explicacion']} Respaldo: {texto_respaldo(p, corto, chat)}. "
              f"Estado: {ESTADOS.get(estado, estado).lower()}.", "",
              f"**Lo que pasa afuera.** {md_seguro(p['tendencia'])}", ""]
        for ev in p["evidencia"]:
            marca = "comprobada en su fuente" if ev["verificada"] else "no aparece en su fuente, no cuenta"
            origen = (f"su uso {de(chat)}, {ev['fuente']}" if ev.get("tipo") == "uso" else
                      f"[{md_seguro(ev['medio'])}, {ev['fecha']}]({enlace_seguro(ev['enlace'])})")
            l += [f"> «{md_seguro(ev['cita'])}» ({origen}): {marca}.", ""]
        l += [f"**El problema.** {md_seguro(p['problema'])}", "",
              f"**La propuesta.** {md_seguro(p['propuesta'])}", ""]
        if p.get("dinero"):
            l += [f"**El dinero.** {md_seguro(p['dinero'])}", ""]
        l += [f"**Cómo probarla.** {md_seguro(como_probarla(p))}", ""]
        if p["riesgos"]:
            l += ["**Riesgos.** " + "; ".join(md_seguro(r) for r in p["riesgos"]) + ".", ""]
        l += [f"**Gobernanza.** {texto_revision(p['revision'])}", ""]
        if p["dato_interno"]:
            l += [f"**Cifra {de(corto)}.** {md_seguro(texto_dato(p, corto))}", ""]
        if p["avisos"]:
            l += ["*Avisos del director:* " + " ".join(p["avisos"]), ""]
    for v in acta["vps"]:
        if v["estado"] != "presente":
            l += [f"*{POR_ID[v['vp']]['nombre']} no presentó propuesta: {v['motivo']}*", ""]
    uso_acta = acta.get("uso") or {}
    if uso_acta.get("resumen"):
        r = uso_acta["resumen"]
        if r.get("unidad") == "conversaciones":
            hecho = (f"Tuvieron {numero(r['pedidos'])} de {numero(r['planeados'])} conversaciones con {chat}, con su "
                     "mismo código y la misma ficha de la IA, sin pasar por WhatsApp.")
        else:
            hecho = (f"Hicieron {numero(r['pedidos'])} de {numero(r['planeados'])} pedidos al mismo equipo de agentes "
                     "de la página en vivo.")
        l += [f"## Lo que vio cada vicepresidencia usando {chat}", "", f"{hecho} Registro completo: `{r['archivo']}`.", ""]
        for vp in VPS:
            datos = (uso_acta.get("por_vp") or {}).get(vp["id"])
            if datos:
                l += [f"**{vp['corto']}**"] + [f"- {m['etiqueta']}: {m['valor']}" for m in datos["lecturas"]] + [""]
    l += ["## Lo que midió cada vicepresidencia", ""]
    for m in acta["mediciones"]["comun"]:
        l.append(f"- {m['etiqueta']}: {m['valor']}")
    for vp in VPS:
        l += ["", f"**{vp['corto']}**"]
        l += [f"- {m['etiqueta']}: {m['valor']}" for m in acta["mediciones"].get(vp["id"], [])]
    l += ["", "## Lo que leyó la mesa", ""]
    l += [f"- {linea}" for linea in procedencia(acta)]
    l += ["", "## Costo de la sesión", "", texto_costo(acta), ""]
    return "\n".join(l)


def texto_costo(acta):
    _, chat, _ = nombres(acta)
    c = acta["costo"]
    texto = (f"La reunión hizo {numero(c['consultas'])} consultas a {acta['modelo']}: {dolares(c['usd'])} a precio de "
             "lista")
    u = ((acta.get("uso") or {}).get("resumen") or {}).get("costo")
    if u:
        texto += (f". Usar {chat} tomó {numero(u['consultas'])} consultas más: {dolares(u['usd'])}. En total, "
                  f"{dolares(c['usd'] + u['usd'])} (unos ${numero(c['pesos'] + u['pesos'])})")
    return texto + ". En el nivel gratis de Gemini no se cobra."


def procedencia(acta):
    """Lo que leyó la mesa en la sesión, en frases."""
    _, chat, nueva = nombres(acta)
    lecturas = acta.get("lecturas") or {}
    lineas = []
    repo = lecturas.get("repositorio") or {}
    if repo:
        version = f", versión {repo['commit']} del {fecha_corta(date.fromisoformat(repo['fecha_commit']))}" \
            if repo.get("commit") and repo.get("fecha_commit") else ""
        cambios = repo.get("commits_leidos") or 0
        leido = repo.get("que_leyo") or "el README, el resumen de la última corrida con Gemini, los límites de la página en vivo"
        lineas.append(f"El repositorio {repo['repositorio']}{version}: {leido}"
                      + (f" y {plural(cambios, 'cambio reciente', 'cambios recientes')}." if cambios else "."))
    hoja = lecturas.get("hoja")
    if hoja and "visitantes" in hoja:
        lineas.append(f"La hoja de uso de la página en vivo: {plural(hoja['filas'], 'fila', 'filas')}, de ellas "
                      f"{numero(hoja['visitantes'])} de visitantes reales (las pruebas no cuentan).")
    elif hoja:
        lineas.append(f"La hoja de inscritos del piloto: {plural(hoja.get('inscritos', 0), 'inscrito', 'inscritos')}, "
                      f"{plural(hoja.get('mensajes', 0), 'mensaje', 'mensajes')} para el equipo y "
                      f"{plural(hoja.get('solicitudes', 0), 'pedido', 'pedidos')} de borrar datos. Al acta solo llegan "
                      "totales y porcentajes.")
    elif nueva:
        lineas.append("La hoja de inscritos del piloto no estaba conectada.")
    else:
        lineas.append("La hoja de uso de la página en vivo no estaba conectada.")
    r = (acta.get("uso") or {}).get("resumen")
    if r and r.get("unidad") == "conversaciones":
        lineas.append(f"{plural(r['pedidos'], 'conversación', 'conversaciones')} de las vicepresidencias con {chat} "
                      f"({plural(r.get('mensajes', 0), 'mensaje', 'mensajes')}), con su mismo código y la misma ficha de "
                      f"la IA, sin pasar por WhatsApp. Todo quedó en {r['archivo']}.")
    elif r:
        lineas.append(f"{plural(r['pedidos'], 'pedido hecho', 'pedidos hechos')} por las vicepresidencias a {chat}, con "
                      "el mismo código, catálogo y modelo de la página en vivo, sin pasar por ella. Todo quedó en "
                      f"{r['archivo']}.")
    leidos = [f for v in acta["vps"] for f in v["leidos"]]
    medios = {f["medio"] for f in leidos}
    if leidos:
        lineas.append(f"{plural(len(leidos), 'artículo', 'artículos')} de {plural(len(medios), 'medio', 'medios')}, "
                      "abiertos en su sitio original y solo si su robots.txt lo permite.")
    titulares = sum(len(v.get("titulares") or []) for v in acta["vps"])
    if titulares:
        lineas.append(f"{plural(titulares, 'titular que no se pudo abrir', 'titulares que no se pudieron abrir')}: "
                      "se mostraron sin texto y no se pueden citar.")
    if lecturas.get("github"):
        lineas.append("La ficha pública del repositorio en GitHub.")
    return lineas


def texto_revision(r):
    v = r["veredicto"]
    if v == "sin reparos":
        return "sin reparos."
    if v == "con condiciones":
        return f"con condiciones: {con_punto(md_seguro(r['condicion'] or r['riesgo']))}"
    if v == "bloquear":
        return f"bloqueada: {con_punto(md_seguro(r['riesgo']))}"
    if v == "propia":
        return "es la propuesta de Gobernanza; nadie más la revisa."
    return "no la revisó en esta sesión."


def cuerpo_issue(acta, url_acta):
    corto, chat, _ = nombres(acta)
    fecha = date.fromisoformat(acta["fecha"])
    enlace = f" [Ver el acta completa]({url_acta})" if url_acta else ""
    l = [f"**Acta n.º {acta['numero']}, {fecha_larga(fecha, con_dia=True)}.**{enlace}", "",
         "Marca **Aprobar** o **Descartar** en cada propuesta. Para dejar una nota, comenta `P-0000: tu nota` "
         "(también sirve `P-0000: aprobar, tu nota`). La próxima sesión lee tus marcas y tus notas, y la mesa "
         "aprende de ellas. Si marcas una casilla, manda la casilla.", ""]
    decidibles = [p for p in acta["propuestas"] if p["estado"] == "pendiente"]
    hoy = en_orden(acta)
    otras = sorted((p for p in decidibles if p["id"] not in acta["para_hoy"]), key=lambda p: -p["ice"]["total"])
    for titulo, grupo in (("Para decidir hoy", hoy), ("Otras propuestas", otras)):
        if not grupo:
            continue
        l += [f"## {titulo}", ""]
        for p in grupo:
            l += [f"### {p['id']}: {md_seguro(p['titulo'])}",
                  f"> {p['vp_nombre']}. Tema: {p['tema_nombre']}. ICE {p['ice']['total']} de 125. "
                  f"Respaldo: {texto_respaldo(p, corto, chat)}.",
                  f"> {md_seguro(p['propuesta'])}"]
            if p.get("dinero"):
                l.append(f"> Dinero: {md_seguro(p['dinero'])}")
            if p["revision"]["veredicto"] == "con condiciones":
                l.append(f"> Gobernanza pide: {con_punto(md_seguro(p['revision']['condicion'] or p['revision']['riesgo']))}")
            if p.get("parecida_a"):
                l.append(f"> Ojo: se parece a {p['parecida_a']['id']}.")
            l += ["", "- [ ] Aprobar", "- [ ] Descartar", ""]
    bloqueadas = [p for p in acta["propuestas"] if p["estado"] == "bloqueada"]
    if bloqueadas:
        l += ["## Bloqueadas por Gobernanza (no se deciden)", ""]
        l += [f"> {p['id']}: {md_seguro(p['titulo'])}. Motivo: {con_punto(md_seguro(p['revision']['riesgo']))}"
              for p in bloqueadas]
        l.append("")
    return "\n".join(l)


# ------------------------------------------------------------------ La mesa vista desde arriba

ICONOS = {
    "monetizacion": '<text x="0" y="8.5" text-anchor="middle" font-size="24" font-weight="600" fill="#fff" '
                    'font-family="Archivo, Arial, sans-serif">$</text>',
    "producto": '<path d="M-9 -3 H9 L10.5 12 H-10.5 Z M-4.5 -3 V-6 a4.5 4.5 0 0 1 9 0 V-3" fill="none" '
                'stroke="#fff" stroke-width="2.4" stroke-linejoin="round"/>',
    "tecnologia": '<path d="M-6 -7 L-13 0 L-6 7 M6 -7 L13 0 L6 7 M2.5 -10 L-2.5 10" fill="none" stroke="#fff" '
                  'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>',
    "gobernanza": '<path d="M0 -12 L10 -8 V0 C10 7 5.5 11 0 13 C-5.5 11 -10 7 -10 0 V-8 Z" fill="none" '
                  'stroke="#fff" stroke-width="2.4" stroke-linejoin="round"/>',
    "marketing": '<path d="M-11 -4 H-5 L8 -11 V11 L-5 4 H-11 Z M-6 4 L-3.5 11" fill="none" stroke="#fff" '
                 'stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>',
    "director": '<path d="M-8 -6 H8 M-8 0 H8 M-8 6 H3" fill="none" stroke="#fff" stroke-width="2.4" '
                'stroke-linecap="round"/>',
}


def mesa_svg(sillas, base, logo, nombre="el producto"):
    """La mesa vista desde arriba: el director a la cabecera, las cinco vicepresidencias alrededor y el producto
    asesorado en el centro. 'sillas' es {vp_id: (tema del día o None, presente)}."""
    ancho, alto, cx, cy, w, h = 660, 640, 330, 322, 236, 404
    lado, fila = w / 2 + 42, 96
    puestos = {  # (silla x, silla y, hoja x, hoja y, giro de la hoja, dónde va el nombre)
        "director": (cx, cy - h / 2 - 42, cx, cy - h / 2 + 36, 180, "arriba"),
        "monetizacion": (cx + lado, cy - fila, cx + w / 2 - 36, cy - fila, 270, "derecha"),
        "producto": (cx + lado, cy + fila, cx + w / 2 - 36, cy + fila, 270, "derecha"),
        "tecnologia": (cx, cy + h / 2 + 42, cx, cy + h / 2 - 36, 0, "abajo"),
        "gobernanza": (cx - lado, cy + fila, cx - w / 2 + 36, cy + fila, 90, "izquierda"),
        "marketing": (cx - lado, cy - fila, cx - w / 2 + 36, cy - fila, 90, "izquierda"),
    }
    partes = [f'<svg viewBox="0 0 {ancho} {alto}" role="img" aria-labelledby="mesa-titulo">',
              '<title id="mesa-titulo">La mesa vista desde arriba: el director en código a la cabecera y las cinco '
              f'vicepresidencias alrededor, con {e(nombre)} en el centro.</title>',
              '<defs><filter id="sombra" x="-20%" y="-20%" width="140%" height="140%">'
              '<feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#2b1a10" flood-opacity=".28"/></filter></defs>',
              f'<rect x="{cx - w / 2 - 3}" y="{cy - h / 2 + 5}" width="{w + 6}" height="{h + 4}" rx="{w / 2 - 12}" '
              'fill="#2b1a10" opacity=".14"/>',
              f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" rx="{w / 2 - 14}" fill="#6e4b36"/>',
              f'<rect x="{cx - w / 2 + 14}" y="{cy - h / 2 + 14}" width="{w - 28}" height="{h - 28}" rx="{w / 2 - 28}" '
              'fill="none" stroke="#8a644b" stroke-width="2"/>']
    for clave, (sx, sy, hx, hy, giro, donde) in puestos.items():
        if clave == "director":
            color, nombre, detalle, presente = "#1b2a41", "Director en código", "Ordena, verifica y puntúa", True
        else:
            vp = POR_ID[clave]
            tema, presente = sillas.get(clave, (None, True))
            color, nombre = vp["color"], vp["corto"]
            detalle = f"{vp['nombre']}. Tema de hoy: {tema}" if tema else vp["nombre"]
        if presente:
            partes.append(f'<g transform="translate({hx:.1f} {hy:.1f}) rotate({giro})">'
                          '<rect x="-17" y="-12" width="34" height="24" rx="2" fill="#fbfbfa"/>'
                          f'<rect x="-11" y="-6" width="22" height="3.5" rx="1.5" fill="{color}"/>'
                          '<rect x="-11" y="1" width="15" height="2.5" rx="1" fill="#c9ced6"/></g>')
        partes.append(f'<g transform="translate({sx:.1f} {sy:.1f})"><title>{e(detalle)}</title>'
                      f'<circle r="27" fill="#fff"/><circle r="24" fill="{color}"'
                      f'{"" if presente else " opacity=.35"}/>{ICONOS[clave]}</g>')
        lx, ly, ancla = {"arriba": (sx, sy - 40, "middle"), "abajo": (sx, sy + 52, "middle"),
                         "derecha": (sx + 36, sy + 7, "start"), "izquierda": (sx - 36, sy + 7, "end")}[donde]
        tamano = 18 if clave == "director" else 20
        partes.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{ancla}" font-size="{tamano}" '
                      f'font-weight="600" fill="#1b2a41" font-family="Archivo, Arial, sans-serif">{e(nombre)}</text>')
    fw, fh = 184, 124
    partes.append(f'<g transform="translate({cx} {cy}) rotate(-3)" filter="url(#sombra)">'
                  f'<rect x="{-fw / 2}" y="{-fh / 2}" width="{fw}" height="{fh}" rx="3" fill="#fff"/>'
                  f'<image href="{e(base + logo)}" x="-78" y="-50" width="156" height="96" '
                  'preserveAspectRatio="xMidYMid meet"/></g>')
    partes.append("</svg>")
    return "".join(partes)


# ------------------------------------------------------------------ La página

ESTILO = """
:root{color-scheme:light;--papel:#fff;--tinta:#1b2a41;--texto:#2b3340;--suave:#5e6673;--linea:#d9dee5;
--fondo:#f3f5f8;--laton:#b08d57;--serif:"Bitter","Roboto Slab",Rockwell,Georgia,serif;
--sans:"Archivo","Helvetica Neue",Arial,sans-serif;--bien:#0aac23;--ojo:#c98500;--alto:#dc3c3d}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--papel);color:var(--texto);font:400 17px/1.55 var(--sans)}
a{color:var(--tinta);text-decoration-thickness:1px;text-underline-offset:3px}
a:focus-visible{outline:3px solid var(--laton);outline-offset:3px;border-radius:2px}
.envoltura{max-width:1120px;margin:0 auto;padding:0 24px}
.barra{border-bottom:1px solid var(--linea)}
.barra .envoltura{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:64px}
.marca{display:flex;align-items:center;gap:10px;font:700 21px/1 var(--serif);color:var(--tinta);text-decoration:none}
.marca img{width:26px;height:26px}
.barra nav{display:flex;gap:22px;font-size:15px}
.barra nav a{color:var(--suave);text-decoration:none}
.barra nav a:hover{color:var(--tinta);text-decoration:underline}
.portada{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,.95fr);gap:40px;align-items:center;padding:44px 0 36px}
.asesora{display:flex;align-items:center;gap:10px;margin:0 0 22px;color:var(--suave);font-size:15px}
.asesora img{width:96px;height:auto;display:block}
h1{font:700 clamp(40px,6vw,62px)/1.02 var(--serif);color:var(--tinta);margin:0;letter-spacing:-.02em}
.cuando{margin:10px 0 22px;color:var(--suave)}
h1+.resumen{margin-top:18px}
.resumen{font-size:19px;line-height:1.55;max-width:33em;margin:0 0 26px}
.acciones{display:flex;flex-wrap:wrap;align-items:center;gap:12px 22px;margin:0}
.boton{display:inline-block;background:var(--tinta);color:#fff;text-decoration:none;padding:12px 18px;border-radius:8px;font-weight:600}
.boton:hover{background:#2a3f61}
.mesa{margin:0}
.mesa svg{display:block;width:100%;height:auto;max-height:600px}
.mesa figcaption{color:var(--suave);font-size:15px;max-width:31em;margin:6px auto 0;text-align:center}
.seccion{padding:40px 0;border-top:1px solid var(--linea)}
h2{font:700 30px/1.15 var(--serif);color:var(--tinta);margin:0 0 8px;letter-spacing:-.01em}
.entrada{color:var(--suave);max-width:42em;margin:0 0 24px}
.punto{display:inline-block;flex:none;width:11px;height:11px;border-radius:50%;background:var(--vp)}
.para-hoy{list-style:none;margin:0;padding:0;counter-reset:puesto}
.para-hoy li{counter-increment:puesto;border-top:1px solid var(--linea)}
.para-hoy a{display:grid;grid-template-columns:40px minmax(0,1fr) auto;gap:4px 16px;align-items:baseline;padding:18px 4px;color:inherit;text-decoration:none}
.para-hoy a:hover .t{text-decoration:underline}
.para-hoy a::before{content:counter(puesto);grid-row:span 2;font:700 28px/1 var(--serif);color:var(--laton)}
.para-hoy .t{font:600 21px/1.3 var(--serif);color:var(--tinta)}
.para-hoy .quien{grid-column:2;display:flex;align-items:center;gap:8px;color:var(--suave);font-size:15px}
.para-hoy .ice{grid-column:3;grid-row:1/span 2;align-self:center;font-weight:600;color:var(--tinta);white-space:nowrap}
.propuesta{border-left:4px solid var(--vp);padding:2px 0 2px 24px;margin:0 0 44px;scroll-margin-top:20px}
.propuesta:last-of-type{margin-bottom:8px}
.quien{display:flex;align-items:center;gap:8px;color:var(--suave);font-size:15px;margin:0 0 6px}
.propuesta h3{font:700 26px/1.22 var(--serif);color:var(--tinta);margin:0 0 8px;max-width:30em}
.estado{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;font-size:15px;color:var(--suave);margin:0 0 18px}
.ficha{display:inline-block;padding:2px 10px;border-radius:999px;background:var(--fondo);color:var(--tinta);font-weight:600;font-size:14px}
.ficha.aprobada{background:#e3f4e6}.ficha.descartada{background:#eceef1}.ficha.bloqueada{background:#fbe5e5}
.cuerpo{display:grid;grid-template-columns:minmax(0,1.65fr) minmax(0,1fr);gap:36px}
dl{margin:0}
dt{font-weight:600;color:var(--tinta);margin-top:14px}
dt:first-child{margin-top:0}
dd{margin:2px 0 0;max-width:38em}
dd ul{margin:4px 0 0;padding-left:20px}
.lado{font-size:15px}
.lado h4{font:600 15px/1.3 var(--sans);color:var(--tinta);margin:20px 0 6px}
.ice-valor{font:700 38px/1 var(--serif);color:var(--tinta)}
.ice-de{color:var(--suave);margin-left:6px}
.ice-barra{height:8px;background:var(--fondo);border-radius:4px;margin:10px 0 8px;overflow:hidden}
.ice-barra span{display:block;height:100%;background:var(--vp);border-radius:0 4px 4px 0}
.porque{margin:0;color:var(--suave)}
.revision{display:flex;gap:8px;align-items:flex-start;margin:18px 0 0}
.revision svg{flex:none;width:18px;height:18px;margin-top:2px}
.fuentes{margin:0;padding-left:20px}
.fuentes li{margin:0 0 8px}
.fuentes span{display:block;color:var(--suave);font-size:14px}
.aviso{margin:14px 0 0;color:var(--suave);font-size:14px}
.ausente{color:var(--suave);margin:0 0 10px}
.paneles{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:30px 44px}
.panel h3{display:flex;align-items:center;gap:8px;font:600 18px/1.3 var(--sans);color:var(--tinta);margin:0 0 8px}
.temas{list-style:none;margin:0;padding:0}
.temas li{display:grid;grid-template-columns:minmax(0,1fr) 116px;gap:0 14px;align-items:center;padding:8px 0;border-bottom:1px solid var(--linea)}
.temas .nombre{font-size:15px;color:var(--texto)}
.temas .hoy{display:inline-block;margin-left:6px;padding:0 7px;border-radius:999px;background:var(--fondo);color:var(--tinta);font-size:12px;font-weight:600}
.temas .cuenta{grid-column:1/-1;color:var(--suave);font-size:13px}
.pista{position:relative;height:16px}
.pista::before{content:"";position:absolute;left:0;right:0;top:7px;height:2px;background:var(--linea)}
.pista .mitad{position:absolute;left:50%;top:2px;width:1px;height:12px;background:#aab2bd}
.pista .franja{position:absolute;top:4px;height:8px;border-radius:4px;background:var(--vp);opacity:.28}
.pista .centro{position:absolute;top:0;width:4px;height:16px;margin-left:-2px;border-radius:2px;background:var(--vp)}
.sub{font:600 18px/1.3 var(--sans);color:var(--tinta);margin:0 0 8px}
.decididas{margin:0 0 26px;padding-left:20px;max-width:52em}
.decididas li{margin:0 0 6px}
q{quotes:"«" "»"}
.evidencia{list-style:none;margin:10px 0 0;padding:0}
.evidencia li{display:flex;gap:8px;align-items:flex-start;margin:0 0 8px;font-size:15px;color:var(--suave)}
.evidencia svg{flex:none;width:18px;height:18px;margin-top:3px}
.evidencia q{font-style:italic;color:var(--texto)}
.evidencia a{color:var(--suave)}
.evidencia li.no q{text-decoration:line-through;text-decoration-color:#aab2bd}
.medidas{margin:0}
.medidas div{padding:8px 0;border-bottom:1px solid var(--linea)}
.medidas dt{margin:0;font-weight:500;color:var(--suave);font-size:14px}
.medidas dd{margin:2px 0 0;font-size:15px;color:var(--texto);max-width:none}
.ficha.sin{background:#fdf1dc}
.casos-titulo{font:600 15px/1.3 var(--sans);color:var(--tinta);margin:16px 0 6px}
.casos{list-style:none;margin:0;padding:0}
.casos li{padding:8px 0;border-bottom:1px solid var(--linea);font-size:14px;scroll-margin-top:20px}
.casos li:target{background:#fff8e6}
.casos span{display:block}
.casos .caso{color:var(--suave);font-weight:600}
.casos .respondio{color:var(--suave)}
.sub{margin-top:18px}
.archivo{list-style:none;margin:0;padding:0;columns:2 320px}
.archivo li{padding:6px 0;break-inside:avoid}
.archivo span{color:var(--suave)}
.vps{margin-top:18px;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:26px 40px}
.vps h3{display:flex;align-items:center;gap:8px;font:600 18px/1.3 var(--sans);color:var(--tinta);margin:0 0 4px}
.vps p{margin:0 0 6px}
.vps .metricas{color:var(--suave);font-size:15px}
.pie{border-top:1px solid var(--linea);padding:28px 0 44px;color:var(--suave);font-size:15px}
.pie p{max-width:52em;margin:0 0 8px}
@media (max-width:860px){
 .portada{grid-template-columns:1fr;gap:20px;padding-top:30px}
 .mesa svg{max-height:440px}
 .cuerpo{grid-template-columns:1fr;gap:4px}
 .propuesta{padding-left:16px}
 .lado{margin-top:18px}
 .barra nav{gap:14px}
}
@media (max-width:520px){
 .envoltura{padding:0 18px}
 .barra nav a.opcional{display:none}
 .para-hoy a{grid-template-columns:30px minmax(0,1fr)}
 .para-hoy .ice{grid-column:2;grid-row:auto;font-size:15px}
 h2{font-size:26px}
 .propuesta h3{font-size:23px}
}
@media print{.barra nav,.acciones{display:none}.propuesta{break-inside:avoid}}
"""

ICONO_REVISION = {
    "sin reparos": ('var(--bien)', '<path d="M4 10.5 L8 14.5 L16 5.5" fill="none" stroke="currentColor" '
                                   'stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'),
    "con condiciones": ('var(--ojo)', '<path d="M10 2.5 L18 17 H2 Z" fill="none" stroke="currentColor" '
                                      'stroke-width="2" stroke-linejoin="round"/><path d="M10 8 V11.5 M10 14.2 V14.4" '
                                      'stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>'),
    "bloquear": ('var(--alto)', '<circle cx="10" cy="10" r="7.5" fill="none" stroke="currentColor" stroke-width="2"/>'
                                '<path d="M5 15 L15 5" stroke="currentColor" stroke-width="2"/>'),
}


def bloque_revision(r):
    v = r["veredicto"]
    if v == "propia":
        return '<p class="revision">Es la propuesta de Gobernanza: nadie más la revisa.</p>'
    if v not in ICONO_REVISION:
        return '<p class="revision">Gobernanza no la revisó en esta sesión.</p>'
    color, icono = ICONO_REVISION[v]
    texto = {"sin reparos": "<strong>Gobernanza:</strong> sin reparos.",
             "con condiciones": f"<strong>Gobernanza:</strong> con condiciones. {e(con_punto(r['condicion'] or r['riesgo']))}",
             "bloquear": f"<strong>Bloqueada por Gobernanza.</strong> {e(con_punto(r['riesgo']))}"}[v]
    return (f'<p class="revision"><svg viewBox="0 0 20 20" style="color:{color}" aria-hidden="true">{icono}</svg>'
            f'<span>{texto}</span></p>')


def ficha_estado(p, estados, para_hoy):
    actual = estados.get(p["id"], {})
    estado = actual.get("estado", p["estado"])
    piezas = [f'<span>{e(p["id"])}</span>']
    if estado == "pendiente" and p["id"] in para_hoy:
        piezas.append('<span class="ficha">Para decidir hoy</span>')
    elif estado != "pendiente":
        cuando = ""
        if actual.get("decidida"):
            cuando = f" el {fecha_corta(date.fromisoformat(actual['decidida'][:10]))}"
        piezas.append(f'<span class="ficha {e(estado)}">{e(ESTADOS.get(estado, estado))}{e(cuando if estado in ("aprobada", "descartada") else "")}</span>')
    if actual.get("nota"):
        piezas.append(f'<span>Nota del dueño: «{e(actual["nota"])}»</span>')
    if p.get("parecida_a"):
        piezas.append(f'<span>Se parece a {e(p["parecida_a"]["id"])}</span>')
    if not p["respaldo"]:
        piezas.append('<span class="ficha sin">Sin respaldo verificable</span>')
    return f'<p class="estado">{"".join(piezas)}</p>'


ICONO_CITA = {
    True: '<svg viewBox="0 0 20 20" style="color:var(--bien)" aria-label="Comprobada"><path d="M4 10.5 L8 14.5 '
          'L16 5.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" '
          'stroke-linejoin="round"/></svg>',
    False: '<svg viewBox="0 0 20 20" style="color:var(--alto)" aria-label="No comprobada"><path d="M5 5 L15 15 '
           'M15 5 L5 15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
}
IDIOMAS = {"es": "en español", "en": "en inglés"}


def _cuando(fecha):
    return fecha_corta(date.fromisoformat(fecha)) if fecha else ""


def articulo(p, estados, para_hoy, fila, corto="el producto", chat="el producto"):
    vp = POR_ID[p["vp"]]
    riesgos = "".join(f"<li>{e(r)}</li>" for r in p["riesgos"])
    evidencia = "".join(
        f'<li class="{"si" if ev["verificada"] else "no"}">{ICONO_CITA[ev["verificada"]]}<span><q>{e(ev["cita"])}</q> '
        + (f'<a href="#{e(ev["fuente"])}">Su uso {e(de(chat))}, {e(ev["fuente"])}</a>.' if ev.get("tipo") == "uso" else
           f'<a href="{e(enlace_seguro(ev["enlace"]))}" rel="noopener nofollow">{e(ev["medio"])}</a>'
           f'{", " + e(_cuando(ev["fecha"])) if ev["fecha"] else ""}.')
        + (f'{"" if ev["verificada"] else " No aparece tal cual en su fuente, así que no cuenta."}</span></li>')
        for ev in p["evidencia"])
    leidos = (fila or {}).get("leidos") or []
    lista = "".join(
        f'<li><a href="{e(enlace_seguro(f["enlace"]))}" rel="noopener nofollow">{e(f["titulo"])}</a>'
        f'<span>{e(", ".join(x for x in (f["medio"], _cuando(f["fecha"]), IDIOMAS.get(f["idioma"], "")) if x))}</span></li>'
        for f in leidos)
    if lista:
        leyo = f'<h4>Artículos que leyó</h4><ol class="fuentes">{lista}</ol>'
    elif (fila or {}).get("titulares"):
        leyo = '<h4>Artículos que leyó</h4><p class="porque">Ninguno completo: solo encontró titulares que no se pudieron abrir.</p>'
    else:
        leyo = '<h4>Artículos que leyó</h4><p class="porque">No encontró artículos recientes sobre el tema.</p>'
    dato = (f'<h4>Cifra {e(de(corto))} que usó</h4><p class="porque">{e(texto_dato(p, corto))}</p>'
            if p["dato_interno"] else "")
    avisos = "".join(f'<p class="aviso">{e(a)}</p>' for a in p["avisos"])
    ancho = round(100 * p["ice"]["total"] / 125, 1)
    return f"""<article class="propuesta" id="{e(p['id'])}" style="--vp:{vp['color']}">
<p class="quien"><span class="punto" aria-hidden="true"></span>{e(vp['nombre'])}. Tema: {e(p['tema_nombre'])}</p>
<h3>{e(p['titulo'])}</h3>
{ficha_estado(p, estados, para_hoy)}
<div class="cuerpo">
<dl>
<dt>Lo que pasa afuera</dt><dd>{e(p['tendencia'])}{f'<ul class="evidencia">{evidencia}</ul>' if evidencia else ''}</dd>
<dt>El problema</dt><dd>{e(p['problema'])}</dd>
<dt>La propuesta</dt><dd>{e(p['propuesta'])}</dd>
{f"<dt>El dinero</dt><dd>{e(p['dinero'])}</dd>" if p.get('dinero') else ''}
<dt>Cómo probarla</dt><dd>{e(como_probarla(p))}</dd>
{f'<dt>Riesgos</dt><dd><ul>{riesgos}</ul></dd>' if riesgos else ''}
</dl>
<div class="lado">
<div><span class="ice-valor">{p['ice']['total']}</span><span class="ice-de">de 125 en ICE</span></div>
<div class="ice-barra" role="img" aria-label="ICE {p['ice']['total']} de 125"><span style="width:{ancho}%"></span></div>
<p class="porque">{e(p['ice']['explicacion'])}</p>
{bloque_revision(p['revision'])}
{leyo}
{dato}{avisos}
</div>
</div>
</article>"""


def panel_aprendizaje(vp_id, filas, tema_hoy):
    vp = POR_ID[vp_id]
    items = []
    for f in filas:
        nombre = nombre_tema(vp_id, f["tema"])
        partes = []
        if f["aprobadas"]:
            partes.append(f"{f['aprobadas']} {'aprobada' if f['aprobadas'] == 1 else 'aprobadas'}")
        if f["descartadas"]:
            partes.append(f"{f['descartadas']} {'descartada' if f['descartadas'] == 1 else 'descartadas'}")
        if f["bloqueadas"]:
            partes.append(f"{f['bloqueadas']} {'bloqueada' if f['bloqueadas'] == 1 else 'bloqueadas'}")
        centro = round(100 * f["centro"])
        cuenta = f"{centro} % ({', '.join(partes) if partes else 'sin decisiones todavía'})"
        detalle = (f"{nombre}: probabilidad estimada de aprobación {centro} %, con el 80 % del azar entre "
                   f"{round(100 * f['bajo'])} % y {round(100 * f['alto'])} %")
        hoy = '<span class="hoy">hoy</span>' if f["tema"] == tema_hoy else ""
        items.append(
            f'<li title="{e(detalle)}"><span class="nombre">{e(nombre)}{hoy}</span>'
            f'<span class="pista" aria-hidden="true"><span class="mitad"></span>'
            f'<span class="franja" style="left:{100 * f["bajo"]:.1f}%;width:{100 * (f["alto"] - f["bajo"]):.1f}%"></span>'
            f'<span class="centro" style="left:{100 * f["centro"]:.1f}%"></span></span>'
            f'<span class="cuenta">{e(cuenta)}</span></li>')
    return (f'<div class="panel" style="--vp:{vp["color"]}"><h3><span class="punto" aria-hidden="true"></span>'
            f'{e(vp["corto"])}</h3><ul class="temas">{"".join(items)}</ul></div>')


def seccion_uso(acta):
    _, chat, nueva = nombres(acta)
    uso_acta = acta.get("uso") or {}
    r = uso_acta.get("resumen")
    if not r:
        return f'<p class="entrada">En esta sesión las vicepresidencias no usaron {e(chat)}.</p>'
    quien = "El chat" if r.get("unidad") == "conversaciones" else mayuscula(chat)
    verbo = "Escribió" if r.get("unidad") == "conversaciones" else "Pidió"
    paneles = []
    for vp in VPS:
        datos = (uso_acta.get("por_vp") or {}).get(vp["id"]) or {}
        items = "".join(f"<div><dt>{e(m['etiqueta'])}</dt><dd>{e(m['valor'])}</dd></div>" for m in datos.get("lecturas", []))
        casos = "".join(
            f'<li id="{e(f["id"])}"><span class="caso">{e(f["id"])}, {e(f["clase"])}</span>'
            + "".join(f'<span class="dijo">{verbo}: «{e(t["pedido"])}»</span>'
                      f'<span class="respondio">{e(quien)}: «{e(una_linea(t["respuesta"] or "sin respuesta", 220))}»</span>'
                      for t in f["turnos"]) + "</li>"
            for f in datos.get("fuentes", [])[:6])
        paneles.append(f'<div class="panel" style="--vp:{vp["color"]}"><h3><span class="punto" aria-hidden="true">'
                       f'</span>{e(vp["corto"])}</h3><dl class="medidas">{items}</dl>'
                       + (f'<h4 class="casos-titulo">Conversaciones que vio</h4><ul class="casos">{casos}</ul>' if casos else "")
                       + "</div>")
    if r.get("unidad") == "conversaciones":
        entrada = (f'Antes de la reunión, las vicepresidencias tuvieron {numero(r["pedidos"])} conversaciones con '
                   f'{e(chat)} ({numero(r["por_vp"])} por cada una, si alcanza la cuota): cada una escribió las suyas '
                   'según su área, más las que le habían fallado en la sesión anterior. Las atendió el mismo código del '
                   'chat de WhatsApp, con la misma ficha de la IA y el mismo modelo, sin pasar por WhatsApp. ')
    else:
        entrada = (f'Antes de la reunión, las vicepresidencias le hicieron {numero(r["pedidos"])} pedidos a '
                   f'{e(chat)} ({numero(r["por_vp"])} por cada una, si alcanza la cuota): cada una escribió los suyos '
                   'según su área, más los que le habían fallado en la sesión anterior. Los atendió el mismo equipo de '
                   'agentes de la página en vivo, con el mismo catálogo y el mismo modelo, sin pasar por la página. ')
    return (f'<p class="entrada">{entrada}Todo quedó guardado en {e(r["archivo"])}.</p>'
            f'<div class="paneles">{"".join(paneles)}</div>')


def seccion_mediciones(acta):
    medidas = acta.get("mediciones") or {}
    comun = "".join(f'<p class="entrada">{e(m["etiqueta"])}: {e(con_punto(m["valor"]))}</p>'
                    for m in medidas.get("comun", []))
    paneles = []
    for vp in VPS:
        items = "".join(f"<div><dt>{e(m['etiqueta'])}</dt><dd>{e(m['valor'])}</dd></div>"
                        for m in medidas.get(vp["id"]) or [])
        paneles.append(f'<div class="panel" style="--vp:{vp["color"]}"><h3><span class="punto" aria-hidden="true">'
                       f'</span>{e(vp["corto"])}</h3><dl class="medidas">{items}</dl></div>')
    return comun + f'<div class="paneles">{"".join(paneles)}</div>'


def notas_director(acta):
    avisos = acta.get("avisos") or []
    if not avisos:
        return ""
    return ('<h3 class="sub">Notas del director</h3><ul class="decididas">'
            + "".join(f"<li>{e(a)}</li>" for a in avisos) + "</ul>")


def cabeza(titulo, descripcion, base):
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<link rel="icon" href="{base}marca/mesa.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600&family=Bitter:wght@600;700&display=swap">
<style>{ESTILO}</style>
</head>
<body>
<header class="barra"><div class="envoltura">
<a class="marca" href="{base}index.html"><img src="{base}marca/mesa.svg" alt="" width="26" height="26">Mesa ejecutiva</a>
<nav aria-label="Secciones"><a class="opcional" href="#aprendizaje">Cómo aprende</a><a href="#actas">Actas</a>
<a href="{{repo}}">Cómo funciona</a></nav>
</div></header>
<main class="envoltura">"""


def pie(producto):
    nombre = producto.get("nombre") or "el producto"
    corto = producto.get("corto") or nombre
    aviso = producto.get("aviso") or (f"{nombre} es otro proyecto del mismo portafolio y no está afiliado a Mercado "
                                      "Libre." if nombre == "PriceX" else "")
    texto_enlace = producto.get("enlace_texto") or f"Probar {nombre}"
    return f"""</main>
<footer class="pie"><div class="envoltura">
<p>Mesa ejecutiva es un proyecto de portafolio de Juan David Pachón Moya. Las propuestas las redacta Gemini a partir de
artículos recientes que la mesa lee y de los datos reales {e(de(corto))}; el código comprueba citas y cifras, calcula el
puntaje y lleva la memoria, y una persona decide. Nada de esto cambia {e(corto)} por sí solo.</p>
<p>{e(aviso)}
<a href="{e(enlace_seguro(producto.get('enlace')))}">{e(texto_enlace)}</a></p>
</div></footer>
</body>
</html>"""


def lista_actas(actas, base, actual=None):
    if not actas:
        return '<p class="entrada">Todavía no hay actas.</p>'
    filas = []
    for a in actas:
        fecha = fecha_larga(date.fromisoformat(a["fecha"]))
        marca = ", la que estás viendo" if a["clave"] == actual else ""
        filas.append(f'<li><a href="{base}actas/{e(a["clave"])}.html">Acta n.º {a["numero"]}</a> '
                     f'<span>del {e(fecha)}: {a["propuestas"]} propuestas{marca}</span></li>')
    return f'<ul class="archivo">{"".join(filas)}</ul>'


def pagina_acta(acta, estados, actas, base, repo):
    fecha = date.fromisoformat(acta["fecha"])
    producto = acta["producto"]
    corto, chat, nueva = nombres(acta)
    sillas = {v["vp"]: (v["tema_nombre"], v["estado"] == "presente") for v in acta["vps"]}
    hoy = en_orden(acta)
    lista_hoy = "".join(
        f'<li style="--vp:{POR_ID[p["vp"]]["color"]}"><a href="#{e(p["id"])}"><span class="t">{e(p["titulo"])}</span>'
        f'<span class="quien"><span class="punto" aria-hidden="true"></span>{e(p["vp_corto"])}, {e(p["tema_nombre"])}</span>'
        f'<span class="ice">ICE {p["ice"]["total"]}</span></a></li>' for p in hoy)
    orden = {vp["id"]: i for i, vp in enumerate(VPS)}
    filas = {v["vp"]: v for v in acta["vps"]}
    articulos = "".join(articulo(p, estados, acta["para_hoy"], filas.get(p["vp"]), corto, chat)
                        for p in sorted(acta["propuestas"], key=lambda p: orden[p["vp"]]))
    ausentes = "".join(f'<p class="ausente">La {e(POR_ID[v["vp"]]["nombre"])} no presentó propuesta en esta sesión: '
                       f'{e(v["motivo"])}</p>' for v in acta["vps"] if v["estado"] != "presente")
    decididas = acta.get("decisiones_previas") or []
    if decididas:
        items = "".join(f'<li><a href="{base}actas/{e(d["acta"])}.html#{e(d["id"])}">{e(d["id"])}</a> '
                        f'«{e(d["titulo"])}» ({e(d["vp_corto"])}): {e(ESTADOS.get(d["decision"], d["decision"]).lower())}'
                        f'{". Nota: «" + e(d["nota"]) + "»" if d.get("nota") else ""}</li>' for d in decididas)
        previas = f'<h3 class="sub">Lo que se decidió desde la sesión anterior</h3><ul class="decididas">{items}</ul>'
    else:
        previas = '<p class="entrada">No hubo decisiones nuevas desde la sesión anterior.</p>'
    temas_hoy = {v["vp"]: v["tema"] for v in acta["vps"]}
    paneles = "".join(panel_aprendizaje(vp["id"], acta["aprendizaje"][vp["id"]], temas_hoy.get(vp["id"]))
                      for vp in VPS if vp["id"] in acta["aprendizaje"])
    issue = acta.get("issue") or {}
    boton = (f'<a class="boton" href="{e(enlace_seguro(issue.get("url")))}">Decidir en GitHub</a>'
             if enlace_seguro(issue.get("url")) else "")
    cuerpo = f"""
<section class="portada">
<div>
<p class="asesora">Asesora a <img src="{base}{e(producto['logo'])}" alt="{e(producto['nombre'])}" width="96" height="59"></p>
<h1>Acta n.º {acta['numero']}</h1>
<p class="cuando">{e(fecha_larga(fecha, con_dia=True).capitalize())}, {e(acta['hora'])}</p>
<p class="resumen">{e(acta['resumen'])}</p>
<p class="acciones">{boton}<a href="#propuestas">Leer las propuestas</a></p>
</div>
<figure class="mesa">{mesa_svg(sillas, base, producto['logo'], producto['nombre'])}
<figcaption>Cada mañana, cinco vicepresidencias de IA leen artículos recientes de su área, miden el uso real {e(de(corto))} y le proponen una mejora{' que deje dinero' if nueva else ''}. Una persona decide, y la mesa aprende de sus decisiones.</figcaption>
</figure>
</section>
{f'<section class="seccion" id="para-hoy"><h2>Para decidir hoy</h2><p class="entrada">Las {len(hoy)} propuestas con mayor puntaje ICE que tienen respaldo verificable y que Gobernanza no bloqueó.</p><ol class="para-hoy">{lista_hoy}</ol></section>' if hoy else ''}
<section class="seccion" id="propuestas">
<h2>Propuestas de cada vicepresidencia</h2>
<p class="entrada">Cada una leyó artículos de los últimos 30 días sobre su tema y midió algo real {e(de(corto))} antes
de proponer. El código comprobó que cada cita esté tal cual en el artículo y que cada cifra {e(de(corto))} esté copiada
tal cual de su repositorio o de las mediciones del día, y Gobernanza revisó las otras cuatro.</p>
{ausentes}{articulos}
</section>
<section class="seccion" id="uso">
<h2>Lo que vio cada vicepresidencia usando {e(chat)}</h2>
{seccion_uso(acta)}
</section>
<section class="seccion" id="mediciones">
<h2>Lo que midió cada vicepresidencia</h2>
<p class="entrada">Antes de proponer, cada una midió algo real {e(de(corto))}: {'la hoja de inscritos del piloto (solo totales y porcentajes)' if nueva else 'el uso de la página en vivo (solo visitantes, nunca las pruebas)'},
su código y su ficha pública en GitHub. Si una fuente faltaba, la medición lo dice; ninguna cifra se rellena.</p>
{seccion_mediciones(acta)}
</section>
<section class="seccion" id="aprendizaje">
<h2>Lo que aprendió la mesa</h2>
<p class="entrada">Cada vicepresidencia elige su tema del día con muestreo de Thompson, un algoritmo de aprendizaje por
refuerzo: cada tema tiene una probabilidad estimada de que apruebes sus propuestas, que empieza en 50 % y se mueve con
cada decisión. La raya de color marca esa probabilidad, la franja muestra qué tan segura está la mesa y la marca gris
fina es el 50 %. Cada mañana se sortea un número para cada tema según su franja, y gana el más alto. Así la mesa insiste en lo que apruebas sin dejar de probar lo
poco explorado.</p>
{previas}
<div class="paneles">{paneles}</div>
</section>
<section class="seccion" id="como">
<h2>Cómo trabajó la mesa</h2>
<h3 class="sub">Lo que leyó en esta sesión</h3>
<ul class="decididas">{"".join(f"<li>{e(linea)}</li>" for linea in procedencia(acta))}</ul>
<h3 class="sub">Cómo se puntúa</h3>
<p class="entrada">ICE es impacto por confianza por facilidad, de 1 a 125. La vicepresidencia estima el impacto, de 1
a 5, y el código lo limita a 3 si la métrica no es de las suyas. La confianza empieza en 1 y suma un punto por cada
respaldo verificado: una cita que está tal cual en un artículo leído o en una conversación con {e(chat)}, una cifra
{e(de(corto))} copiada tal cual de su repositorio o de las mediciones, un experimento con meta numérica y la revisión de Gobernanza sin reparos. La facilidad sale del
esfuerzo: 5 si toma días, 3 si toma un par de semanas y 1 si toma más de un mes.</p>
{notas_director(acta)}
<p class="entrada">{e(texto_costo(acta))}</p>
</section>
<section class="seccion" id="actas">
<h2>Actas</h2>
{lista_actas(actas, base, acta['clave'])}
</section>
"""
    descripcion = f"Acta n.º {acta['numero']} de la mesa ejecutiva que asesora a {producto['nombre']}."
    return (cabeza(f"Acta n.º {acta['numero']} | Mesa ejecutiva", descripcion, base).replace("{repo}", e(repo))
            + cuerpo + pie(producto))


def pagina_vacia(producto, repo):
    sillas = {vp["id"]: (None, True) for vp in VPS}
    vps = "".join(f'<div style="--vp:{vp["color"]}"><h3><span class="punto" aria-hidden="true"></span>'
                  f'{e(vp["nombre"])}</h3><p>{e(vp["mision"])}</p><p class="metricas">Mide: '
                  f'{e("; ".join(vp["metricas"]).lower())}.</p></div>' for vp in VPS)
    cuerpo = f"""
<section class="portada">
<div>
<p class="asesora">Asesora a <img src="{e(producto['logo'])}" alt="{e(producto['nombre'])}" width="96" height="59"></p>
<h1>Mesa ejecutiva</h1>
<p class="resumen">Cada mañana, cinco vicepresidencias de IA leen artículos recientes de su área, miden el uso real de
{e(producto['nombre'])} y le proponen una mejora. Una persona aprueba o descarta cada propuesta, y la mesa aprende de
esas decisiones.</p>
<p class="resumen">Todavía no hay actas: la primera aparece aquí cuando la reunión corre por primera vez.</p>
<p class="acciones"><a class="boton" href="{e(repo)}">Ver cómo funciona</a></p>
</div>
<figure class="mesa">{mesa_svg(sillas, "", producto['logo'], producto['nombre'])}
<figcaption>La mesa vista desde arriba: el director en código a la cabecera y las cinco vicepresidencias alrededor.</figcaption>
</figure>
</section>
<section class="seccion" id="quienes">
<h2>Quién se sienta a la mesa</h2>
<div class="vps">{vps}</div>
</section>
<section class="seccion" id="actas"><h2>Actas</h2>{lista_actas([], "")}</section>
"""
    return (cabeza("Mesa ejecutiva", f"Cinco vicepresidencias de IA que asesoran a {producto['nombre']}.", "")
            .replace("{repo}", e(repo)).replace('<a class="opcional" href="#aprendizaje">Cómo aprende</a>', "")
            + cuerpo + pie(producto))


# ------------------------------------------------------------------ Escribir todo

def construir_sitio(raiz, producto, estados, repo):
    """Vuelve a generar todas las páginas a partir de los JSON de actas/, con el estado actual de cada propuesta."""
    sitio = raiz / "sitio"
    (sitio / "actas").mkdir(parents=True, exist_ok=True)
    (sitio / "marca").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(raiz / "marca" / "mesa.svg", sitio / "marca" / "mesa.svg")
    (sitio / ".nojekyll").write_text("", encoding="utf-8")
    actas = []
    for archivo in sorted((raiz / "actas").glob("*.json")):
        datos = json.loads(archivo.read_text(encoding="utf-8"))
        actas.append(datos)
    # Los logos del producto de hoy y de los que la mesa asesoró antes, para que las actas viejas se vean bien
    for logo in {producto.logo} | {(a.get("producto") or {}).get("logo") for a in actas}:
        if logo and (raiz / logo).is_file():
            (sitio / logo).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(raiz / logo, sitio / logo)
    actas.sort(key=lambda a: a["numero"], reverse=True)
    resumen = [{"clave": a["clave"], "numero": a["numero"], "fecha": a["fecha"], "propuestas": len(a["propuestas"])}
               for a in actas]
    for a in actas:
        (sitio / "actas" / f"{a['clave']}.html").write_text(pagina_acta(a, estados, resumen, "../", repo),
                                                           encoding="utf-8")
    ficha = producto.como_acta()
    indice = pagina_acta(actas[0], estados, resumen, "", repo) if actas else pagina_vacia(ficha, repo)
    (sitio / "index.html").write_text(indice, encoding="utf-8")
    return sitio
