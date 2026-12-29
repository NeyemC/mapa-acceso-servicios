import * as maplibregl from "./vendor/maplibre-gl.mjs";

/* s, z, b, j: nombres cortos de cada servicio en datos/manzanas.geojson (ver scripts/generar_mapa.py). */
const CAPAS = {
  resumen: { corto: "Cuántos quedan cerca", nota: "Cuántos de cuatro servicios quedan a la distancia recomendada, caminando por las calles: consultorio (1.500 m), plaza (400 m), colegio con básica (1.000 m) y jardín o parvularia (400 m)" },
  salud: { letra: "s", corto: "Consultorios", uno: "Consultorio", destino: "el CESFAM, CECOSF o posta rural más cercano" },
  plaza: { letra: "z", corto: "Plazas", uno: "Plaza o parque", destino: "la plaza o parque público más cercano" },
  basica: { letra: "b", corto: "Colegios", uno: "Colegio con básica", destino: "el colegio con enseñanza básica más cercano", punto: "Colegio" },
  inicial: { letra: "j", corto: "Jardines", uno: "Jardín o parvularia", destino: "el jardín o colegio con parvularia más cercano", punto: "Jardín o colegio", aviso: " Los jardines de Junji e Integra son los que tenían matrícula en 2025, más uno que Integra informa en 2026." },
};
const SERVICIOS = Object.keys(CAPAS).filter((k) => CAPAS[k].letra);
const COLOR_CUMPLE = [5, 4, 3, 1, 0]; // de ninguno a los cuatro, en la escala de colores
/* Nombres de calles: capa externa y opcional. Si falla, el mapa sigue funcionando. */
const CALLES = {
  url: "https://tiles.openfreemap.org/planet",
  letras: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf",
  niveles: [
    { id: "calles-menores", desde: 14.5, tam: 11, clases: ["minor", "residential", "unclassified", "living_street", "service"] },
    { id: "calles-medias", desde: 13.5, tam: 12, clases: ["secondary", "tertiary"] },
    { id: "calles-mayores", desde: 12, tam: 12.5, clases: ["motorway", "trunk", "primary"] },
  ],
};

const $ = (s) => document.querySelector(s);
const raiz = document.documentElement;
const nf = new Intl.NumberFormat("es-CL");
const pct = (v) => `${nf.format(Math.round(v))} %`;
const metros = (v) => `${nf.format(v)} m`;
const crear = (etiqueta, texto, clase) => {
  const e = document.createElement(etiqueta);
  if (texto != null) e.textContent = texto;
  if (clase) e.className = clase;
  return e;
};
const tinta = (nombre) => getComputedStyle(raiz).getPropertyValue(`--${nombre}`).trim();
const avisar = (texto, error = false) => {
  $("#nivel").textContent = texto;
  $("#nivel").hidden = !texto;
  $("#nivel").classList.toggle("error", error);
};

const params = new URLSearchParams(location.search);
let capa = params.get("capa") in CAPAS ? params.get("capa") : "resumen";
let datos, manzanas, porId, mapa, elegida = null;
const completo = () => raiz.classList.contains("completo");
const enUrl = (clave, valor) => {
  const u = new URL(location.href);
  if (valor) u.searchParams.set(clave, valor);
  else u.searchParams.delete(clave);
  history.replaceState(history.state, "", u);
};

/* --- Colores y leyenda --- */
const colorDe = (k) => {
  const tramo = k === "resumen"
    ? ["match", ["get", "u"], ...COLOR_CUMPLE.flatMap((c, i) => [i, tinta(`d${c}`)]), tinta("sin")]
    : ["match", ["get", `${CAPAS[k].letra}t`], ...[0, 1, 2, 3, 4, 5].flatMap((i) => [i, tinta(`d${i}`)]), tinta("sin")];
  return ["case", ["==", ["get", "p"], 0], tinta("sin"), tramo];
};

