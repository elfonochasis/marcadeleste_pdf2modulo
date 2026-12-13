"""Interfaz gráfica: una página local (http://127.0.0.1) donde se arrastra el PDF, se sigue el progreso, se revisa en el editor
y se descarga o instala el módulo. Solo usa la biblioteca estándar de Python; no expone nada fuera del propio ordenador."""
import json, os, re, shutil, threading, time, traceback, urllib.parse, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

from . import extraer as ex, construir as co, informe, sistema, aplicacion, enriquecer, codex, biblioteca as bib
from .foundry import slug
from .registro import Registro
from .externos import binario

TRABAJOS = {}     # id → {"fase", "mensajes", "error", "terminado"}
CANDADO = threading.Lock()
_CACHE_VERSION = {"t": 0, "datos": None}


def _version_app(forzar=False):
    """Estado de la aplicación en GitHub (en caché 6 h: la API de GitHub limita las consultas sin cuenta)."""
    if os.environ.get("MARCA2FOUNDRY_SIN_RED"):
        return {"actual": aplicacion.version_actual(), "modo": aplicacion.modo(), "ultima": None, "hay_nueva": False, "puede": False,
                "error": "Sin conexión (MARCA2FOUNDRY_SIN_RED)."}
    if forzar or time.time() - _CACHE_VERSION["t"] > 6 * 3600 or not _CACHE_VERSION["datos"]:
        _CACHE_VERSION["datos"] = aplicacion.estado()
        _CACHE_VERSION["t"] = time.time()
    return _CACHE_VERSION["datos"]


def _guardar_proyecto(c, pr):
    ruta = os.path.join(c, "proyecto.json")
    if os.path.exists(ruta):
        shutil.copy2(ruta, ruta + ".bak")
    with open(ruta + ".tmp", "w", encoding="utf-8") as f:
        json.dump(pr, f, ensure_ascii=False, indent=1)
    os.replace(ruta + ".tmp", ruta)


def _reenlazar(c):
    with open(os.path.join(c, "proyecto.json"), encoding="utf-8") as f:
        pr = json.load(f)
    res = enriquecer.reenlazar(pr, sistema.cargar_referencia())
    _guardar_proyecto(c, pr)
    return {**res, "titulo": pr.get("titulo"), "referencia": pr.get("referencia")}

