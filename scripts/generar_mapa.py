"""Paso 3. Genera sitio/index.html, una sola página sin dependencias."""
import json
from pathlib import Path

import geopandas as gpd

from calcular_acceso import ESTANDARES, resumen

RAIZ = Path(__file__).resolve().parents[1]
# clave: botón, título, a qué se camina, cortes de color. El tercer corte es siempre el estándar.
VISTAS = {
    "salud": ("Consultorios", "Una de cada cuatro personas vive a más de 1,5 km de un consultorio",
              "el CESFAM o CECOSF más cercano", (500, 1000, 1500, 2000, 3000)),
    "plaza": ("Plazas", "Una de cada cuatro personas vive a más de 400 m de una plaza",
              "la plaza o parque público más cercano", (150, 300, 400, 600, 1000)),
    "basica": ("Colegios", "Una de cada ocho personas vive a más de 1 km de un colegio con básica",
               "el colegio con enseñanza básica más cercano", (300, 600, 1000, 1500, 2000)),
    "inicial": ("Jardines", "Más de cuatro de cada diez personas viven a más de 400 m de un jardín",
                "el jardín o colegio con educación parvularia más cercano", (150, 300, 400, 600, 1000)),
}
DATO = {"salud": "s", "plaza": "z", "basica": "b", "inicial": "j"}  # data-i y data-p son código y personas
PAGINA = "https://neyemc.github.io/mapa-acceso-servicios/"
DESCRIPCION = "Cuánto hay que caminar desde cada manzana hasta un consultorio, una plaza, un colegio y un jardín."
CUMPLE = ("ninguno", "1", "2", "3", "los cuatro")
COLOR_CUMPLE = (5, 4, 3, 1, 0)        # posición en la escala de colores
A_LA_IZQUIERDA = ("Videla", "Tortuga")  # etiquetas que chocarían con otra
SIN_DATO = '<span><i style="background:var(--n)"></i>sin población informada</span>'


def miles(n: float) -> str:
    return f"{round(n):,}".replace(",", ".")