function pintarLeyenda() {
  const c = CAPAS[capa], lista = $("#ley-colores");
  $("#ley-titulo").textContent = datos.titulos[capa];
  lista.classList.toggle("cinco", capa === "resumen");
  $("#ley-plaza").hidden = capa !== "plaza";
  $("#ley-sin").textContent = capa === "plaza" ? "Sin población informada o sin dato de plazas" : "Sin población informada";
  $("#ley-punto").hidden = $("#ley-nombres").hidden = !c.punto;
  $("#ley-punto span").textContent = c.punto ?? "";
  let tramos;
  if (capa === "resumen") {
    $("#ley-nota").textContent = `${c.nota}.`;
    tramos = ["Ninguno", "1", "2", "3", "Los 4"].map((t, i) => [t, COLOR_CUMPLE[i]]);
  } else {
    const l = datos.lejos[capa], x = datos.cortes[capa], f = (n) => nf.format(n);
    $("#ley-nota").textContent = `Son unas ${f(Math.round(l.personas / 1000))} mil personas: ${pct(l.pct[0])} en Alto Hospicio y ${pct(l.pct[1])} en Iquique. Metros caminando hasta ${c.destino}. El estándar es ${metros(datos.estandares[capa])}: en azul se cumple y en naranjo, no.${c.aviso ?? ""}`;
    tramos = [`≤ ${f(x[0])}`, ...x.slice(1).map((n) => `≤ ${f(n)}`), `> ${f(x[4])}`].map((t, i) => [t, i]);
  }
  lista.replaceChildren(...tramos.map(([texto, i]) => {
    const li = crear("li"), muestra = crear("i");
    muestra.style.background = `var(--d${i})`;
    li.append(muestra, texto);
    return li;
  }));
}

function cambiarCapa(k) {
  capa = k;
  enUrl("capa", k);
  mapa.setPaintProperty("manzanas", "fill-color", colorDe(k));
  mapa.setLayoutProperty("plazas", "visibility", k === "plaza" ? "visible" : "none");
  mapa.setLayoutProperty("puntos", "visibility", CAPAS[k].punto ? "visible" : "none");
  if (CAPAS[k].punto) mapa.setFilter("puntos", ["==", ["get", "k"], CAPAS[k].letra]);
  mapa.fire("acomodar");
  pintarLeyenda();
  pintarFicha();
}

/* --- Ficha de una manzana --- */
/* Código INE: comuna (4 dígitos aquí, porque el INE omite el cero), distrito (2), área (1), zona (3), manzana (3). */
function identificar(p) {
  const n = (a, b) => Number(p.id.slice(a, b));
  const comuna = p.c === 1101 ? "Iquique" : "Alto Hospicio", localidad = Object.keys(datos.localidades)[p.o - 1];
  return { nombre: `Manzana ${n(10, 13)}`, comuna: localidad ? `${localidad}, comuna de ${comuna}` : comuna, lugar: `distrito ${n(4, 6)}, zona ${n(7, 10)}` };
}

/* En las localidades de la costa no hay dato de plazas: se cuentan tres servicios. */
const cuantos = (p) => (p.o ? 3 : 4);