PAGINA = r"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>marca2foundry</title>
<style>
body{font:15px/1.5 system-ui,sans-serif;margin:0;background:#f4efe9;color:#222}header{background:#8a2a22;color:#fff;padding:14px 24px}header h1{margin:0;font-size:22px}
header p{margin:2px 0 0;opacity:.85}main{max-width:980px;margin:0 auto;padding:20px}
#zona{border:3px dashed #8a2a22;border-radius:12px;background:#fff;padding:40px;text-align:center;cursor:pointer;transition:.2s}#zona.sobre{background:#fbeee9}
#zona b{font-size:18px;color:#8a2a22}.opc{display:flex;gap:18px;flex-wrap:wrap;justify-content:center;margin-top:14px;font-size:14px}
.card{background:#fff;border-radius:10px;padding:14px 18px;margin:14px 0;box-shadow:0 1px 3px #0001}
.card h3{margin:0 0 6px}.log{font:12px/1.4 ui-monospace,monospace;background:#1d1d1d;color:#ddd;padding:8px;border-radius:6px;max-height:180px;overflow:auto;white-space:pre-wrap}
button,a.b{background:#8a2a22;color:#fff;border:0;border-radius:5px;padding:7px 14px;cursor:pointer;text-decoration:none;font:inherit;display:inline-block;margin:4px 4px 0 0}
button.s,a.s{background:#eee;color:#8a2a22}button:disabled{opacity:.6;cursor:wait}.dos{display:grid;grid-template-columns:1fr 1fr;gap:18px}@media(max-width:760px){.dos{grid-template-columns:1fr}}
h4{margin:6px 0;color:#8a2a22}.notas{background:#faf7f2;border-radius:6px;padding:6px 10px;font-size:13px;max-height:180px;overflow:auto;white-space:pre-wrap}
.banner{background:#fff3c4;border:1px solid #e0c060;border-radius:8px;padding:10px 14px;margin:14px 0}.tag{background:#eee;border-radius:10px;padding:0 7px;font-size:12px}
details.dif summary{cursor:pointer}details.dif li{font-size:13px}
nav.secs{background:#6f211b;padding:0 24px;display:flex;gap:4px}nav.secs button{background:none;border-radius:0;margin:0;padding:9px 14px;color:#f3dcd8;border-bottom:3px solid transparent}
nav.secs button.on{color:#fff;border-bottom-color:#fff}#cx-nuevas:not(:empty){background:#f0c040;color:#222;border-radius:9px;padding:0 6px;font-size:12px}
.cxbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:6px 0;font-size:14px}.cxbar input,.cxbar select{font:inherit;padding:3px 6px;border:1px solid #ccc;border-radius:5px}
.cxgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}.cx{background:#fff;border-radius:10px;box-shadow:0 1px 3px #0001;display:flex;gap:10px;padding:10px}
.cx img{width:92px;height:128px;object-fit:cover;border-radius:4px;background:#eee;flex:none}.cx .d{flex:1;min-width:0;font-size:13px}.cx h4{margin:0 0 2px;font-size:15px;color:#222}
.cx .res{color:#555;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;cursor:pointer}.cx .res.abierto{-webkit-line-clamp:unset}
.cx .acc button,.cx .acc a{font-size:12px;padding:4px 8px}.b-of{background:#e3f1dd;color:#2a6a22}.b-com{background:#e1eaf7;color:#1f4e8c}.b-nueva{background:#f0c040}.b-conv{background:#d8efd3;color:#2a6a22}
.prog{height:6px;background:#eee;border-radius:3px;overflow:hidden;margin:4px 0}.prog i{display:block;height:100%;background:#8a2a22;transition:width .4s}.ok{color:#2a6a22}.err{color:#a00}small{color:#666}table{width:100%;border-collapse:collapse}td{padding:4px;border-bottom:1px solid #eee}
</style>
<header><h1>marca2foundry</h1><p>Aventuras de la Marca del Este en PDF → módulo de Foundry VTT</p></header>
<nav class="secs"><button data-s="pdf" class="on">📄 Convertir y proyectos</button><button data-s="codex">📚 Códex de la Marca <span id="cx-nuevas"></span></button></nav>
<main>
<div id="trabajos"></div>
<section id="sec-pdf">
<div id="zona"><b>Arrastra aquí el PDF de la aventura</b><br><small>o haz clic para elegirlo (puedes soltar varios)</small>
<input type="file" id="fich" accept="application/pdf" multiple hidden>
<div class="opc"><label>PDF → módulo <select id="juego"><option value="aventuras">Aventuras → Aventuras</option><option value="cronicas">Crónicas → Crónicas</option><option value="aventuras>cronicas">Aventuras → Crónicas (conversión)</option><option value="aventuras>ambos">Aventuras → los dos</option><option value="cronicas>aventuras">Crónicas → Aventuras (conversión)</option><option value="cronicas>ambos">Crónicas → los dos</option></select></label>
<label>OCR <select id="ocr"><option value="auto">automático</option><option value="siempre">siempre</option><option value="nunca">nunca</option></select></label>
<label><input type="checkbox" id="sinimg"> sin imágenes (más rápido)</label></div></div>
<div id="aviso-app"></div>
<div class="card"><h3>Proyectos <input id="busca" placeholder="🔍 buscar…" style="float:right;font:inherit;padding:3px 8px;border:1px solid #ccc;border-radius:5px"></h3><div id="proy"><small>Cargando…</small></div></div>
<div class="card"><h3>Biblioteca de aventuras <small>— un solo módulo con todas</small></h3>
<p><small>Cada aventura que construyes se añade (o se actualiza) en un módulo único: <i>La Marca del Este: biblioteca de aventuras</i>
(y otro para Crónicas), con cada aventura en su carpeta de cada compendio. Instálalo una vez en Foundry y, al actualizarlo, tendrás las aventuras nuevas y mejoradas.</small></p>
<label><input type="checkbox" id="bib-auto"> Añadir automáticamente cada aventura que se construya</label><div id="bib"></div></div>
<div class="card"><h3>Actualizaciones</h3>
<div class="dos"><div><h4>Aplicación</h4><div id="app"><small>Comprobando…</small></div></div>
<div><h4>Compendios del sistema La Marca del Este</h4><div id="sis"><small>Comprobando…</small></div></div></div></div>
<div class="card"><h3>Sistema y requisitos</h3><div id="diag"><small>Comprobando…</small></div>
<button class="s" onclick="if(confirm('¿Cerrar marca2foundry? La página dejará de funcionar hasta que lo vuelvas a abrir.'))fetch('/api/cerrar',{method:'POST'}).then(()=>document.body.innerHTML='<main><h2>marca2foundry se ha cerrado.</h2></main>')">⏻ Cerrar la aplicación</button></div>
</section>
<section id="sec-codex" hidden>
<div class="card"><h3>Códex de la Marca <small>— las aventuras publicadas en <a href="https://codexdelamarca.com/allposts/" target="_blank">codexdelamarca.com</a></small></h3>
<div class="cxbar"><input id="cx-q" placeholder="🔍 título, autor, etiqueta…"><select id="cx-linea"><option value="">todas las líneas</option></select>
<select id="cx-of"><option value="">oficiales y de la comunidad</option><option value="1">oficiales</option><option value="0">de la comunidad</option></select>
<select id="cx-est"><option value="">todas</option><option value="sin">sin convertir</option><option value="conv">ya convertidas</option><option value="nueva">nuevas</option><option value="desc">descargadas</option></select>
<label>nivel <input id="cx-niv" type="number" min="1" max="36" style="width:56px"></label>
<select id="cx-ord"><option value="fecha">más recientes</option><option value="titulo">por título</option><option value="nivel">por nivel</option></select>
<button class="s" id="cx-act">⟳ Actualizar catálogo</button><button class="s" id="cx-dir" title="Carpeta con los archivos descargados">📂 Descargas</button></div>
<div class="cxbar"><label>Convertir para <select id="cx-para"><option value="">el reglamento de la aventura</option><option value="aventuras">Aventuras</option><option value="cronicas">Crónicas</option><option value="ambos">los dos</option></select></label>
<label>OCR <select id="cx-ocr"><option value="auto">automático</option><option value="siempre">siempre</option><option value="nunca">nunca</option></select></label>
<span id="cx-info"><small>Cargando el catálogo…</small></span></div></div>
<div id="cx-lista" class="cxgrid"></div>
</section>
</main>
<script>
const z = document.getElementById('zona'), fich = document.getElementById('fich');
z.onclick = (ev) => { if (!['SELECT', 'INPUT', 'OPTION', 'LABEL'].includes(ev.target.tagName)) fich.click(); };
z.ondragover = (ev) => { ev.preventDefault(); z.classList.add('sobre'); }; z.ondragleave = () => z.classList.remove('sobre');
z.ondrop = (ev) => { ev.preventDefault(); z.classList.remove('sobre'); [...ev.dataTransfer.files].forEach(subir); };
fich.onchange = () => [...fich.files].forEach(subir);
const e = (t) => String(t ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function subir(f) {
  if (!f.name.toLowerCase().endsWith('.pdf')) { alert(f.name + ' no es un PDF'); return; }
  const card = document.createElement('div'); card.className = 'card'; card.innerHTML = `<h3>${e(f.name)}</h3><div class="est">Subiendo…</div><div class="log"></div><div class="acc"></div>`;
  document.getElementById('trabajos').prepend(card);
  const q = new URLSearchParams({nombre: f.name, juego: juego.value, ocr: ocr.value, sin_imagenes: sinimg.checked ? '1' : ''});
  const r = await fetch('/api/subir?' + q, {method: 'POST', body: f}); const d = await r.json();
  if (d.error) { card.querySelector('.est').innerHTML = `<span class="err">✘ ${e(d.error)}</span>`; return; }
  seguir(d.id, card);
}
async function seguir(id, card) {
  const d = await (await fetch('/api/estado/' + id)).json();
  card.querySelector('.est').innerHTML = e(d.fase) + (d.progreso !== undefined && !d.terminado ? `<div class="prog"><i style="width:${d.progreso}%"></i></div>` : '');
  const log = card.querySelector('.log'); log.textContent = d.mensajes.join('\n'); log.scrollTop = 1e9;
  if (d.error) { card.querySelector('.est').innerHTML = `<span class="err">✘ ${e(d.error)}</span>`; cargar(); return; }
  if (!d.terminado) { setTimeout(() => seguir(id, card), 1000); return; }
  card.querySelector('.est').innerHTML = `<span class="ok">✔ Terminado${d.duracion ? ' en ' + (d.duracion > 90 ? Math.round(d.duracion / 60) + ' min' : d.duracion + ' s') : ''}</span>`;
  if (CX) cargarCodex(false);
  card.querySelector('.acc').innerHTML = id === 'biblioteca' ? '' : acciones(id); cargar(); biblio();
}
function acciones(id) {
  return `<a class="b" href="/editor/${id}/" target="_blank">✎ Revisar y editar</a><button onclick="construir('${id}', this)">⚙ Construir módulo</button>
    <a class="b s" href="/api/descargar/${id}">⬇ Descargar .zip</a><button class="s" onclick="instalar('${id}', this)">⤓ Instalar en Foundry</button>
    <button class="s" title="Crear un mundo de Foundry con la aventura cargada (nombre, descripción y portada de la aventura)" onclick="construir('${id}', this, 'mundo')">🌍 Crear mundo</button>
    <button class="s" title="Volver a buscar fichas, conjuros y objetos en los compendios (tras actualizarlos)" onclick="reenlazar('${id}', this)">↻ Compendios</button>
    <button class="s" title="Abrir la carpeta del proyecto" onclick="fetch('/api/abrir/${id}',{method:'POST'})">📂</button>
    <button class="s" title="Mover el proyecto a la papelera" onclick="borrar('${id}')">🗑</button>`;
}
async function post(url) { const r = await fetch(url, {method: 'POST'}); try { return await r.json(); } catch (_) { return {error: 'respuesta no válida (' + r.status + ')'}; } }
async function reenlazar(id, b) { b.disabled = true; const d = await post('/api/reenlazar/' + id); b.disabled = false;
  alert(d.error ? 'Error: ' + d.error : `Enlaces revisados con los compendios ${d.referencia.version} ${d.referencia.commit}:\n${d.fichas} fichas, ${d.conjuros} conjuros y ${d.objetos} objetos cambian de enlace` + (d.enlaces_rotos ? `\n⚠ ${d.enlaces_rotos} enlaces ya no existen en los compendios` : '') + '\nVuelve a construir el módulo para aplicarlo.'); }
async function borrar(id) { if (!confirm('¿Mover este proyecto a la papelera? (carpeta .papelera, se puede recuperar)')) return; const d = await post('/api/borrar/' + id); if (d.error) alert(d.error); cargar(); }
const md = (t) => e(t).replace(/^#+\s*(.*)$/gm, '<b>$1</b>').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/^[-*]\s+/gm, '• ');
async function estadoApp(forzar) {
  const d = await (await fetch('/api/version' + (forzar ? '?forzar=1' : ''))).json(); const el = document.getElementById('app'), u = d.ultima;
  el.innerHTML = `Instalada: <b>${e(d.actual)}</b> <span class="tag">${{ejecutable: 'ejecutable', git: 'copia de git', codigo: 'código'}[d.modo]}</span><br>
    Última publicada: ${u ? `<b>${e(u.version)}</b>${u.fecha ? ' · ' + e(u.fecha) : ''} <a href="${e(u.url)}" target="_blank">ver en GitHub</a>` : '—'}
    ${d.hay_nueva ? '<br><b class="ok">Hay una versión nueva.</b>' : (u ? '<br><span class="ok">✔ Estás en la última versión.</span>' : '')}
    ${d.error ? `<br><span class="err">${e(d.error)}</span>` : ''}
    ${u && u.notas && d.hay_nueva ? `<div class="notas">${md(u.notas)}</div>` : ''}
    <div>${d.hay_nueva && d.puede ? '<button onclick="actualizarApp(this)">⬆ Actualizar la aplicación</button>' : ''}<button class="s" onclick="estadoApp(true)">Buscar de nuevo</button></div>`;
  document.getElementById('aviso-app').innerHTML = d.hay_nueva ? `<div class="banner">⬆ Hay una versión nueva de marca2foundry (<b>${e(u.version)}</b>). Puedes instalarla desde «Actualizaciones», más abajo.</div>` : '';
}
async function actualizarApp(b) {
  if (!confirm('Se descargará e instalará la última versión. Si hay un trabajo en marcha, espera a que termine. ¿Seguir?')) return;
  b.disabled = true; b.textContent = 'Actualizando…'; const d = await post('/api/actualizar_app');
  if (!d.ok) { b.disabled = false; b.textContent = '⬆ Actualizar la aplicación'; alert('No se ha podido actualizar: ' + (d.mensaje || d.error)); return; }
  document.getElementById('app').innerHTML = `<b class="ok">${e(d.mensaje)}</b><br><small>La página se recargará cuando el programa vuelva a estar en marcha…</small>`;
  const esperar = async (n) => { try { const r = await fetch('/api/ping'); if (r.ok) { location.reload(); return; } } catch (_) {} if (n < 120) setTimeout(() => esperar(n + 1), 1500); };
  setTimeout(() => esperar(0), 3000);
}
async function estadoSistema(consultar) {
  const d = await (await fetch('/api/sistema' + (consultar ? '' : '?local=1'))).json(); const el = document.getElementById('sis');
  const r = (j) => d.resumen[j] ? `${d.resumen[j].criaturas} criaturas, ${d.resumen[j].conjuros} conjuros, ${d.resumen[j].objetos} objetos, ${d.resumen[j].tablas} tablas` : '';
  const c = d.ultimos_cambios;
  el.innerHTML = `En uso: <b>${e(d.version || '—')}</b>${d.commit ? ` <span class="tag">${e(d.commit)}</span>` : ''}${d.fecha ? ' · ' + e(String(d.fecha).slice(0, 10)) : ''}<br>
    <small>Aventuras: ${r('aventuras')}<br>Crónicas: ${r('cronicas')}</small><br>
    En GitHub: ${d.remota ? `<b>${e(d.remota)}</b>${d.commit_remoto ? ` <span class="tag">${e(d.commit_remoto)}</span>` : ''}` : '—'}
    ${d.hay_nueva ? '<br><b class="ok">Hay cambios nuevos en los compendios.</b>' : (d.remota ? '<br><span class="ok">✔ Al día.</span>' : '')}
    ${d.error ? `<br><span class="err">${e(d.error)}</span>` : ''}
    ${c ? `<details class="dif"><summary>Última actualización (${e(c.fecha)}): ${c.total.nuevas} nuevas, ${c.total.cambiadas} modificadas, ${c.total.quitadas} quitadas</summary><ul>${Object.entries(c.packs).map(([p, v]) =>
      `<li><b>${e(p)}</b>: ${v.nuevas.length ? '+' + v.nuevas.length + ' (' + e(v.nuevas.slice(0, 8).join(', ')) + (v.nuevas.length > 8 ? '…' : '') + ')' : ''} ${v.cambiadas.length ? '~' + v.cambiadas.length : ''} ${v.quitadas.length ? '−' + v.quitadas.length + ' (' + e(v.quitadas.slice(0, 5).join(', ')) + ')' : ''}</li>`).join('') || '<li>Sin cambios en el contenido.</li>'}</ul></details>` : ''}
    <div><button onclick="actualizarSistema(this, false)">⟳ Actualizar compendios</button><button class="s" onclick="actualizarSistema(this, true)" title="Descarga y regenera aunque no haya cambios">Forzar</button>
    <button class="s" onclick="reenlazarTodos(this)" title="Revisa los enlaces de todos los proyectos con los compendios actuales">↻ Reenlazar todos los proyectos</button></div>`;
}
async function actualizarSistema(b, forzar) { b.disabled = true; const t = b.textContent; b.textContent = 'Descargando…'; const d = await post('/api/actualizar' + (forzar ? '?forzar=1' : ''));
  b.disabled = false; b.textContent = t; alert((d.mensajes || []).join('\n') || d.error || 'Hecho'); estadoSistema(true); diag();
  if (d.actualizado && confirm('Los compendios han cambiado. ¿Revisar ahora los enlaces de todos los proyectos?')) reenlazarTodos(b); }
async function reenlazarTodos(b) { b.disabled = true; const d = await post('/api/reenlazar_todos'); b.disabled = false;
  alert(d.error ? 'Error: ' + d.error : d.proyectos.map(p => `${p.titulo}: ${p.error ? '✘ ' + p.error : `${p.fichas} fichas, ${p.conjuros} conjuros, ${p.objetos} objetos`}`).join('\n') + '\n\nVuelve a construir los módulos para aplicarlo.'); }
async function construir(id, b, crear) { const t = b.textContent; b.disabled = true; b.textContent = crear === 'mundo' ? 'Creando el mundo…' : 'Construyendo…';
  const d = await (await fetch('/api/construir/' + id + (crear ? '?crear=' + crear : ''), {method: 'POST'})).json();
  b.disabled = false; b.textContent = t; if (d.error) { alert('Error: ' + d.error); return; }
  alert(crear === 'mundo' ? `Mundo creado (${d.modulo}). Se descarga su .zip: descomprímelo en la carpeta Data/worlds de Foundry, o usa «⤓ Instalar en Foundry».` : 'Módulo construido: ' + d.modulo);
  location.href = '/api/descargar/' + id; cargar(); biblio(); }
async function biblio() {
  const d = await (await fetch('/api/biblioteca')).json(); document.getElementById('bib-auto').checked = d.automatica;
  document.getElementById('bib').innerHTML = d.bibliotecas.map(b => `<div style="margin:8px 0"><b>${e(b.titulo)}</b> ${b.version ? `<span class="tag">versión ${e(b.version)}</span> · ${b.aventuras.length} aventuras` : '<small>(vacía)</small>'}
    ${b.aventuras.length ? `<details class="dif"><summary>Ver aventuras</summary><ul>${b.aventuras.map(a => `<li>${e(a.titulo)} <small>· ${e(a.fecha)}${a.veces > 1 ? ' · actualizada ' + (a.veces - 1) + ' veces' : ''}</small> <a href="#" onclick="quitarBib('${b.juego}','${e(a.id)}');return false" title="Quitar de la biblioteca">✕</a></li>`).join('')}</ul></details>
    <div><a class="b s" href="/api/biblioteca/zip/${b.juego}">⬇ Descargar .zip</a><button class="s" onclick="instalarBib('${b.juego}', this)">⤓ Instalar en Foundry</button></div>` : ''}</div>`).join('')
    + `<button class="s" onclick="reconstruirTodo(this)" title="Vuelve a construir todos tus proyectos con la versión actual de la herramienta y los compendios, y los actualiza en la biblioteca">↻ Reconstruir todas las aventuras con la versión actual</button>`;
}
document.getElementById('bib-auto').onchange = (ev) => post('/api/biblioteca/ajustes?automatica=' + (ev.target.checked ? 1 : 0));
async function quitarBib(j, id) { if (!confirm('¿Quitar esta aventura de la biblioteca? (el proyecto no se borra)')) return; await post(`/api/biblioteca/quitar/${j}/${encodeURIComponent(id)}`); biblio(); }
async function instalarBib(j, b) { const ruta = prompt('Carpeta «Data» de Foundry (déjalo vacío para buscarla sola):', ''); if (ruta === null) return;
  b.disabled = true; const d = await post(`/api/biblioteca/instalar/${j}?ruta=` + encodeURIComponent(ruta)); b.disabled = false; alert(d.error ? 'Error: ' + d.error : 'Instalada en ' + d.ruta + '. Reinicia Foundry.'); }
async function reconstruirTodo(b) { if (!confirm('Se volverán a construir todos los proyectos (puede tardar unos minutos). ¿Seguir?')) return;
  const d = await post('/api/biblioteca/reconstruir'); const card = document.createElement('div'); card.className = 'card';
  card.innerHTML = '<h3>Reconstruir todas las aventuras</h3><div class="est">Reconstruyendo…</div><div class="log"></div><div class="acc"></div>';
  document.getElementById('trabajos').prepend(card); window.scrollTo({top: 0, behavior: 'smooth'}); seguir(d.id, card); }
async function instalar(id, b) { const ruta = prompt('Carpeta «Data» de Foundry (déjalo vacío para buscarla sola):', '') ; if (ruta === null) return;
  b.disabled = true; const d = await (await fetch('/api/instalar/' + id + '?ruta=' + encodeURIComponent(ruta), {method: 'POST'})).json(); b.disabled = false;
  alert(d.error ? 'Error: ' + d.error : 'Instalado en ' + d.ruta + '. Reinicia Foundry o vuelve a cargar el mundo.'); }
let PROY = [];
async function cargar() { PROY = await (await fetch('/api/proyectos')).json(); pintarProy(); }
function pintarProy() {
  const q = (document.getElementById('busca').value || '').toLowerCase(), d = PROY.filter(p => !q || (p.titulo + ' ' + p.id).toLowerCase().includes(q));
  document.getElementById('proy').innerHTML = d.length ? '<table>' + d.map(p => `<tr><td><b>${e(p.titulo)}</b><br><small>${e(p.carpeta)} · ${p.actores} fichas · ${p.mapas} mapas${p.para ? ' · para ' + e(p.para) : ''}${p.zip ? ' · módulo construido' : ''}${p.referencia ? ' · compendios ' + e(p.referencia) : ''}</small></td><td>${acciones(p.id)}</td></tr>`).join('') + '</table>'
    : `<small>${PROY.length ? 'Ningún proyecto coincide.' : 'Todavía no hay proyectos.'}</small>`;
}
document.getElementById('busca').oninput = pintarProy;
async function diag() { const d = await (await fetch('/api/diagnostico')).json(); document.getElementById('diag').innerHTML = d.map(x => `<div class="${x.ok ? 'ok' : 'err'}">${x.ok ? '✔' : '✘'} ${e(x.texto)}${!x.ok && x.ayuda ? ' — <small>' + e(x.ayuda) + '</small>' : ''}</div>`).join(''); }
// ---------- secciones
document.querySelectorAll('nav.secs button').forEach(b => b.onclick = () => {
  document.querySelectorAll('nav.secs button').forEach(x => x.classList.toggle('on', x === b));
  document.getElementById('sec-pdf').hidden = b.dataset.s !== 'pdf'; document.getElementById('sec-codex').hidden = b.dataset.s !== 'codex';
  if (b.dataset.s === 'codex') { cargarCodex(false); fetch('/api/codex/visto', {method: 'POST'}); document.getElementById('cx-nuevas').textContent = ''; }
  history.replaceState(null, '', b.dataset.s === 'codex' ? '#codex' : '#');
});
// ---------- Códex de la Marca
let CX = null;
async function cargarCodex(forzar) {
  document.getElementById('cx-info').innerHTML = '<small>' + (forzar ? 'Actualizando el catálogo…' : 'Cargando…') + '</small>';
  try { CX = await (await fetch('/api/codex' + (forzar ? '?forzar=1' : ''))).json(); } catch (err) { document.getElementById('cx-info').innerHTML = '<span class="err">No se ha podido cargar el catálogo</span>'; return; }
  const lineas = [...new Set(CX.entradas.map(x => x.linea).filter(Boolean))].sort(), sl = document.getElementById('cx-linea'), v = sl.value;
  sl.innerHTML = '<option value="">todas las líneas</option>' + lineas.map(l => `<option>${e(l)}</option>`).join('') + '<option value="-">sin línea (comunidad, oneshots…)</option>'; sl.value = v;
  const nuevas = CX.entradas.filter(x => x.nueva).length; if (document.getElementById('sec-codex').hidden) document.getElementById('cx-nuevas').textContent = nuevas || '';
  pintarCodex();
}
function nivelTxt(x) { return x.nivel_min ? `Niv. ${x.nivel_min}${x.nivel_max && x.nivel_max !== x.nivel_min ? '–' + x.nivel_max : ''}` : ''; }
function pintarCodex() {
  if (!CX) return;
  const q = document.getElementById('cx-q').value.toLowerCase(), li = document.getElementById('cx-linea').value, of = document.getElementById('cx-of').value,
    es = document.getElementById('cx-est').value, nv = +document.getElementById('cx-niv').value, ord = document.getElementById('cx-ord').value;
  let l = CX.entradas.filter(x => (!q || [x.titulo, x.resumen, x.autores.join(' '), x.etiquetas.join(' '), x.categorias.join(' ')].join(' ').toLowerCase().includes(q))
    && (!li || (li === '-' ? !x.linea : x.linea === li)) && (of === '' || String(+x.oficial) === of)
    && (!es || (es === 'sin' && !x.proyectos.length) || (es === 'conv' && x.proyectos.length) || (es === 'nueva' && x.nueva) || (es === 'desc' && x.descargado))
    && (!nv || ((x.nivel_min || 0) <= nv && nv <= (x.nivel_max || x.nivel_min || 99))));
  if (ord === 'titulo') l.sort((a, b) => a.titulo.localeCompare(b.titulo, 'es', {numeric: true})); else if (ord === 'nivel') l.sort((a, b) => (a.nivel_min || 99) - (b.nivel_min || 99));
  const conv = CX.entradas.filter(x => x.proyectos.length).length;
  document.getElementById('cx-info').innerHTML = `${l.length} de ${CX.entradas.length} · <b>${conv}</b> ya convertidas`
    + (CX.origen ? ` <small>(catálogo leído de ${e(CX.origen)}${CX.t ? ', ' + new Date(CX.t * 1000).toLocaleString('es') : ''})</small>` : '')
    + (CX.error ? ` <span class="err">${e(CX.error)}</span>` : '') + (CX.rar ? '' : ' <small class="err">· para los .rar instala 7-Zip</small>');
  const cont = document.getElementById('cx-lista'); cont.innerHTML = '';
  l.forEach(x => {
    const enCurso = CX.trabajos && x.proyectos.some(p => CX.trabajos[p.id] === false);
    const noComp = x.juego === 'estelar';
    const el = document.createElement('div'); el.className = 'cx';
    el.innerHTML = `<img loading="lazy" src="/api/codex/portada/${encodeURIComponent(x.slug)}" alt="" onerror="this.style.visibility='hidden'">
      <div class="d"><h4>${e(x.titulo)}</h4>
      <div>${x.linea ? `<span class="tag">${e(x.linea)}</span> ` : ''}<span class="tag ${x.oficial ? 'b-of' : 'b-com'}">${x.oficial ? 'oficial' : 'comunidad'}</span>
        ${x.nueva ? '<span class="tag b-nueva">nueva</span>' : ''}${x.tipo === 'suplemento' ? ' <span class="tag">suplemento</span>' : ''}${x.juego !== 'aventuras' ? ` <span class="tag">${x.juego === 'cronicas' ? 'Crónicas' : 'Marca Estelar'}</span>` : ''}
        ${x.proyectos.length ? ' <span class="tag b-conv">✔ convertida</span>' : ''}</div>
      <small>${[nivelTxt(x), x.pj_min ? `${x.pj_min}${x.pj_max && x.pj_max !== x.pj_min ? '–' + x.pj_max : ''} PJ` : '', x.sesiones ? x.sesiones + ' ses.' : '', x.fecha].filter(Boolean).join(' · ')}<br>${e(x.autores.join(', '))}</small>
      ${x.resumen ? `<div class="res" title="Pulsa para leer más">${e(x.resumen)}</div>` : ''}
      <div class="acc">${noComp ? '<small>La Marca Estelar es otro sistema: no se convierte.</small>' :
        x.descarga_externa ? `<a class="b s" href="${e(x.descarga)}" target="_blank">↗ Descarga externa</a>` :
        (x.descarga || x.solo_web) ? `<button data-a="conv" ${enCurso ? 'disabled' : ''}>${enCurso ? 'Convirtiendo…' : x.proyectos.length ? '↻ Volver a convertir' : '⬇ Descargar y convertir'}</button><button class="s" data-a="desc">⬇ Solo descargar</button>` :
        `<small>Sin descarga en el Códex${x.mas_info ? ': <a href="' + e(x.mas_info) + '" target="_blank">más información</a>' : ''}</small>`}
        ${x.proyectos.map(p => `<a class="b s" href="/editor/${e(p.id)}/" target="_blank">✎ Editar</a>${p.zip ? `<a class="b s" href="/api/descargar/${e(p.id)}">⬇ Módulo</a>` : ''}`).join('')}
        <a class="b s" href="${e(x.url)}" target="_blank">↗ Códex</a></div></div>`;
    const r = el.querySelector('.res'); if (r) r.onclick = () => r.classList.toggle('abierto');
    const bc = el.querySelector('[data-a=conv]'); if (bc) bc.onclick = () => convertirCodex(x, bc);
    const bd = el.querySelector('[data-a=desc]'); if (bd) bd.onclick = () => descargarCodex(x, bd);
    cont.appendChild(el);
  });
  if (!l.length) cont.innerHTML = '<p><small>Ninguna aventura coincide con los filtros.</small></p>';
}
async function convertirCodex(x, b) {
  if (x.proyectos.length && !confirm('Esta aventura ya está convertida. ¿Volver a descargarla y convertirla? (se sustituye el proyecto; tus cambios del editor se pierden)')) return;
  const para = document.getElementById('cx-para').value, origen = x.juego === 'cronicas' ? 'cronicas' : 'aventuras';
  const q = new URLSearchParams({juego: para ? `${origen}>${para}` : origen, ocr: document.getElementById('cx-ocr').value});
  b.disabled = true; b.textContent = 'Empezando…';
  const d = await post('/api/codex/convertir/' + encodeURIComponent(x.slug) + '?' + q);
  if (d.error) { alert(d.error); b.disabled = false; b.textContent = '⬇ Descargar y convertir'; return; }
  const card = document.createElement('div'); card.className = 'card'; card.innerHTML = `<h3>${e(x.titulo)} <small>(del Códex)</small></h3><div class="est">Descargando…</div><div class="log"></div><div class="acc"></div>`;
  document.getElementById('trabajos').prepend(card); window.scrollTo({top: 0, behavior: 'smooth'}); b.textContent = 'Convirtiendo…';
  CX.trabajos = {...(CX.trabajos || {}), [d.id]: false}; seguir(d.id, card);
}
async function descargarCodex(x, b) {
  b.disabled = true; const t = b.textContent; b.textContent = 'Descargando…';
  const d = await post('/api/codex/descargar/' + encodeURIComponent(x.slug)); b.disabled = false; b.textContent = t;
  if (d.error) { alert('No se ha podido descargar: ' + d.error); return; }
  alert(`Descargado en ${d.archivo}\n\nPDF del paquete:\n` + d.pdfs.map(p => `• ${p.nombre} (${p.paginas ?? '?'} pág., ${Math.round(p.tam / 1048576)} MB)`).join('\n')); x.descargado = true;
}
['cx-q', 'cx-niv'].forEach(i => document.getElementById(i).oninput = pintarCodex);
['cx-linea', 'cx-of', 'cx-est', 'cx-ord'].forEach(i => document.getElementById(i).onchange = pintarCodex);
document.getElementById('cx-act').onclick = () => cargarCodex(true);
document.getElementById('cx-dir').onclick = () => fetch('/api/codex/carpeta', {method: 'POST'});
if (location.hash === '#codex') document.querySelector('nav.secs [data-s=codex]').click();
else setTimeout(async () => { try { const d = await (await fetch('/api/codex')).json(); CX = d; const n = d.entradas.filter(x => x.nueva).length; document.getElementById('cx-nuevas').textContent = n || ''; } catch (_) {} }, 1500);

cargar(); biblio(); diag(); estadoSistema(false); estadoApp(false); setTimeout(() => estadoSistema(true), 300);
</script></html>"""


def _diagnostico():
    import shutil as sh, subprocess, sys
    out = []
    def l(ok, texto, ayuda=""):
        out.append({"ok": bool(ok), "texto": texto, "ayuda": ayuda})
    node = binario("node")
    l(node, "Node.js (compila los compendios)", "Instala Node.js 18+ desde nodejs.org")
    tess = binario("tesseract")
    l(tess, "Tesseract OCR (PDF escaneados y números de los mapas)", "Instálalo con el idioma español")
    ref = sistema.cargar_referencia()
    v = (ref.get("sistema") or {}).get("version")
    l(bool(ref), f"Referencia del sistema La Marca del Este {v or ''}".strip(), "Pulsa «Buscar actualización del sistema»")
    l(co.carpeta_foundry(), f"Carpeta de Foundry: {co.carpeta_foundry() or 'no encontrada'}", "Al instalar, indica la carpeta Data a mano")
    return out


def _vendor(prog):
    from .sistema import RAIZ
    import sys
    base = getattr(sys, "_MEIPASS", RAIZ)
    for c in (os.path.join(base, "vendor", prog, prog + (".exe" if os.name == "nt" else "")), os.path.join(base, "vendor", prog, "bin", prog)):
        if os.path.exists(c):
            return c
    return None


class Manejador(BaseHTTPRequestHandler):
    servidor_carpeta = None

    def log_message(self, *a):
        pass

    def _json(self, datos, codigo=200):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers(); self.wfile.write(cuerpo)

    def _html(self, texto):
        cuerpo = texto.encode("utf-8")
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers(); self.wfile.write(cuerpo)

    def _archivo(self, ruta, tipo=None, descarga=None):
        if not os.path.isfile(ruta):
            self.send_error(404); return
        self.send_response(200)
        self.send_header("Content-Type", tipo or {"webp": "image/webp", "png": "image/png", "jpg": "image/jpeg", "zip": "application/zip"}.get(ruta.rsplit(".", 1)[-1], "application/octet-stream"))
        self.send_header("Content-Length", str(os.path.getsize(ruta)))
        if descarga:
            self.send_header("Content-Disposition", f"attachment; filename=\"{descarga}\"")
        self.end_headers()
        with open(ruta, "rb") as f:
            shutil.copyfileobj(f, self.wfile)

    def _carpeta(self, pid):
        # carpetas creadas desde la interfaz o con «convertir … -o» (mayúsculas, «_»); nunca rutas («..», «/»)
        pid = urllib.parse.unquote(pid or "")
        if not re.fullmatch(r"[A-Za-z0-9_\-][A-Za-z0-9_.\-]*", pid) or ".." in pid:
            return None
        c = os.path.join(self.servidor_carpeta, pid)
        return c if os.path.isdir(c) else None

    # ------------------------------------------------------------ GET
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); partes = [p for p in u.path.split("/") if p]
        try:
            if not partes:
                return self._html(PAGINA)
            if partes == ["favicon.ico"]:
                self.send_response(204); self.end_headers(); return
            if partes[0] == "api" and partes[1:2] == ["proyectos"]:
                return self._json(self._proyectos())
            if partes[0] == "api" and partes[1:2] == ["diagnostico"]:
                return self._json(_diagnostico())
            if partes[0] == "api" and partes[1:2] == ["codex"] and len(partes) == 2:
                q = urllib.parse.parse_qs(u.query)
                c = codex.catalogo(forzar=bool(q.get("forzar")))
                proys = self._proyectos()
                for x in c.get("entradas", []):
                    x["proyectos"] = [{"id": p["id"], "titulo": p["titulo"], "zip": p["zip"]} for p in codex.proyectos_de(x, proys)]
                    d = codex.carpeta_descargas(x["slug"])
                    x["descargado"] = os.path.isdir(d) and any(not f.endswith(".part") for f in os.listdir(d))
                    x["nueva"] = x["slug"] in (c.get("nuevas") or []) or (bool(c.get("visto")) and (x.get("fecha") or "") > time.strftime("%Y-%m-%d", time.localtime(c["visto"])))
                return self._json({"entradas": c.get("entradas", []), "origen": c.get("origen"), "error": c.get("error"), "t": c.get("t"),
                                   "rar": bool(codex.herramienta_rar()), "trabajos": {k: v.get("terminado") for k, v in TRABAJOS.items()}})
            if partes[0] == "api" and partes[1:3] == ["codex", "portada"] and len(partes) == 4:
                slug = urllib.parse.unquote(partes[3])
                e = next((x for x in codex.leer_cache().get("entradas", []) if x["slug"] == slug), None)
                ruta = codex.portada(e) if e else None
                if not ruta:
                    self.send_response(204); self.end_headers(); return
                self.send_response(200); self.send_header("Content-Type", "image/jpeg" if ruta.endswith(".jpg") else "image/png")
                self.send_header("Cache-Control", "max-age=604800"); self.send_header("Content-Length", str(os.path.getsize(ruta))); self.end_headers()
                with open(ruta, "rb") as f:
                    shutil.copyfileobj(f, self.wfile)
                return
            if partes[0] == "api" and partes[1:2] == ["biblioteca"] and len(partes) == 2:
                return self._json(bib.estado())
            if partes[0] == "api" and partes[1:3] == ["biblioteca", "zip"] and len(partes) == 4:
                z = bib.carpeta(partes[3]) + ".zip"
                if not os.path.exists(z):
                    return self._json({"error": "La biblioteca todavía no tiene aventuras"}, 404)
                self.send_response(200); self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", f'attachment; filename="{os.path.basename(z)}"'); self.send_header("Content-Length", str(os.path.getsize(z))); self.end_headers()
                with open(z, "rb") as f:
                    shutil.copyfileobj(f, self.wfile)
                return
            if partes[0] == "api" and partes[1:2] == ["ping"]:
                return self._json({"app": "marca2foundry", "version": aplicacion.version_actual()})
            if partes[0] == "api" and partes[1:2] == ["version"]:
                q = urllib.parse.parse_qs(u.query)
                return self._json(_version_app(bool(q.get("forzar"))))
            if partes[0] == "api" and partes[1:2] == ["sistema"]:
                q = urllib.parse.parse_qs(u.query)
                return self._json(sistema.estado(consultar=not q.get("local")))
            if partes[0] == "api" and partes[1:2] == ["estado"] and len(partes) == 3:
                t = TRABAJOS.get(partes[2]) or {"fase": "desconocido", "mensajes": [], "terminado": True, "error": "trabajo no encontrado"}
                return self._json({**t, "mensajes": t["mensajes"][-200:]})
            if partes[0] == "api" and partes[1:2] == ["descargar"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                z = self._zip(c) if c else None
                if not z:
                    return self._json({"error": "Primero construye el módulo"}, 404)
                return self._archivo(z, descarga=os.path.basename(z))
            if partes[0] == "editor" and len(partes) >= 2:
                c = self._carpeta(partes[1])
                if not c:
                    return self.send_error(404)
                if len(partes) == 2:
                    if not u.path.endswith("/"):
                        self.send_response(301); self.send_header("Location", f"/editor/{partes[1]}/"); self.end_headers(); return
                    return self._html(informe.generar(c, servidor_id=partes[1]))
                if partes[2] == "assets":
                    ruta = os.path.normpath(os.path.join(c, "assets", *partes[3:]))
                    if not ruta.startswith(os.path.join(c, "assets")):
                        return self.send_error(403)
                    return self._archivo(ruta)
            self.send_error(404)
        except BrokenPipeError:
            pass

    # ------------------------------------------------------------ POST
    def do_POST(self):
        u = urllib.parse.urlparse(self.path); partes = [p for p in u.path.split("/") if p]; q = urllib.parse.parse_qs(u.query)
        largo = int(self.headers.get("Content-Length") or 0)
        try:
            if partes[:2] == ["api", "subir"]:
                if largo > 600 * 1024 * 1024:
                    return self._json({"error": "El PDF es demasiado grande (máx. 600 MB)"}, 413)
                nombre = os.path.basename(q.get("nombre", ["aventura.pdf"])[0])
                pid = slug(os.path.splitext(nombre)[0], 50)
                carpeta = os.path.join(self.servidor_carpeta, pid)
                os.makedirs(carpeta, exist_ok=True)
                seguro = re.sub(r"[^\w\-. ]+", "_", nombre).strip() or "aventura.pdf"
                for viejo in os.listdir(carpeta):
                    if viejo.lower().endswith(".pdf"):
                        os.remove(os.path.join(carpeta, viejo))
                pdf = os.path.join(carpeta, seguro)
                with open(pdf, "wb") as f:
                    restante = largo
                    while restante > 0:
                        trozo = self.rfile.read(min(1 << 20, restante))
                        if not trozo:
                            break
                        f.write(trozo); restante -= len(trozo)
                with open(pdf, "rb") as f:
                    if f.read(5) != b"%PDF-":
                        return self._json({"error": "El archivo no es un PDF válido"}, 400)
                j = q.get("juego", ["aventuras"])[0]
                opciones = {"juego": j.split(">")[0] if j.split(">")[0] in ("aventuras", "cronicas") else "aventuras",
                            "para": j.split(">")[1] if ">" in j and j.split(">")[1] in ("aventuras", "cronicas", "ambos") else None, "ocr": q.get("ocr", ["auto"])[0], "imagenes_on": not q.get("sin_imagenes", [""])[0]}
                _lanzar(pid, pdf, carpeta, opciones)
                return self._json({"id": pid})
            if partes[:2] == ["api", "proyecto"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if not c:
                    return self._json({"error": "proyecto no encontrado"}, 404)
                datos = json.loads(self.rfile.read(largo).decode("utf-8"))
                tmp = os.path.join(c, "proyecto.json.tmp")
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(datos, f, ensure_ascii=False, indent=1)
                os.replace(tmp, os.path.join(c, "proyecto.json"))
                return self._json({"ok": True})
            if partes[:2] == ["api", "construir"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if not c:
                    return self._json({"error": "proyecto no encontrado"}, 404)
                crear = q.get("crear", [None])[0]
                with CANDADO:
                    destino, z = co.construir(c, progreso=lambda *a, **k: None, crear=crear if crear in ("modulo", "mundo", "ambos") else None)
                nombres = [os.path.basename(x) for x in (destino if isinstance(destino, list) else [destino])]
                return self._json({"ok": True, "modulo": ", ".join(nombres), "zip": os.path.basename(z or ""), "crear": crear})
            if partes[:2] == ["api", "instalar"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                destinos = self._modulos(c) if c else []
                if not destinos:
                    return self._json({"error": "Primero construye el módulo"}, 404)
                ruta = (q.get("ruta", [""])[0] or "auto").strip()
                from . import mundo as mu
                u = self._ultima(c) or {}
                hechos = [co.instalar_modulo(d, ruta) for d in destinos] if not u.get("mundos") or u.get("solo_mundo") is not True else []
                hechos += [mu.instalar(m, ruta) for m in u.get("mundos", [])]
                return self._json({"ok": True, "ruta": ", ".join(hechos)})
            if partes[:2] == ["api", "actualizar"]:
                msgs = []
                with CANDADO:
                    hecho, _ = sistema.actualizar(forzar=bool(q.get("forzar")), progreso=lambda *a, **k: msgs.append(" ".join(map(str, a)).strip()))
                return self._json({"mensajes": msgs, "actualizado": hecho})
            if partes[:2] == ["api", "actualizar_app"]:
                msgs = []
                if any(not t.get("terminado") for t in TRABAJOS.values()):
                    return self._json({"ok": False, "mensaje": "Hay una extracción en marcha: espera a que termine."})
                with CANDADO:
                    r = aplicacion.actualizar(progreso=lambda *a, **k: msgs.append(" ".join(map(str, a)).strip()))
                r["mensajes"] = msgs
                if r.get("ok") and r.get("reiniciar") == "proceso":
                    threading.Thread(target=aplicacion.reiniciar_proceso, daemon=True).start()
                elif r.get("ok") and r.get("reiniciar") == "script":
                    threading.Timer(1.0, lambda: os._exit(0)).start()
                return self._json(r)
            if partes[:2] == ["api", "reenlazar"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if not c:
                    return self._json({"error": "proyecto no encontrado"}, 404)
                with CANDADO:
                    return self._json(_reenlazar(c))
            if partes[:2] == ["api", "reenlazar_todos"]:
                out = []
                with CANDADO:
                    for p in self._proyectos():
                        try:
                            out.append(_reenlazar(p["carpeta"]))
                        except Exception as e:  # noqa: BLE001
                            out.append({"titulo": p["titulo"], "error": str(e)})
                return self._json({"proyectos": out})
            if partes[:2] == ["api", "abrir"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if c:
                    import subprocess, sys as _s
                    if os.name == "nt":
                        os.startfile(c)  # noqa: S606
                    else:
                        subprocess.Popen(["open" if _s.platform == "darwin" else "xdg-open", c], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return self._json({"ok": bool(c)})
            if partes[:2] == ["api", "borrar"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                if not c or not os.path.exists(os.path.join(c, "proyecto.json")) and not any(f.endswith(".pdf") for f in os.listdir(c)):
                    return self._json({"error": "proyecto no encontrado"}, 404)
                if partes[2] in TRABAJOS and not TRABAJOS[partes[2]].get("terminado"):
                    return self._json({"error": "El proyecto se está extrayendo"}, 409)
                papelera = os.path.join(self.servidor_carpeta, ".papelera")
                os.makedirs(papelera, exist_ok=True)
                shutil.move(c, os.path.join(papelera, f"{partes[2]}-{time.strftime('%Y%m%d-%H%M%S')}"))
                return self._json({"ok": True})
            if partes[:2] == ["api", "codex"] and len(partes) == 4 and partes[2] in ("convertir", "descargar"):
                slug = urllib.parse.unquote(partes[3])
                e = next((x for x in codex.leer_cache().get("entradas", []) if x["slug"] == slug), None)
                if not e:
                    return self._json({"error": "Aventura no encontrada en el catálogo (actualízalo)"}, 404)
                if partes[2] == "descargar":
                    archivo = codex.descargar(e)
                    pdfs = codex.abrir_paquete(archivo)
                    return self._json({"ok": True, "archivo": archivo, "pdfs": [{k: p[k] for k in ("nombre", "paginas", "tam")} for p in pdfs]})
                j = q.get("juego", [e.get("juego") or "aventuras"])[0]
                origen = j.split(">")[0] if j.split(">")[0] in ("aventuras", "cronicas") else "aventuras"
                para = j.split(">")[1] if ">" in j and j.split(">")[1] in ("aventuras", "cronicas", "ambos") else None
                pid = _lanzar_codex(self.servidor_carpeta, e, {"juego": origen, "para": para, "ocr": q.get("ocr", ["auto"])[0],
                                                               "imagenes_on": not q.get("sin_imagenes", [""])[0], "pdf": q.get("pdf", [None])[0]})
                return self._json({"id": pid})
            if partes[:2] == ["api", "codex"] and partes[2:3] == ["visto"]:
                codex.marcar_visto()
                return self._json({"ok": True})
            if partes[:2] == ["api", "codex"] and partes[2:3] == ["carpeta"]:
                import subprocess, sys as _s
                d = os.path.join(codex.CARPETA, "descargas"); os.makedirs(d, exist_ok=True)
                if os.name == "nt":
                    os.startfile(d)  # noqa: S606
                else:
                    subprocess.Popen(["open" if _s.platform == "darwin" else "xdg-open", d], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return self._json({"ok": True})
            if partes[:2] == ["api", "biblioteca"] and partes[2:3] == ["ajustes"]:
                bib.guardar_ajustes({"biblioteca_automatica": q.get("automatica", ["1"])[0] == "1"})
                return self._json(bib.estado())
            if partes[:2] == ["api", "biblioteca"] and partes[2:3] == ["quitar"] and len(partes) == 5:
                with CANDADO:
                    bib.quitar(partes[3], urllib.parse.unquote(partes[4]))
                return self._json(bib.estado())
            if partes[:2] == ["api", "biblioteca"] and partes[2:3] == ["instalar"] and len(partes) == 4:
                return self._json({"ok": True, "ruta": bib.instalar(partes[3], (q.get("ruta", [""])[0] or "auto").strip())})
            if partes[:2] == ["api", "biblioteca"] and partes[2:3] == ["reconstruir"]:
                return self._json({"id": _reconstruir_todo(self._proyectos())})
            if partes[:2] == ["api", "cerrar"]:
                threading.Timer(0.5, lambda: os._exit(0)).start()
                return self._json({"ok": True})
            self.send_error(404)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            return self._json({"error": str(e)}, 500)

    # ------------------------------------------------------------ util
    def _modulo(self, c):
        """El último módulo construido (puede haber uno para Aventuras y otro para Crónicas)."""
        ms = [os.path.join(c, d) for d in os.listdir(c) if d.startswith("marca-") and os.path.isfile(os.path.join(c, d, "module.json"))]
        return max(ms, key=lambda m: os.path.getmtime(os.path.join(m, "module.json"))) if ms else None

    def _ultima(self, c):
        try:
            with open(os.path.join(c, "ultima_construccion.json"), encoding="utf-8") as f:
                u = json.load(f)
            return u if all(os.path.isdir(m) for m in u.get("modulos", [])) else None
        except (OSError, ValueError):
            return None

    def _modulos(self, c):
        """Los módulos de la última construcción (dos si se construyó para los dos reglamentos)."""
        u = self._ultima(c)
        if u:
            return u["modulos"]
        ms = [os.path.join(c, d) for d in os.listdir(c) if d.startswith("marca-") and os.path.isfile(os.path.join(c, d, "module.json"))]
        if not ms:
            return []
        t = max(os.path.getmtime(os.path.join(m, "module.json")) for m in ms)
        return [m for m in ms if t - os.path.getmtime(os.path.join(m, "module.json")) < 120]

    def _zip(self, c):
        u = self._ultima(c)
        if u and u.get("zip") and os.path.exists(u["zip"]):
            return u["zip"]
        ms = self._modulos(c)
        if len(ms) > 1:
            ambos = [os.path.join(c, f) for f in os.listdir(c) if f.endswith("-ambos.zip")]
            if ambos:
                return max(ambos, key=os.path.getmtime)
        m = self._modulo(c)
        return m + ".zip" if m and os.path.exists(m + ".zip") else None

    def _proyectos(self):
        out = []
        base = self.servidor_carpeta
        for d in sorted(os.listdir(base), key=lambda d: -os.path.getmtime(os.path.join(base, d))):
            pj = os.path.join(base, d, "proyecto.json")
            if not os.path.exists(pj):
                continue
            try:
                p = json.load(open(pj, encoding="utf-8"))
            except Exception:  # noqa: BLE001
                continue
            ref_p = p.get("referencia") or {}
            extra_codex = {"codex": p.get("codex"), "codigo": p.get("codigo")}
            out.append({"id": d, "titulo": p.get("titulo"), "carpeta": os.path.join(base, d), "actores": len(p.get("actores", [])),
                        "para": {"cronicas": "Crónicas", "ambos": "los dos", "aventuras": "Aventuras"}.get(p.get("construir_para") or p.get("juego") or "aventuras"),
                        "referencia": f"{ref_p.get('version', '')} {ref_p.get('commit', '')}".strip(), **extra_codex,
                        "mapas": sum(1 for i in p.get("imagenes", []) if i.get("tipo") == "mapa"), "zip": bool(self._zip(os.path.join(base, d)))})
        return out


def _lanzar(pid, pdf, carpeta, opciones, preparar=None, extra=None):
    """Extrae y construye en segundo plano. `preparar(salida)` (opcional) se ejecuta antes —p. ej. descargar del Códex— y
    devuelve la ruta del PDF; `extra` son datos que se guardan en proyecto.json (de dónde viene la aventura…)."""
    estado = {"fase": "Descargando…" if preparar else "Extrayendo…", "mensajes": [], "terminado": False, "error": None, "inicio": time.time()}
    TRABAJOS[pid] = estado
    def salida(*a, **k):
        t = " ".join(str(x) for x in a).strip()
        if t:
            if k.get("end") == "\r" and estado["mensajes"] and estado["mensajes"][-1].startswith("…"):
                estado["mensajes"][-1] = "…" + t
            else:
                estado["mensajes"].append(("…" if k.get("end") == "\r" else "") + t)
            m = re.search(r"p[aá]gina\s+(\d+)\s*(?:/|de)\s*(\d+)", t)
            if m and int(m.group(2)):
                estado["progreso"] = round(100 * int(m.group(1)) / int(m.group(2)))
    def trabajo():
        os.makedirs(carpeta, exist_ok=True)
        reg = Registro(os.path.join(carpeta, "registro.txt"), salida=salida)
        reg.tty = True     # para ver el progreso página a página
        datos_extra = dict(extra or {})
        try:
            ruta_pdf = pdf
            if preparar:
                ruta_pdf, mas = preparar(salida)
                datos_extra.update(mas or {})
                estado["fase"] = "Extrayendo…"
            with CANDADO:
                ex.extraer(ruta_pdf, carpeta, juego=opciones["juego"], ocr=opciones["ocr"], imagenes_on=opciones["imagenes_on"],
                           ref=sistema.cargar_referencia(), progreso=reg, forzar=True)
                rp = os.path.join(carpeta, "proyecto.json")
                if opciones.get("para") or datos_extra:    # que el editor y «Construir módulo» recuerden la elección
                    pj = json.load(open(rp, encoding="utf-8"))
                    if opciones.get("para"):
                        pj["construir_para"] = opciones["para"]
                    pj.update(datos_extra)
                    with open(rp, "w", encoding="utf-8") as f:
                        json.dump(pj, f, ensure_ascii=False, indent=1)
                informe.generar(carpeta)
                estado["fase"] = "Construyendo el módulo…"; estado["progreso"] = 100
                co.construir(carpeta, progreso=salida, para=opciones.get("para"))
            estado["fase"] = "Listo"
        except Exception as e:  # noqa: BLE001
            estado["error"] = str(e).splitlines()[0] if str(e) else type(e).__name__
            reg.lineas.append(traceback.format_exc()); reg.guardar()
        estado["terminado"] = True
        estado["duracion"] = round(time.time() - estado["inicio"])
    threading.Thread(target=trabajo, daemon=True).start()


def _reconstruir_todo(proyectos):
    """Vuelve a construir todos los proyectos con la versión actual (mejoras de la herramienta y de los compendios)
    y los actualiza en la biblioteca."""
    pid = "biblioteca"
    estado = {"fase": "Reconstruyendo…", "mensajes": [], "terminado": False, "error": None, "inicio": time.time(), "progreso": 0}
    TRABAJOS[pid] = estado
    def trabajo():
        hechos, fallos = 0, []
        for k, p in enumerate(proyectos):
            estado["mensajes"].append(f"[{k + 1}/{len(proyectos)}] {p['titulo']}")
            try:
                with CANDADO:
                    co.construir(p["carpeta"], progreso=lambda *a, **kw: None, biblioteca=True)
                hechos += 1
            except Exception as e:  # noqa: BLE001
                fallos.append(p["titulo"]); estado["mensajes"].append(f"   ✘ {e}")
            estado["progreso"] = round(100 * (k + 1) / max(1, len(proyectos)))
        estado["mensajes"].append(f"{hechos} aventuras reconstruidas" + (f"; con errores: {', '.join(fallos)}" if fallos else ""))
        estado["fase"] = "Listo"; estado["terminado"] = True; estado["duracion"] = round(time.time() - estado["inicio"])
    threading.Thread(target=trabajo, daemon=True).start()
    return pid


def _lanzar_codex(base, e, opciones):
    """Descarga una aventura del Códex, elige su PDF principal y la convierte (el resto de PDF del paquete van a «extras»)."""
    pid = re.sub(r"[^A-Za-z0-9_\-]+", "-", codex.norm(e["slug"]).replace(" ", "-"))[:60].strip("-") or "codex"
    carpeta = os.path.join(base, pid)
    def preparar(salida):
        archivo = codex.descargar(e, progreso=salida)
        pdfs = codex.abrir_paquete(archivo, progreso=salida)
        if not pdfs:
            raise RuntimeError("El archivo descargado no contiene ningún PDF")
        elegido = next((p for p in pdfs if p["nombre"] == opciones.get("pdf")), pdfs[0])
        os.makedirs(carpeta, exist_ok=True)
        for viejo in os.listdir(carpeta):
            if viejo.lower().endswith(".pdf"):
                os.remove(os.path.join(carpeta, viejo))
        destino = os.path.join(carpeta, re.sub(r"[^\w\-. ]+", "_", elegido["nombre"]))
        shutil.copy2(elegido["ruta"], destino)
        otros = [p for p in pdfs if p is not elegido]
        if otros:
            os.makedirs(os.path.join(carpeta, "extras"), exist_ok=True)
            for p in otros:
                shutil.copy2(p["ruta"], os.path.join(carpeta, "extras", p["nombre"]))
            salida(f"Se convierte «{elegido['nombre']}» ({elegido['paginas']} pág.); los otros PDF del paquete están en la carpeta extras: "
                   + ", ".join(p["nombre"] for p in otros))
        return destino, {"codex": {"slug": e["slug"], "titulo": e["titulo"], "url": e["url"], "archivo": e.get("descarga"), "pdf": elegido["nombre"],
                                   "otros": [p["nombre"] for p in otros], "fecha": time.strftime("%Y-%m-%d")}}
    _lanzar(pid, None, carpeta, opciones, preparar=preparar, extra={})
    return pid


def lanzar(carpeta=None, puerto=8765, abrir=True):
    carpeta = os.path.abspath(carpeta or os.path.join(os.path.expanduser("~"), "marca2foundry-proyectos"))
    os.makedirs(carpeta, exist_ok=True)
    Manejador.servidor_carpeta = carpeta
    # ¿ya está abierta? (doble clic otra vez en el ejecutable): se abre el navegador en la que hay
    for p in range(puerto, puerto + 20):
        try:
            import urllib.request as _ur
            with _ur.urlopen(f"http://127.0.0.1:{p}/api/ping", timeout=0.4) as r:
                if json.loads(r.read().decode()).get("app") == "marca2foundry":
                    url = f"http://127.0.0.1:{p}/"
                    print(f"marca2foundry ya está abierto en {url}")
                    if abrir:
                        webbrowser.open(url)
                    return
        except Exception:  # noqa: BLE001
            continue
    srv = None
    for p in range(puerto, puerto + 20):
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", p), Manejador); break
        except OSError:
            continue
    if not srv:
        raise RuntimeError("No hay ningún puerto libre entre %d y %d" % (puerto, puerto + 19))
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"marca2foundry: interfaz en {url}\n  proyectos en {carpeta}\n  (cierra esta ventana o pulsa Ctrl+C para salir)")
    threading.Thread(target=sistema.comprobar_al_iniciar, kwargs={"progreso": lambda *a, **k: None}, daemon=True).start()
    if abrir:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nAdiós.")
