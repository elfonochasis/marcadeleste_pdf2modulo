"""Aspecto y piezas comunes de la página de inicio y del editor: colores, tipografía, iconos, avisos y diálogos.

La idea visual sale de los mapas de mazmorra clásicos, impresos en azul sobre papel cuadriculado: la barra lateral es la «roca»
azul y cada sección, una sala; la sala abierta comunica con la página."""
from ._recursos import FUENTE, ICONOS

_ICONOS_CSS = "".join(f'.i-{k}{{--m:url("data:image/svg+xml,{v}")}}\n' for k, v in ICONOS.items())

CSS = r"""
@font-face{font-family:Grenze;font-weight:600;font-display:block;src:url(data:font/woff2;base64,__FUENTE__) format('woff2')}
:root{color-scheme:light;--roca:#1d5f96;--roca2:#174e7c;--roca-tx:#d9e9f6;--azul:#1d5f96;--azul-h:#164b77;--sobre-azul:#fff;--fondo:#eef3f7;--papel:#fff;--papel2:#f5f8fb;--linea:#cbd9e4;--linea2:#e1eaf1;
 --tinta:#17232d;--tinta2:#4d606e;--rojo:#b02a25;--rojo-f:#fbe9e7;--verde:#246b43;--verde-f:#e2f2e8;--ambar:#8a5a00;--ambar-f:#fdf0cf;--azul-f:#e2eef8;--violeta-f:#ece8f6;--violeta:#52418c;--luz:#f2b632;
 --cuadro:#1d5f9614;--titulo:Grenze,Georgia,serif;--texto:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif;--sombra:0 10px 34px #0b1f3040}
:root[data-tema=oscuro]{color-scheme:dark;--roca:#12395a;--roca2:#0d2b45;--roca-tx:#bcd5e8;--azul:#7db9e6;--azul-h:#a2cff0;--sobre-azul:#0c1a25;--fondo:#0f1920;--papel:#18252f;--papel2:#1e2d38;--linea:#34495a;--linea2:#263845;
 --tinta:#e5edf3;--tinta2:#a3b5c2;--rojo:#f19a92;--rojo-f:#43211f;--verde:#8fd3aa;--verde-f:#1b3a29;--ambar:#f0c469;--ambar-f:#3d3012;--azul-f:#1d3a52;--violeta-f:#2f2a49;--violeta:#c5b8f0;--cuadro:#7db9e612;--sombra:0 10px 34px #000a}
*{box-sizing:border-box}html{scrollbar-color:var(--linea) transparent}
body{font:15px/1.5 var(--texto);margin:0;background:var(--fondo);color:var(--tinta)}
h1,h2,h3{font-family:var(--titulo);font-weight:600;line-height:1.15;margin:0;letter-spacing:.002em}h1{font-size:32px}h2{font-size:25px}h3{font-size:21px}
h1,h2,h3{text-wrap:balance}p{text-wrap:pretty}::selection{background:var(--luz);color:#17232d}
a{color:var(--azul);text-underline-offset:.15em}small{color:var(--tinta2);font-size:13px}[hidden]{display:none!important}
:focus-visible{outline:2px solid var(--azul);outline-offset:2px}
.i{display:inline-block;width:1.1em;height:1.1em;vertical-align:-.2em;background:currentColor;-webkit-mask:var(--m) center/contain no-repeat;mask:var(--m) center/contain no-repeat;flex:none}
button,a.b{font:inherit;font-size:14px;line-height:1.3;color:var(--tinta);background:var(--papel);border:1px solid var(--linea);border-radius:4px;padding:6px 11px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
button:enabled:active,a.b:active{transform:translateY(1px)}
button.pri,a.b.pri{background:var(--azul);border-color:var(--azul);color:var(--sobre-azul);font-weight:600}
button.mudo,a.b.mudo{background:none;border-color:transparent}button.mal{color:var(--rojo)}
@media (hover:hover){button:where(:enabled):hover,a.b:hover{border-color:var(--azul);color:var(--azul)}button.pri:where(:enabled):hover,a.b.pri:hover{background:var(--azul-h);border-color:var(--azul-h);color:var(--sobre-azul)}
 button.mudo:where(:enabled):hover,a.b.mudo:hover{background:var(--azul-f)}button.mal:where(:enabled):hover{border-color:var(--rojo);color:var(--rojo)}input:hover,select:hover,textarea:hover{border-color:var(--azul)}aside .bajo button:hover{color:#fff;border-color:#fff}}
button:disabled{opacity:.5;cursor:not-allowed}button.ocupado{cursor:wait;opacity:.75}button.ocupado::before{content:"";box-sizing:border-box;flex:none;width:1.1em;height:1.1em;border:2px solid currentColor;border-right-color:transparent;border-radius:50%;animation:giro .8s linear infinite}
button.ocupado>.i{display:none}button.ocupado:not(:has(>.i)){position:relative;color:transparent!important}button.ocupado:not(:has(>.i))::before{position:absolute;left:calc(50% - .55em);color:var(--tinta)}@keyframes giro{to{transform:rotate(1turn)}}
input,select,textarea{font:inherit;color:var(--tinta);background:var(--papel);border:1px solid var(--linea);border-radius:4px;padding:5px 8px}input{text-overflow:ellipsis}select{max-width:100%}
input[type=checkbox]{accent-color:var(--azul);width:16px;height:16px;vertical-align:-3px;margin:0}input.inc{width:20px;height:20px;vertical-align:-5px}.verp{min-height:24px}th:has(>.oculto){position:relative}.oculto{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}input::placeholder,textarea::placeholder{color:var(--tinta2);opacity:1}
.tag{display:inline-block;padding:1px 7px;border-radius:3px;background:var(--linea2);color:var(--tinta);font-size:12.5px;line-height:1.45}.tag.ver{background:var(--verde-f);color:var(--verde)}.tag.amb{background:var(--ambar-f);color:var(--ambar)}
.tag.azu{background:var(--azul-f);color:var(--azul-h)}.tag.roj{background:var(--rojo-f);color:var(--rojo)}.ok{color:var(--verde)}.err{color:var(--rojo)}
.busq{position:relative;display:inline-flex}.busq>.i{position:absolute;left:9px;top:50%;margin-top:-.55em;color:var(--tinta2);pointer-events:none}.busq>input{padding-left:32px;width:100%}
:where(aside:not(#pdf)){background:var(--roca) repeating-linear-gradient(-45deg,transparent 0 7px,#ffffff0b 7px 8px);color:var(--roca-tx);position:sticky;top:0;height:100vh;overflow:auto;display:flex;flex-direction:column}
aside .bajo{margin-top:auto;padding:16px}aside .bajo button{background:none;border-color:#ffffff55;color:var(--roca-tx)}
/* sala: sección abierta en la roca */
.salas{display:flex;flex-direction:column;position:relative;gap:10px}
.salas::before{content:"";position:absolute;left:29px;top:12px;bottom:12px;width:8px;background:var(--roca-tx);opacity:.28}
.salas button{position:relative;background:var(--roca2);border:1px solid #ffffff38;color:var(--roca-tx);border-radius:0;padding:9px 12px;margin:0 16px;justify-content:flex-start;gap:10px;font-size:15px;text-align:left}
@media (hover:hover){.salas button:not(.on):hover{color:#fff;border-color:#ffffff90}}.salas button .n{margin-left:auto;font-size:12.5px;opacity:.85;font-variant-numeric:tabular-nums}.salas button:focus-visible{outline-color:#fff}
.salas button.on{background:var(--fondo) linear-gradient(var(--cuadro) 1px,transparent 1px) 0 0/12px 12px;background-image:linear-gradient(var(--cuadro) 1px,transparent 1px),linear-gradient(90deg,var(--cuadro) 1px,transparent 1px);background-size:12px 12px;color:var(--tinta);border-color:transparent;font-weight:600;margin-right:0}
.salas button.on:active{transform:none}
/* avisos, menús y diálogos */
#avisos{position:fixed;right:18px;bottom:18px;z-index:60;display:flex;flex-direction:column;gap:8px;align-items:flex-end;max-width:min(460px,calc(100vw - 36px))}
body:has(#lote:not([hidden])) #avisos{bottom:88px}
.aviso{background:var(--tinta);color:var(--fondo);border-radius:4px;padding:10px 12px;box-shadow:var(--sombra);display:flex;gap:10px;align-items:flex-start;font-size:14px;border:1px solid transparent}.aviso::before{content:"";flex:none;width:9px;height:9px;margin-top:6px;border-radius:50%;background:var(--luz)}
.aviso.mal::before{background:#e0544c}.aviso.bien::before{background:#46a86f}.aviso>div{white-space:pre-line;overflow-wrap:anywhere;max-height:40vh;overflow:auto}.aviso button,.aviso a.b{background:none;border-color:currentColor;color:inherit;padding:2px 9px;font-size:13px;margin:6px 6px 0 0}
.aviso button.x{border:0;padding:2px;margin:0}.aviso button:hover,.aviso a.b:hover{color:var(--luz);border-color:var(--luz)}
dialog{border:1px solid var(--linea);border-radius:5px;background:var(--papel);color:var(--tinta);box-shadow:var(--sombra);padding:0;width:min(520px,calc(100vw - 32px));max-height:86vh}dialog::backdrop{background:#0b1f3088}
dialog>form,dialog>.cd{padding:20px 22px}dialog h3{margin:0 0 8px}dialog p{margin:0 0 12px;white-space:pre-line}dialog .pie{display:flex;justify-content:flex-end;gap:8px;margin-top:16px;flex-wrap:wrap}dialog input[type=text]{width:100%}
.menu-f{position:fixed;z-index:50;background:var(--papel);border:1px solid var(--linea);border-radius:4px;box-shadow:var(--sombra);padding:5px;min-width:220px;max-width:340px}
.menu-f button,.menu-f a.b{display:flex;width:100%;border:0;background:none;padding:7px 10px;text-align:left;white-space:normal}.menu-f button:hover,.menu-f button:focus-visible,.menu-f a.b:hover,.menu-f a.b:focus-visible{background:var(--azul-f);outline:0}.menu-f hr{border:0;border-top:1px solid var(--linea2);margin:5px 0}
@media (prefers-reduced-motion:no-preference){.menu-f{animation:sale .15s cubic-bezier(.2,.9,.3,1)}dialog[open]{animation:sale .18s cubic-bezier(.2,.9,.3,1)}}@keyframes sale{from{opacity:0;transform:scale(.98)}}
.prog{height:6px;background:var(--linea2);overflow:hidden}.prog i{display:block;height:100%;background:var(--azul);transition:width .4s}.prog.ind i{width:35%!important;animation:vaiven 1.4s ease-in-out infinite alternate}@keyframes vaiven{from{margin-left:0}to{margin-left:65%}}
.avs{margin:0;padding-left:20px;max-height:50vh;overflow:auto}.avs li{margin:4px 0;overflow-wrap:anywhere}dialog.copias{max-width:min(680px,calc(100vw - 24px));width:680px}.copias li button{flex:none}.copias ul{list-style:none;padding:0;margin:0 0 14px;max-height:min(420px,55vh);overflow:auto;border:1px solid var(--linea2)}.copias li{display:flex;gap:12px;align-items:center;padding:9px 12px;border-bottom:1px solid var(--linea2)}.copias li:last-child{border:0}.copias li span{flex:1}.copias small{display:block}
.lver{display:grid;border:1px solid var(--linea);border-radius:4px;background:var(--papel)}.lver label{display:flex;align-items:center;gap:12px;padding:6px 8px 6px 12px;font-size:14px}.lver label+label{border-top:1px solid var(--linea2)}.lver span{flex:1}.lver select{min-width:112px}
@media (hover:none){.marcar,.im .marcar,.pro .marcar,#d-lista li button,.libro button{opacity:1!important}button,a.b,select,input:not([type=checkbox],[type=radio],[type=range]){min-height:44px}button{min-width:44px;justify-content:center}.menu-f button{justify-content:flex-start}:is(input,select,textarea):not(#titulo,h3 input,.dnom,.gr *){font-size:16px!important}input[type=checkbox]{width:24px!important;height:24px!important}}
@media (prefers-reduced-motion:reduce){*{animation-duration:3s!important;transition:none!important}}
""".replace("__FUENTE__", FUENTE) + _ICONOS_CSS