function pintarFicha() {
  const ficha = $("#ficha");
  $("#panel").classList.toggle("con-ficha", !!elegida);
  if (!elegida) {
    ficha.replaceChildren(crear("p", "Toca una manzana para ver a qué distancia queda de cada servicio.", "ayuda"));
    return;
  }
  const p = elegida, quien = identificar(p);
  const cabeza = crear("div", null, "ficha-cabeza"), textos = crear("div"), cerrar = crear("button", "Cerrar", "cerrar");
  textos.append(crear("h2", quien.nombre), crear("p", `${quien.comuna}, ${quien.lugar}`));
  cerrar.type = "button";
  cerrar.onclick = () => elegir(null);
  cabeza.append(textos, cerrar);
  const codigo = crear("p", "Código INE ", "codigo"), copiar = crear("button", "Copiar", "enlace");
  copiar.type = "button";
  copiar.onclick = async () => {
    try {
      await navigator.clipboard.writeText(p.id);
      copiar.textContent = "Copiado";
    } catch {
      copiar.textContent = "Selecciónalo para copiarlo";
    }
  };
  codigo.append(crear("b", p.id), " ", copiar);
  ficha.replaceChildren(cabeza, codigo, crear("p", p.p ? `${nf.format(p.p)} ${p.p === 1 ? "persona" : "personas"}` : "Sin población informada", "conteo"));

  const cumple = crear("p", null, "cumple"), barra = crear("div", null, "puntos");
  cumple.append(crear("b", p.u), ` de ${cuantos(p)} servicios a la distancia recomendada`);
  for (let i = 0; i < cuantos(p); i++) {
    const t = crear("i");
    if (i < p.u) t.style.background = `var(--d${COLOR_CUMPLE[p.u]})`;
    barra.append(t);
  }
  barra.setAttribute("aria-hidden", "true");
  ficha.append(cumple, barra);
  if (p.r) ficha.append(crear("p", "No hay calles conectadas a pie cerca de aquí: las distancias se estimaron en línea recta.", "aviso"));

  const tabla = crear("table"), th = crear("thead"), tb = crear("tbody"), enc = crear("tr");
  enc.append(...["Servicio", "Distancia", "Estándar", ""].map((t) => crear("th", t)));
  th.append(enc);
  for (const k of SERVICIOS) {
    const { letra, uno } = CAPAS[k], tr = crear("tr", null, k === capa ? "activa" : ""), nombre = crear("th", uno);
    const cual = datos.nombres[p[`${letra}l`]], sinDato = p[letra] < 0, cerca = !sinDato && p[`${letra}t`] < 3;
    if (cual) nombre.append(crear("small", cual));
    const marca = crear("td", sinDato ? "" : cerca ? "✓" : "✕");
    if (!sinDato) marca.setAttribute("aria-label", cerca ? "Cumple" : "No cumple");
    marca.style.color = `var(--d${cerca ? 0 : 4})`;
    tr.append(nombre, crear("td", sinDato ? "Sin dato" : metros(p[letra])), crear("td", metros(datos.estandares[k])), marca);
    tb.append(tr);
  }
  tabla.append(th, tb);
  const osm = crear("a", "Ver las calles en OpenStreetMap", "osm");
  osm.href = `https://www.openstreetmap.org/?mlat=${p.y}&mlon=${p.x}#map=17/${p.y}/${p.x}`;
  osm.target = "_blank";
  osm.rel = "noopener";
  ficha.append(tabla, osm);
}

function elegir(p) {
  elegida = p;
  mapa.setFilter("elegida", ["==", ["get", "id"], p ? p.id : ""]);
  pintarFicha();
  if (p && completo()) $("#ficha").scrollIntoView({ block: "nearest" });
}

/* --- Pantalla completa --- */
let altura = 0;
function ponerModo(activo) {
  if (activo === completo()) return;
  if (activo) altura = scrollY;
  raiz.classList.toggle("completo", activo);
  enUrl("vista", activo ? "completa" : null);
  rotularBoton();
  mapa?.cooperativeGestures[activo ? "disable" : "enable"]();
  mapa?.resize();
  scrollTo(0, activo ? 0 : altura);
}
const rotularBoton = () => { $("#pantalla").textContent = completo() ? "Volver al informe" : "Pantalla completa"; };
function alternarPantalla() {
  const activar = !completo();
  ponerModo(activar);
  // El navegador puede no permitirlo (por ejemplo, en iPhone): el mapa igual ocupa toda la ventana.
  if (activar) raiz.requestFullscreen?.().catch(() => {});
  else if (document.fullscreenElement) document.exitFullscreen();
}