def main() -> None:
    fuentes = RAIZ / "fuentes"
    m = gpd.read_parquet(fuentes / "acceso.parquet")
    plazas = gpd.read_parquet(fuentes / "plazas.parquet")
    x0, y0, x1, y1 = m.total_bounds
    ancho = (x1 - x0) / 5

    def punto(x, y):
        return round((x - x0) / 5, 1), round((y1 - y) / 5, 1)

    def trazo(g):
        anillos = [a for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon"
                   for a in (p.exterior, *p.interiors)]
        return "".join("M" + "L".join("%s %s" % punto(*q[:2]) for q in list(a.coords)[:-1]) + "Z" for a in anillos)

    def clases(r):
        if r.personas == 0:
            return "z s"
        tramo = {k: sum(getattr(r, f"{k}_m") > c for c in v[3]) for k, v in VISTAS.items()}
        return f"z u{COLOR_CUMPLE[r.cumple]} " + " ".join(f"{k[0]}{t}" for k, t in tramo.items())

    # Primero las grandes, para que nunca tapen a las chicas.
    dibujo = m.assign(geometry=m.simplify(1.5), area=m.area).sort_values("area", ascending=False)
    manzanas = "".join(
        f'<path class="{clases(r)}" d="{trazo(r.geometry)}" data-i="{r.id}" data-p="{int(r.personas)}" data-u="{r.cumple}"'
        + "".join(f' data-{DATO[k]}="{int(round(getattr(r, k + "_m"), -1))}"' for k in VISTAS) + "/>"
        for r in dibujo.itertuples())
    verdes = "".join(f'<path d="{trazo(g)}"/>' for g in plazas.simplify(1))

    def marcas(clave):
        s = gpd.read_parquet(fuentes / f"{clave}.puntos.parquet").cx[x0:x1, y0:y1]
        html = ""
        for r in s.itertuples():
            x, y = punto(r.geometry.x, r.geometry.y)
            if clave == "salud":
                dx, ancla = (-13, "end") if any(t in r.nombre for t in A_LA_IZQUIERDA) else (13, "start")
                dentro = (f'<circle r="9"/><path d="M-5 0H5M0 -5V5"/>'
                          f'<text x="{dx}" y="5" text-anchor="{ancla}">{r.nombre}</text>')
            else:
                dentro = '<circle r="4"/>'
            html += f'<g transform="translate({x} {y})"><g class="e">{dentro}</g></g>'
        return f'<g class="v {clave} c">{html}</g>'

    def caja(comuna, abajo=None):
        a, b, c, d = m[(m["comuna"] == comuna) & (m["personas"] > 0)].total_bounds
        return [*map(float, punto(a, d)), float(punto(c, d)[0]), float(abajo or punto(c, b)[1])]

    # Las caletas del sur quedan muy lejos: no entran en el encuadre inicial.
    cajas = {"iq": caja("Iquique", 2250), "ah": caja("Alto Hospicio"), "to": [0, 0, float(ancho), 2900]}

    comunas = {n: m[m["comuna"] == n] for n in ("Alto Hospicio", "Iquique")}
    pct = {n: 100 * g.groupby("cumple")["personas"].sum() / g["personas"].sum() for n, g in (*comunas.items(), ("Ambas", m))}
    textos = (f'<div class="v resumen"><h1>En Iquique, el {pct["Iquique"][4]:.0f} % vive cerca de los cuatro servicios básicos; '
              f'en Alto Hospicio, el {pct["Alto Hospicio"][4]:.0f} %</h1><p class="m">Cuántos de cuatro servicios básicos quedan a la distancia '
              f'recomendada, caminando por las calles: consultorio (1.500 m), plaza (400 m), colegio con básica (1.000 m) y '
              f'jardín o parvularia (400 m).</p><div class="leg"><b>Estándares que cumple</b>'
              + "".join(f'<span><i style="background:var(--d{c})"></i>{t}</span>' for t, c in zip(CUMPLE, COLOR_CUMPLE))
              + f"{SIN_DATO}</div></div>")
    for k, (_, titulo, destino, cortes) in VISTAS.items():
        t = resumen(m, f"{k}_m", ESTANDARES[k])
        c = {n: resumen(g, f"{k}_m", ESTANDARES[k])["pct"] for n, g in comunas.items()}
        tramos = [f"hasta {cortes[0]} m", *(f"{miles(a)}–{miles(b)}" for a, b in zip(cortes, cortes[1:])),
                  f"más de {miles(cortes[-1])}"]
        aviso = (" <b>Los jardines de Junji e Integra son de 2021</b> y pueden haber cambiado." if k == "inicial" else "")
        punto_o_plaza = {"plaza": '<span><i style="background:var(--v)"></i>plaza o parque</span>',
                         "basica": '<span><i class="pt"></i>colegio</span>',
                         "inicial": '<span><i class="pt"></i>jardín o colegio</span>'}.get(k, "")
        textos += (f'<div class="v {k}"><h1>{titulo} en Iquique y Alto Hospicio</h1><p class="m">Son unas '
                   f'{miles(t["lejos"] / 1000)} mil personas: {c["Alto Hospicio"]:.0f} % en Alto Hospicio y '
                   f'{c["Iquique"]:.0f} % en Iquique. Distancia caminando por las calles hasta {destino}. El estándar de '
                   f'referencia es {miles(ESTANDARES[k])} m.{aviso}</p><div class="leg">'
                   + "".join(f'<span><i style="background:var(--d{i})"></i>{x}</span>' for i, x in enumerate(tramos))
                   + f"{SIN_DATO}{punto_o_plaza}</div></div>")
    filas = "".join(f"<tr><td>{t.capitalize()}</td>" + "".join(f"<td>{pct[n].get(i, 0):.0f} %</td>" for n in pct) + "</tr>"
                    for i, t in enumerate(CUMPLE))
    lejos = "".join(
        f"<tr><td>{v[0]} ({miles(ESTANDARES[k])} m)</td>"
        + "".join(f'<td>{resumen(g, k + "_m", ESTANDARES[k])["pct"]:.0f} %</td>' for g in (*comunas.values(), m)) + "</tr>"
        for k, v in VISTAS.items())
    cabeza = "<th>Alto Hospicio</th><th>Iquique</th><th>Ambas</th></tr>"
    botones = '<button data-m="resumen" aria-pressed="true">Resumen</button>' + "".join(
        f'<button data-m="{k}" aria-pressed="false">{v[0]}</button>' for k, v in VISTAS.items())
    colores = "".join(f".resumen .u{i}," + ",".join(f".{k} .{k[0]}{i}" for k in VISTAS) + f"{{fill:var(--d{i})}}" for i in range(6))
    mostrar = ",".join(f"main.{k} .v.{k}" for k in ("resumen", *VISTAS)) + "{display:block}" + ",".join(
        f"main.{k} g.v.{k}" for k in VISTAS) + "{display:inline}"

    html = f'''<!DOCTYPE html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Acceso a servicios básicos: Iquique y Alto Hospicio</title><meta name="description" content="{DESCRIPCION}"><meta property="og:type" content="website"><meta property="og:title" content="Acceso a servicios básicos: Iquique y Alto Hospicio"><meta property="og:description" content="{DESCRIPCION}"><meta property="og:url" content="{PAGINA}"><meta property="og:image" content="{PAGINA}vista.png"><meta name="twitter:card" content="summary_large_image"><style>
:root{{color-scheme:light dark;--s:#fff;--i:#191919;--m:#666;--l:#d5d5d5;--n:#ececec;--v:#1c7a3a;--d0:#1f66b8;--d1:#5f9fe0;--d2:#b5d4f4;--d3:#fbc99a;--d4:#e8772e;--d5:#9c3208}}
@media(prefers-color-scheme:dark){{:root{{--s:#191919;--i:#efefef;--m:#9c9c9c;--l:#444;--n:#2b2b2b;--v:#5fd183;--d0:#8cc0f7;--d1:#4a8fd8;--d2:#234f7d;--d3:#7a4218;--d4:#d9691f;--d5:#ffb27a}}}}
body{{margin:0;background:var(--s);color:var(--i);font:16px/1.5 system-ui,sans-serif}}main{{max-width:860px;margin:auto;padding:24px 16px}}h1{{font-size:24px;line-height:1.25;margin:12px 0 6px}}h2{{font-size:18px;margin:24px 0 8px}}p{{margin:0 0 14px}}a{{color:inherit}}.m{{color:var(--m);font-size:14px}}
svg{{width:100%;height:76vh;display:block;cursor:grab;touch-action:none;border:1px solid var(--l);border-radius:6px}}.z{{stroke:var(--s);stroke-width:.5;vector-effect:non-scaling-stroke}}.z:hover{{stroke:var(--i);stroke-width:2.5}}main .z.s{{fill:var(--n)}}{colores}
.v{{display:none}}{mostrar}g.plaza{{fill:var(--v);stroke:var(--s);stroke-width:.5;pointer-events:none}}
.c{{pointer-events:none}}.c circle{{fill:var(--i);stroke:var(--s);stroke-width:1.5}}.c path{{stroke:var(--s);stroke-width:2.5}}text{{fill:var(--i);font-size:13px;font-weight:600;paint-order:stroke;stroke:var(--s);stroke-width:4px;stroke-linejoin:round}}
.leg{{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:14px;margin:0 0 10px}}.leg i{{display:inline-block;width:14px;height:14px;margin-right:6px;vertical-align:-2px;border-radius:3px}}.leg .pt{{width:9px;height:9px;border-radius:9px;background:var(--i);vertical-align:0}}
@media(max-width:600px){{svg{{height:62vh}}h1{{font-size:20px}}td,th{{padding-right:12px}}}}.ctl{{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px}}button{{font:inherit;font-size:14px;min-width:36px;height:36px;background:var(--s);color:var(--i);border:1px solid var(--l);border-radius:6px;cursor:pointer;padding:0 12px}}button[aria-pressed=true]{{background:var(--i);color:var(--s)}}
@media(max-width:600px){{.ctl{{gap:6px}}button{{padding:0 9px}}}}#t{{position:fixed;display:none;background:var(--s);border:1px solid var(--l);border-radius:6px;padding:8px 10px;font-size:14px;pointer-events:none;max-width:260px;white-space:pre-line}}table{{border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}}td,th{{text-align:left;padding:5px 20px 5px 0;border-bottom:1px solid var(--l)}}</style>
<main class="resumen"><div class="ctl">{botones}</div>
{textos}
<div class="ctl"><button data-v="iq">Iquique</button><button data-v="ah">Alto Hospicio</button><button data-v="to">Ambas</button><button id="mas" style="margin-left:auto" aria-label="Acercar">+</button><button id="men" aria-label="Alejar">−</button></div>
<svg viewBox="0 0 {ancho:.0f} {(y1 - y0) / 5:.0f}" role="img" aria-label="Mapa por manzana de la cercanía a los servicios básicos; las tablas de abajo resumen los datos"><g id="v">{manzanas}<g class="v plaza">{verdes}</g>{marcas("salud")}{marcas("basica")}{marcas("inicial")}</g></svg>
<h2>Personas según cuántos estándares cumple su manzana</h2><table><tr><th>Estándares</th>{cabeza}{filas}</table>
<h2>Personas que viven más lejos que el estándar</h2><table><tr><th>Servicio</th>{cabeza}{lejos}</table>
<h2>Cómo leerlo</h2><p class="m">Es una estimación. Se camina por las calles de OpenStreetMap, desde el centroide de cada manzana llevado a la calle más próxima. No considera pendientes, rejas, cruces peligrosos ni veredas. Quedan fuera las localidades rurales y las manzanas cuya población no aparece en los datos. Las manzanas grandes del borde ocupan mucho espacio, pero pueden tener poca gente.</p>
<p class="m"><b>Cerca no significa disponible.</b> No mide cupos, horarios, precios ni estado. Los porcentajes son sobre toda la población, no solo sobre quienes usan cada servicio. Los colegios y jardines incluyen a los particulares.</p>
<p class="m">Fuentes: INE, Censo 2024 y Catastro de Áreas Verdes 2024. Minsal (DEIS), directorio de establecimientos, vía chile-hub. Mineduc, directorio de establecimientos 2026 y educación parvularia 2021. Calles © colaboradores de <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> (ODbL), 27 de diciembre de 2026. Estándares propuestos por el CNDU. Procesamiento propio; ninguna institución respalda este proyecto. <a href="https://github.com/NeyemC/mapa-acceso-servicios">Código, datos y método</a>. Desarrollado por Neyem Cares, con apoyo de inteligencia artificial (Claude).</p></main><div id="t"></div>
<script>const $=i=>document.getElementById(i),t=$('t'),M=document.querySelector('main'),s=document.querySelector('svg'),v=$('v'),V=s.viewBox.baseVal,CJ={json.dumps(cajas)},N={{s:'Consultorio',z:'Plaza',b:'Colegio con básica',j:'Jardín'}};let k=1,x=0,y=0,d=null;
const pt=e=>{{const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(s.getScreenCTM().inverse());return[p.x,p.y]}};
function pinta(){{v.setAttribute('transform',`translate(${{x}} ${{y}}) scale(${{k}})`);const u=1/(k*s.getScreenCTM().a);document.querySelectorAll('.e').forEach(q=>q.setAttribute('transform','scale('+u+')'))}}
function zoom(f,p){{const n=Math.min(60,Math.max(.8,k*f));x=p[0]-(p[0]-x)*n/k;y=p[1]-(p[1]-y)*n/k;k=n;pinta()}}
function ver(c){{const[a,b,e,f]=CJ[c],r=s.getBoundingClientRect(),m=s.getScreenCTM().a;k=.94*Math.min(r.width/m/(e-a),r.height/m/(f-b));x=V.width/2-k*(a+e)/2;y=V.height/2-k*(b+f)/2;pinta()}}
const c=()=>[V.width/2,V.height/2];$('mas').onclick=()=>zoom(1.6,c());$('men').onclick=()=>zoom(1/1.6,c());document.querySelectorAll('[data-v]').forEach(b=>b.onclick=()=>ver(b.dataset.v));
document.querySelectorAll('[data-m]').forEach(b=>b.onclick=()=>{{M.className=b.dataset.m;document.querySelectorAll('[data-m]').forEach(o=>o.setAttribute('aria-pressed',o==b))}});
s.addEventListener('wheel',e=>{{e.preventDefault();zoom(e.deltaY<0?1.25:.8,pt(e))}},{{passive:false}});const P=new Map();s.addEventListener('pointerdown',e=>{{P.set(e.pointerId,pt(e));d=[...pt(e),x,y];if(e.pointerType=='touch'&&P.size==1)info(e)}});for(const f of['pointerup','pointercancel'])addEventListener(f,e=>{{P.delete(e.pointerId);d=null}});
const n=q=>(+q).toLocaleString('es-CL');s.addEventListener('pointermove',e=>{{if(P.size==2&&P.has(e.pointerId)){{const o=[...P].find(a=>a[0]!=e.pointerId)[1],a=P.get(e.pointerId),b=pt(e),D=(u,w)=>Math.hypot(u[0]-w[0],u[1]-w[1])||1;zoom(D(b,o)/D(a,o),o);P.set(e.pointerId,b);t.style.display='none';return}}if(d&&P.size==1){{const p=pt(e);if(e.pointerType=='touch'&&Math.hypot(p[0]-d[0],p[1]-d[1])*s.getScreenCTM().a<6)return;x=d[2]+p[0]-d[0];y=d[3]+p[1]-d[1];pinta();t.style.display='none';return}}info(e)}});
function info(e){{const q=e.target.dataset;if(!q.i||!q.u){{t.style.display='none';return}}t.textContent=Object.keys(N).map(a=>N[a]+': '+n(q[a])+' m').join('\\n')+'\\n'+(q.p>0?n(q.p)+' personas · cumple '+q.u+' de 4':'Sin población informada')+'\\nManzana '+q.i;t.style.display='block';t.style.left=Math.min(e.clientX+14,innerWidth-t.offsetWidth-8)+'px';t.style.top=Math.min(e.clientY+14,innerHeight-t.offsetHeight-8)+'px'}}s.addEventListener('pointerleave',e=>{{if(e.pointerType!='touch')t.style.display='none'}});addEventListener('scroll',()=>t.style.display='none',{{passive:true}});addEventListener('resize',pinta);ver('to')</script></html>'''
    (RAIZ / "sitio").mkdir(exist_ok=True)
    (RAIZ / "sitio" / "index.html").write_text(html, encoding="utf-8")
    print(f"sitio/index.html {len(html) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
