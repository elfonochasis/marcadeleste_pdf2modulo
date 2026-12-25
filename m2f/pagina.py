"""Página de inicio de la interfaz gráfica: proyectos, Códex de la Marca, biblioteca y ajustes."""
from . import ed_param
from .estilo import CSS, JS, JS_TEMA

_CSS = r"""
body{display:grid;grid-template-columns:232px minmax(0,1fr);min-height:100vh}
.marca{padding:24px 16px 26px;color:#fff;font:600 27px/1 var(--titulo)}.marca small{display:block;font:13.5px/1.4 var(--texto);color:var(--roca-tx);margin-top:8px}
aside .bajo{font-size:13px;display:flex;align-items:center;justify-content:space-between}
main{padding:26px clamp(16px,3vw,44px) 110px;min-width:0;max-width:1500px;width:100%}
.cab{display:flex;gap:10px 14px;align-items:center;flex-wrap:wrap;margin-bottom:18px}.cab h1{margin-right:auto}.sub{color:var(--tinta2);max-width:70ch;margin:-8px 0 18px}
#zona,.zona{border:2px dashed var(--azul);background:var(--papel);background-image:linear-gradient(var(--cuadro) 1px,transparent 1px),linear-gradient(90deg,var(--cuadro) 1px,transparent 1px);background-size:16px 16px;padding:18px 20px;margin-bottom:26px;display:flex;gap:12px 26px;align-items:center;flex-wrap:wrap}
#zona .ll,.zona .ll{flex:1 1 260px}#zona .ll b,.zona .ll b{font:600 21px/1.2 var(--titulo);display:block}#zona .opc{display:flex;gap:10px 16px;flex-wrap:wrap;align-items:end;font-size:13.5px}#zona .opc label{display:grid;gap:3px;color:var(--tinta2)}#zona .opc label.l{display:block;padding-bottom:7px;color:var(--tinta)}
body.arrastra::after{content:attr(data-suelta);text-align:center;position:fixed;inset:0;z-index:70;background:#174e7ceb;color:#fff;display:grid;place-items:center;font:600 40px var(--titulo);pointer-events:none;border:10px dashed #ffffff80}
.rej{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(390px,100%),1fr));gap:14px}
.pro{background:var(--papel);border:1px solid var(--linea);border-radius:4px;display:grid;grid-template-columns:116px minmax(0,1fr);min-height:172px;position:relative;content-visibility:auto;contain-intrinsic-size:auto 176px}
.pro.sel{border-color:var(--azul);box-shadow:0 0 0 2px var(--azul)}.pro .por,.cx .por{background:var(--roca2);position:relative;overflow:hidden;border-radius:3px 0 0 3px;display:block}
.por{background-image:linear-gradient(#ffffff14 1px,transparent 1px),linear-gradient(90deg,#ffffff14 1px,transparent 1px)!important;background-size:12px 12px!important}.pro .por img,.cx .por img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:top}
.pro .d,.cx .d{padding:12px 14px;display:flex;flex-direction:column;gap:5px;min-width:0}.pro h3,.cx h3{overflow-wrap:anywhere}.pro h3 a,.cx h3 a{color:inherit;text-decoration:none}.pro h3 a:hover{color:var(--azul)}.pro .acc,.cx .acc{margin-top:auto;padding-top:8px;display:flex;gap:6px;flex-wrap:wrap}
.pro .marcar{position:absolute;left:8px;top:8px;width:20px;height:20px;opacity:0}.pro:hover .marcar,.pro .marcar:focus-visible,.eligiendo .marcar{opacity:1}
#lote{position:fixed;left:50%;transform:translateX(-50%);bottom:18px;z-index:30;background:var(--papel);border:1px solid var(--azul);border-radius:4px;box-shadow:var(--sombra);padding:10px 14px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;max-width:calc(100vw - 32px)}
.vacio{border:1px solid var(--linea);background:var(--papel);padding:34px;text-align:center;color:var(--tinta2)}.vacio h3{color:var(--tinta);margin-bottom:6px}
#trabajos{display:grid;gap:10px;margin-bottom:20px}#trabajos:empty{display:none}.tra{background:var(--papel);border:1px solid var(--linea);border-radius:4px;padding:12px 16px}.tra.fin{border-color:var(--verde)}.tra.mal{border-color:var(--rojo)}
.tra .c{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.tra h3{flex:1;min-width:180px}.tra .prog{margin:8px 0}.tra details{font-size:13.5px}.tra summary{cursor:pointer;color:var(--tinta2);overflow-wrap:anywhere}.log{font:12.5px/1.5 ui-monospace,Consolas,monospace;background:var(--papel2);border:1px solid var(--linea2);padding:8px 10px;max-height:220px;overflow:auto;white-space:pre-wrap;margin-top:6px}
.filtros{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:10px}.filtros select{max-width:240px}.filtros label{font-size:14px;color:var(--tinta2);display:inline-flex;align-items:center;gap:6px}
.cx{background:var(--papel);border:1px solid var(--linea);border-radius:4px;display:grid;grid-template-columns:128px minmax(0,1fr);min-height:214px;content-visibility:auto;contain-intrinsic-size:auto 230px}
.cx .res{font-size:14px;color:var(--tinta2);display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;cursor:pointer}.cx .res.abierto{-webkit-line-clamp:unset}.cx .t{display:flex;gap:4px;flex-wrap:wrap}
.estante{margin-bottom:34px}.estante .c{display:flex;gap:8px;align-items:center;flex-wrap:wrap;border-bottom:2px solid var(--linea);padding-bottom:10px}.estante .c h2{margin-right:auto}.libros{display:grid;grid-template-columns:repeat(auto-fill,minmax(118px,1fr));gap:20px 16px;margin-top:18px}
.libro{position:relative;font-size:13.5px;line-height:1.3}.libro .por{aspect-ratio:3/4;background:var(--roca2);overflow:hidden;margin-bottom:6px;border:1px solid var(--linea)}.libro img{width:100%;height:100%;object-fit:cover;object-position:top;display:block}.libro small{display:block;font-size:12.5px}
.libro button{position:absolute;right:5px;top:5px;padding:4px;opacity:0}.libro:hover button,.libro button:focus-visible{opacity:1}
.aj{display:grid;gap:26px 40px}#sec-ajustes .aj{display:block;columns:2 380px;column-gap:44px}#sec-ajustes .aj section{break-inside:avoid;margin-bottom:28px}.aj section{border-top:2px solid var(--linea);padding-top:14px}#esp ul{list-style:none;padding:0;margin:10px 0 0;border:1px solid var(--linea);background:var(--papel)}#esp li{display:flex;gap:12px;align-items:center;padding:8px 12px;border-bottom:1px solid var(--linea2);min-height:52px}#esp li:last-child{border:0}#esp li span{flex:1}#esp small{display:block}#esp b{font-variant-numeric:tabular-nums}dialog label.fila{display:flex;gap:8px;align-items:flex-start;margin-bottom:6px}
.aj h2{margin-bottom:8px}.aj .acc{display:flex;gap:6px;flex-wrap:wrap;margin-top:12px}.aj ul{padding-left:20px;margin:6px 0;font-size:14px}
.notas{background:var(--papel);border:1px solid var(--linea);padding:8px 12px;font-size:14px;max-height:220px;overflow:auto;white-space:pre-wrap;margin-top:8px}.req{display:grid;grid-template-columns:22px 1fr;gap:4px;margin:4px 0}.nueva-v{background:var(--ambar-f);color:var(--ambar);padding:10px 14px;margin-bottom:18px;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
@media (max-width:820px){body{display:block}aside{height:auto;position:static}.marca{padding:16px 16px 14px}.marca small,.salas::before,aside .bajo span{display:none}.salas{flex-direction:row;overflow:auto;gap:4px;padding:0 12px}.salas button,.salas button.on{margin:0;flex:none}aside .bajo{position:absolute;right:0;top:0;margin:0;padding:6px 12px}main{padding-top:18px}}@media (max-width:560px){.cab .busq,.filtros .busq{flex:1 1 100%}.cab select,.filtros select{flex:1 1 42%;min-width:0;max-width:none}.filtros label:not(.busq){flex:1 1 100%}.filtros label:not(.busq) select{flex:1}}
"""