/* --- Buscador, tablas y ventanas --- */
function irA(nombre) {
  const v = nombre ? { ...datos.vistas, ...datos.localidades } : datos.vistas, b = new maplibregl.LngLatBounds();
  for (const n of nombre ? [nombre] : Object.keys(v)) b.extend(v[n]);
  mapa.fitBounds(b, { padding: { top: 56, bottom: 30, left: 20, right: 20 }, maxZoom: 16 });
}

function armarControles() {
  for (const [k, c] of Object.entries(CAPAS)) {
    const label = crear("label"), input = crear("input");
    Object.assign(input, { type: "radio", name: "capa", value: k, checked: k === capa, autocomplete: "off" });
    input.onchange = () => { cambiarCapa(k); if (completo()) label.scrollIntoView({ block: "nearest", inline: "center" }); };
    label.append(input, c.corto);
    $(c.letra ? "#capas-servicios" : "#capas-resumen").append(label);
  }
  $("#comuna").onchange = (e) => irA(e.target.value);
  const error = $("#codigo-error");
  $("#codigo").oninput = () => { error.textContent = ""; };
  $("#buscar").onsubmit = (e) => {
    e.preventDefault();
    const id = $("#codigo").value.replace(/[\s.·-]/g, "").replace(/^0+(?=\d)/, ""), p = porId.get(id);
    error.textContent = !id ? "Escribe un código." : p ? "" : "No encontré esa manzana en Iquique ni Alto Hospicio. El código tiene 13 dígitos.";
    if (!p) return;
    mapa.jumpTo({ center: [p.x, p.y], zoom: 16 });
    elegir(p);
  };

  const tabla = (id, encabezado, filas) => {
    const th = crear("thead"), tb = crear("tbody"), fila = crear("tr");
    fila.append(...encabezado.map((t) => crear("th", t)));
    th.append(fila);
    tb.append(...filas.map((f) => {
      const tr = crear("tr");
      tr.append(...f.map((t) => crear("td", t)));
      return tr;
    }));
    $(id).replaceChildren(th, tb);
  };
  tabla("#tabla-cumple", ["Estándares", ...datos.grupos], datos.cumple.map((v, i) => [["Ninguno", "1", "2", "3", "Los cuatro"][i], ...v.map((x, j) => (j === 3 && i === 4 ? "No aplica" : pct(x)))]));
  tabla("#tabla-lejos", ["Servicio", ...datos.grupos], SERVICIOS.map((k) => [`${CAPAS[k].corto} (${metros(datos.estandares[k])})`, ...datos.lejos[k].pct.map((x) => (x == null ? "Sin dato" : pct(x)))]));

  const abrir = (titulo, origen) => {
    $("#ventana-titulo").textContent = titulo;
    const copia = $(origen).cloneNode(true);
    copia.querySelectorAll("[id]").forEach((e) => e.removeAttribute("id"));
    $("#ventana .texto").replaceChildren(...copia.childNodes);
    $("#ventana").showModal();
  };
  $("#ver-tabla").onclick = () => abrir("Resultados", "#resultados");
  $("#ver-acerca").onclick = () => abrir("Fuentes y límites", "#notas");
}

/* --- Capas externas y etiquetas --- */
function armarCalles() {
  mapa.addSource("calles", { type: "vector", url: CALLES.url });
  for (const { id, desde, tam, clases } of CALLES.niveles) {
    mapa.addLayer({
      id, type: "symbol", source: "calles", "source-layer": "transportation_name", minzoom: desde,
      filter: ["in", ["get", "class"], ["literal", clases]],
      layout: {
        "symbol-placement": "line", "symbol-spacing": 320, "text-field": ["get", "name"],
        "text-font": ["Noto Sans Regular"], "text-size": ["interpolate", ["linear"], ["zoom"], desde, tam, 17, tam + 3],
      },
      paint: { "text-color": tinta("tinta"), "text-halo-color": tinta("papel"), "text-halo-width": 1.6 },
    });
  }
  mapa.on("sourcedata", (e) => { if (e.sourceId === "calles" && e.tile) $("#calles-estado").textContent = ""; });
  $("#con-calles").onchange = (e) => {
    for (const { id } of CALLES.niveles) mapa.setLayoutProperty(id, "visibility", e.target.checked ? "visible" : "none");
  };
}
const esDeCalles = (e) => e.sourceId === "calles" || /openfreemap/.test(`${e.error?.url} ${e.error?.message}`);

