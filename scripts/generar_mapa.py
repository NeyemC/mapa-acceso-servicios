"""Paso 3. Genera sitio/index.html, una sola página sin dependencias."""
import json
from pathlib import Path

import geopandas as gpd

from calcular_acceso import ESTANDAR_PLAZA, ESTANDAR_SALUD, resumen

RAIZ = Path(__file__).resolve().parents[1]
CORTES = {"salud_m": (500, 1000, 1500, 2000, 3000), "plaza_m": (150, 300, 400, 600, 1000)}
A_LA_IZQUIERDA = ("Videla", "Tortuga")  # etiquetas que chocarían con otra


def miles(n: float) -> str:
    return f"{round(n):,}".replace(",", ".")


def main() -> None:
    m = gpd.read_parquet(RAIZ / "fuentes" / "acceso.parquet")
    s = gpd.read_parquet(RAIZ / "fuentes" / "consultorios.parquet")
    v = gpd.read_parquet(RAIZ / "fuentes" / "verdes.parquet")
    x0, y0, x1, y1 = m.total_bounds
    ancho, alto = (x1 - x0) / 5, (y1 - y0) / 5

    def punto(x, y):
        return round((x - x0) / 5, 1), round((y1 - y) / 5, 1)

    def trazo(g):
        anillos = [a for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon"
                   for a in (p.exterior, *p.interiors)]
        return "".join("M" + "L".join("%s %s" % punto(*q) for q in list(a.coords)[:-1]) + "Z" for a in anillos)

    def clase(r):
        if r.personas == 0:
            return "hs ps"
        return " ".join(letra + str(sum(getattr(r, col) > c for c in CORTES[col]))
                        for letra, col in (("h", "salud_m"), ("p", "plaza_m")))

    def bajada(columna, estandar, servicio):
        t = resumen(m, columna, estandar)
        c = {n: resumen(g, columna, estandar)["pct"] for n, g in m.groupby("comuna")}
        return (f"Son unas {miles(t['lejos'] / 1000)} mil personas: {c['Alto Hospicio']:.0f} % en Alto Hospicio y "
                f"{c['Iquique']:.0f} % en Iquique. Distancia caminando por las calles hasta {servicio}. "
                f"El estándar de referencia es {miles(estandar)} m.")

    def leyenda(cortes):
        t = [f"hasta {cortes[0]} m", *(f"{miles(a)}–{miles(b)}" for a, b in zip(cortes, cortes[1:])),
             f"más de {miles(cortes[-1])}"]
        return "".join(f'<span><i style="background:var(--d{i})"></i>{x}</span>' for i, x in enumerate(t))

    dibujo = m.assign(geometry=m.simplify(1.5))
    manzanas = "".join(
        f'<path class="z {clase(r)}" d="{trazo(r.geometry)}" data-i="{r.id}" data-p="{int(r.personas)}"'
        f' data-d="{int(round(r.salud_m, -1))}" data-c="{r.consultorio}" data-q="{int(round(r.plaza_m, -1))}"/>' for r in dibujo.itertuples())
    plazas = "".join(f'<path d="{trazo(q)}"/>' for q in v.geometry)
    marcas = ""
    for r in s.itertuples():
        x, y = punto(r.geometry.x, r.geometry.y)
        dx, ancla = (-13, "end") if any(t in r.nombre for t in A_LA_IZQUIERDA) else (13, "start")
        marcas += (f'<g class="c" transform="translate({x} {y})"><g class="e"><circle r="9"/>'
                   f'<path d="M-5 0H5M0 -5V5"/><text x="{dx}" y="5" text-anchor="{ancla}">{r.nombre}</text></g></g>')

    def caja(comuna, abajo=None):
        a, b, c, d = m[(m["comuna"] == comuna) & (m["personas"] > 0)].total_bounds
        return [*map(float, punto(a, d)), float(punto(c, d)[0]), float(abajo or punto(c, b)[1])]

    # Las caletas del sur quedan muy lejos: no entran en el encuadre inicial.
    vistas = {"iq": caja("Iquique", 2250), "ah": caja("Alto Hospicio"), "to": [0, 0, float(ancho), 2900]}
    tabla = m.assign(lejos=m["personas"].where(m["salud_m"] > ESTANDAR_SALUD, 0)).groupby("consultorio")[["personas", "lejos"]].sum()
    filas = "".join(f"<tr><td>{n}</td><td>{miles(r.personas)}</td><td>{miles(r.lejos)}</td></tr>"
                    for n, r in tabla.sort_values("personas", ascending=False).iterrows())
    html = f'''<!DOCTYPE html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Acceso a consultorios: Iquique y Alto Hospicio</title><style>
:root{{color-scheme:light dark;--s:#fff;--i:#191919;--m:#666;--l:#d5d5d5;--n:#ececec;--v:#1c7a3a;--d0:#1f66b8;--d1:#5f9fe0;--d2:#b5d4f4;--d3:#fbc99a;--d4:#e8772e;--d5:#9c3208}}
@media(prefers-color-scheme:dark){{:root{{--s:#191919;--i:#efefef;--m:#9c9c9c;--l:#444;--n:#2b2b2b;--v:#5fd183;--d0:#8cc0f7;--d1:#4a8fd8;--d2:#234f7d;--d3:#7a4218;--d4:#d9691f;--d5:#ffb27a}}}}
body{{margin:0;background:var(--s);color:var(--i);font:16px/1.5 system-ui,sans-serif}}main{{max-width:860px;margin:auto;padding:24px 16px}}h1{{font-size:24px;line-height:1.25;margin:0 0 6px}}h2{{font-size:18px;margin:24px 0 8px}}p{{margin:0 0 14px}}.m{{color:var(--m);font-size:14px}}
svg{{width:100%;height:76vh;display:block;cursor:grab;touch-action:pan-y;border:1px solid var(--l);border-radius:6px}}.z{{stroke:var(--s);stroke-width:.5;vector-effect:non-scaling-stroke}}.z:hover{{stroke:var(--i);stroke-width:2.5}}{''.join(f'.salud .h{i},.plazas .p{i}{{fill:var(--d{i})}}' for i in range(6))}.hs{{fill:var(--n)}}.salud .q,.plazas .r{{display:none}}#pl{{fill:var(--v);stroke:var(--s);stroke-width:.5;vector-effect:non-scaling-stroke;pointer-events:none}}button[aria-pressed=true]{{background:var(--i);color:var(--s)}}
.c{{pointer-events:none}}.c circle{{fill:var(--i);stroke:var(--s);stroke-width:2}}.c path{{stroke:var(--s);stroke-width:2.5}}text{{fill:var(--i);font-size:13px;font-weight:600;paint-order:stroke;stroke:var(--s);stroke-width:4px;stroke-linejoin:round}}
.leg{{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:14px;margin:0 0 10px}}.leg i{{display:inline-block;width:14px;height:14px;margin-right:6px;vertical-align:-2px;border-radius:3px}}.ctl{{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px}}button{{font:inherit;font-size:14px;min-width:36px;height:36px;background:var(--s);color:var(--i);border:1px solid var(--l);border-radius:6px;cursor:pointer;padding:0 12px}}
#t{{position:fixed;display:none;background:var(--s);border:1px solid var(--l);border-radius:6px;padding:8px 10px;font-size:14px;pointer-events:none;max-width:260px}}table{{border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}}td,th{{text-align:left;padding:5px 20px 5px 0;border-bottom:1px solid var(--l)}}a{{color:inherit}}</style>
<main class="salud"><div class="ctl"><button data-m="salud" aria-pressed="true">Consultorios</button><button data-m="plazas" aria-pressed="false">Plazas y parques</button></div>
<div class="r"><h1>Una de cada cuatro personas vive a más de 1,5 km de un consultorio en Iquique y Alto Hospicio</h1><p class="m">{bajada("salud_m", ESTANDAR_SALUD, "el consultorio público más cercano")}</p><div class="leg">{leyenda(CORTES["salud_m"])}<span><i style="background:var(--n)"></i>sin población informada</span></div></div>
<div class="q"><h1>La mitad de las personas no tiene a 400 m una plaza que figure en OpenStreetMap</h1><p class="m">{bajada("plaza_m", ESTANDAR_PLAZA, "la plaza o parque más cercano")} <b>Resultado provisorio:</b> si una plaza no está dibujada en OpenStreetMap, aquí falta.</p><div class="leg">{leyenda(CORTES["plaza_m"])}<span><i style="background:var(--n)"></i>sin población informada</span><span><i style="background:var(--v)"></i>plaza o parque</span></div></div>
<div class="ctl"><button data-v="iq">Iquique</button><button data-v="ah">Alto Hospicio</button><button data-v="to">Ambas</button><button id="mas" style="margin-left:auto" aria-label="Acercar">+</button><button id="men" aria-label="Alejar">−</button></div>
<svg viewBox="0 0 {ancho:.0f} {alto:.0f}" role="img" aria-label="Mapa de distancia por manzana al consultorio o a la plaza más cercana"><g id="v">{manzanas}<g id="pl" class="q">{plazas}</g><g class="r">{marcas}</g></g></svg>
<div class="r"><h2>Cuál es el más cercano</h2><table><tr><th>Consultorio</th><th>Personas que lo tienen más cerca</th><th>A más de 1.500 m</th></tr>{filas}</table></div>
<h2>Cómo leerlo</h2><p class="m">Es una estimación. Se camina por las calles de OpenStreetMap, desde el centroide de cada manzana llevado a la calle más próxima. No considera pendientes, rejas, cruces peligrosos ni veredas. Quedan fuera las localidades rurales y las manzanas cuya población no aparece en los datos. Las manzanas grandes del borde ocupan mucho espacio, pero pueden tener poca gente.</p><p class="m"><b>Consultorios:</b> CESFAM y CECOSF; no hospitales, SAPU ni SAR. El más cercano puede no ser donde la persona está inscrita. <b>Plazas:</b> plazas, parques y juegos infantiles de 450 m² o más, sin medir su estado ni sus áreas verdes reales.</p><p class="m">Fuentes: INE, Censo 2024. Minsal (DEIS), directorio de establecimientos, vía chile-hub. Calles y plazas © colaboradores de <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> (ODbL), 27 de diciembre de 2026. Estándar propuesto por el CNDU. Procesamiento propio; ninguna institución respalda este proyecto. <a href="https://github.com/NeyemC/mapa-acceso-servicios">Código, datos y método</a>. Desarrollado por Neyem Cares, con apoyo de inteligencia artificial (Claude).</p></main><div id="t"></div>
<script>const $=i=>document.getElementById(i),t=$('t'),s=document.querySelector('svg'),v=$('v'),V=s.viewBox.baseVal,CJ={json.dumps(vistas)};let k=1,x=0,y=0,d=null;
const pt=e=>{{const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(s.getScreenCTM().inverse());return[p.x,p.y]}};
function pinta(){{v.setAttribute('transform',`translate(${{x}} ${{y}}) scale(${{k}})`);const u=1/(k*s.getScreenCTM().a);document.querySelectorAll('.e').forEach(q=>q.setAttribute('transform','scale('+u+')'))}}
function zoom(f,p){{const n=Math.min(60,Math.max(.8,k*f));x=p[0]-(p[0]-x)*n/k;y=p[1]-(p[1]-y)*n/k;k=n;pinta()}}
function ver(c){{const[a,b,e,f]=CJ[c],r=s.getBoundingClientRect(),m=s.getScreenCTM().a;k=.94*Math.min(r.width/m/(e-a),r.height/m/(f-b));x=V.width/2-k*(a+e)/2;y=V.height/2-k*(b+f)/2;pinta()}}
const c=()=>[V.width/2,V.height/2];$('mas').onclick=()=>zoom(1.6,c());$('men').onclick=()=>zoom(1/1.6,c());document.querySelectorAll('[data-m]').forEach(b=>b.onclick=()=>{{document.querySelector('main').className=b.dataset.m;document.querySelectorAll('[data-m]').forEach(o=>o.setAttribute('aria-pressed',o==b))}});document.querySelectorAll('[data-v]').forEach(b=>b.onclick=()=>ver(b.dataset.v));
s.addEventListener('wheel',e=>{{e.preventDefault();zoom(e.deltaY<0?1.25:.8,pt(e))}},{{passive:false}});s.addEventListener('pointerdown',e=>d=[...pt(e),x,y]);addEventListener('pointerup',()=>d=null);
s.addEventListener('pointermove',e=>{{if(d){{const p=pt(e);x=d[2]+p[0]-d[0];y=d[3]+p[1]-d[1];pinta();t.style.display='none';return}}const q=e.target.dataset;if(!q||!q.i){{t.style.display='none';return}}t.textContent='Unos '+(document.querySelector('main').className=='salud'?(+q.d).toLocaleString('es-CL')+' m a '+q.c:(+q.q).toLocaleString('es-CL')+' m a la plaza más cercana')+' · '+(q.p>0?(+q.p).toLocaleString('es-CL')+' personas':'sin población informada')+' · manzana '+q.i;t.style.display='block';t.style.left=Math.min(e.clientX+14,innerWidth-t.offsetWidth-8)+'px';t.style.top=e.clientY+14+'px'}});s.addEventListener('pointerleave',()=>t.style.display='none');addEventListener('resize',pinta);ver('to')</script></html>'''
    (RAIZ / "sitio").mkdir(exist_ok=True)
    (RAIZ / "sitio" / "index.html").write_text(html, encoding="utf-8")
    print(f"sitio/index.html {len(html) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