_JS = r"""
const g = (i) => document.getElementById(i), e = esc;
const lee = (k, d) => { try { const v = localStorage.getItem('m2f-' + k); return v === null ? d : v; } catch (_) { return d; } }, pon = (k, v) => { try { localStorage.setItem('m2f-' + k, v); } catch (_) {} };
const hace = (t) => { if (!t) return ''; const s = Date.now() / 1000 - t; return s < 90 ? 'ahora mismo' : s < 3600 ? `hace ${Math.round(s / 60)} min` : s < 86400 ? `hace ${Math.round(s / 3600)} h` : s < 86400 * 2 ? 'ayer' : s < 86400 * 30 ? `hace ${Math.round(s / 86400)} días` : new Date(t * 1000).toLocaleDateString('es'); };
const pl = (n, u, v) => `${n} ${n === 1 ? u : v}`;
const llano = (t) => String(t ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const demora = (f, ms = 120) => { let t; return () => { clearTimeout(t); t = setTimeout(f, ms); }; };
// ---------- opciones que se recuerdan
['juego', 'ocr', 'orden', 'filtro', 'cx-ord', 'cx-of', 'cx-est', 'cx-para', 'cx-ocr'].forEach(i => { const x = g(i), v = lee('op-' + i, null); if (v !== null && [...x.options].some(o => o.value === v)) x.value = v; x.addEventListener('change', () => pon('op-' + i, x.value)); });
// ---------- secciones
const SEC = ['proyectos', 'codex', 'competicion', 'biblioteca', 'ajustes'];
function abrir(s) {
  if (!SEC.includes(s)) s = 'proyectos'; SEC.forEach(x => g('sec-' + x).hidden = x !== s);
  document.querySelectorAll('.salas button').forEach(b => { const on = b.dataset.s === s; b.classList.toggle('on', on); on ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'); });
  if (location.hash.slice(1) !== s) history.replaceState(null, '', '#' + s);
  if (s === 'codex') { CX ? pintarCodex() : cargarCodex(false); post('/api/codex/visto'); g('n-codex').textContent = ''; }
  g('trabajos').hidden = !['proyectos', 'competicion'].includes(s); if (s === 'competicion') cargarLiga(); if (s === 'biblioteca') biblio(); if (s === 'ajustes' && !abrir.aj) { abrir.aj = true; diag(); espacio(); estadoSistema(false).then(() => estadoSistema(true)); }
  window.scrollTo(0, 0);
}
document.querySelectorAll('.salas button').forEach(b => b.onclick = () => abrir(b.dataset.s)); addEventListener('hashchange', () => abrir(location.hash.slice(1)));
// ---------- soltar PDF en cualquier parte
let arr = 0; const conArchivos = (ev) => [...(ev.dataTransfer?.types || [])].includes('Files');
addEventListener('dragenter', (ev) => { if (conArchivos(ev)) { arr++; document.body.dataset.suelta = enLiga() ? 'Suelta el PDF para preparar su ficha de competición' : 'Suelta los PDF para convertirlos'; document.body.classList.add('arrastra'); } }); addEventListener('dragleave', (ev) => { if (conArchivos(ev) && --arr <= 0) { arr = 0; document.body.classList.remove('arrastra'); } });
addEventListener('dragover', (ev) => { if (conArchivos(ev)) ev.preventDefault(); }); addEventListener('drop', (ev) => { if (!conArchivos(ev)) return; ev.preventDefault(); arr = 0; document.body.classList.remove('arrastra'); enLiga() ? subirLiga(ev.dataTransfer.files) : subirTodos(ev.dataTransfer.files); });
g('elegir').onclick = () => g('fich').click(); g('fich').onchange = () => { subirTodos(g('fich').files); g('fich').value = ''; };
const enLiga = () => !g('sec-competicion').hidden;
async function subirTodos(l) { abrir('proyectos'); for (const f of [...l]) await subir(f); }
async function subir(f) {
  if (/\.zip$/i.test(f.name)) { const quitar = avisar(`Abriendo ${f.name}…`, {ms: 0}), d = await post('/api/importar', f); quitar(); if (d.error) return avisar(`${f.name}: ${d.error}`, {tipo: 'mal'}); await cargar(); return avisar(`«${d.titulo}» está en tus proyectos.`, {tipo: 'bien', acciones: [['Editar', () => location.href = `/editor/${encodeURIComponent(d.id)}/`]]}); }
  if (!f.name.toLowerCase().endsWith('.pdf')) { avisar(`«${f.name}» no es un PDF ni una copia de un proyecto.`, {tipo: 'mal'}); return; }
  const q = new URLSearchParams({nombre: f.name, juego: g('juego').value, ocr: g('ocr').value, sin_imagenes: g('sinimg').checked ? '1' : ''});
  let quitar = avisar(`Subiendo ${f.name}…`, {ms: 0}), d = await post('/api/subir?' + q, f); quitar();
  if (d.existe) { if (!await dialogo({titulo: 'Ya hay un proyecto con este nombre', texto: `«${d.titulo}» se volverá a convertir desde cero. Los cambios que hiciste en el editor se guardan aparte, en «proyecto-anterior.json».`, aceptar: 'Volver a convertir'})) return;
    quitar = avisar(`Subiendo ${f.name}…`, {ms: 0}); d = await post('/api/subir?reemplazar=1&' + q, f); quitar(); }
  if (d.error) { avisar(d.error, {tipo: 'mal'}); return; } trabajos();
}
// ---------- trabajos en marcha (sobreviven a recargar la página)
const VISTOS = new Set(), TITULO0 = document.title; let sondeo = null;
async function trabajos() {
  clearTimeout(sondeo); const l = await api('/api/trabajos'); if (l.error) { sondeo = setTimeout(trabajos, 5000); return; }
  const cont = g('trabajos'), vivos = l.filter(t => !t.terminado);
  [...cont.children].forEach(x => { if (!l.some(t => t.id === x.dataset.id)) x.remove(); });
  l.forEach(t => { let x = [...cont.children].find(c => c.dataset.id === t.id);
    if (!x) { x = document.createElement('div'); x.dataset.id = t.id; x.innerHTML = '<div class="c"><h3></h3><span class="f"></span><span class="a"></span></div><div class="prog"><i></i></div><details><summary></summary><div class="log"></div></details>'; cont.appendChild(x); }
    const clave = [t.terminado, t.error].join(); x.className = 'tra ' + (t.error ? 'mal' : t.terminado ? 'fin' : ''); x.querySelector('h3').textContent = t.titulo;
    x.querySelector('.f').textContent = t.error ? '' : t.terminado ? `Terminado${t.duracion ? ' en ' + (t.duracion > 90 ? Math.round(t.duracion / 60) + ' min' : t.duracion + ' s') : ''}` : t.fase + (t.progreso ? ` ${t.progreso} %` : '');
    const p = x.querySelector('.prog'); p.hidden = t.terminado; p.classList.toggle('ind', !t.progreso); p.firstChild.style.width = (t.progreso || 0) + '%';
    x.querySelector('summary').textContent = t.error || t.mensajes[t.mensajes.length - 1] || 'Detalles'; const log = x.querySelector('.log'), abajo = log.scrollTop + log.clientHeight >= log.scrollHeight - 20; log.textContent = t.mensajes.join('\n'); if (abajo) log.scrollTop = 1e9;
    if (x._clave !== clave) { x._clave = clave; const a = x.querySelector('.a'); a.innerHTML = !t.terminado ? `<button data-x="cancelar">${ico('ban')} Cancelar</button>` : (t.error ? '' : t.forzar ? `<button data-x="forzar">Aplicar igualmente</button> ` : t.liga ? `<a class="b pri" href="/liga/${encodeURIComponent(t.liga)}/">${ico('trophy')} Abrir la ficha</a> ` : t.proyecto ? `<a class="b pri" href="/editor/${encodeURIComponent(t.id)}/">${ico('pencil')} Revisar</a> ` : '') + `<button class="mudo" data-x="quitar" title="Quitar de la lista" aria-label="Quitar de la lista">${ico('x')}</button>`;
      a.querySelectorAll('[data-x]').forEach(b => b.onclick = async () => { const c = b.dataset.x; b.disabled = true; if (c === 'forzar' && !await dialogo({titulo: 'Aplicar aunque se pierda algo', texto: `${t.mensajes.filter(m => m.includes('se perdería')).join('\n')}\n\nEl proyecto de ahora se guarda en «Copias anteriores».`, aceptar: 'Aplicar'})) { b.disabled = false; return; }
        await post(`/api/trabajos/${c === 'cancelar' ? c : 'quitar'}/` + encodeURIComponent(t.id)); c === 'forzar' ? reprocesar(t.forzar, true) : trabajos(); });
      if (t.terminado) { cargar(); cargarLiga(); if (CX) cargarCodex(false); if (!VISTOS.has(t.id + t.inicio) && trabajos.listo) { avisar(t.error ? `${t.titulo}: ${t.error}` : `${t.titulo}: terminado.`, {tipo: t.error ? 'mal' : 'bien'});
        if (document.hidden && window.Notification && Notification.permission === 'granted') new Notification('marca2foundry', {body: t.titulo + (t.error ? ': ' + t.error : ': terminado')}); } VISTOS.add(t.id + t.inicio); } } });
  trabajos.listo = true; document.title = vivos.length ? `(${vivos[0].progreso ? vivos[0].progreso + ' %' : '…'}) ${TITULO0}` : TITULO0;
  if (vivos.length) { sondeo = setTimeout(trabajos, document.hidden ? 3000 : 900); if (window.Notification && Notification.permission === 'default' && !trabajos.pedido && navigator.userActivation?.isActive) { trabajos.pedido = true; Notification.requestPermission(); } }
}
// ---------- proyectos
let PROY = null, AJ = {}; const ELEG = new Set();
async function cargar() { const d = await api('/api/proyectos'); if (d.error) return; PROY = d.proyectos; g('b-papelera').hidden = !d.papelera; g('b-papelera').lastChild.textContent = ` Papelera (${d.papelera})`; g('n-proyectos').textContent = PROY.length || '';
  [...ELEG].forEach(i => { if (!PROY.some(p => p.id === i)) ELEG.delete(i); }); pintarProy(); pintarAtrasadas(); }
// aventuras extraídas con una versión anterior de la aplicación o de los compendios
function pintarAtrasadas() { const n = PROY.filter(p => p.atrasado).length, c = g('atrasadas'); if (!n || AJ.reprocesar_solo) { c.innerHTML = ''; return; }
  c.innerHTML = `<div class="nueva-v">${ico('refresh-cw')} <span style="flex:1 1 300px">${n === 1 ? 'Hay 1 aventura extraída' : `Hay ${n} aventuras extraídas`} con una versión anterior. Al reprocesar se conservan tus cambios y solo se aplica lo que mejora.</span><button class="pri" data-r="ahora">Reprocesar</button><button data-r="siempre">Hacerlo siempre</button></div>`;
  c.querySelectorAll('[data-r]').forEach(b => b.onclick = async () => { b.disabled = true; if (b.dataset.r === 'siempre' && !await ponerReproceso(true)) { b.disabled = false; return; } c.innerHTML = ''; reprocesar(null); }); }
async function ponerReproceso(v) { const r = await post('/api/ajustes', JSON.stringify({reprocesar_solo: v}), 'application/json'); if (r.error) { avisar(r.error, {tipo: 'mal'}); return false; } AJ.reprocesar_solo = v; g('aj-rep').checked = v; return true; }
async function reprocesar(ids, forzar) { const d = await post('/api/reprocesar', JSON.stringify({ids, forzar}), 'application/json'); if (d.error) return avisar(d.error, {tipo: 'mal'}); if (enLiga()) abrir('proyectos'); window.scrollTo(0, 0); trabajos(); }
function estadoP(p) { return p.estropeado ? '<span class="tag roj">no se puede leer</span>' : !p.zip ? '<span class="tag">sin construir</span>' : p.pendiente ? '<span class="tag amb" title="Has cambiado el proyecto después de construirlo">cambios sin construir</span>' : `<span class="tag ver">${p.tipo === 'mundo' ? 'mundo creado' : 'módulo listo'}</span>`; }
function pintarProy() {
  if (!PROY) return; const q = llano(g('busca').value), f = g('filtro').value, o = g('orden').value;
  const l = PROY.filter(p => (!q || llano(p.titulo + ' ' + p.id).includes(q)) && (!f || (f === 'pend' ? p.pendiente || !p.zip : p.zip && !p.pendiente)));
  if (o === 'titulo') l.sort((a, b) => a.titulo.localeCompare(b.titulo, 'es', {numeric: true})); else if (o === 'fichas') l.sort((a, b) => b.actores - a.actores); else l.sort((a, b) => b.fecha - a.fecha);
  const c = g('proy'); c.className = l.length ? 'rej' : '';
  c.innerHTML = l.length ? l.map(p => { const u = `/editor/${encodeURIComponent(p.id)}/`; return `<article class="pro ${ELEG.has(p.id) ? 'sel' : ''}" data-id="${e(p.id)}"><a class="por" href="${u}" tabindex="-1" aria-hidden="true"><img src="/api/portada/${encodeURIComponent(p.id)}?v=${Math.round(p.fecha)}" loading="lazy" alt="" onerror="this.remove()"></a>
      <input type="checkbox" class="marcar" aria-label="Elegir ${e(p.titulo)}" ${ELEG.has(p.id) ? 'checked' : ''}>
      <div class="d"><h3><a href="${u}">${e(p.titulo)}</a></h3><small>${p.estropeado ? `El archivo del proyecto está dañado. Modificado ${hace(p.fecha)}.` : `${pl(p.actores, 'ficha', 'fichas')}, ${pl(p.objetos, 'objeto', 'objetos')}, ${pl(p.mapas, 'mapa', 'mapas')}<br>Para ${e(p.para)}. Modificado ${hace(p.fecha)}.`}</small><div>${estadoP(p)}</div>
      <div class="acc">${p.estropeado ? `<button class="pri" data-a="recuperar">${ico('undo-2')} Recuperar la última copia</button><button class="mal" data-a="borrar" title="Mover a la papelera" aria-label="Mover a la papelera">${ico('trash-2')}</button></div></div></article>` : `<a class="b ${p.pendiente || !p.zip ? '' : 'pri'}" href="${u}">${ico('pencil')} Editar</a><button class="${p.pendiente || !p.zip ? 'pri' : ''}" data-a="construir">${ico('hammer')} Construir</button><button data-a="mas" title="Más acciones" aria-label="Más acciones de ${e(p.titulo)}" aria-haspopup="menu">${ico('ellipsis')}</button></div></div></article>`}`; }).join('')
    : PROY.length ? '<div class="vacio"><h3>Ningún proyecto coincide</h3>Cambia la búsqueda o el filtro.</div>' : '<div class="vacio"><h3>Todavía no hay aventuras</h3>Suelta un PDF arriba, o busca una en el Códex y conviértela desde ahí.</div>';
  g('proy').classList.toggle('eligiendo', ELEG.size > 0); g('lote').hidden = !ELEG.size; g('lote-n').textContent = pl(ELEG.size, 'elegida', 'elegidas');
}
const proyDe = (el) => PROY.find(p => p.id === el.closest('.pro').dataset.id);
g('proy').addEventListener('change', (ev) => { if (!ev.target.matches('.marcar')) return; const p = proyDe(ev.target); ev.target.checked ? ELEG.add(p.id) : ELEG.delete(p.id); pintarProy(); });
g('proy').addEventListener('click', (ev) => { const b = ev.target.closest('[data-a]'); if (!b) return; const p = proyDe(b), id = encodeURIComponent(p.id);
  if (b.dataset.a === 'construir') return construir(p, b); if (b.dataset.a === 'borrar') return borrar([p]);
  if (b.dataset.a === 'recuperar') return ocupado(b, 'Recuperando…', () => post(`/api/historial/${id}/ultima`)).then(d => { cargar(); avisar(d.error || `«${d.titulo}» se ha recuperado de su última copia. Ábrelo y comprueba que está todo.`, {tipo: d.error ? 'mal' : 'bien', ms: 9000}); });
  menu(b, [['package', 'Construir el módulo', () => construir(p, b, 'modulo')], ['globe', 'Crear un mundo con la aventura', () => construir(p, b, 'mundo')], ['combine', 'Construir módulo y mundo', () => construir(p, b, 'ambos')], '-',
    p.zip && ['hard-drive-download', 'Instalar en Foundry', () => instalarEn('/api/instalar/' + id)], p.zip && ['download', 'Descargar el .zip', '/api/descargar/' + id], p.zip && '-',
    ['refresh-cw', 'Actualizar enlaces con los compendios', () => reenlazar(p)], ['trophy', 'Preparar para competición', () => crearLiga({proyecto: p.id}, p.titulo, p.para === 'Crónicas' ? 'cronicas' : 'aventuras')], p.fuente && ['wand-sparkles', 'Reprocesar conservando mis cambios', () => reprocesar([p.id])], p.fuente && ['zap', 'Volver a extraer desde cero', () => reextraer(p)], '-', ['history', 'Copias anteriores', () => copiasDe(p.id, p.titulo, () => { cargar(); avisar(`«${p.titulo}» ha vuelto a esa copia. Constrúyelo para aplicarlo.`, {tipo: 'bien', ms: 7000}); })], ['copy', 'Duplicar', () => duplicar(p)], ['archive', 'Guardar una copia para otro ordenador', () => exportar(p)], ['folder-open', 'Abrir la carpeta', () => post('/api/abrir/' + id)], '-', ['trash-2', 'Mover a la papelera', () => borrar([p]), 'mal']]); });
async function construir(p, b, crear) {
  const d = await ocupado(b, b.dataset.a === 'mas' ? '' : 'Construyendo…', () => post('/api/construir/' + encodeURIComponent(p.id) + (crear ? '?crear=' + crear : ''))); cargar();
  if (d.error) { avisar(`${p.titulo}: ${d.error}`, {tipo: 'mal'}); return; }
  const que = d.crear === 'mundo' ? 'mundo creado' : d.crear === 'ambos' ? 'módulo y mundo listos' : 'módulo listo';
  avisar(`${p.titulo}: ${que}.`, {tipo: 'bien', ms: 15000, acciones: [...(d.avisos?.length ? [[pl(d.avisos.length, 'aviso', 'avisos'), () => verAvisos(d.avisos)]] : []), ['Instalar en Foundry', () => instalarEn('/api/instalar/' + encodeURIComponent(p.id))], ['Descargar .zip', () => location.href = '/api/descargar/' + encodeURIComponent(p.id)]]});
}
async function duplicar(p) { const quitar = avisar('Duplicando…', {ms: 0}), d = await post('/api/duplicar/' + encodeURIComponent(p.id)); quitar(); if (d.error) return avisar(d.error, {tipo: 'mal'}); await cargar(); avisar(`Hay una copia de «${p.titulo}», con su propio identificador en Foundry.`, {tipo: 'bien', acciones: [['Editarla', () => location.href = `/editor/${encodeURIComponent(d.id)}/`]]}); }
async function exportar(p) { let pdf = false; const t = dialogo({titulo: `Guardar una copia de «${p.titulo}»`, texto: 'Se descarga un .zip con los datos y las imágenes del proyecto. Para abrirlo en otro ordenador, suéltalo en esta misma página.', html: p.fuente ? '<label class="fila"><input type="checkbox" id="ex-pdf"> Incluir también el PDF (hace falta para ver sus páginas en el editor)</label>' : '', aceptar: 'Descargar'}); const x = g('ex-pdf'); if (x) x.onchange = () => pdf = x.checked; if (await t) location.href = `/api/exportar/${encodeURIComponent(p.id)}${pdf ? '?pdf=1' : ''}`; }
async function reenlazar(p) { const d = await post('/api/reenlazar/' + encodeURIComponent(p.id)); cargar(); if (d.error) return avisar(d.error, {tipo: 'mal'});
  const n = d.fichas + d.conjuros + d.objetos; avisar(n || d.enlaces_rotos ? `${p.titulo}: cambian ${d.fichas} fichas, ${d.conjuros} conjuros y ${d.objetos} objetos.${d.enlaces_rotos ? ` ${d.enlaces_rotos} enlaces ya no existen en los compendios.` : ''} Construye para aplicarlo.` : `${p.titulo}: los enlaces ya estaban al día.`, {tipo: 'bien', ms: 7000}); }
async function reextraer(p) { if (!await dialogo({titulo: `Volver a extraer «${p.titulo}» desde cero`, texto: 'Se lee otra vez el PDF con la versión actual de la herramienta. El proyecto se rehace desde cero; lo que cambiaste en el editor se guarda aparte, en «proyecto-anterior.json».', aceptar: 'Volver a extraer'})) return;
  const d = await post('/api/reextraer/' + encodeURIComponent(p.id)); if (d.error) return avisar(d.error, {tipo: 'mal'}); window.scrollTo(0, 0); trabajos(); }
async function borrar(l) { const hechos = []; for (const p of l) { const d = await post('/api/borrar/' + encodeURIComponent(p.id)); if (d.error) avisar(`${p.titulo}: ${d.error}`, {tipo: 'mal'}); else hechos.push(d.papelera); } ELEG.clear(); await cargar();
  if (hechos.length) avisar(hechos.length === 1 ? `«${l[0].titulo}» está en la papelera.` : `${hechos.length} proyectos están en la papelera.`, {acciones: [['Deshacer', async () => { for (const h of hechos) await post('/api/restaurar/' + encodeURIComponent(h)); cargar(); }]]}); }
g('b-papelera').onclick = async () => { const l = await api('/api/papelera'); if (l.error) return; const d = document.createElement('dialog');
  d.innerHTML = `<div class="cd"><h3>Papelera</h3>${l.map(x => `<div class="filtros"><span style="flex:1"><b>${e(x.titulo)}</b><br><small>${hace(x.fecha)}</small></span><button data-r="${e(x.nombre)}">${ico('undo-2')} Restaurar</button></div>`).join('') || '<p>Está vacía.</p>'}<div class="pie">${l.length ? '<button class="mal vaciar">Vaciar</button>' : ''}<button class="cerrar">Cerrar</button></div></div>`;
  document.body.appendChild(d); d.onclose = () => d.remove(); d.querySelector('.cerrar').onclick = () => d.close(); d.showModal();
  d.querySelectorAll('[data-r]').forEach(b => b.onclick = async () => { const r = await post('/api/restaurar/' + encodeURIComponent(b.dataset.r)); if (r.error) return avisar(r.error, {tipo: 'mal'}); b.closest('.filtros').remove(); cargar(); });
  const v = d.querySelector('.vaciar'); if (v) v.onclick = async () => { d.close(); if (await dialogo({titulo: 'Vaciar la papelera', texto: `Se borrarán para siempre ${pl(l.length, 'proyecto', 'proyectos')}. No se puede deshacer.`, aceptar: 'Borrar para siempre', peligro: true})) { const r = await post('/api/papelera/vaciar'); if (r.error) avisar(r.error, {tipo: 'mal'}); cargar(); } }; };
// varias a la vez
const elegidos = () => PROY.filter(p => ELEG.has(p.id));
g('lote-todas').onclick = () => { document.querySelectorAll('#proy .pro').forEach(x => ELEG.add(x.dataset.id)); pintarProy(); }; g('lote-no').onclick = () => { ELEG.clear(); pintarProy(); };
g('lote-con').onclick = async () => { const l = elegidos().map(p => p.id); ELEG.clear(); pintarProy(); const d = await post('/api/construir_varios', JSON.stringify({ids: l}), 'application/json'); if (d.error) avisar(d.error, {tipo: 'mal'}); window.scrollTo(0, 0); trabajos(); };
g('lote-ins').onclick = async () => { const l = elegidos().filter(p => p.zip); if (!l.length) return avisar('Ninguna de las elegidas está construida.', {tipo: 'mal'}); ELEG.clear(); pintarProy(); for (const p of l) if (!await instalarEn('/api/instalar/' + encodeURIComponent(p.id))) break; };
g('lote-bor').onclick = () => borrar(elegidos());
g('busca').oninput = demora(pintarProy); g('orden').addEventListener('change', pintarProy); g('filtro').addEventListener('change', pintarProy);
// ---------- competición (flujo aparte: ni crea proyectos ni construye módulos)
let LIGA = null;
async function cargarLiga() { const d = await api('/api/liga'); if (d.error) return; LIGA = d; g('n-competicion').textContent = d.length || ''; const q = llano(g('lg-q').value), l = d.filter(x => !q || llano(x.titulo + ' ' + x.codigo).includes(q)); const c = g('lg'); c.className = l.length ? 'rej' : ''; g('lg-q').parentNode.hidden = d.length < 5;
  c.innerHTML = l.map(x => { const u = `/liga/${encodeURIComponent(x.id)}/`, ok = x.pasos.filter(p => p === 'ok').length; return `<article class="pro" data-id="${e(x.id)}"><a class="por" href="${u}" tabindex="-1" aria-hidden="true"><img src="/api/liga/${encodeURIComponent(x.id)}/pagina/1?ancho=400" loading="lazy" alt="" onerror="this.remove()"></a><div class="d"><h3><a href="${u}">${e(x.titulo)}</a></h3>
    <small><b>${e(x.codigo)}</b>, versión ${e(x.version)}<br>Rango ${x.rango}, para nivel ${x.nivel}, ${String(x.duracion).replace('.', ',')} horas. Modificada ${hace(x.fecha)}.</small><div>${x.errores || x.pendientes ? `<span class="tag amb">borrador, ${ok} de ${x.pasos.length} pasos</span>` : '<span class="tag ver">lista para publicar</span>'}${x.errores ? ` <span class="tag roj">${pl(x.errores, 'regla incumplida', 'reglas incumplidas')}</span>` : ''}</div>
    <div class="acc"><a class="b pri" href="${u}">${ico('pencil')} Editar</a><a class="b" href="/api/liga/${encodeURIComponent(x.id)}/documento.pdf">${ico('download')} PDF</a><button data-l="mas" title="Más acciones" aria-label="Más acciones de ${e(x.titulo)}" aria-haspopup="menu">${ico('ellipsis')}</button></div></div></article>`; }).join('') || (d.length ? '<div class="vacio"><h3>Ninguna ficha coincide</h3></div>' : '<div class="vacio"><h3>Todavía no hay fichas</h3>Elige un PDF, una aventura del Códex o un proyecto que ya tengas.</div>'); }
g('lg-q').oninput = demora(cargarLiga);
g('lg').addEventListener('click', (ev) => { const b = ev.target.closest('[data-l]'); if (!b) return; const x = LIGA.find(y => y.id === b.closest('.pro').dataset.id), u = '/api/liga/' + encodeURIComponent(x.id);
  menu(b, [['package', 'Descargar todo en un .zip', u + '/documento.zip'], ['file-text', 'Descargar en Word', u + '/documento.docx'], ['list-checks', 'Descargar el informe de mesa', u + '/documento.pdf?para=informe'], ['download', 'Descargar el JSON para la web', u + '/documento.json'], '-',
    ['split', 'Duplicar como otro capítulo', async () => { const d = await post(u + '/duplicar'); if (d.error) return avisar(d.error, {tipo: 'mal'}); cargarLiga(); avisar(`Creado el capítulo «${d.capitulo}» de «${x.titulo}».`, {tipo: 'bien', acciones: [['Abrir', () => location.href = `/liga/${encodeURIComponent(d.id)}/`]]}); }], '-',
    ['trash-2', 'Eliminar la ficha', async () => { const d = await post(u + '/borrar'); if (d.error) return avisar(d.error, {tipo: 'mal'}); cargarLiga(); avisar(`Se ha eliminado la ficha de «${x.titulo}».`, {acciones: [['Deshacer', async () => { await post('/api/liga/restaurar/' + encodeURIComponent(d.papelera)); cargarLiga(); }]]}); }, 'mal']]); });
async function pideLiga(titulo, rama, pdf) { const d = document.createElement('dialog'); return new Promise(res => { d.innerHTML = `<form method="dialog"><h3>Preparar para competición</h3><p>Se crea una Ficha de Liga de «${e(titulo)}». La aventura y sus módulos no cambian.</p><div class="aj" style="grid-template-columns:1fr;gap:12px">
    ${pdf ? `<label>El PDF está escrito para <select name="juego"><option value="aventuras">Aventuras en la Marca del Este</option><option value="cronicas">Crónicas de la Marca</option></select></label>` : ''}<label>Se jugará en la rama <select name="rama"><option value="aventuras">Clásica (AME)</option><option value="cronicas">Crónicas (CRM)</option></select></label>
    <label>Rango <select name="rango"><option value="">según los niveles de la aventura</option><option value="1">R1, niveles 1 a 3</option><option value="2">R2, niveles 4 a 6</option><option value="3">R3, niveles 7 a 9</option><option value="4">R4, nivel 10 o más</option></select></label></div><div class="pie"><button type="button" class="no">Cancelar</button><button class="pri">Preparar la ficha</button></div></form>`;
  document.body.appendChild(d); let v = null; const s = (n) => d.querySelector(`[name=${n}]`); s('rama').value = rama; if (pdf) s('juego').onchange = () => { s('rama').value = s('juego').value; }; d.querySelector('.no').onclick = () => d.close(); d.querySelector('form').onsubmit = () => { v = {rama: s('rama').value, rango: s('rango').value, ...(pdf ? {juego: s('juego').value} : {})}; }; d.onclose = () => { d.remove(); res(v); }; d.showModal(); }); }
async function crearLiga(de, titulo, rama) { const o = await pideLiga(titulo, rama); if (!o) return; const quitar = avisar('Preparando la ficha…', {ms: 0}), d = await post('/api/liga/crear?' + new URLSearchParams({...de, ...o})); quitar(); if (d.error) return avisar(d.error, {tipo: 'mal'});
  if (d.listo) { location.href = `/liga/${encodeURIComponent(d.id)}/`; return; } abrir('competicion'); trabajos(); }
async function subirLiga(l) { for (const f of [...l]) { if (!f.name.toLowerCase().endsWith('.pdf')) { avisar(`«${f.name}» no es un PDF.`, {tipo: 'mal'}); continue; } const o = await pideLiga(f.name.replace(/\.pdf$/i, ''), 'aventuras', true); if (!o) continue;
  const quitar = avisar(`Subiendo ${f.name}…`, {ms: 0}), d = await post('/api/liga/crear?' + new URLSearchParams({nombre: f.name, ...o}), f); quitar(); if (d.error) avisar(d.error, {tipo: 'mal'}); trabajos(); } }
let PAR = null; const parGuarda = demora(async () => { const r = await post('/api/liga/parametros', JSON.stringify(PAR.valores), 'application/json'); if (r.error) return avisar(r.error, {tipo: 'mal'}); parAvisos(r); }, 400);
function parAvisos(r) { g('par-av').innerHTML = r.problemas.map(t => `<div class="par-av mal">${ico('triangle-alert')} ${e(t)}</div>`).join('') + (r.fuera.length ? `<div class="par-av">${ico('triangle-alert')} Te apartas del reglamento en: ${e(r.fuera.join('; '))}. Se dirá en la guía, porque los resultados dejan de poder compararse con los de otras ligas.</div>` : ''); }
async function parAbre(si) { g('lg-vista').hidden = si; g('lg-par').hidden = !si; if (!si) return; window.scrollTo(0, 0); const d = await api('/api/liga/parametros'); if (d.error) return avisar(d.error, {tipo: 'mal'}); PAR = d; parPinta(); parGuarda(); }
const parPinta = () => formParametros(g('par'), PAR.grupos, PAR.valores, parGuarda);
g('lg-ajustes').onclick = () => parAbre(true); g('par-vuelve').onclick = () => parAbre(false);
g('par-mas').onclick = (ev) => menu(ev.currentTarget, [['download', 'Guardar en un archivo', () => { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify({parametros_liga: soloCambios(PAR.grupos, PAR.valores)}, null, 1)], {type: 'application/json'})); a.download = 'parametros de competicion.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); }],
  ['upload', 'Cargar de un archivo', () => { const f = document.createElement('input'); f.type = 'file'; f.accept = '.json,application/json'; f.onchange = async () => { let d; try { d = JSON.parse(await f.files[0].text()).parametros_liga; } catch (_) {} if (!d || typeof d !== 'object') return avisar('Ese archivo no contiene parámetros de competición.', {tipo: 'mal'}); const r = await post('/api/liga/parametros', JSON.stringify(d), 'application/json'); if (r.error) return avisar(r.error, {tipo: 'mal'}); PAR.valores = r.valores; parPinta(); parAvisos(r); avisar('Parámetros cargados.', {tipo: 'bien'}); }; f.click(); }], '-',
  ['undo-2', 'Volver a los valores del reglamento', async () => { const antes = soloCambios(PAR.grupos, PAR.valores), r = await post('/api/liga/parametros', '{}', 'application/json'); if (r.error) return avisar(r.error, {tipo: 'mal'}); PAR.valores = r.valores; parPinta(); parAvisos(r); avisar('Todos los parámetros vuelven a los del reglamento.', {acciones: [['Deshacer', async () => { const x = await post('/api/liga/parametros', JSON.stringify(antes), 'application/json'); PAR.valores = x.valores; parPinta(); parAvisos(x); }]]}); }]]);
g('lg-pdf').onclick = () => g('lg-f').click(); g('lg-f').onchange = () => { subirLiga(g('lg-f').files).then(() => g('lg-f').value = ''); }; g('lg-cx').onclick = () => { abrir('codex'); avisar('Busca la aventura, abre su menú de los tres puntos y elige «Preparar para competición».', {ms: 9000}); };
g('lg-pr').onclick = () => { if (!PROY?.length) return avisar('Todavía no hay proyectos.'); menu(g('lg-pr'), PROY.slice(0, 14).map(p => ['map', p.titulo, () => crearLiga({proyecto: p.id}, p.titulo, p.para === 'Crónicas' ? 'cronicas' : 'aventuras')])); };
// ---------- biblioteca
async function biblio() {
  const d = await api('/api/biblioteca'); if (d.error) return; g('bib-auto').checked = d.automatica;
  g('bib').innerHTML = d.bibliotecas.map(b => `<section class="estante"><div class="c"><h2>${e(b.titulo.split(':')[0])}</h2>${b.version ? `<small>versión ${e(b.version)}, ${pl(b.aventuras.length, 'aventura', 'aventuras')}</small><button class="pri" data-i="${b.juego}">${ico('hard-drive-download')} Instalar en Foundry</button><a class="b" href="/api/biblioteca/zip/${b.juego}">${ico('download')} Descargar .zip</a>` : ''}</div>
    ${b.aventuras.length ? `<div class="libros">${b.aventuras.map(a => `<div class="libro"><div class="por"><img loading="lazy" alt="" src="/api/biblioteca/portada/${b.juego}/${encodeURIComponent(a.id)}?v=${encodeURIComponent(a.fecha)}" onerror="this.remove()"></div>${e(a.titulo)}<small>${e(a.fecha.slice(0, 10).split('-').reverse().join('/'))}</small><button data-j="${b.juego}" data-m="${e(a.id)}" data-t="${e(a.titulo)}" title="Quitar de la biblioteca" aria-label="Quitar ${e(a.titulo)}">${ico('x')}</button></div>`).join('')}</div>` : '<p><small>Vacía. Se llena al construir aventuras para este reglamento.</small></p>'}</section>`).join('');
  g('bib').querySelectorAll('[data-i]').forEach(b => b.onclick = () => ocupado(b, 'Instalando…', () => instalarEn('/api/biblioteca/instalar/' + b.dataset.i)));
  g('bib').querySelectorAll('[data-m]').forEach(b => b.onclick = async () => { if (!await dialogo({titulo: `Quitar «${b.dataset.t}»`, texto: 'Se quita del módulo de la biblioteca. El proyecto no se borra: al volver a construirlo se añade otra vez.', aceptar: 'Quitar'})) return; await ocupado(b, '', () => post(`/api/biblioteca/quitar/${b.dataset.j}/${encodeURIComponent(b.dataset.m)}`)); biblio(); });
}
g('bib-auto').onchange = (ev) => post('/api/biblioteca/ajustes?automatica=' + (ev.target.checked ? 1 : 0));
g('bib-rec').onclick = async () => { if (!await dialogo({titulo: 'Reconstruir todas las aventuras', texto: 'Se vuelven a construir todos tus proyectos con la versión actual de la herramienta y de los compendios, y se actualizan en la biblioteca. Puede tardar unos minutos; mientras tanto puedes seguir usando el programa.', aceptar: 'Reconstruir'})) return;
  const d = await post('/api/biblioteca/reconstruir'); if (d.error) return avisar(d.error, {tipo: 'mal'}); abrir('proyectos'); trabajos(); };
// ---------- ajustes
const md = (t) => e(t).replace(/^#+\s*(.*)$/gm, '<b>$1</b>').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/^[-*]\s+/gm, '• ');
async function estadoApp(forzar) {
  const d = await api('/api/version' + (forzar ? '?forzar=1' : '')); if (d.caido) return; const u = d.ultima; g('ver').textContent = 'Versión ' + d.actual;
  g('app').innerHTML = `Tienes la versión <b>${e(d.actual)}</b> (${{ejecutable: 'ejecutable', git: 'copia de git', codigo: 'código'}[d.modo]}). ${d.hay_nueva ? `<b class="ok">Hay una versión nueva: ${e(u.version)}.</b>` : u ? '<span class="ok">Es la última.</span>' : ''} ${u ? `<a href="${e(web(u.url))}" target="_blank" rel="noopener">Ver en GitHub</a>` : ''}
    ${d.error ? `<p class="err">${e(d.error)}</p>` : ''}${u && u.notas && d.hay_nueva ? `<div class="notas">${md(u.notas)}</div>` : ''}<div class="acc">${d.hay_nueva && d.puede ? `<button class="pri" id="act-app">${ico('download')} Actualizar la aplicación</button>` : ''}<button id="bus-app">${ico('refresh-cw')} Buscar de nuevo</button></div>`;
  g('bus-app').onclick = (ev) => ocupado(ev.currentTarget, 'Buscando…', () => estadoApp(true)); if (g('act-app')) g('act-app').onclick = (ev) => actualizarApp(ev.currentTarget);
  g('aviso-app').innerHTML = d.hay_nueva ? `<div class="nueva-v">${ico('download')} <span>Hay una versión nueva de marca2foundry: <b>${e(u.version)}</b>.</span><button>Ver novedades</button></div>` : ''; const b = g('aviso-app').querySelector('button'); if (b) b.onclick = () => abrir('ajustes'); g('n-ajustes').textContent = d.hay_nueva ? 'nueva' : '';
}
async function actualizarApp(b) {
  if (!await dialogo({titulo: 'Actualizar la aplicación', texto: 'Se descarga e instala la última versión y el programa se reinicia. Tus proyectos no se tocan.', aceptar: 'Actualizar'})) return;
  const d = await ocupado(b, 'Actualizando…', () => post('/api/actualizar_app')); if (!d.ok) { avisar('No se ha podido actualizar: ' + (d.mensaje || d.error), {tipo: 'mal'}); return; }
  g('app').innerHTML = `<b class="ok">${e(d.mensaje)}</b><br><small>La página se recargará cuando el programa vuelva a estar en marcha.</small>`;
  const esperar = async (n) => { try { const r = await fetch('/api/ping'); if (r.ok) { location.reload(); return; } } catch (_) {} if (n < 120) setTimeout(() => esperar(n + 1), 1500); }; setTimeout(() => esperar(0), 3000);
}
async function estadoSistema(consultar) {
  const d = await api('/api/sistema' + (consultar ? '' : '?local=1')); if (d.error && !d.resumen) { g('sis').innerHTML = `<p class="err">${e(d.error)}</p>`; return; }
  const r = (j) => d.resumen[j] ? `${d.resumen[j].criaturas} criaturas, ${d.resumen[j].conjuros} conjuros, ${d.resumen[j].objetos} objetos y ${d.resumen[j].tablas} tablas` : '—', c = d.ultimos_cambios;
  g('sis').innerHTML = `En uso, la versión <b>${e(d.version || '—')}</b>${d.fecha ? ` del ${e(String(d.fecha).slice(0, 10).split('-').reverse().join('/'))}` : ''}${d.commit ? ` <small>(${e(d.commit)})</small>` : ''}. ${d.hay_nueva ? '<b class="ok">Hay cambios nuevos en GitHub.</b>' : d.remota ? '<span class="ok">Al día.</span>' : consultar ? '' : '<small>Comprobando…</small>'}
    <ul><li>Aventuras: ${r('aventuras')}</li><li>Crónicas: ${r('cronicas')}</li></ul>${d.error ? `<p class="err">${e(d.error)}</p>` : ''}
    ${c ? `<details><summary>Última actualización (${e(c.fecha)}): ${c.total.nuevas} nuevas, ${c.total.cambiadas} modificadas, ${c.total.quitadas} quitadas</summary><ul>${Object.entries(c.packs).map(([p, v]) => `<li><b>${e(p)}</b>: ${[v.nuevas.length ? `${v.nuevas.length} nuevas (${e(v.nuevas.slice(0, 8).join(', '))}${v.nuevas.length > 8 ? '…' : ''})` : '', v.cambiadas.length ? `${v.cambiadas.length} modificadas` : '', v.quitadas.length ? `${v.quitadas.length} quitadas (${e(v.quitadas.slice(0, 5).join(', '))})` : ''].filter(Boolean).join('; ')}</li>`).join('') || '<li>Sin cambios en el contenido.</li>'}</ul></details>` : ''}
    <div class="acc"><button class="${d.hay_nueva ? 'pri' : ''}" id="s-act">${ico('refresh-cw')} Actualizar compendios</button><button id="s-for" title="Descarga y regenera aunque no haya cambios">Volver a descargar</button><button id="s-ree">Revisar los enlaces de todos los proyectos</button></div>`;
  g('s-act').onclick = (ev) => actualizarSistema(ev.currentTarget, false); g('s-for').onclick = (ev) => actualizarSistema(ev.currentTarget, true); g('s-ree').onclick = (ev) => reenlazarTodos(ev.currentTarget);
}
async function actualizarSistema(b, forzar) { const d = await ocupado(b, 'Descargando…', () => post('/api/actualizar' + (forzar ? '?forzar=1' : ''))); await estadoSistema(true); diag();
  avisar(d.error || (d.mensajes || []).join('\n') || 'Compendios comprobados.', {tipo: d.error ? 'mal' : 'bien', ms: 9000, acciones: d.actualizado ? [['Revisar los enlaces de los proyectos', () => reenlazarTodos(g('s-ree'))]] : []}); }
async function reenlazarTodos(b) { const d = await ocupado(b, 'Revisando…', () => post('/api/reenlazar_todos')); cargar(); if (d.error) return avisar(d.error, {tipo: 'mal'});
  const c = d.proyectos.filter(p => p.error || p.fichas + p.conjuros + p.objetos), l = c.map(p => `${p.titulo}: ${p.error ? 'error, ' + p.error : `${p.fichas} fichas, ${p.conjuros} conjuros, ${p.objetos} objetos`}`);
  dialogo({titulo: 'Enlaces revisados', texto: c.length ? `Cambian ${pl(c.length, 'proyecto', 'proyectos')} de ${d.proyectos.length}:\n\n${l.join('\n')}\n\nVuelve a construirlos para aplicarlo.` : `Los ${d.proyectos.length} proyectos ya estaban al día.`, cancelar: '', aceptar: 'Cerrar'}); }
async function diag() { const d = await api('/api/diagnostico'); if (d.error) return; g('diag').innerHTML = d.requisitos.map(x => `<div class="req ${x.ok ? '' : 'err'}"><span class="${x.ok ? 'ok' : 'err'}">${ico(x.ok ? 'check' : 'triangle-alert')}</span><span>${e(x.texto)}${!x.ok && x.ayuda ? `<br><small>${e(x.ayuda)}</small>` : ''}</span></div>`).join('');
  g('fd').innerHTML = d.foundry ? `Se instala en <b style="overflow-wrap:anywhere">${e(d.foundry)}</b>${d.foundry_elegida ? '' : ' (encontrada automáticamente)'}.` : 'No se ha encontrado la carpeta de datos de Foundry en este ordenador.'; g('fd').dataset.v = d.foundry || ''; }
g('fd-b').onclick = async () => { const v = await dialogo({titulo: 'Carpeta de datos de Foundry', texto: 'La carpeta «Data», la que contiene «modules» y «worlds». Déjala vacía para buscarla automáticamente.', campo: {valor: g('fd').dataset.v}, aceptar: 'Guardar'}); if (v === null) return;
  const d = await post('/api/ajustes', JSON.stringify({foundry_data: v}), 'application/json'); avisar(d.error || 'Carpeta guardada.', {tipo: d.error ? 'mal' : 'bien'}); diag(); };
g('aj-rep').onchange = async (ev) => { if (!await ponerReproceso(ev.target.checked)) ev.target.checked = !ev.target.checked; else { pintarAtrasadas(); if (ev.target.checked && PROY.some(p => p.atrasado)) reprocesar(null); } };
api('/api/ajustes').then(d => { AJ = d; g('aj-rep').checked = !!d.reprocesar_solo; if (PROY) pintarAtrasadas(); const v = d.visibilidad || {}; listaVer(g('aj-ver'), v, VER_BASE, async (k, x) => { if (x) v[k] = x; else delete v[k]; const r = await post('/api/ajustes', JSON.stringify({visibilidad: v}), 'application/json'); if (r.error) avisar(r.error, {tipo: 'mal'}); }); });
// ---------- espacio en el disco
const ESP = [['vistas', 'Vistas previas', 'Páginas y miniaturas; se vuelven a crear solas.'], ['propias', 'Imágenes que ya no se usan', 'Recortes y mapas unidos que no salen en ningún proyecto ni en sus copias.'], ['codex', 'Descargas del Códex', 'Los archivos originales. Se pueden volver a descargar.'], ['papelera', 'Papelera', 'Proyectos y fichas eliminados. No se podrán recuperar.', 1]];
function pintaEsp(d) { g('esp').innerHTML = `Tus proyectos ocupan <b>${tamano(d.total)}</b>.<ul>${ESP.map(([k, n, t]) => { const p = d.partes[k]; return `<li><span>${n}<small>${t}</small></span><b>${tamano(p.tam)}</b>${p.n ? `<button data-k="${k}" aria-label="Borrar: ${n}">Borrar</button>` : ''}</li>`; }).join('')}</ul>`; }
async function espacio() { const d = await api('/api/espacio'); if (!d.error) pintaEsp(d); }
g('esp').onclick = async (ev) => { const b = ev.target.closest('[data-k]'); if (!b) return; const x = ESP.find(y => y[0] === b.dataset.k); if (x[3] && !await dialogo({titulo: 'Vaciar la papelera', texto: 'Se borrarán para siempre los proyectos y las fichas de competición que hay en ella.', aceptar: 'Borrar para siempre', peligro: true})) return;
  const d = await ocupado(b, 'Borrando…', () => post('/api/espacio', JSON.stringify({que: x[0]}), 'application/json')); if (d.error) return avisar(d.error, {tipo: 'mal'}); pintaEsp(d); cargar(); avisar(`Se han liberado ${tamano(d.liberado)}.`, {tipo: 'bien'}); };
const tema = g('tema'); tema.value = lee('tema', ''); tema.onchange = () => ponerTema(tema.value);
g('b-tema').onclick = () => { const v = document.documentElement.dataset.tema === 'oscuro' ? 'claro' : 'oscuro'; ponerTema(v); tema.value = v; };
g('cerrar').onclick = async () => { if (!await dialogo({titulo: 'Cerrar marca2foundry', texto: 'La página dejará de funcionar hasta que vuelvas a abrir el programa.', aceptar: 'Cerrar el programa'})) return; { let r = await post('/api/cerrar'); if (r.vivos) { if (!await dialogo({titulo: 'Hay un trabajo a medias', texto: `${r.error}. Si cierras ahora, se pierde lo que lleva hecho.`, aceptar: 'Cerrar igualmente', cancelar: 'Seguir', peligro: true})) return; r = await post('/api/cerrar?forzar=1'); } if (r.error && !r.caido) return avisar(r.error, {tipo: 'mal'}); } document.body.innerHTML = '<main><h1>marca2foundry se ha cerrado</h1><p>Ya puedes cerrar esta pestaña.</p></main>'; document.body.style.display = 'block'; };
// ---------- Códex de la Marca
let CX = null;
async function cargarCodex(forzar) {
  g('cx-info').textContent = forzar ? 'Actualizando el catálogo…' : 'Cargando el catálogo…'; const d = await api('/api/codex' + (forzar ? '?forzar=1' : '')); if (!d.entradas) { g('cx-info').innerHTML = '<span class="err">No se ha podido cargar el catálogo.</span>'; return; }
  CX = d; CX.entradas.forEach(x => x._b = llano([x.titulo, x.resumen, x.autores.join(' '), x.etiquetas.join(' '), x.categorias.join(' ')].join(' ')));
  const lin = [...new Set(CX.entradas.map(x => x.linea).filter(Boolean))].sort(), sl = g('cx-linea'), v = sl.value;
  sl.innerHTML = '<option value="">Todas las líneas</option>' + lin.map(l => `<option>${e(l)}</option>`).join('') + '<option value="-">Sin línea (comunidad, oneshots…)</option>'; sl.value = v;
  if (g('sec-codex').hidden) g('n-codex').textContent = CX.entradas.filter(x => x.nueva).length ? pl(CX.entradas.filter(x => x.nueva).length, 'nueva', 'nuevas') : ''; else pintarCodex();
}
const rango = (a, b) => a ? `${a}${b && b !== a ? '–' + b : ''}` : '';
function pintarCodex() {
  if (!CX) return; const q = llano(g('cx-q').value), li = g('cx-linea').value, of = g('cx-of').value, es = g('cx-est').value, nv = +g('cx-niv').value, ord = g('cx-ord').value;
  const l = CX.entradas.filter(x => (!q || x._b.includes(q)) && (!li || (li === '-' ? !x.linea : x.linea === li)) && (of === '' || String(+x.oficial) === of)
    && (!es || (es === 'sin' && !x.proyectos.length) || (es === 'conv' && x.proyectos.length) || (es === 'nueva' && x.nueva) || (es === 'desc' && x.descargado)) && (!nv || ((x.nivel_min || 0) <= nv && nv <= (x.nivel_max || x.nivel_min || 99))));
  if (ord === 'titulo') l.sort((a, b) => a.titulo.localeCompare(b.titulo, 'es', {numeric: true})); else if (ord === 'nivel') l.sort((a, b) => (a.nivel_min || 99) - (b.nivel_min || 99));
  const filtrado = q || li || of || es || nv;
  g('cx-info').innerHTML = `${filtrado ? `${l.length} de ${CX.entradas.length} aventuras` : `${CX.entradas.length} aventuras`}, ${CX.entradas.filter(x => x.proyectos.length).length} ya convertidas. ${CX.t ? `<small>Catálogo del ${new Date(CX.t * 1000).toLocaleString('es', {dateStyle: 'short', timeStyle: 'short'})}.</small>` : ''} ${CX.error ? `<span class="err">${e(CX.error)}</span>` : ''}${CX.rar ? '' : ' <small class="err">Para los .rar hace falta 7-Zip.</small>'}`; g('cx-limpia').hidden = !filtrado;
  const c = g('cx-lista'); c.className = l.length ? 'rej' : '';
  c.innerHTML = l.map(x => { const curso = x.proyectos.some(p => CX.trabajos?.[p.id] === false), conv = x.proyectos[0];
    const pri = x.juego === 'estelar' ? '<small>La Marca Estelar es otro sistema: no se convierte.</small>' : conv ? `<a class="b pri" href="/editor/${encodeURIComponent(conv.id)}/">${ico('pencil')} Editar</a>` : x.descarga_externa ? `<a class="b" href="${e(x.descarga)}" target="_blank" rel="noopener">${ico('external-link')} Descarga externa</a>`
      : (x.descarga || x.solo_web) ? `<button class="pri" data-a="conv" ${curso ? 'disabled' : ''}>${ico('download')} ${curso ? 'Convirtiendo…' : 'Descargar y convertir'}</button>` : `<small>Sin descarga en el Códex${x.mas_info ? `: <a href="${e(web(x.mas_info))}" target="_blank" rel="noopener">más información</a>` : ''}</small>`;
    return `<article class="cx" data-s="${e(x.slug)}"><div class="por"><img loading="lazy" src="/api/codex/portada/${encodeURIComponent(x.slug)}" alt="" onerror="this.remove()"></div><div class="d"><h3>${e(x.titulo)}</h3>
      <div class="t">${x.nueva ? '<span class="tag amb">nueva</span>' : ''}${conv ? '<span class="tag ver">convertida</span>' : ''}${x.linea ? `<span class="tag">${e(x.linea)}</span>` : ''}<span class="tag ${x.oficial ? 'azu' : ''}">${x.oficial ? 'oficial' : 'comunidad'}</span>${x.tipo === 'suplemento' ? '<span class="tag">suplemento</span>' : ''}${x.juego !== 'aventuras' ? `<span class="tag">${x.juego === 'cronicas' ? 'Crónicas' : 'Marca Estelar'}</span>` : ''}</div>
      <small>${[x.nivel_min ? 'Nivel ' + rango(x.nivel_min, x.nivel_max) : '', x.pj_min ? rango(x.pj_min, x.pj_max) + ' jugadores' : '', x.sesiones ? pl(+x.sesiones, 'sesión', 'sesiones') : ''].filter(Boolean).join(', ')}${x.autores.length ? `<br>${e(x.autores.join(', '))}` : ''}</small>
      ${x.resumen ? `<div class="res" title="Pulsa para leerlo entero">${e(x.resumen)}</div>` : ''}<div class="acc">${pri}<button data-a="mas" aria-label="Más acciones" title="Más acciones" aria-haspopup="menu">${ico('ellipsis')}</button></div></div></article>`; }).join('') || (CX.entradas.length ? '<div class="vacio"><h3>Ninguna aventura coincide</h3>Prueba a quitar algún filtro.</div>' : '<div class="vacio"><h3>El catálogo todavía no se ha descargado</h3>Con conexión a internet, pulsa «Actualizar catálogo».</div>');
}
g('cx-lista').addEventListener('click', (ev) => { const r = ev.target.closest('.res'); if (r) return r.classList.toggle('abierto'); const b = ev.target.closest('[data-a]'); if (!b) return; const x = CX.entradas.find(y => y.slug === b.closest('.cx').dataset.s);
  if (b.dataset.a === 'conv') return convertirCodex(x, b); const puede = x.juego !== 'estelar' && !x.descarga_externa && (x.descarga || x.solo_web);
  menu(b, [puede && x.proyectos.length && ['refresh-cw', 'Volver a convertir', () => convertirCodex(x, b)], puede && ['trophy', 'Preparar para competición', () => crearLiga({codex: x.slug}, x.titulo, x.juego === 'cronicas' ? 'cronicas' : 'aventuras')], puede && ['download', 'Descargar sin convertir', () => descargarCodex(x, b)], ...x.proyectos.filter(p => p.zip).map(p => ['package', 'Descargar el módulo: ' + p.titulo, '/api/descargar/' + encodeURIComponent(p.id)]), ['external-link', 'Ver en el Códex', x.url]]); });
async function convertirCodex(x, b) {
  if (x.proyectos.length && !await dialogo({titulo: `Volver a convertir «${x.titulo}»`, texto: 'Se descarga y se convierte desde cero. Lo que cambiaste en el editor se guarda aparte, en «proyecto-anterior.json».', aceptar: 'Volver a convertir'})) return;
  const para = g('cx-para').value, o = x.juego === 'cronicas' ? 'cronicas' : 'aventuras', q = new URLSearchParams({juego: para ? `${o}>${para}` : o, ocr: g('cx-ocr').value});
  const d = await post('/api/codex/convertir/' + encodeURIComponent(x.slug) + '?' + q); if (d.error) return avisar(d.error, {tipo: 'mal'});
  if (b.dataset.a === 'conv') { b.disabled = true; b.textContent = 'Convirtiendo…'; } trabajos(); avisar(`«${x.titulo}» se está convirtiendo. Puedes seguir eligiendo otras: esperan su turno.`, {acciones: [['Ver el progreso', () => abrir('proyectos')]]});
}
async function descargarCodex(x, b) { const d = await ocupado(b, '', () => post('/api/codex/descargar/' + encodeURIComponent(x.slug))); if (d.error) return avisar('No se ha podido descargar: ' + d.error, {tipo: 'mal'}); x.descargado = true;
  avisar(`Descargado: ${d.archivo}\n` + d.pdfs.map(p => `• ${p.nombre} (${p.paginas ?? '?'} pág., ${Math.round(p.tam / 1048576)} MB)`).join('\n'), {tipo: 'bien', ms: 12000, acciones: [['Abrir la carpeta', () => post('/api/codex/carpeta')]]}); }
['cx-q', 'cx-niv'].forEach(i => g(i).oninput = demora(pintarCodex)); ['cx-linea', 'cx-of', 'cx-est', 'cx-ord'].forEach(i => g(i).addEventListener('change', pintarCodex));
g('cx-limpia').onclick = () => { ['cx-q', 'cx-niv', 'cx-linea', 'cx-of', 'cx-est'].forEach(i => { g(i).value = ''; if (i === 'cx-of' || i === 'cx-est') pon('op-' + i, ''); }); pintarCodex(); };
g('cx-act').onclick = (ev) => ocupado(ev.currentTarget, 'Actualizando…', () => cargarCodex(true)); g('cx-dir').onclick = () => post('/api/codex/carpeta');
addEventListener('keydown', (ev) => { if (ev.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName) && !document.querySelector('dialog[open]')) { const b = !g('sec-codex').hidden ? g('cx-q') : !g('sec-proyectos').hidden ? g('busca') : null; if (b) { ev.preventDefault(); b.focus(); } }
  if (ev.key === 'Escape' && ELEG.size && !document.querySelector('dialog[open]')) { ELEG.clear(); pintarProy(); } });
addEventListener('focus', () => { if (PROY) cargar(); if (LIGA) cargarLiga(); });   // al volver del editor, con lo que se haya guardado
abrir(location.hash.slice(1)); cargar(); if (!LIGA) cargarLiga(); trabajos(); estadoApp(false); if (!CX && g('sec-codex').hidden) setTimeout(() => { if (!CX) cargarCodex(false); }, 1200);
"""