/* Nombres de los establecimientos. Se crean al abrir cada capa y se ocultan los que chocan con otro.
   Los consultorios son pocos y se ven siempre; los colegios y jardines, solo de cerca. */
const NOMBRES_DESDE = 13;
function armarNombres(servicios) {
  const grupos = {};
  const crearGrupo = (letra) => servicios.features.filter((f) => f.properties.k === letra).map((f) => {
    const el = crear("div", null, letra === "s" ? "centro" : "centro solo-nombre"), texto = crear("span", f.properties.nombre);
    el.append(crear("i"), texto);
    const lugar = f.geometry.coordinates;
    new maplibregl.Marker({ element: el, anchor: "left", offset: [letra === "s" ? -9 : 0, 0] }).setLngLat(lugar).addTo(mapa);
    return { el, texto, lugar, ancho: 0 };
  });
  const acomodar = () => {
    const actual = CAPAS[capa].letra, visibles = actual === "s" || mapa.getZoom() >= NOMBRES_DESDE;
    if ("sbj".includes(actual ?? "-") && visibles) grupos[actual] ??= crearGrupo(actual);
    for (const [letra, lista] of Object.entries(grupos)) {
      const mostrar = letra === actual && visibles;
      for (const { el } of lista) el.hidden = !mostrar;
    }
    if (!visibles || !grupos[actual]) return;
    const puestas = [];
    for (const n of grupos[actual]) n.ancho ||= n.texto.offsetWidth + 28;
    for (const { el, lugar, ancho: w } of grupos[actual]) {
      const { x, y } = mapa.project(lugar);
      const choca = puestas.some((p) => x < p.x + p.w && p.x < x + w && Math.abs(p.y - y) < 18);
      el.classList.toggle("oculta", choca);
      if (!choca) puestas.push({ x, y, w });
    }
  };
  for (const e of ["move", "resize", "acomodar"]) mapa.on(e, acomodar);
  document.fonts.ready.then(() => {
    for (const n of Object.values(grupos).flat()) n.ancho = 0;
    acomodar();
  });
}

/* --- Tema claro u oscuro --- */
const oscuro = () => raiz.dataset.tema === "oscuro";
function ponerTema(tema) {
  raiz.dataset.tema = tema;
  $("#tema").textContent = oscuro() ? "Tema claro" : "Tema oscuro";
  if (mapa?.getLayer("manzanas")) repintar();
}
function armarTema() {
  const guardado = () => { try { return localStorage.getItem("acceso-tema"); } catch { return null; } };
  ponerTema(raiz.dataset.tema);
  $("#tema").onclick = () => {
    ponerTema(oscuro() ? "claro" : "oscuro");
    try { localStorage.setItem("acceso-tema", raiz.dataset.tema); } catch { /* sin almacenamiento, dura lo que la visita */ }
  };
  // Mientras la persona no elija, sigue al equipo.
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", (e) => { if (!guardado()) ponerTema(e.matches ? "oscuro" : "claro"); });
}

function repintar() {
  const poner = (c, prop, color) => mapa.setPaintProperty(c, prop, tinta(color));
  poner("fondo", "background-color", "fondo-mapa");
  poner("tierra", "fill-color", "tierra");
  poner("comunas", "line-color", "tinta");
  poner("borde", "line-color", "papel");
  poner("elegida", "line-color", "tinta");
  poner("plazas", "fill-color", "verde");
  poner("puntos", "circle-color", "tinta");
  poner("puntos", "circle-stroke-color", "papel");
  for (const { id } of CALLES.niveles) if (mapa.getLayer(id)) { poner(id, "text-color", "tinta"); poner(id, "text-halo-color", "papel"); }
  mapa.setPaintProperty("manzanas", "fill-color", colorDe(capa));
}