# se ejecuta antes de pintar nada, para que no parpadee el tema claro
JS_TEMA = r"""(() => { let t = null; try { t = localStorage.getItem('m2f-tema'); } catch (_) {}
  const os = matchMedia('(prefers-color-scheme: dark)'); const pon = () => { let v = t; try { v = localStorage.getItem('m2f-tema'); } catch (_) {}
    document.documentElement.dataset.tema = (v === 'claro' || v === 'oscuro') ? v : os.matches ? 'oscuro' : 'claro'; };
  pon(); os.addEventListener('change', pon); addEventListener('storage', pon); window.ponerTema = (v) => { try { v ? localStorage.setItem('m2f-tema', v) : localStorage.removeItem('m2f-tema'); } catch (_) {} pon(); }; })();"""

JS = r"""
const ico = (n) => `<i class="i i-${n}" aria-hidden="true"></i>`;
const esc = (t) => String(t ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
// avisos: avisar('texto', {tipo: 'bien' | 'mal', ms, acciones: [['Deshacer', f]]}) → función para cerrarlo
function avisar(texto, {tipo = '', ms, acciones = []} = {}) {
  let c = document.getElementById('avisos'); if (!c) { c = document.createElement('div'); c.id = 'avisos'; c.setAttribute('role', 'status'); c.setAttribute('aria-live', 'polite'); document.body.appendChild(c); }
  const a = document.createElement('div'); a.className = 'aviso ' + tipo; a.innerHTML = `<div></div><button class="x" title="Cerrar" aria-label="Cerrar">${ico('x')}</button>`;
  const d = a.firstChild; d.textContent = texto; const quitar = () => a.remove();
  if (acciones.length) { const p = document.createElement('div'); acciones.forEach(([t, f]) => { const b = document.createElement('button'); b.textContent = t; b.onclick = () => { quitar(); f(); }; p.appendChild(b); }); d.appendChild(p); }
  a.lastChild.onclick = quitar; c.appendChild(a); while (c.children.length > 5) c.firstChild.remove();
  const t = ms ?? (tipo === 'mal' ? 12000 : acciones.length ? 9000 : 3500); if (t) { let r = setTimeout(quitar, t); a.onmouseenter = () => clearTimeout(r); a.onmouseleave = () => r = setTimeout(quitar, 2500); }
  return quitar;
}
// diálogo: devuelve null si se cancela, true o el texto escrito si se acepta
function dialogo({titulo, texto = '', aceptar = 'Aceptar', cancelar = 'Cancelar', peligro = false, campo = null, html = ''}) {
  return new Promise(res => {
    const d = document.createElement('dialog'); d.innerHTML = `<form method="dialog"><h3>${esc(titulo)}</h3>${texto ? `<p>${esc(texto)}</p>` : ''}${html}${campo !== null ? `<input type="text" name="v" value="${esc(campo.valor || '')}" placeholder="${esc(campo.ejemplo || '')}" aria-label="${esc(campo.nombre || titulo)}">` : ''}
      <div class="pie">${cancelar ? `<button type="button" class="no">${esc(cancelar)}</button>` : ''}<button class="${peligro ? 'mal' : 'pri'}" value="ok" ${peligro || campo !== null ? '' : 'autofocus'}>${esc(aceptar)}</button></div></form>`;
    document.body.appendChild(d); let v = null; const no = d.querySelector('.no'); if (no) no.onclick = () => d.close();
    d.querySelector('form').onsubmit = () => { v = campo !== null ? d.querySelector('input[name=v]').value.trim() : true; };
    d.onclose = () => { d.remove(); res(v); }; d.showModal(); const i = d.querySelector('input[name=v]'); if (i) i.select();
  });
}
// menú junto a un botón: [[icono, texto, acción | url, 'mal'?] | '-']
function menu(b, ops) {
  document.querySelector('.menu-f')?.remove(); if (b._menu) { b._menu = false; return; }
  const m = document.createElement('div'); m.className = 'menu-f'; m.setAttribute('role', 'menu');
  ops.filter(Boolean).forEach(o => { if (o === '-') { m.appendChild(document.createElement('hr')); return; }
    const x = document.createElement(typeof o[2] === 'string' ? 'a' : 'button'); x.setAttribute('role', 'menuitem'); x.className = (typeof o[2] === 'string' ? 'b ' : '') + (o[3] || ''); x.innerHTML = ico(o[0]) + `<span>${esc(o[1])}</span>`;
    if (typeof o[2] === 'string') { x.href = o[2]; if (/^https?:/.test(o[2])) { x.target = '_blank'; x.rel = 'noopener'; } x.onclick = () => cerrar(); } else x.onclick = () => { cerrar(); o[2](); }; m.appendChild(x); });
  document.body.appendChild(m); b._menu = true; b.setAttribute('aria-expanded', 'true');
  const r = b.getBoundingClientRect(); m.style.left = Math.max(8, Math.min(r.right - m.offsetWidth, innerWidth - m.offsetWidth - 8)) + 'px';
  const sube = r.bottom + m.offsetHeight + 8 > innerHeight && r.top > m.offsetHeight; m.style.top = (sube ? r.top - m.offsetHeight - 4 : r.bottom + 4) + 'px'; m.style.transformOrigin = `${r.left + r.width / 2 - m.offsetLeft}px ${sube ? '100%' : '0'}`; m.firstChild.focus();
  const fuera = (ev) => { if (!m.contains(ev.target) && !b.contains(ev.target)) cerrar(); }, tecla = (ev) => { const l = [...m.querySelectorAll('button,a')], k = l.indexOf(document.activeElement);
    if (ev.key === 'Escape') { ev.stopPropagation(); cerrar(); b.focus(); } else if (ev.key === 'ArrowDown') { ev.preventDefault(); l[(k + 1) % l.length].focus(); } else if (ev.key === 'ArrowUp') { ev.preventDefault(); l[(k - 1 + l.length) % l.length].focus(); } };
  function cerrar() { m.remove(); b._menu = false; b.removeAttribute('aria-expanded'); removeEventListener('pointerdown', fuera, true); removeEventListener('keydown', tecla, true); removeEventListener('scroll', cerrar); }
  addEventListener('pointerdown', fuera, true); addEventListener('keydown', tecla, true); setTimeout(() => { if (b._menu) addEventListener('scroll', cerrar); }, 120);
}
// llamadas al programa: siempre devuelven un objeto; con {error} si algo falla
let _caido = false;
async function api(url, {metodo = 'GET', cuerpo, tipo} = {}) {
  try {
    const r = await fetch(url, {method: metodo, body: cuerpo, headers: tipo ? {'Content-Type': tipo} : undefined}); _caido = false;
    try { return await r.json(); } catch (_) { return {error: `Respuesta no válida (${r.status})`}; }
  } catch (_) { if (!_caido) avisar('No hay conexión con marca2foundry. Si has cerrado el programa, vuelve a abrirlo.', {tipo: 'mal'}); _caido = true; return {error: 'El programa no responde', caido: true}; }
}
// si el programa está con otro trabajo, se espera el turno y se dice a qué se espera
async function post(url, cuerpo, tipo) {
  let d = await api(url, {metodo: 'POST', cuerpo, tipo}), quitar, no = false;
  while (d.ocupado && !no) { quitar = quitar || avisar(`Empezará cuando termine «${d.ocupado}».`, {ms: 0, acciones: [['No esperar', () => { no = true; }]]}); await new Promise(r => setTimeout(r, 1200)); if (!no) d = await api(url, {metodo: 'POST', cuerpo, tipo}); }
  quitar?.(); return no ? {error: 'No se ha hecho: has decidido no esperar.', cancelado: true} : d;
}
const web = (u) => /^https?:\/\//i.test(u || '') ? u : '#';      // enlaces que vienen de fuera: solo páginas web
const verAvisos = (l) => dialogo({titulo: l.length === 1 ? 'Un aviso al construir' : `${l.length} avisos al construir`, texto: 'El módulo está hecho. Esto se ha corregido o se ha dejado fuera:', html: `<ul class="avs">${l.map(t => `<li>${esc(t)}</li>`).join('')}</ul>`, cancelar: '', aceptar: 'Cerrar'});
const cuando = (t) => new Date(t * 1000).toLocaleString('es', {day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit'});
const tamano = (n) => n > 1 << 30 ? (n / (1 << 30)).toFixed(1).replace('.', ',') + ' GB' : n > 1 << 20 ? Math.round(n / (1 << 20)) + ' MB' : n ? Math.max(1, Math.round(n / 1024)) + ' KB' : 'nada';
// copias anteriores de un proyecto: `hecho` se llama después de recuperar una
async function copiasDe(id, titulo, hecho) {
  const l = await api('/api/historial/' + encodeURIComponent(id)); if (l.error) return avisar(l.error, {tipo: 'mal'});
  const d = document.createElement('dialog'); d.className = 'copias'; d.innerHTML = `<div class="cd"><h3>Copias anteriores de «${esc(titulo)}»</h3><p>Se guarda una al empezar a hacer cambios, como mucho cada cinco minutos, y se conservan las 25 últimas.</p><ul>${l.map(x => `<li><span><b>${cuando(x.fecha)}</b><small>${esc(x.motivo[0].toUpperCase() + x.motivo.slice(1))}. ${[[x.fichas, 'ficha'], [x.objetos, 'objeto'], [x.mapas, 'mapa'], [x.pines, 'pin', 'pines'], [x.paginas, 'página']].map(([n, u, v]) => `${n} ${n === 1 ? u : v || u + 's'}`).join(', ')}</small></span><button data-c="${esc(x.id)}">${ico('undo-2')} Volver a esta</button></li>`).join('') || '<li>Todavía no hay ninguna. La primera se guardará con tu próximo cambio.</li>'}</ul><div class="pie"><button class="cerrar">Cerrar</button></div></div>`;
  document.body.appendChild(d); d.onclose = () => d.remove(); d.querySelector('.cerrar').onclick = () => d.close(); d.showModal();
  d.querySelectorAll('[data-c]').forEach(b => b.onclick = async () => { const r = await ocupado(b, 'Recuperando…', () => post(`/api/historial/${encodeURIComponent(id)}/${b.dataset.c}`)); if (r.error) return avisar(r.error, {tipo: 'mal'}); d.close(); hecho(r); });
}
// el botón conserva su texto y su ancho (nada se mueve al lado); `texto` lo oye quien usa lector de pantalla
async function ocupado(b, texto, f) { const foco = document.activeElement === b, l = b.getAttribute('aria-label'); b.disabled = true; b.classList.add('ocupado'); if (texto) b.setAttribute('aria-label', texto);
  try { return await f(); } finally { b.disabled = false; b.classList.remove('ocupado'); l === null ? b.removeAttribute('aria-label') : b.setAttribute('aria-label', l); if (foco && document.activeElement === document.body) b.focus(); } }
// instalar en Foundry: usa la carpeta guardada (o la detectada) y solo la pide si no la encuentra
async function instalarEn(url) {
  let d = await post(url);
  if (d.error && d.falta_carpeta) {
    const ruta = await dialogo({titulo: 'Carpeta de datos de Foundry', texto: `${d.error}\n\nEscribe la ruta de la carpeta «Data» (la que contiene «modules» y «worlds»). Se recordará para la próxima vez.`, campo: {valor: d.carpeta || '', ejemplo: 'C:\\Users\\…\\FoundryVTT\\Data'}, aceptar: 'Guardar e instalar'});
    if (!ruta) return null; const g = await post('/api/ajustes', JSON.stringify({foundry_data: ruta}), 'application/json');
    if (g.error) { avisar(g.error, {tipo: 'mal'}); return null; } d = await post(url);
  }
  avisar(d.error ? 'No se ha podido instalar: ' + d.error : `Instalado en ${d.ruta}.\n${d.aviso || 'Reinicia Foundry para verlo.'}`, {tipo: d.error ? 'mal' : d.aviso ? 'aviso' : 'bien', ms: d.error || d.aviso ? 12000 : 7000}); return d;
}

// ---------- lo que ven los jugadores (editor y Ajustes)
const VER = {oculto: 'Oculto', limitado: 'Limitado', visible: 'Visible'}, VER_ICO = {oculto: 'eye-off', limitado: 'lock', visible: 'eye'};
const VER_TIPOS = [['portada', 'Escena de portada'], ['diario', 'Diario de la aventura', 1], ['laminas', 'Ilustraciones'], ['escenas', 'Mapas'], ['fichas', 'Criaturas puestas en los mapas'], ['actores', 'Fichas de PNJ y criaturas', 1], ['objetos', 'Objetos', 1], ['tablas', 'Tablas']];
const VER_BASE = {portada: 'visible', diario: 'oculto', laminas: 'oculto', escenas: 'oculto', fichas: 'oculto', actores: 'oculto', objetos: 'oculto', tablas: 'oculto'};
// una lista por tipo; `base` es lo que vale si no se elige nada
function listaVer(cont, val, base, cambia) { cont.className = 'lver'; cont.innerHTML = VER_TIPOS.map(([k, n, lim]) => `<label><span>${n}</span><select data-vt="${k}">${Object.entries(VER).filter(([v]) => v !== 'limitado' || lim).map(([v, t]) => `<option value="${v}" ${(val[k] || base[k]) === v ? 'selected' : ''}>${t}</option>`).join('')}</select></label>`).join('');
  cont.onchange = (ev) => { const k = ev.target.dataset.vt; if (!k) return; cambia(k, ev.target.value === base[k] ? null : ev.target.value); }; }
"""