_ico = lambda n: f'<i class="i i-{n}" aria-hidden="true"></i>'  # noqa: E731

_HTML = f"""
<aside><div class="marca">marca2foundry<small>De los PDF de La Marca del Este a Foundry VTT</small></div>
<nav class="salas" aria-label="Secciones"><button data-s="proyectos">{_ico('map')} Proyectos <span class="n" id="n-proyectos"></span></button><button data-s="codex">{_ico('book-open')} Códex <span class="n" id="n-codex"></span></button>
<button data-s="competicion">{_ico('trophy')} Competición <span class="n" id="n-competicion"></span></button><button data-s="biblioteca">{_ico('library')} Biblioteca</button><button data-s="ajustes">{_ico('settings')} Ajustes <span class="n" id="n-ajustes"></span></button></nav>
<div class="bajo"><span id="ver"></span><button id="b-tema" title="Cambiar entre claro y oscuro" aria-label="Cambiar entre claro y oscuro">{_ico('moon')}</button></div></aside>
<main>
<div id="aviso-app"></div><div id="trabajos"></div>
<section id="sec-proyectos">
<div class="cab"><h1>Proyectos</h1><button id="b-papelera" class="mudo" hidden>{_ico('trash-2')} </button><label class="busq">{_ico('search')}<input id="busca" type="search" placeholder="Buscar proyecto" aria-label="Buscar proyecto"></label>
<select id="filtro" aria-label="Filtrar"><option value="">Todos</option><option value="pend">Por construir</option><option value="ok">Construidos y al día</option></select>
<select id="orden" aria-label="Ordenar"><option value="fecha">Últimos cambios</option><option value="titulo">Por título</option><option value="fichas">Más fichas</option></select></div>
<div id="zona"><div class="ll"><b>Suelta aquí el PDF de una aventura</b><small>O varios a la vez, en cualquier parte de la página. También vale el .zip con la copia de un proyecto.</small></div>
<div class="opc"><label>Convertir de y a <select id="juego"><option value="aventuras">Aventuras a Aventuras</option><option value="cronicas">Crónicas a Crónicas</option><option value="aventuras>cronicas">Aventuras a Crónicas</option><option value="aventuras>ambos">Aventuras a los dos</option><option value="cronicas>aventuras">Crónicas a Aventuras</option><option value="cronicas>ambos">Crónicas a los dos</option></select></label>
<label>Leer texto escaneado (OCR) <select id="ocr"><option value="auto">Solo si hace falta</option><option value="siempre">Siempre</option><option value="nunca">Nunca</option></select></label>
<label class="l"><input type="checkbox" id="sinimg"> Sin imágenes</label></div>
<button class="pri" id="elegir">{_ico('plus')} Elegir PDF</button><input type="file" id="fich" accept="application/pdf,.zip" multiple hidden></div>
<div id="atrasadas"></div><div id="proy"></div>
<div id="lote" hidden><b id="lote-n"></b><button class="pri" id="lote-con">{_ico('hammer')} Construir</button><button id="lote-ins">{_ico('hard-drive-download')} Instalar</button><button class="mal" id="lote-bor">{_ico('trash-2')} Papelera</button><button class="mudo" id="lote-todas">Elegir todas</button><button class="mudo" id="lote-no">Cancelar</button></div>
</section>
<section id="sec-codex" hidden>
<div class="cab"><h1>Códex de la Marca</h1><button id="cx-dir" title="Carpeta con los archivos descargados">{_ico('folder-open')} Descargas</button><button id="cx-act">{_ico('refresh-cw')} Actualizar catálogo</button></div>
<p class="sub">Las aventuras publicadas en <a href="https://codexdelamarca.com/allposts/" target="_blank" rel="noopener">codexdelamarca.com</a>. Se descargan y se convierten desde aquí.</p>
<div class="filtros"><label class="busq">{_ico('search')}<input id="cx-q" type="search" placeholder="Título, autor o etiqueta" aria-label="Buscar en el Códex"></label><select id="cx-linea" aria-label="Línea"><option value="">Todas las líneas</option></select>
<select id="cx-of" aria-label="Origen"><option value="">Oficiales y comunidad</option><option value="1">Oficiales</option><option value="0">De la comunidad</option></select>
<select id="cx-est" aria-label="Estado"><option value="">Convertidas o no</option><option value="sin">Sin convertir</option><option value="conv">Ya convertidas</option><option value="nueva">Nuevas</option><option value="desc">Descargadas</option></select>
<label>Nivel <input id="cx-niv" type="number" min="1" max="36" style="width:64px"></label><select id="cx-ord" aria-label="Ordenar"><option value="fecha">Más recientes</option><option value="titulo">Por título</option><option value="nivel">Por nivel</option></select><button class="mudo" id="cx-limpia" hidden>Quitar filtros</button></div>
<div class="filtros"><span id="cx-info" style="margin-right:auto"></span><label>Convertir para <select id="cx-para"><option value="">el reglamento de la aventura</option><option value="aventuras">Aventuras</option><option value="cronicas">Crónicas</option><option value="ambos">los dos</option></select></label>
<label>OCR <select id="cx-ocr"><option value="auto">solo si hace falta</option><option value="siempre">siempre</option><option value="nunca">nunca</option></select></label></div>
<div id="cx-lista"></div></section>
<section id="sec-competicion" hidden><div id="lg-par" hidden><div class="cab"><h1>Parámetros de competición</h1><button id="par-vuelve">{_ico('arrow-left')} Volver a las fichas</button><button id="par-mas" aria-haspopup="menu">{_ico('ellipsis')} Más</button></div>
<p class="sub">Con ellos nace cada ficha nueva. Se guardan solos. Las fichas que ya tienes conservan los suyos, que se cambian en su propia pantalla «Parámetros».</p><div id="par-av"></div><div id="par"></div></div>
<div id="lg-vista"><div class="cab"><h1>Competición</h1><button id="lg-ajustes">{_ico('settings')} Parámetros</button><label class="busq" hidden>{_ico('search')}<input id="lg-q" type="search" placeholder="Buscar ficha" aria-label="Buscar ficha"></label></div>
<p class="sub">Convierte una aventura en una Ficha de Liga: hitos, encuentros, lotes, criterios y la guía para el máster. No crea ningún módulo de Foundry.</p>
<div id="zona-l" class="zona"><div class="ll"><b>¿Qué aventura quieres preparar?</b><small>También puedes soltar el PDF en cualquier parte de esta página.</small></div><button class="pri" id="lg-pdf">{_ico('plus')} Elegir PDF</button><input type="file" id="lg-f" accept="application/pdf" multiple hidden><button id="lg-cx">{_ico('book-open')} Buscar en el Códex</button><button id="lg-pr" aria-haspopup="menu">{_ico('map')} Usar un proyecto</button></div><div id="lg"></div></div></section>
<section id="sec-biblioteca" hidden><div class="cab"><h1>Biblioteca</h1><button id="bib-rec">{_ico('refresh-cw')} Reconstruir todas las aventuras</button></div>
<p class="sub">Un solo módulo de Foundry con todas tus aventuras, cada una en su carpeta. Al construir una, se añade o se actualiza aquí.</p><p><label><input type="checkbox" id="bib-auto"> Añadir cada aventura al construirla</label></p><div id="bib"></div></section>
<section id="sec-ajustes" hidden><div class="cab"><h1>Ajustes</h1></div><div class="aj">
<section><h2>Foundry</h2><div id="fd"></div><div class="acc"><button id="fd-b">{_ico('folder-open')} Cambiar la carpeta</button></div></section>
<section><h2>Lo que ven los jugadores</h2><p>Con esto empieza cada aventura. En su editor se cambia para ella sola o para un solo elemento.</p><div id="aj-ver"></div></section>
<section><h2>Aventuras ya convertidas</h2><label class="k"><input type="checkbox" id="aj-rep"> Reprocesarlas solas cuando se actualicen la aplicación o los compendios</label><p><small>Tus cambios se conservan. Si la versión nueva pierde algo, la aventura se queda como está y se te avisa.</small></p></section>
<section><h2>Aspecto</h2><label>Tema <select id="tema"><option value="">como el sistema</option><option value="claro">claro</option><option value="oscuro">oscuro</option></select></label></section>
<section><h2>Aplicación</h2><div id="app"><small>Comprobando…</small></div></section>
<section><h2>Compendios de La Marca del Este</h2><div id="sis"><small>Comprobando…</small></div></section>
<section><h2>Requisitos</h2><div id="diag"><small>Comprobando…</small></div></section>
<section><h2>Espacio en el disco</h2><div id="esp"><small>Calculando…</small></div></section>
<section><h2>Si algo falla</h2><p>El informe reúne la versión, los requisitos y los últimos errores. No lleva el contenido de tus aventuras.</p><div class="acc"><a class="b" href="/api/informe">{_ico('file-text')} Descargar el informe</a><a class="b" href="https://github.com/elfonochasis/marcadeleste_pdf2modulo/issues" target="_blank" rel="noopener">{_ico('external-link')} Contar el problema en GitHub</a></div></section>
<section><h2>Programa</h2>Sigue en marcha aunque cierres esta pestaña.<div class="acc"><button class="mal" id="cerrar">{_ico('power')} Cerrar marca2foundry</button></div></section></div></section>
</main>"""

PAGINA = (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>marca2foundry</title><link rel="icon" href="/favicon.svg">'
          f"<script>{JS_TEMA}</script><style>{CSS}{ed_param.CSS}{_CSS}</style></head><body>{_HTML}<script>{JS}{ed_param.JS}{_JS}</script></body></html>")