async function iniciar() {
  armarTema();
  rotularBoton();
  $("#pantalla").onclick = alternarPantalla;
  document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement) ponerModo(false); });
  avisar("Cargando el mapa");
  const json = (n) => fetch(`datos/${n}`).then((r) => (r.ok ? r.json() : Promise.reject(new Error(`${n}: ${r.status}`))));
  let plazas, servicios, comunas;
  [datos, manzanas, plazas, servicios, comunas] = await Promise.all(
    ["resumen.json", "manzanas.geojson", "plazas.geojson", "servicios.geojson", "comunas.geojson"].map(json));
  porId = new Map(manzanas.features.map((f) => [f.properties.id, f.properties]));
  armarControles();
  pintarLeyenda();
  pintarFicha();

  const b = new maplibregl.LngLatBounds();
  for (const v of Object.values(datos.vistas)) b.extend(v);
  const visible = (si) => ({ visibility: si ? "visible" : "none" });
  mapa = new maplibregl.Map({
    container: "mapa", hash: "m", bounds: b, fitBoundsOptions: { padding: { top: 56, bottom: 30, left: 20, right: 20 } },
    minZoom: 9, maxZoom: 18, maxBounds: [[-70.9, -21.2], [-69.3, -19.6]],
    dragRotate: false, pitchWithRotate: false, touchPitch: false, attributionControl: false,
    cooperativeGestures: !completo(),
    style: {
      version: 8, glyphs: CALLES.letras,
      sources: {
        comunas: { type: "geojson", data: comunas },
        manzanas: { type: "geojson", data: manzanas, tolerance: 0.2 },
        plazas: { type: "geojson", data: plazas, tolerance: 0.2 },
        servicios: { type: "geojson", data: servicios },
      },
      layers: [
        { id: "fondo", type: "background", paint: { "background-color": tinta("fondo-mapa") } },
        { id: "tierra", type: "fill", source: "comunas", paint: { "fill-color": tinta("tierra"), "fill-antialias": false } },
        { id: "comunas", type: "line", source: "comunas", paint: { "line-color": tinta("tinta"), "line-width": 1, "line-opacity": 0.35 } },
        { id: "manzanas", type: "fill", source: "manzanas", paint: { "fill-color": colorDe(capa), "fill-antialias": false } },
        { id: "borde", type: "line", source: "manzanas", paint: { "line-color": tinta("papel"), "line-width": ["interpolate", ["linear"], ["zoom"], 11, 0.2, 15, 1] } },
        { id: "plazas", type: "fill", source: "plazas", layout: visible(capa === "plaza"), paint: { "fill-color": tinta("verde") } },
        { id: "elegida", type: "line", source: "manzanas", filter: ["==", ["get", "id"], ""], paint: { "line-color": tinta("tinta"), "line-width": 3 } },
        { id: "puntos", type: "circle", source: "servicios", filter: ["==", ["get", "k"], CAPAS[capa].letra ?? ""], layout: visible(CAPAS[capa].punto),
          paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 11, 3, 15, 6], "circle-color": tinta("tinta"), "circle-stroke-color": tinta("papel"), "circle-stroke-width": 1.5 } },
      ],
    },
    locale: {
      "NavigationControl.ZoomIn": "Acercar", "NavigationControl.ZoomOut": "Alejar", "Map.Title": "Mapa", "AttributionControl.ToggleAttribution": "Mostrar fuentes",
      "CooperativeGesturesHandler.WindowsHelpText": "Usa Ctrl y la rueda para acercarte, o abre la pantalla completa",
      "CooperativeGesturesHandler.MacHelpText": "Usa ⌘ y la rueda para acercarte, o abre la pantalla completa",
      "CooperativeGesturesHandler.MobileHelpText": "Usa dos dedos para mover el mapa, o abre la pantalla completa",
    },
  });
  mapa.touchZoomRotate.disableRotation();
  mapa.keyboard.disableRotation();
  mapa.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
  mapa.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-left");
  mapa.addControl(new maplibregl.AttributionControl({ compact: innerWidth < 760, customAttribution: "Fuente: INE, Minsal, Mineduc y OpenStreetMap. Procesamiento propio (CC BY-SA 4.0)" }), "bottom-right");
  window.mapaML = mapa; // para inspeccionarlo desde la consola
  mapa.on("error", (e) => {
    console.error(e.error);
    if (esDeCalles(e)) $("#calles-estado").textContent = "No disponibles por ahora";
    else avisar("No se pudo cargar una parte del mapa. Recarga la página", true);
  });
  await new Promise((ok) => mapa.once("load", ok));
  avisar("");
  // En pantallas chicas la nota de fuentes parte cerrada, para no tapar el mapa.
  document.querySelector(".maplibregl-compact-show")?.classList.remove("maplibregl-compact-show");
  armarCalles();
  armarNombres(servicios);

  const globo = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 10 });
  const bajo = (e) => {
    const f = mapa.queryRenderedFeatures(e.point, { layers: ["manzanas"] })[0];
    return f && porId.get(f.properties.id);
  };
  // Con un margen de unos píxeles, porque los puntos son chicos para el dedo.
  const establecimiento = ({ point: { x, y } }, m) => mapa.queryRenderedFeatures([[x - m, y - m], [x + m, y + m]], { layers: ["puntos"] })
    .sort((a, b) => lejania(a, x, y) - lejania(b, x, y))[0];
  const lejania = (f, x, y) => { const p = mapa.project(f.geometry.coordinates); return Math.hypot(p.x - x, p.y - y); };
  const mostrarNombre = (f) => globo.setLngLat(f.geometry.coordinates).setDOMContent(crear("b", f.properties.nombre)).addTo(mapa);
  let sobre = null;
  mapa.on("acomodar", () => { sobre = null; globo.remove(); }); // al cambiar de capa
  if (matchMedia("(hover: hover)").matches) {
    mapa.on("mousemove", (e) => {
      const punto = establecimiento(e, 3);
      if (punto) {
        mapa.getCanvas().style.cursor = "pointer";
        sobre = null;
        return mostrarNombre(punto);
      }
      const p = bajo(e);
      mapa.getCanvas().style.cursor = p ? "pointer" : "";
      if (!p) { sobre = null; return globo.remove(); }
      globo.setLngLat(e.lngLat);
      if (sobre === p.id + capa) return;
      sobre = p.id + capa;
      const caja = crear("div"), quien = identificar(p);
      caja.append(crear("b", !p.p ? "Sin población informada" : capa === "resumen" ? `${p.u} de ${cuantos(p)} servicios cerca` : p[CAPAS[capa].letra] < 0 ? "Sin dato" : metros(p[CAPAS[capa].letra])),
        crear("div", capa === "resumen" ? "" : `hasta ${CAPAS[capa].destino}`), crear("div", `${quien.nombre}, ${quien.comuna}`));
      globo.setDOMContent(caja).addTo(mapa);
    });
    mapa.on("mouseout", () => { sobre = null; globo.remove(); });
  }
  mapa.on("click", (e) => {
    const punto = establecimiento(e, 10);
    if (punto) mostrarNombre(punto);
    else if (!sobre) globo.remove();
    elegir(bajo(e) ?? null);
  });
}

iniciar().catch((e) => {
  console.error(e);
  avisar("No se pudo cargar el mapa. Recarga la página", true);
});
