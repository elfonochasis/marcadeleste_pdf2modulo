"""revision.html: editor del proyecto. Funciona abierto como archivo (descarga el proyecto.json corregido) y dentro de la
interfaz gráfica (guarda directamente y construye el módulo)."""
import html, json, os

from .estilo import CSS, JS, JS_TEMA

PLANTILLA = r"""<!doctype html><html lang="es"><link rel="icon" href="/favicon.svg"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Editar: __TITULO__</title>
<script>__TEMA__</script><style>__BASE__body{font-size:14.5px;display:grid;grid-template-columns:228px minmax(0,1fr);min-height:100vh}
aside{background:var(--roca);background-image:repeating-linear-gradient(-45deg,transparent 0 7px,#ffffff0b 7px 8px);color:var(--roca-tx);position:sticky;top:0;height:100vh;overflow:auto;display:flex;flex-direction:column;z-index:6}
aside .volver{color:#fff;font:600 21px/1.1 var(--titulo);text-decoration:none;display:flex;gap:9px;align-items:center;padding:18px 16px 22px}aside .volver:hover{color:var(--luz)}
aside .bajo{margin-top:auto;padding:14px 16px}aside .bajo button{background:none;border-color:#ffffff55;color:var(--roca-tx)}aside .bajo button:hover{color:#fff;border-color:#fff}
.salas button{padding:7px 10px;font-size:14.5px}.salas button small{margin-left:auto;color:inherit;opacity:.85;font-weight:400}
.pag{min-width:0}header{position:sticky;top:0;background:var(--fondo);border-bottom:1px solid var(--linea);padding:10px 22px;display:flex;gap:8px 12px;align-items:center;z-index:5;flex-wrap:wrap}
#titulo{font:600 25px/1.2 var(--titulo);border-color:transparent;background:none;flex:1 1 240px;min-width:160px;padding:3px 8px;margin-left:-8px;text-overflow:ellipsis}#titulo:hover,#titulo:focus{border-color:var(--linea);background:var(--papel)}
header label{font-size:13.5px;color:var(--tinta2);white-space:nowrap}#est{font-size:13px;color:var(--tinta2)}#est.sucio{color:var(--ambar)}#est.sucio::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--luz);margin-right:6px}
main{padding:20px 22px 90px;max-width:1420px}.tab{display:none}.tab.on{display:block}h3{margin:18px 0 8px}h4{margin:10px 0 4px}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid var(--linea);padding:4px 7px;vertical-align:top;text-align:left}th{background:var(--papel2);font-weight:600}
tr.off>td,.off{opacity:.5}input[type=text],input[type=number],textarea{width:100%}.mini{width:62px!important}input,select{padding:4px 7px}
button.p,select.addmag{padding:3px 9px;font-size:13.5px}button.p.solo{padding:4px 6px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}
figure{margin:0;border:1px solid var(--linea);padding:8px;border-radius:4px;background:var(--papel)}figure.mapa{border-color:var(--azul);box-shadow:inset 0 4px 0 var(--azul)}
figure img{width:100%;height:160px;object-fit:contain;background:var(--papel2);cursor:zoom-in;margin-bottom:6px}figcaption{display:grid;gap:5px;justify-items:start}figcaption select{width:100%}
.ficha{color:var(--tinta2);font-size:13.5px;max-width:95ch}.avisos{color:var(--ambar);background:var(--ambar-f);padding:9px 13px;max-width:95ch}ul.avisos{padding-left:30px}
.tag.n{background:var(--verde-f);color:var(--verde)}.tag.s{background:var(--violeta-f);color:var(--violeta)}.tag.av{background:var(--rojo-f);color:var(--rojo)}.tag.cr{background:var(--azul-f);color:var(--azul-h)}.tag a{color:inherit;text-decoration:none}
#zoom{position:fixed;inset:0;background:#000c;display:none;align-items:center;justify-content:center;z-index:9;cursor:zoom-out}#zoom img{max-width:95vw;max-height:95vh}
.campos{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:9px 14px;margin:10px 0;align-items:end}.campos label{display:flex;flex-direction:column;gap:2px;font-size:13px;color:var(--tinta2)}
.campos label input:not([type=checkbox]),.campos label select{width:100%;color:var(--tinta)}.campos input[type=color]{height:31px;padding:2px}.ataque{display:flex;gap:6px;margin:4px 0;max-width:560px}.ataque input:first-child{flex:1}
h3 small,legend small{font-family:var(--texto);font-weight:400;font-size:13px}.retr,.mret{width:46px;height:46px;border-radius:50%;background:var(--papel2) no-repeat;vertical-align:middle}.retr{object-fit:cover}.mret{display:inline-block}
.bloques{font-size:13px;color:var(--tinta2);max-height:260px;overflow:auto;border:1px solid var(--linea);padding:6px;margin-top:4px}
details.actor,details.card{border:1px solid var(--linea);border-radius:4px;margin:6px 0;background:var(--papel);padding:0 14px}details[open].actor,details[open].card{padding-bottom:14px;border-color:var(--azul)}
details.actor>summary,details.card>summary{cursor:pointer;padding:9px 0;list-style:none;line-height:1.75}details.actor>summary::-webkit-details-marker,details.card>summary::-webkit-details-marker{display:none}
details.actor>summary::before,details.card>summary::before{content:"";display:inline-block;width:0;height:0;border:5px solid transparent;border-left:7px solid var(--tinta2);margin-right:4px}details[open].actor>summary::before,details[open].card>summary::before{border:5px solid transparent;border-top:7px solid var(--azul);vertical-align:-3px;margin-right:6px;margin-left:-2px}
details.off{opacity:1}details.off>summary{opacity:.5}.flash{animation:flash 1.6s}@keyframes flash{0%,60%{box-shadow:0 0 0 4px var(--luz)}}
.dos{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:8px 0}fieldset.sis{border:1px solid var(--linea);border-radius:4px;padding:4px 12px 10px;margin:0;min-width:0;background:var(--papel2)}fieldset.sis legend{font:600 17px var(--titulo);padding:0 5px}
.sis-aventuras legend{color:var(--rojo)}.sis-cronicas legend{color:var(--azul)}.sis .campos{grid-template-columns:repeat(auto-fill,minmax(130px,1fr))}.best{font-size:13px;display:block;margin:4px 0}
.campos .sub{grid-column:1/-1;font-size:13.5px;color:var(--tinta);margin:0}.campos label.chk{flex-direction:row;align-items:center;padding-bottom:5px}
.barra{display:flex;gap:7px;align-items:center;flex-wrap:wrap;margin:-20px 0 8px;position:sticky;top:var(--alto,58px);background:var(--fondo);z-index:2;padding:14px 0 9px}.barra .fbus{width:260px}.fcuenta{margin-left:auto}
.modal{position:fixed;inset:0;background:#0b1f30aa;display:none;z-index:8;align-items:stretch;justify-content:center;padding:2vh 2vw}.modal.on{display:flex}
.caja{background:var(--papel);border-radius:5px;display:flex;flex-direction:column;width:100%;max-width:1600px;overflow:hidden}.caja>h3{margin:0;padding:9px 14px;background:var(--roca);color:#fff;display:flex;gap:8px;align-items:center}
.caja>h3 span{flex:1}.caja>h3 button{background:none;border-color:#ffffff66;color:#fff}.caja>h3 button.pri{background:#fff;color:#164b77}
.cuerpo{display:flex;flex:1;min-height:0}.lienzo{flex:1;overflow:auto;background:#26323b;position:relative}#mm-l{cursor:grab}#mm-l.pon{cursor:crosshair}.lado{width:320px;overflow:auto;padding:8px 14px 20px;border-left:1px solid var(--linea);font-size:14px}
.lado h4{margin:16px 0 6px;font:600 19px var(--titulo)}.lado label{display:flex;justify-content:space-between;align-items:center;gap:8px;margin:5px 0}.lado input[type=number]{width:84px}.lado input[type=text]{width:auto}
.mapa-in{position:relative;margin:0 auto;user-select:none}.mapa-in img{width:100%;display:block;pointer-events:none}.rejilla{position:absolute;inset:0;pointer-events:none}
.pin{position:absolute;transform:translate(-50%,-50%);min-width:26px;height:26px;border-radius:13px;background:#b02a25;color:#fff;font:bold 13.5px/26px var(--texto);text-align:center;padding:0 5px;box-shadow:0 0 0 2px #fff,0 1px 4px #000;cursor:grab;touch-action:none}.pin.dud{background:#a85b00}.pin.man{background:#1f7a45}.pin.sel{box-shadow:0 0 0 4px var(--luz),0 1px 6px #000}
.claves{display:flex;flex-wrap:wrap;gap:5px}.claves button{padding:2px 9px;font-size:13px}.claves button.ok{background:var(--verde-f);color:var(--verde);border-color:transparent}.claves button.falta{background:var(--rojo-f);color:var(--rojo);border-color:transparent}.claves button.act{outline:3px solid var(--luz)}
.punto{position:absolute;width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;background:#0ff;box-shadow:0 0 0 2px #000;pointer-events:none}
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px;padding:12px;overflow:auto;flex:1;align-content:start}.gal figure{cursor:pointer;padding:5px}.gal figure img{height:110px;cursor:pointer}.gal figure.sel{border-color:var(--azul);box-shadow:0 0 0 2px var(--azul)}.gal small{display:block;text-align:center}
.rec{position:absolute;border:2px solid #ff0;box-shadow:0 0 0 9999px #0008;cursor:move;touch-action:none;border-radius:50%}.rec i{position:absolute;right:-7px;bottom:-7px;width:14px;height:14px;background:#ff0;border-radius:3px;cursor:nwse-resize}
.dia{display:grid;grid-template-columns:290px minmax(0,1fr);gap:24px;min-height:70vh}.pags{max-height:calc(100vh - var(--alto,58px) - 40px);overflow:auto;position:sticky;top:calc(var(--alto,58px) + 20px);align-self:start;padding:3px}
.pags ol{list-style-position:inside;padding:0;margin:8px 0}.pags li{cursor:pointer;padding:5px 9px;border-left:4px solid transparent}.pags li:hover{background:var(--azul-f)}.pags li.on{background:var(--papel);border-left-color:var(--azul);font-weight:600}.pags li small{display:block;font-weight:400}
.pagina{background:var(--papel);border:1px solid var(--linea);border-radius:4px;padding:0 18px 24px}.dcab{position:sticky;top:var(--alto,58px);background:var(--papel);z-index:3;padding:14px 0 10px;border-bottom:1px solid var(--linea);margin-bottom:8px}
.dnom{font:600 23px/1.2 var(--titulo)!important;margin-bottom:8px}.dbot{display:flex;flex-wrap:wrap;gap:5px}.bq{display:grid;grid-template-columns:128px minmax(0,1fr) auto;gap:8px;padding:4px 0;border-bottom:1px dashed var(--linea2)}.bq:hover{background:var(--papel2)}
.bqiz select{width:100%;font-size:13px}.bqde{opacity:.2;white-space:nowrap}.bq:hover .bqde,.bqde:focus-within{opacity:1}.bqde button{padding:3px 5px!important}
.ed{outline:none;padding:4px 7px;border-radius:3px;min-height:1.4em;max-width:85ch;line-height:1.6}.ed:focus{background:var(--papel);box-shadow:0 0 0 2px var(--azul)}.t-leer .ed{background:var(--azul-f);border-left:5px solid var(--azul)}
.t-li .ed::before{content:"• ";color:var(--tinta2)}.ed.h{font-family:var(--titulo);font-weight:600;line-height:1.25}.ed.h1{font-size:27px}.ed.h2{font-size:23px}.ed.h3{font-size:20px}.ed.h4{font-size:17px}
.t-ficha .bqc{background:var(--violeta-f);padding:7px;border-radius:3px}.t-ficha textarea{font-size:13px;margin-top:4px}.bqimg{max-width:100%;max-height:280px;display:block;margin-top:5px}.menu{grid-column:1/-1;background:var(--papel2);padding:7px;display:flex;gap:5px;flex-wrap:wrap;align-items:center;font-size:13.5px}
.vista{max-width:76ch;font-size:16px;line-height:1.65}.vista img{max-width:100%}.vista blockquote{background:var(--azul-f);border-left:5px solid var(--azul);margin:10px 0;padding:8px 14px}.vficha{background:var(--violeta-f);padding:8px 12px;margin:8px 0;font-size:14.5px}.vista table{width:auto;margin:8px 0}
.campos.tipo{background:var(--papel2);border:1px solid var(--linea2);padding:8px 12px}table.filas{margin:6px 0}table.filas td{padding:3px}table.filas th{border-width:0 0 1px;background:none;font-size:13px;color:var(--tinta2)}table.filas td{border:0}table.filas select{width:100%}table.filas textarea{min-height:30px;resize:vertical}table.filas td:last-child{white-space:nowrap;width:1%}
table.filas tr.sel td{background:var(--ambar-f)}.tirada{align-self:center;margin-left:8px}.modf{display:inline-flex;gap:3px;margin:3px 8px 3px 0}details.tbl table.filas td:nth-child(-n+2){width:76px}details.tbl table.filas td:nth-child(4){width:210px}
details.tes table.filas td:nth-child(1){width:76px}details.tes table.filas td:nth-child(3){width:120px}details.tes table.filas td:nth-child(4){width:140px}.esc-cuerpo{display:grid;grid-template-columns:280px minmax(0,1fr);gap:16px}.esc-img{width:100%;max-height:320px;object-fit:contain;background:#26323b}
.res2{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(300px,1fr);gap:30px 44px;align-items:start}.res2 h3:first-child{margin-top:0}.prs{display:grid;grid-template-columns:172px minmax(0,1fr);gap:18px}.prs label{display:grid;gap:3px;font-size:13.5px;color:var(--tinta2);margin-bottom:12px}#pp{width:172px;height:228px;background:var(--papel2) center/cover no-repeat;border:1px solid var(--linea);margin-bottom:7px}
ul.revision{list-style:none;padding:0;margin:0}ul.revision li{display:flex;gap:10px;align-items:center;padding:7px 0;border-bottom:1px solid var(--linea2)}ul.revision li>span{flex:1}ul.revision li>.i{color:var(--ambar)}ul.revision li.ok{color:var(--tinta2)}ul.revision li.ok>.i{color:var(--verde)}
kbd{font:12.5px ui-monospace,Consolas,monospace;border:1px solid var(--linea);border-bottom-width:2px;border-radius:3px;padding:0 5px;background:var(--papel)}
dialog.pal{width:min(660px,calc(100vw - 32px));margin-top:10vh}dialog.pal input{width:100%;border:0;border-bottom:1px solid var(--linea);border-radius:0;padding:15px 18px;font-size:17px;outline:0}dialog.pal ul{list-style:none;margin:0;padding:6px;max-height:56vh;overflow:auto}dialog.pal li{padding:7px 12px;cursor:pointer;display:flex;gap:10px;align-items:baseline;border-radius:3px}dialog.pal li.on{background:var(--azul-f)}dialog.pal li span{min-width:0;overflow-wrap:anywhere}dialog.pal li small{display:block}dialog.pal li>small{margin-left:auto;white-space:nowrap}dialog.pal mark{background:var(--ambar-f);color:var(--ambar)}
@media (max-width:1000px){body{display:block}aside{height:auto;position:static}.salas{flex-direction:row;overflow:auto;gap:4px;padding:0 10px}.salas::before{display:none}.salas button,.salas button.on{margin:0;flex:none}aside .volver{padding:10px 14px}aside .bajo{position:absolute;right:0;top:0;padding:8px 12px}.dos,.dia,.esc-cuerpo,.res2{grid-template-columns:minmax(0,1fr)}#fr{overflow-x:auto}.pags{position:static;max-height:240px}.cuerpo{flex-direction:column}.lado{width:auto;max-height:40vh;border-left:0}}@media (max-width:560px){.prs{grid-template-columns:minmax(0,1fr)}.tab{overflow-x:clip}}
</style>
<aside><a class="volver" href="/" id="volver"><i class="i i-arrow-left" aria-hidden="true"></i> Proyectos</a><nav id="nav" class="salas" aria-label="Partes de la aventura"></nav>
<div class="bajo"><button id="b-tema" title="Cambiar entre claro y oscuro" aria-label="Cambiar entre claro y oscuro"><i class="i i-moon" aria-hidden="true"></i></button></div></aside><div class="pag">
<header><input id="titulo" aria-label="Título de la aventura" title="Título de la aventura"><span id="est" role="status"></span><button id="b-pal" title="Buscar en toda la aventura (Ctrl+K)"><i class="i i-search" aria-hidden="true"></i> Buscar</button>
<label>Crear <select id="crear"><option value="modulo">módulo</option><option value="mundo">mundo</option><option value="ambos">módulo y mundo</option></select></label>
<label>para <select id="para"><option value="aventuras">Aventuras</option><option value="cronicas">Crónicas</option><option value="ambos">los dos reglamentos</option></select></label>
<button onclick="guardar()" id="bguardar" title="Ctrl+S"><i class="i i-save" aria-hidden="true"></i> <span>Guardar proyecto.json</span></button><button class="pri" id="bconstruir" style="display:none" onclick="construir()"></button></header>
<main id="cont"></main></div><label id="l-id" hidden>Identificador en Foundry<input type="text" id="idmod"></label><div id="zoom" onclick="this.style.display='none'"><img alt=""></div>
<div class="modal" id="mmapa" role="dialog" aria-label="Pines y cuadrícula"><div class="caja"><h3><span id="mm-t"></span><button id="mm-zm" title="Alejar (rueda del ratón)" aria-label="Alejar">−</button><button id="mm-zp" title="Acercar (rueda del ratón)" aria-label="Acercar">+</button><button class="pri" id="mm-ok">Hecho</button></h3>
<div class="cuerpo"><div class="lienzo" id="mm-l"><div class="mapa-in" id="mm-in"><img id="mm-img"><div class="rejilla" id="mm-rej"></div></div></div>
<div class="lado"><h4>Pines de zona</h4><p class="ficha" id="mm-ayuda"></p>
<div class="claves" id="mm-claves"></div><label>Otra clave <input type="text" id="mm-nueva" style="width:80px"><button class="p" id="mm-add">Colocar</button></label>
<label><span>Pin seleccionado: <b id="mm-sel">—</b></span><button class="p" id="mm-del"><i class="i i-trash-2" aria-hidden="true"></i> Quitar</button></label>
<div id="mm-pin" style="display:none"><label>Texto<input type="text" id="mm-ptx" placeholder="(clave + título)" style="width:170px"></label>
<label>Entrada del diario<select id="mm-ppg" style="width:170px"></select></label><label>Icono<select id="mm-pic"></select></label>
<label><span><input type="checkbox" id="mm-pgl"> visible para todos</span></label></div>
<h4>Cuadrícula</h4><label><span><input type="checkbox" id="mm-ver" checked> ver cuadrícula</span></label>
<label><span><input type="checkbox" id="mm-tiene"> el mapa tiene cuadrícula</span></label>
<label>Casilla (px del mapa)<input type="number" id="mm-c" step="0.1" min="4"></label>
<label>Desplazamiento X<input type="number" id="mm-ox" step="0.5"></label><label>Desplazamiento Y<input type="number" id="mm-oy" step="0.5"></label>
<label>Cada casilla mide<input type="number" id="mm-d" step="0.5" min="0"></label><label>Unidades<input type="text" id="mm-u" style="width:80px"></label>
<label>Opacidad en Foundry<input type="number" id="mm-op" step="0.1" min="0" max="1"></label>
<p class="ficha"><b>Medir</b>: pulsa dos cruces de la cuadrícula del mapa que estén en la misma fila (o columna) y di cuántas casillas hay entre ellas.</p>
<label>Casillas entre los puntos<input type="number" id="mm-n" value="5" min="1"></label><button class="p" id="mm-medir">Medir</button>
<p class="ficha">En Foundry la casilla medirá 100 px: el mapa se escala y se desplaza para que su cuadrícula coincida con la de la escena.</p></div></div></div></div>
<div class="modal" id="mret"><div class="caja"><h3><span id="mr-t"></span><button id="mr-sin">Sin retrato</button><button id="mr-no">Cancelar</button><button class="pri" id="mr-ok">Usar</button></h3>
<div class="cuerpo"><div class="gal" id="mr-gal"></div><div class="lienzo" id="mr-l" style="flex:1.2;display:flex;align-items:center;justify-content:center">
<div style="position:relative;overflow:hidden" id="mr-in"><img id="mr-img" style="display:block;max-width:100%;max-height:80vh"><div class="rec" id="mr-rec"><i></i></div></div></div></div></div></div>
<script id="datos" type="application/json">__DATOS__</script>
<script>
__JS__
let P = JSON.parse(document.getElementById('datos').textContent);
// borrador automático: si el navegador se cerró con cambios sin guardar, se ofrecen al volver
const CLAVE_BORRADOR = 'm2f-borrador-' + (window.M2F_PROYECTO || P.id_modulo || P.titulo); let BORRADOR = null, RECUPERADO = false;
try {
  const b = JSON.parse(localStorage.getItem(CLAVE_BORRADOR) || 'null');
  if (b && b.base === (P._guardado || 0) && b.P) { if (sessionStorage.getItem(CLAVE_BORRADOR)) { sessionStorage.removeItem(CLAVE_BORRADOR); P = b.P; RECUPERADO = true; } else BORRADOR = b; }
} catch (_) {}
const SERV = window.location.protocol.startsWith('http') && window.M2F_PROYECTO !== undefined;
const e = esc;
const $ = (h) => { h = h.trim(); if (/^<tr[\s>]/i.test(h)) { const t = document.createElement('tbody'); t.innerHTML = h; return t.firstElementChild; }
  const d = document.createElement('div'); d.innerHTML = h; return d.firstElementChild; };
let _av = null; const aviso = (t, ms = 2500, op = {}) => { if (_av) _av(); _av = avisar(t, {ms, ...op}); };
const ti = document.getElementById('titulo'); ti.value = P.titulo; ti.oninput = () => { P.titulo = ti.value; document.title = 'Editar: ' + ti.value; };
const im = document.getElementById('idmod'); im.value = P.id_modulo; im.oninput = () => P.id_modulo = im.value;
if (SERV) { document.querySelector('#bguardar span').textContent = 'Guardar'; document.getElementById('bconstruir').style.display = ''; } else document.getElementById('volver').style.visibility = 'hidden';
const cont = document.getElementById('cont'), nav = document.getElementById('nav'); const tabs = {};
const ICO_TAB = {res: 'layout-dashboard', act: 'users', obj: 'sword', tab: 'dices', tes: 'coins', img: 'images', esc: 'map', dia: 'scroll-text'};
// cada pestaña se pinta la primera vez que se abre: así el editor arranca igual de rápido con aventuras grandes
const PEND = {}; const alAbrir = (id, f) => { PEND[id] = f; }; const pintada = (id) => !PEND[id];
function pestana(id, titulo, n) {
  const b = $(`<button>${ico(ICO_TAB[id])} ${titulo}${n !== undefined ? ` <small>${n}</small>` : ''}</button>`); const t = $(`<div class="tab"></div>`);
  b.onclick = () => { Object.values(tabs).forEach(([bb, tt]) => { bb.classList.remove('on'); bb.removeAttribute('aria-current'); tt.classList.remove('on'); }); b.classList.add('on'); b.setAttribute('aria-current', 'page'); t.classList.add('on');
    if (PEND[id]) { const f = PEND[id]; delete PEND[id]; f(); } window.scrollTo(0, 0); };
  nav.appendChild(b); cont.appendChild(t); tabs[id] = [b, t]; return t;
}
// enlaza inputs con data-k (ruta dentro del objeto)
function enlazar(nodo, x) {
  nodo.querySelectorAll('[data-k]').forEach(el => {
    const ruta = el.dataset.k.split('.'); let o = x; for (let i = 0; i < ruta.length - 1; i++) { o[ruta[i]] ??= {}; o = o[ruta[i]]; }
    const k = ruta[ruta.length - 1];
    if (el.type === 'checkbox') el.checked = !!o[k]; else if (o[k] !== undefined && o[k] !== null) el.value = o[k];
    el.addEventListener(el.type === 'checkbox' || el.tagName === 'SELECT' ? 'change' : 'input', () => { o[k] = el.type === 'checkbox' ? el.checked : el.type === 'number' ? Number(el.value) : el.value; });
  });
}
function incluir(x, fila) { const c = fila.querySelector('.inc'); c.checked = x.incluir !== false; fila.classList.toggle('off', !c.checked); c.onchange = () => { x.incluir = c.checked; fila.classList.toggle('off', !c.checked); }; }

// ---------- resumen y avisos
const r = pestana('res', 'Resumen'); 
// ---------- actores
const SK = [['veneno', 'Veneno/muerte'], ['varitas', 'Varitas'], ['paralisis', 'Parálisis'], ['aliento', 'Aliento'], ['conjuros', 'Conjuros']];
const CLASES = ['Guerrero', 'Ladrón', 'Mago', 'Clérigo', 'Elfo', 'Enano', 'Halfling', 'Druida', 'Explorador', 'Paladín', 'Asesino', 'Bárbaro', 'Bardo', 'Místico'];
const ta = pestana('act', 'PNJ y criaturas', P.actores.length);
function miniRetrato(a) {
  if (!a.retrato) return '';
  const r = a.recorte;
  if (r && r.lado && r.w) { const k = 46 / r.lado; return `<span class="mret" style="background-image:url('assets/${e(a.retrato)}');background-size:${r.w * k}px ${r.h * k}px;background-position:${-r.x * k}px ${-r.y * k}px"></span>`; }
  return `<img class="retr" src="assets/${e(a.retrato_cambiado ? a.retrato : (a.token || a.retrato))}">`;
}
// ----- valores de cada reglamento (lo mismo que cronicas.efectivos en Python)
const ORIGEN = P.juego || 'aventuras';
const NJ = {aventuras: 'Aventuras en la Marca del Este', cronicas: 'Crónicas de la Marca'};
const FISICAS = ['Guerrero', 'Ladrón', 'Enano', 'Halfling', 'Explorador', 'Paladín', 'Asesino', 'Bárbaro', 'Místico'];
const AL_CRON = ['Legal bueno (LB)', 'Neutral bueno (NB)', 'Caótico bueno (CB)', 'Legal neutral (LN)', 'Neutral (N)', 'Caótico neutral (CN)', 'Legal maligno (LM)', 'Neutral maligno (NM)', 'Caótico maligno (CM)', 'Cualquiera'];
const aventurero = (d) => !!((d.caracteristicas && Object.keys(d.caracteristicas).length) || (d.salvaciones && Object.values(d.salvaciones).some(v => v)));
const catDe = (d) => d.ts_clase === 'Elfo' && aventurero(d) ? (d.conjuros ? 'M' : 'F') : FISICAS.includes(d.ts_clase) ? 'F' : d.ts_clase ? 'M' : (d.ts_cat || 'F');
const usaBest = (a, j) => j !== ORIGEN && a._bestiario && a._bestiario[j] && !aventurero(a.datos) && !/\(variante\)/.test(a.datos.nombre) && ((a.sistemas || {})[j] || {}).bestiario !== false;
function defecto(a, j) {
  const d = a.datos, dg = Math.max(1, d.dg || 1), asc = d.ca_asc ?? (19 - d.ca);
  let v;
  if (j === ORIGEN) v = j === 'aventuras' ? {ca: d.ca, ca_asc: asc, ba: d.ba || 0, ts_clase: d.ts_clase || 'Guerrero', ts_nivel: d.ts_nivel || 1, mov_texto: d.mov_texto || (d.mov ? d.mov + ' m' : ''), alineamiento: d.alineamiento}
    : {ca: asc, ba: d.ba || dg, ts_cat: d.ts_cat || 'F', mov_texto: d.mov_texto || (d.mov ? d.mov + ' metros' : ''), alineamiento: d.alineamiento, tamano: d.tamano, inteligencia: d.inteligencia, tipo: ''};
  else if (j === 'cronicas') v = {ca: asc, ba: dg, ts_cat: catDe(d), mov_texto: d.mov ? d.mov + ' metros' : d.mov_texto, alineamiento: d.alineamiento, tamano: d.tamano, inteligencia: d.inteligencia, tipo: ''};
  else v = {ca: 19 - asc, ca_asc: asc, ba: 0, ts_clase: d.ts_cat === 'M' ? 'Mago' : 'Guerrero', ts_nivel: dg, mov_texto: d.mov ? d.mov + ' m' : d.mov_texto, alineamiento: d.alineamiento};
  if (usaBest(a, j)) { const b = a._bestiario[j]; const m = String(b.ca).match(/(-?\d+)(?:\s*\[(-?\d+)\])?/);
    Object.assign(v, j === 'cronicas' ? {ca: +m[1], ts_cat: /mental/i.test(b.salvacion) ? 'M' : 'F'} : {ca: +m[1], ca_asc: m[2] ? +m[2] : 19 - m[1], ts_clase: '', ts_nivel: ''},
      {ba: b.ba, mov_texto: b.mov, alineamiento: b.al}); }
  return v;
}
const efectivo = (a, j, k) => { const o = ((a.sistemas || {})[j] || {})[k]; return o !== undefined && o !== '' && o !== null ? o : defecto(a, j)[k]; };
function panelSistema(a, j) {
  const fuente = j === ORIGEN ? 'texto del PDF' : 'convertido', b = (a._bestiario || {})[j], ov = ((a.sistemas ??= {})[j] ??= {});
  const best = j !== ORIGEN && b ? `<label class="best"><span><input type="checkbox" class="ubest" ${ov.bestiario !== false ? 'checked' : ''}> usar los valores del bestiario: <b>${e(b.nombre)}</b>
    <small>(CA ${e(b.ca)} · DG ${e(b.dg)} · PG ${e(b.pg)} · ${e(b.salvacion)} · ${e(b.mov)})</small></span></label>` : (j !== ORIGEN ? '<p class="ficha">No está en el bestiario: se convierte con el apéndice.</p>' : (b ? `<p class="ficha">También está en el bestiario de ${NJ[j]}: ${e(b.nombre)}.</p>` : ''));
  const campos = j === 'aventuras'
    ? `<label>CA (descendente)<input type="number" data-o="ca"></label><label>CA ascendente<input type="number" data-o="ca_asc"></label><label>BA<input type="number" data-o="ba"></label>
       <label>Salva como<select data-o="ts_clase"><option value="">(por defecto)</option>${CLASES.map(c => `<option>${c}</option>`).join('')}</select></label><label>Nivel de salvación<input type="number" data-o="ts_nivel"></label>
       <label>Movimiento (texto)<input type="text" data-o="mov_texto"></label><label>Alineamiento<input type="text" data-o="alineamiento" list="al-av"></label>
       ${SK.map(([k, n]) => `<label>TS ${n}<input type="number" data-o="salvaciones.${k}" placeholder="clase"></label>`).join('')}`
    : `<label>CA (ascendente)<input type="number" data-o="ca"></label><label>BA<input type="number" data-o="ba"></label>
       <label>Salvación<select data-o="ts_cat"><option value="">(por defecto)</option><option value="F">Físicas</option><option value="M">Mentales</option></select></label>
       <label>Movimiento (texto)<input type="text" data-o="mov_texto"></label><label>Alineamiento<select data-o="alineamiento"><option value="">(por defecto)</option>${AL_CRON.map(x => `<option>${x}</option>`).join('')}</select></label>
       <label>Tamaño<input type="text" data-o="tamano"></label><label>Inteligencia<input type="text" data-o="inteligencia"></label><label>Tipo<input type="text" data-o="tipo" placeholder="humanoide, muerto viviente…"></label>`;
  const p = $(`<fieldset class="sis sis-${j}"><legend>${NJ[j]} <small>(${fuente})</small></legend>${best}<div class="campos">${campos}</div>
    <small class="ficha">Vacío = valor por defecto (en gris). Lo que escribas aquí solo cambia el módulo de ${NJ[j]}.</small></fieldset>`);
  const ph = () => { const dv = defecto(a, j); p.querySelectorAll('[data-o]').forEach(el => { const k = el.dataset.o; if (k.startsWith('salvaciones.')) return;
    const v = dv[k]; if (el.tagName === 'SELECT') el.options[0].textContent = `(por defecto: ${k === 'ts_cat' ? (v === 'M' ? 'Mentales' : 'Físicas') : (v || '—')})`; else el.placeholder = v ?? ''; }); };
  p.querySelectorAll('[data-o]').forEach(el => { const ruta = el.dataset.o.split('.'); const obj = () => ruta.length > 1 ? (ov[ruta[0]] ??= {}) : ov, k = ruta[ruta.length - 1];
    const v = obj()[k]; if (v !== undefined && v !== null) el.value = v;
    el.addEventListener(el.tagName === 'SELECT' ? 'change' : 'input', () => { const o = obj(); if (el.value === '') delete o[k]; else o[k] = el.type === 'number' ? Number(el.value) : el.value; sucio(); }); });
  const ub = p.querySelector('.ubest'); if (ub) ub.onchange = () => { if (ub.checked) delete ov.bestiario; else ov.bestiario = false; ph(); sucio(); };
  p._ph = ph; ph(); return p;
}
function resumenActor(a) {
  const d = a.datos, t = [];
  ['aventuras', 'cronicas'].forEach(j => { const b = (a._bestiario || {})[j];
    t.push(`<span class="tag ${j === 'cronicas' ? 'cr' : 'av'}" title="${NJ[j]}">${j === 'cronicas' ? 'CR' : 'AEM'} CA ${e(efectivo(a, j, 'ca'))}${j === 'aventuras' ? ' [' + e(efectivo(a, j, 'ca_asc')) + ']' : ''} · ${j === 'cronicas' ? (efectivo(a, j, 'ts_cat') === 'M' ? 'Mentales' : 'Físicas') : 'TS ' + e(efectivo(a, j, 'ts_clase') || '') + ' ' + e(efectivo(a, j, 'ts_nivel') ?? '')}${usaBest(a, j) ? ' · bestiario: ' + e(b.nombre) : ''}</span>`); });
  return `<b>${e(d.nombre)}</b> ${d.numero ? '(' + e(d.numero) + ')' : ''} <span class="tag">${e(a.carpeta)}</span> ${a.en_sistema ? `<span class="tag s">en el sistema: ${e(a.en_sistema.name)}</span>` : '<span class="tag n">nueva</span>'}
    ${t.join(' ')} <small>DG ${d.dg} · PG ${d.pg} · PX ${d.px}${d.px_estimado ? '*' : ''} · pág. ${d.pag ?? ''}</small>`;
}
ta.appendChild($(`<datalist id="al-av"><option>Legal</option><option>Neutral</option><option>Caótico</option></datalist>`));
const barra = $(`<div class="barra"><input type="text" placeholder="Buscar por nombre…" class="fbus"><select class="ffil"><option value="">todas</option><option value="nueva">nuevas frente al sistema</option>
  <option value="sistema">en el sistema</option><option value="bcr">en el bestiario de Crónicas</option><option value="pnj">PNJ</option><option value="cri">criaturas</option><option value="exc">excluidas</option><option value="sinret">sin retrato</option></select>
  <button class="p" data-a="abre">Abrir todas</button><button class="p" data-a="cierra">Cerrar todas</button><span class="fcuenta ficha"></span></div>`);
ta.appendChild(barra);
const filtrarActores = () => { const q = barra.querySelector('.fbus').value.trim().toLowerCase(), f = barra.querySelector('.ffil').value; let n = 0;
  ta.querySelectorAll('details.actor').forEach(el => { const a = P.actores[+el.dataset.i];
    const ok = (!q || a.datos.nombre.toLowerCase().includes(q)) && (!f || (f === 'nueva' && !a.en_sistema) || (f === 'sistema' && a.en_sistema) || (f === 'bcr' && (a._bestiario || {}).cronicas)
      || (f === 'pnj' && a.carpeta === 'PNJ') || (f === 'cri' && a.carpeta !== 'PNJ') || (f === 'exc' && a.incluir === false) || (f === 'sinret' && !a.retrato));
    el.style.display = ok ? '' : 'none'; n += ok; });
  barra.querySelector('.fcuenta').textContent = `${n} de ${P.actores.length}`; };
barra.querySelector('.fbus').oninput = filtrarActores; barra.querySelector('.ffil').onchange = filtrarActores;
barra.querySelector('[data-a=abre]').onclick = () => ta.querySelectorAll('details.actor').forEach(x => { if (x.style.display !== 'none') x.open = true; });
barra.querySelector('[data-a=cierra]').onclick = () => ta.querySelectorAll('details.actor').forEach(x => x.open = false);
function pintarActores() { P.actores.forEach((a, i) => {
  const d = a.datos;
  const f = $(`<details class="actor" data-i="${i}"><summary>
    <input type="checkbox" class="inc" onclick="event.stopPropagation()"> <span class="mr">${miniRetrato(a)}</span> <span class="res"></span></summary>
    <div class="campos"><b class="sub">Común a los dos reglamentos</b>
      <label>Nombre<input type="text" data-k="datos.nombre"></label><label>Carpeta<select data-k="carpeta"><option>PNJ</option><option>Criaturas</option></select></label>
      <label>Número<input type="text" data-k="datos.numero"></label>
      <label>DG<input type="number" data-k="datos.dg"></label><label>Caras del DG<input type="number" data-k="datos.caras"></label><label>Bonif. DG<input type="number" data-k="datos.dg_bonus"></label>
      <label>PG<input type="number" data-k="datos.pg"></label><label>Movimiento (m)<input type="number" data-k="datos.mov"></label>
      <label>Moral<input type="number" data-k="datos.moral"></label><label>PX<input type="number" data-k="datos.px"></label><label>Tesoro<input type="text" data-k="datos.tesoro"></label>
    </div>
    <div class="dos"></div>
    <b style="font-size:13px">Ataques</b> <small class="ficha">(con el bestiario del otro reglamento se usan los suyos)</small><div class="ataques"></div><button class="p" data-a="add">+ Ataque</button>
    <div style="margin-top:6px"><b style="font-size:13px">Conjuros</b> <span class="conj"></span></div>
    <label style="font-size:13px">Especial<textarea rows="2" data-k="datos.especial"></textarea></label>
    <div class="campos"><label>Retrato / token<button class="p retsel" type="button"><i class="i i-image" aria-hidden="true"></i> Elegir retrato y recorte del token</button></label>
    ${a.en_sistema ? `<label class="chk" style="grid-column:span 3"><span><input type="checkbox" data-k="usar_sistema"> en el módulo de ${NJ[ORIGEN]}, enlazar la ficha del sistema («${e(a.en_sistema.name)}») en vez de crear una</span></label>` : ''}</div>
    <div class="ficha">Texto del PDF: ${e(d.ficha)}</div></details>`);
  const res = f.querySelector('.res'), pinta = () => { res.innerHTML = resumenActor(a); };
  // los paneles se crean al abrir la ficha (hay módulos con muchas)
  f.addEventListener('toggle', () => { if (f.open && !f._paneles) { f._paneles = ['aventuras', 'cronicas'].map(j => panelSistema(a, j)); f.querySelector('.dos').append(...f._paneles); } });
  f.addEventListener('input', () => { pinta(); (f._paneles || []).forEach(p => p._ph()); }); f.addEventListener('change', () => { pinta(); (f._paneles || []).forEach(p => p._ph()); });
  enlazar(f, a); incluir(a, f); pinta();
  const atq = f.querySelector('.ataques');
  const pintar = () => { atq.innerHTML = ''; d.ataques.forEach((x, j) => { const fila = $(`<div class="ataque"><input type="text" value="${e(x[0])}"><input type="text" value="${e(x[1])}" style="width:110px"><button class="p" aria-label="Quitar"><i class="i i-x" aria-hidden="true"></i></button></div>`);
    const [n, dm] = fila.querySelectorAll('input'); n.oninput = () => x[0] = n.value; dm.oninput = () => x[1] = dm.value; fila.querySelector('button').onclick = () => { d.ataques.splice(j, 1); pintar(); sucio(); }; atq.appendChild(fila); }); };
  pintar(); f.querySelector('[data-a=add]').onclick = () => { d.ataques.push(['Ataque', '1d6', '']); pintar(); sucio(); };
  const cj = f.querySelector('.conj'); const pc = () => { cj.innerHTML = (a.conjuros || []).map((c, j) => `<span class="tag ${c.uuid_ref ? 's' : 'n'}">${e(c.nombre)} <a href="#" data-j="${j}">✕</a></span>`).join(' ') || '<small>—</small>';
    cj.querySelectorAll('a').forEach(x => x.onclick = (ev) => { ev.preventDefault(); a.conjuros.splice(+x.dataset.j, 1); pc(); sucio(); }); }; pc();
  f.querySelector('.retsel').onclick = () => elegirRetrato(a, () => { f.querySelector('.mr').innerHTML = miniRetrato(a); sucio(); });
  ta.appendChild(f);
});
  filtrarActores(); }
alAbrir('act', pintarActores);

// ---------- utilidades de listas con tarjetas
function barraLista(t, opciones, onFiltro, botones) {
  const b = $(`<div class="barra"><input type="text" class="fbus" placeholder="Buscar…"><select class="ffil"><option value="">todos</option>${opciones.map(([v, n]) => `<option value="${v}">${n}</option>`).join('')}</select>
    ${botones.map(([id, n]) => `<button class="p" data-b="${id}">${n}</button>`).join('')}<button class="p" data-b="abre">Abrir todos</button><button class="p" data-b="cierra">Cerrar</button><span class="fcuenta ficha"></span></div>`);
  const f = () => onFiltro(b.querySelector('.fbus').value.trim().toLowerCase(), b.querySelector('.ffil').value, b.querySelector('.fcuenta'));
  b.querySelector('.fbus').oninput = f; b.querySelector('.ffil').onchange = f;
  b.querySelector('[data-b=abre]').onclick = () => t.querySelectorAll('details.card').forEach(x => { if (x.style.display !== 'none') x.open = true; });
  b.querySelector('[data-b=cierra]').onclick = () => t.querySelectorAll('details.card').forEach(x => x.open = false);
  t.appendChild(b); b._filtrar = f; return b;
}
// quitar algo de una lista, con «Deshacer»
function quitarDe(lista, i, nombre, pintar) { const [x] = lista.splice(i, 1); pintar(); sucio(); aviso(`Se ha quitado «${nombre}».`, 10000, {acciones: [['Deshacer', () => { lista.splice(Math.min(i, lista.length), 0, x); pintar(); sucio(); }]]}); }
const num = (v) => { const n = parseFloat(String(v).replace(',', '.')); return isNaN(n) ? 0 : n; };
const mediaDados = (t) => { const m = String(t).replace(/\s/g, '').match(/^(\d*)d(\d+)(?:[x×*](\d+))?([+-]\d+)?$/i); if (!m) return num(t); return (+(m[1] || 1)) * (+m[2] + 1) / 2 * (+(m[3] || 1)) + (+(m[4] || 0)); };
function tirar(formula) { const m = String(formula).replace(/\s/g, '').match(/^(\d*)d(\d+)([+-]\d+)?$/i); if (!m) return null;
  let s = 0; for (let i = 0; i < (+(m[1] || 1)); i++) s += 1 + Math.floor(Math.random() * +m[2]); return s + (+(m[3] || 0)); }

// ---------- objetos (armas, armaduras, consumibles, equipo y objetos maravillosos)
const OBJ_TIPOS = {weapon: 'Arma', armor: 'Armadura / escudo', consumable: 'Consumible', equipment: 'Equipo / objeto maravilloso'};
const OBJ_ICO = {weapon: ico('sword'), armor: ico('shield'), consumable: ico('flask-conical'), equipment: ico('gem')};
const OBJ_DEF = {
  weapon: {damage: '1d6', bonus: 0, ranged: false, thrown: false, range: '', equipped: true, crit: '', size: '', damageType: '', properties: '', magic: ''},
  armor: {acBonus: 1, maxDex: 99, checkPenalty: 0, equipped: false, onlyFor: '', forbidden: '', slot: 'body'},
  consumable: {formula: '', heals: false, spell: '', charges: {enabled: false, value: 0, max: 0}},
  equipment: {equipped: false, acBonus: 0, saveBonus: 0, abilityMods: [], spell: '', charges: {enabled: false, value: 0, max: 0}}};
const CARPETAS = ['Armas', 'Armaduras', 'Consumibles', 'Objetos maravillosos', 'Tesoros', 'Equipo'];
function asegurarTipo(o) { const s = (o.doc.system ??= {}); Object.entries({quantity: 1, weight: 0, cost: 0, description: ''}).forEach(([k, v]) => s[k] ??= v);
  Object.entries(OBJ_DEF[o.doc.type] || OBJ_DEF.equipment).forEach(([k, v]) => { if (s[k] === undefined) s[k] = JSON.parse(JSON.stringify(v)); }); }
function resumenObjeto(o) { const s = o.doc.system || {}, t = o.doc.type; let v = '';
  if (t === 'weapon') v = `daño ${s.damage || '—'}${s.bonus ? ` · +${s.bonus}` : ''}${s.ranged ? ' · distancia' : ''}`;
  else if (t === 'armor') v = `CA +${s.acBonus ?? 0}${s.slot === 'shield' ? ' · escudo' : ''}`;
  else if (t === 'consumable') v = `${s.formula ? 'fórmula ' + s.formula : ''}${s.heals ? ' (cura)' : ''}${s.charges?.enabled ? ` · ${s.charges.value}/${s.charges.max} cargas` : ''}`;
  else v = `${s.acBonus ? 'CA +' + s.acBonus + ' ' : ''}${s.saveBonus ? 'TS +' + s.saveBonus + ' ' : ''}${(s.abilityMods || []).map(m => m.ability.toUpperCase() + (m.mode === 'set' ? '=' : '+') + m.value).join(' ')}${s.charges?.enabled ? ` · ${s.charges.value}/${s.charges.max} cargas` : ''}`;
  return `${OBJ_ICO[t] || '•'} <b>${e(o.doc.name)}</b> <span class="tag">${OBJ_TIPOS[t] || t}</span> ${o.uuid_ref ? '<span class="tag s">del compendio</span>' : '<span class="tag n">nuevo</span>'}
    ${(s.quantity || 1) > 1 ? `<span class="tag">× ${s.quantity}</span>` : ''} <small>${e(v)}${s.cost ? ` · ${s.cost} mo` : ''}${s.weight ? ` · ${s.weight} kg` : ''}${o.pag ? ` · pág. ${o.pag}` : ''}</small>`; }
function camposTipo(o) {
  const t = o.doc.type, k = (c) => `data-k="doc.system.${c}"`;
  if (t === 'weapon') return `<label>Daño<input type="text" ${k('damage')} placeholder="1d8"></label><label>Bonificador mágico<input type="number" ${k('bonus')}></label>
    <label>Tipo de daño<input type="text" ${k('damageType')} placeholder="cortante, perforante…"></label><label>Crítico<input type="text" ${k('crit')}></label>
    <label>Tamaño<input type="text" ${k('size')} placeholder="pequeña, mediana…"></label><label>Alcance<input type="text" ${k('range')} placeholder="15/30/45"></label>
    <label class="chk"><span><input type="checkbox" ${k('ranged')}> a distancia</span></label><label class="chk"><span><input type="checkbox" ${k('thrown')}> arrojadiza</span></label>
    <label class="chk"><span><input type="checkbox" ${k('equipped')}> equipada</span></label><label style="grid-column:span 2">Propiedades<input type="text" ${k('properties')}></label>`;
  if (t === 'armor') return `<label>Bonif. a la CA<input type="number" ${k('acBonus')}></label><label>Ranura<select ${k('slot')}><option value="body">cuerpo</option><option value="shield">escudo</option><option value="head">cabeza</option></select></label>
    <label>Destreza máx.<input type="number" ${k('maxDex')}></label><label>Penalización<input type="number" ${k('checkPenalty')}></label>
    <label>Solo para<input type="text" ${k('onlyFor')} placeholder="clases"></label><label>Prohibida para<input type="text" ${k('forbidden')}></label><label class="chk"><span><input type="checkbox" ${k('equipped')}> equipada</span></label>`;
  const cargas = `<label class="chk"><span><input type="checkbox" ${k('charges.enabled')}> tiene cargas</span></label><label>Cargas<input type="number" ${k('charges.value')}></label><label>Máximo<input type="number" ${k('charges.max')}></label>`;
  if (t === 'consumable') return `<label>Fórmula<input type="text" ${k('formula')} placeholder="1d6+1"></label><label class="chk"><span><input type="checkbox" ${k('heals')}> cura PG</span></label>
    <label>Conjuro<input type="text" ${k('spell')} list="dl-conj"></label>${cargas}`;
  return `<label>Bonif. a la CA<input type="number" ${k('acBonus')}></label><label>Bonif. a las salvaciones<input type="number" ${k('saveBonus')}></label>
    <label>Conjuro<input type="text" ${k('spell')} list="dl-conj"></label><label class="chk"><span><input type="checkbox" ${k('equipped')}> equipado</span></label>${cargas}
    <div class="mods" style="grid-column:1/-1"></div>`;
}
function pintarMods(o, cont) {
  const s = o.doc.system; s.abilityMods ??= []; cont.innerHTML = '<b style="font-size:13px">Modificadores de característica</b> ';
  s.abilityMods.forEach((m, j) => { const f = $(`<span class="modf"><select>${['fue', 'des', 'con', 'int', 'sab', 'car'].map(a => `<option ${a === m.ability ? 'selected' : ''}>${a}</option>`).join('')}</select>
    <select><option value="add" ${m.mode !== 'set' ? 'selected' : ''}>+</option><option value="set" ${m.mode === 'set' ? 'selected' : ''}>=</option></select><input type="number" value="${m.value ?? 0}" style="width:60px"><button class="p" aria-label="Quitar"><i class="i i-x" aria-hidden="true"></i></button></span>`);
    const [a, md] = f.querySelectorAll('select'), v = f.querySelector('input');
    a.onchange = () => m.ability = a.value; md.onchange = () => m.mode = md.value; v.oninput = () => m.value = Number(v.value);
    f.querySelector('button').onclick = () => { s.abilityMods.splice(j, 1); pintarMods(o, cont); sucio(); }; cont.appendChild(f); });
  const b = $('<button class="p">+ Modificador</button>'); b.onclick = () => { s.abilityMods.push({ability: 'fue', mode: 'add', value: 1}); pintarMods(o, cont); sucio(); }; cont.appendChild(b);
}
const to = pestana('obj', 'Objetos', P.objetos.length);
function tarjetaObjeto(o, i) {
  asegurarTipo(o);
  const f = $(`<details class="card obj" data-i="${i}"><summary><input type="checkbox" class="inc" onclick="event.stopPropagation()"> <span class="res"></span></summary>
    <div class="campos"><b class="sub">Común</b><label style="grid-column:span 2">Nombre<input type="text" data-k="doc.name"></label>
      <label>Tipo<select class="otipo">${Object.entries(OBJ_TIPOS).map(([v, n]) => `<option value="${v}" ${v === o.doc.type ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
      <label>Carpeta<input type="text" data-k="carpeta" list="dl-carp" placeholder="(según el tipo)"></label>
      <label>Cantidad<input type="number" data-k="doc.system.quantity" min="0"></label><label>Coste (mo)<input type="number" data-k="doc.system.cost" step="0.01"></label>
      <label>Peso (kg)<input type="number" data-k="doc.system.weight" step="0.1"></label><label>Icono<input type="text" data-k="doc.img" placeholder="icons/…"></label></div>
    <div class="campos tipo"><b class="sub">${OBJ_TIPOS[o.doc.type] || ''}</b>${camposTipo(o)}</div>
    <label style="font-size:13px">Descripción (HTML)<textarea rows="4" data-k="doc.system.description"></textarea></label>
    <div class="dbot" style="margin-top:4px"><button class="p" data-a="dup"><i class="i i-copy" aria-hidden="true"></i> Duplicar</button><button class="p" data-a="borra"><i class="i i-trash-2" aria-hidden="true"></i> Quitar</button></div>
    ${o.uuid_ref ? `<p class="ficha">Basado en el compendio del sistema (${e(o.uuid_ref.split('.').slice(-3, -2)[0] || '')}): los cambios de aquí se guardan en el objeto del módulo.</p>` : ''}
    ${o.frase ? `<div class="ficha">Texto del PDF${o.pag ? ` (pág. ${o.pag})` : ''}: ${e(o.frase.slice(0, 400))}</div>` : ''}</details>`);
  const res = f.querySelector('.res'), pinta = () => res.innerHTML = resumenObjeto(o);
  enlazar(f, o); incluir(o, f); pinta();
  f.addEventListener('input', pinta); f.addEventListener('change', pinta);
  const mods = f.querySelector('.mods'); if (mods) pintarMods(o, mods);
  f.querySelector('.otipo').onchange = (ev) => { o.doc.type = ev.target.value; asegurarTipo(o); const n = tarjetaObjeto(o, i); n.open = true; f.replaceWith(n); sucio(); };
  f.querySelector('[data-a=dup]').onclick = () => { const c = JSON.parse(JSON.stringify(o)); c.doc.name += ' (copia)'; c.clave = (c.clave || '') + '-copia-' + Date.now(); delete c._id;
    P.objetos.splice(i + 1, 0, c); pintarObjetos(); sucio(); };
  f.querySelector('[data-a=borra]').onclick = () => quitarDe(P.objetos, i, o.doc.name, pintarObjetos);
  return f;
}
const barraObj = barraLista(to, [['weapon', 'armas'], ['armor', 'armaduras'], ['consumable', 'consumibles'], ['equipment', 'equipo y maravillosos'], ['nuevo', 'nuevos'], ['ref', 'del compendio'], ['exc', 'excluidos']],
  (q, fl, cnt) => { let n = 0; to.querySelectorAll('details.obj').forEach(el => { const o = P.objetos[+el.dataset.i];
    const ok = (!q || o.doc.name.toLowerCase().includes(q)) && (!fl || o.doc.type === fl || (fl === 'nuevo' && !o.uuid_ref) || (fl === 'ref' && o.uuid_ref) || (fl === 'exc' && o.incluir === false));
    el.style.display = ok ? '' : 'none'; n += ok; }); cnt.textContent = `${n} de ${P.objetos.length}`; },
  [['nuevo', '+ Objeto nuevo']]);
barraObj.querySelector('[data-b=nuevo]').onclick = () => { P.objetos.unshift({incluir: true, clave: 'nuevo-' + Date.now(), doc: {name: 'Objeto nuevo', type: 'equipment', system: {}}, uuid_ref: null, pag: null, frase: '', puntos: 3});
  pintarObjetos(); to.querySelector('details.obj').open = true; sucio(); };
to.appendChild($(`<datalist id="dl-carp">${CARPETAS.map(c => `<option>${c}</option>`).join('')}</datalist>`));
to.appendChild($(`<datalist id="dl-conj">${[...new Set(P.actores.flatMap(a => (a.conjuros || []).map(c => c.nombre)))].map(c => `<option>${e(c)}</option>`).join('')}</datalist>`));
const listaObj = $('<div></div>'); to.appendChild(listaObj);
function pintarObjetos() { listaObj.innerHTML = ''; P.objetos.forEach((o, i) => listaObj.appendChild(tarjetaObjeto(o, i))); tabs.obj[0].querySelector('small').textContent = `${P.objetos.length}`; barraObj._filtrar(); }
P.objetos.forEach(asegurarTipo);
alAbrir('obj', pintarObjetos);

// ---------- tablas aleatorias
const tt = pestana('tab', 'Tablas', P.tablas.length);
function rangoDado(d) { const m = String(d).replace(/\s/g, '').match(/^(\d*)d(\d+)([+-]\d+)?$/i); if (!m) return null; const n = +(m[1] || 1), c = +m[2], b = +(m[3] || 0); return [n + b, n * c + b]; }
function cobertura(t) { const r = rangoDado(t.dado); if (!r) return {ok: true, txt: 'fórmula libre'};
  const cub = new Map(); t.filas.forEach(f => { for (let v = f.rango[0]; v <= f.rango[1]; v++) cub.set(v, (cub.get(v) || 0) + 1); });
  const huecos = [], dobles = []; for (let v = r[0]; v <= r[1]; v++) { if (!cub.get(v)) huecos.push(v); else if (cub.get(v) > 1) dobles.push(v); }
  const fuera = t.filas.some(f => f.rango[0] < r[0] || f.rango[1] > r[1]);
  const res = (a) => { const out = []; a.forEach(v => { const u = out[out.length - 1]; if (u && u[1] === v - 1) u[1] = v; else out.push([v, v]); }); return out.map(([a, b]) => a === b ? a : `${a}–${b}`).join(', '); };
  const ok = !huecos.length && !dobles.length && !fuera;
  return {ok, txt: ok ? `${r[0]}–${r[1]} completo` : [huecos.length ? `faltan ${res(huecos)}` : '', dobles.length ? `repetidos ${res(dobles)}` : '', fuera ? 'rangos fuera del dado' : ''].filter(Boolean).join(' · ')}; }
function opcVinculo(sel) { return `<option value="">(automático)</option><option value="-" ${sel === '-' ? 'selected' : ''}>ninguno</option>
  <optgroup label="Fichas">${P.actores.map((a, j) => `<option value="a:${j}" ${sel === 'a:' + j ? 'selected' : ''}>${e(a.datos.nombre)}</option>`).join('')}</optgroup>
  <optgroup label="Objetos">${P.objetos.map(o => `<option value="o:${e(o.clave)}" ${sel === 'o:' + o.clave ? 'selected' : ''}>${e(o.doc.name)}</option>`).join('')}</optgroup>`; }
function tarjetaTabla(t, i) {
  const f = $(`<details class="card tbl" data-i="${i}"><summary><input type="checkbox" class="inc" onclick="event.stopPropagation()"> <i class="i i-dices" aria-hidden="true"></i> <b class="tn"></b> <span class="tag td"></span> <span class="tag cob"></span> <small class="nf"></small></summary>
    <div class="campos"><label style="grid-column:span 3">Nombre<input type="text" data-k="nombre"></label><label>Dado / fórmula<input type="text" data-k="dado" placeholder="1d20"></label>
      <label style="grid-column:span 2">Descripción<input type="text" data-k="descripcion"></label></div>
    <table class="filas"><thead><tr><th>Desde</th><th>Hasta</th><th>Resultado</th><th>Enlace</th><th></th></tr></thead><tbody></tbody></table>
    <div class="dbot"><button class="p" data-a="add">+ Resultado</button><button class="p" data-a="renum" title="Rangos seguidos desde el mínimo del dado, uno por resultado">1, 2, 3… renumerar</button>
      <button class="p" data-a="tira"><i class="i i-dices" aria-hidden="true"></i> Probar tirada</button><button class="p" data-a="dup"><i class="i i-copy" aria-hidden="true"></i> Duplicar</button><button class="p" data-a="borra"><i class="i i-trash-2" aria-hidden="true"></i> Quitar</button><span class="tirada"></span></div></details>`);
  const tb = f.querySelector('tbody');
  const pinta = () => { f.querySelector('.tn').textContent = t.nombre; f.querySelector('.td').textContent = t.dado; f.querySelector('.nf').textContent = `${t.filas.length} resultados${t.pag ? ' · pág. ' + t.pag : ''}`;
    const c = cobertura(t), cb = f.querySelector('.cob'); cb.textContent = (c.ok ? '✓ ' : '⚠ ') + c.txt; cb.className = 'tag cob ' + (c.ok ? 's' : 'n'); };
  const filas = () => { tb.innerHTML = ''; t.filas.forEach((r, j) => {
    const tr = $(`<tr><td><input type="number" value="${r.rango[0]}" class="mini"></td><td><input type="number" value="${r.rango[1]}" class="mini"></td>
      <td><textarea rows="1">${e(r.texto)}</textarea></td><td><select>${opcVinculo(r.vinculo)}</select></td>
      <td style="white-space:nowrap"><button class="p" data-x="sube" ${j ? '' : 'disabled'} aria-label="Subir"><i class="i i-arrow-up" aria-hidden="true"></i></button><button class="p" data-x="baja" ${j < t.filas.length - 1 ? '' : 'disabled'} aria-label="Bajar"><i class="i i-arrow-down" aria-hidden="true"></i></button><button class="p" data-x="borra" aria-label="Quitar"><i class="i i-x" aria-hidden="true"></i></button></td></tr>`);
    const [a, b] = tr.querySelectorAll('input'), ta = tr.querySelector('textarea'), sl = tr.querySelector('select');
    a.oninput = () => { r.rango[0] = +a.value; pinta(); }; b.oninput = () => { r.rango[1] = +b.value; pinta(); };
    ta.oninput = () => { r.texto = ta.value; ta.style.height = 'auto'; ta.style.height = ta.scrollHeight + 'px'; }; sl.onchange = () => { if (sl.value) r.vinculo = sl.value; else delete r.vinculo; };
    tr.querySelectorAll('[data-x]').forEach(x => x.onclick = () => { const k = x.dataset.x;
      if (k === 'borra') t.filas.splice(j, 1); else { const o = k === 'sube' ? j - 1 : j + 1; [t.filas[o], t.filas[j]] = [t.filas[j], t.filas[o]]; }
      filas(); pinta(); sucio(); });
    tb.appendChild(tr); }); };
  enlazar(f, t); incluir(t, f); pinta();
  f.addEventListener('toggle', () => { if (f.open && !f._hecho) { f._hecho = true; filas(); tb.querySelectorAll('textarea').forEach(x => { x.style.height = x.scrollHeight + 'px'; }); } });
  f.addEventListener('input', pinta);
  const acc = {add: () => { const u = t.filas[t.filas.length - 1]; const a = u ? u.rango[1] + 1 : (rangoDado(t.dado) || [1])[0]; t.filas.push({rango: [a, a], texto: ''}); filas(); },
    renum: () => { let a = (rangoDado(t.dado) || [1])[0]; t.filas.forEach(r => { r.rango = [a, a]; a++; }); filas(); },
    tira: () => { const v = tirar(t.dado); const r = t.filas.find(x => v >= x.rango[0] && v <= x.rango[1]); f.querySelector('.tirada').innerHTML = v === null ? 'Fórmula no válida' : `<b>${v}</b>: ${e(r ? r.texto : '(ningún resultado)')}`;
      tb.querySelectorAll('tr').forEach((x, j) => x.classList.toggle('sel', t.filas[j] === r)); },
    dup: () => { const c = JSON.parse(JSON.stringify(t)); c.nombre += ' (copia)'; delete c._id; P.tablas.splice(i + 1, 0, c); pintarTablas(); },
    borra: () => { quitarDe(P.tablas, i, t.nombre, pintarTablas); return false; }};
  f.querySelectorAll('[data-a]').forEach(b => b.onclick = () => { if (acc[b.dataset.a]() !== false) { pinta(); if (b.dataset.a !== 'tira') sucio(); } });
  return f;
}
const barraTab = barraLista(tt, [['mal', 'con huecos o repetidos'], ['exc', 'excluidas']], (q, fl, cnt) => { let n = 0;
  tt.querySelectorAll('details.tbl').forEach(el => { const t = P.tablas[+el.dataset.i];
    const ok = (!q || t.nombre.toLowerCase().includes(q) || t.filas.some(f => (f.texto || '').toLowerCase().includes(q))) && (!fl || (fl === 'mal' && !cobertura(t).ok) || (fl === 'exc' && t.incluir === false));
    el.style.display = ok ? '' : 'none'; n += ok; }); cnt.textContent = `${n} de ${P.tablas.length}`; }, [['nueva', '+ Tabla nueva']]);
barraTab.querySelector('[data-b=nueva]').onclick = () => { P.tablas.unshift({incluir: true, nombre: 'Tabla nueva', dado: '1d6', filas: [1, 2, 3, 4, 5, 6].map(v => ({rango: [v, v], texto: ''})), pag: null, grupo: null});
  pintarTablas(); tt.querySelector('details.tbl').open = true; sucio(); };
const listaTab = $('<div></div>'); tt.appendChild(listaTab);
function pintarTablas() { listaTab.innerHTML = ''; P.tablas.forEach((t, i) => listaTab.appendChild(tarjetaTabla(t, i))); tabs.tab[0].querySelector('small').textContent = `${P.tablas.length}`; barraTab._filtrar(); }
alAbrir('tab', pintarTablas);

// ---------- tesoros
const ts = pestana('tes', 'Tesoros', (P.tesoros || []).length); P.tesoros ??= [];
const MONEDAS = [['platino', 'mpt', 5], ['oro', 'mo', 1], ['electro', 'me', 0.5], ['plata', 'mp', 0.1], ['cobre', 'mc', 0.01]];
const TIPO_VAL = {gema: '💎 gema', joya: '📿 joya', arte: '🏺 arte', objeto: '📦 objeto', magico: '✨ mágico'};
function valorTesoro(t) { let v = 0; MONEDAS.forEach(([k, , r]) => { const c = (t.monedas || {})[k]; if (c !== undefined && c !== '') v += mediaDados(String(c).split('+')[0]) * r; });
  (t.objetos || []).forEach(o => v += num(o.valor_unidad) * num(o.cantidad || 1)); return Math.round(v * 100) / 100; }
function tarjetaTesoro(t, i) {
  t.monedas ??= {}; t.objetos ??= []; t.notas ??= []; t.magicos ??= [];
  const f = $(`<details class="card tes" data-i="${i}"><summary><input type="checkbox" class="inc" onclick="event.stopPropagation()"> <i class="i i-coins" aria-hidden="true"></i> <b class="tn"></b> <small class="tr"></small> <span class="tag s tv"></span></summary>
    <div class="campos"><label style="grid-column:span 3">Dónde<input type="text" data-k="seccion"></label><label>Página<input type="number" data-k="pag"></label></div>
    <div class="campos"><b class="sub">Monedas (número o dados: 2d20, 3d6x10)</b>${MONEDAS.map(([k, ab]) => `<label>${k} (${ab})<input type="text" data-m="${k}"></label>`).join('')}</div>
    <b style="font-size:13px">Objetos de valor</b><table class="filas"><thead><tr><th>Cant.</th><th>Qué</th><th>Valor c/u (mo)</th><th>Tipo</th><th></th></tr></thead><tbody></tbody></table>
    <button class="p" data-a="add">+ Objeto de valor</button>
    <div style="margin-top:6px"><b style="font-size:13px">Objetos mágicos del tesoro</b> <span class="mag"></span> <select class="addmag"><option value="">+ añadir…</option>${P.objetos.map(o => `<option value="${e(o.clave)}">${e(o.doc.name)}</option>`).join('')}</select></div>
    <label style="font-size:13px">Notas (una por línea: «30% de posibilidades de…»)<textarea rows="2" class="notas"></textarea></label>
    <div class="dbot"><button class="p" data-a="dup"><i class="i i-copy" aria-hidden="true"></i> Duplicar</button><button class="p" data-a="borra"><i class="i i-trash-2" aria-hidden="true"></i> Quitar</button></div>
    ${t.frase ? `<div class="ficha">Texto del PDF: ${e(t.frase)}</div>` : ''}</details>`);
  const pinta = () => { f.querySelector('.tn').textContent = t.seccion || 'Tesoro'; t.valor_mo = valorTesoro(t);
    f.querySelector('.tv').textContent = `≈ ${t.valor_mo.toLocaleString('es')} mo`;
    f.querySelector('.tr').textContent = [Object.entries(t.monedas).filter(([, v]) => v !== '' && v !== 0).map(([k, v]) => `${v} ${(MONEDAS.find(m => m[0] === k) || [, k])[1]}`).join(', '),
      t.objetos.map(o => `${o.cantidad} × ${o.que}`).join(', '), t.magicos.length ? `${t.magicos.length} mágico(s)` : ''].filter(Boolean).join(' · '); };
  f.querySelectorAll('[data-m]').forEach(x => { const k = x.dataset.m; if (t.monedas[k] !== undefined) x.value = t.monedas[k];
    x.oninput = () => { const v = x.value.trim(); if (!v) delete t.monedas[k]; else t.monedas[k] = /^\d+$/.test(v) ? +v : v; pinta(); }; });
  const tb = f.querySelector('tbody');
  const filas = () => { tb.innerHTML = ''; t.objetos.forEach((o, j) => { const tr = $(`<tr><td><input type="number" class="mini" value="${o.cantidad ?? 1}"></td><td><input type="text" value="${e(o.que)}"></td>
      <td><input type="number" class="mini" style="width:90px!important" value="${o.valor_unidad ?? ''}"></td><td><select>${Object.entries(TIPO_VAL).map(([v, n]) => `<option value="${v}" ${v === o.tipo ? 'selected' : ''}>${n}</option>`).join('')}</select></td><td><button class="p" aria-label="Quitar"><i class="i i-x" aria-hidden="true"></i></button></td></tr>`);
    const [c, q, v] = tr.querySelectorAll('input'), s = tr.querySelector('select');
    c.oninput = () => { o.cantidad = +c.value || 1; pinta(); }; q.oninput = () => o.que = q.value; v.oninput = () => { o.valor_unidad = v.value === '' ? null : +v.value; o.valor = num(o.valor_unidad) * num(o.cantidad); o.unidad = 'mo'; pinta(); };
    s.onchange = () => o.tipo = s.value; tr.querySelector('button').onclick = () => { t.objetos.splice(j, 1); filas(); pinta(); sucio(); }; tb.appendChild(tr); }); };
  const mag = () => { const c = f.querySelector('.mag'); c.innerHTML = t.magicos.map((k, j) => { const o = P.objetos.find(x => x.clave === k); return `<span class="tag s">${e(o ? o.doc.name : k)} <a href="#" data-j="${j}">✕</a></span>`; }).join(' ') || '<small>—</small>';
    c.querySelectorAll('a').forEach(a => a.onclick = (ev) => { ev.preventDefault(); t.magicos.splice(+a.dataset.j, 1); mag(); pinta(); sucio(); }); };
  f.querySelector('.addmag').onchange = (ev) => { if (ev.target.value && !t.magicos.includes(ev.target.value)) t.magicos.push(ev.target.value); ev.target.value = ''; mag(); pinta(); };
  const nt = f.querySelector('.notas'); nt.value = t.notas.join('\n'); nt.oninput = () => t.notas = nt.value.split('\n').map(x => x.trim()).filter(Boolean);
  enlazar(f, t); incluir(t, f); filas(); mag(); pinta(); f.addEventListener('input', pinta);
  const acc = {add: () => { t.objetos.push({cantidad: 1, que: 'gema', valor_unidad: 100, valor: 100, unidad: 'mo', tipo: 'gema'}); filas(); },
    dup: () => { const c = JSON.parse(JSON.stringify(t)); c.seccion += ' (copia)'; P.tesoros.splice(i + 1, 0, c); pintarTesoros(); },
    borra: () => { quitarDe(P.tesoros, i, t.seccion || 'Tesoro', pintarTesoros); return false; }};
  f.querySelectorAll('[data-a]').forEach(b => b.onclick = () => { if (acc[b.dataset.a]() !== false) { pinta(); sucio(); } });
  return f;
}
const barraTes = barraLista(ts, [['texto', 'del texto'], ['ficha', 'de las fichas'], ['exc', 'excluidos']], (q, fl, cnt) => { let n = 0, v = 0;
  ts.querySelectorAll('details.tes').forEach(el => { const t = P.tesoros[+el.dataset.i];
    const ok = (!q || (t.seccion + ' ' + (t.frase || '')).toLowerCase().includes(q)) && (!fl || t.origen === fl || (fl === 'exc' && t.incluir === false));
    el.style.display = ok ? '' : 'none'; n += ok; if (ok && t.incluir !== false) v += valorTesoro(t); }); cnt.textContent = `${n} de ${P.tesoros.length} · ≈ ${Math.round(v).toLocaleString('es')} mo`; }, [['nuevo', '+ Tesoro nuevo']]);
barraTes.querySelector('[data-b=nuevo]').onclick = () => { P.tesoros.unshift({seccion: 'Tesoro nuevo', pag: null, frase: '', monedas: {}, objetos: [], notas: [], magicos: [], valor_mo: 0, origen: 'editor', incluir: true});
  pintarTesoros(); ts.querySelector('details.tes').open = true; sucio(); };
const listaTes = $('<div></div>'); ts.appendChild(listaTes);
function pintarTesoros() { listaTes.innerHTML = ''; P.tesoros.forEach((t, i) => listaTes.appendChild(tarjetaTesoro(t, i))); tabs.tes[0].querySelector('small').textContent = `${P.tesoros.length}`; barraTes._filtrar(); }
alAbrir('tes', pintarTesoros);

// ---------- imágenes: las detectadas y la galería con todas las imágenes del PDF
const ti2 = pestana('img', 'Imágenes y mapas', P.imagenes.length);
function anadirDeGaleria(it, tipo) {
  let k = P.imagenes.findIndex(i => i.archivo === it.archivo);
  if (k < 0) { P.imagenes.push({archivo: it.archivo, pag: it.pag, ancho: it.ancho, alto: it.alto, tipo, incluir: true, zonas: [],
      nombre: tipo === 'mapa' ? `Mapa (pág. ${it.pag})` : `Ilustración (pág. ${it.pag})`, manual: true}); k = P.imagenes.length - 1; }
  else { P.imagenes[k].tipo = tipo; P.imagenes[k].incluir = true; }
  tabs.img[0].querySelector('small').textContent = `${P.imagenes.length}`; return k;
}
// imágenes de la galería que ya están entre las detectadas (otro archivo, misma página y proporción)
const yaDetectada = (g) => P.imagenes.some(i => i.archivo === g.archivo || (i.pag === g.pag && i.ancho && Math.abs(g.ancho / g.alto - i.ancho / i.alto) < 0.05 * (i.ancho / i.alto)));
function pintarImagenes() {
  ti2.innerHTML = ''; const g = $('<div class="grid"></div>');
  if (!P.imagenes.length) ti2.appendChild($(`<p class="avisos"><b>No se ha detectado ninguna ilustración ni mapa.</b> Añádelos desde la galería del PDF de abajo.</p>`));
  P.imagenes.forEach(x => {
  const fz = $(`<figure><img src="assets/${e(x.archivo)}" loading="lazy"><figcaption><label><input type="checkbox" class="inc"> incluir</label>
    <select data-k="tipo"><option value="mapa">mapa (escena)</option><option value="ilustracion">ilustración</option></select>
    <input type="text" data-k="nombre"><small class="inf"></small><button class="p bmapa" type="button" style="margin-top:4px"><i class="i i-map-pin" aria-hidden="true"></i> Pines y cuadrícula</button></figcaption></figure>`);
  const info = () => { const c = x.cuadricula && x.cuadricula.detectada ? ` · cuadrícula ${x.cuadricula.casilla_px}px${x.cuadricula.manual ? ' (a mano)' : ''}` : '';
    fz.querySelector('.inf').innerHTML = `pág. ${x.pag}${c}${(x.zonas || []).length ? ' · ' + x.zonas.length + ' pines' : ''}${x.retrato_de ? ' · retrato de ' + e(x.retrato_de) : ''}`;
    fz.querySelector('.bmapa').style.display = x.tipo === 'mapa' ? '' : 'none'; };
  info(); fz.querySelector('.bmapa').onclick = () => editarMapa(x, info); fz.querySelector('select').addEventListener('change', info);
  enlazar(fz, x); const upd = () => { fz.classList.toggle('mapa', x.tipo === 'mapa'); fz.classList.toggle('off', x.incluir === false); };
  const cb = fz.querySelector('.inc'); cb.checked = x.incluir !== false; cb.onchange = () => { x.incluir = cb.checked; upd(); }; fz.querySelector('select').addEventListener('change', upd); upd();
  fz.querySelector('img').onclick = () => { const z = document.getElementById('zoom'); z.querySelector('img').src = fz.querySelector('img').src; z.style.display = 'flex'; };
  g.appendChild(fz);
  }); ti2.appendChild(g);
  const gal = (P.galeria || []).filter(i => !yaDetectada(i));
  ti2.appendChild($(`<h3>Galería del PDF <small>${gal.length === 1 ? 'una imagen más' : gal.length + ' imágenes más'}</small></h3>`));
  ti2.appendChild($(`<p class="ficha">Todas las imágenes del PDF. Añade como <b>mapa</b> (crea una escena) o como <b>ilustración</b> (va al diario de ilustraciones) las que falten.${P.galeria ? '' : ' Este proyecto no tiene galería: se crea al abrir el editor si el PDF sigue en su sitio.'}</p>`));
  const gg = $('<div class="grid"></div>');
  gal.forEach(it => { const f = $(`<figure><img src="assets/${e(it.min)}" loading="lazy"><figcaption><small>pág. ${it.pag} · ${it.ancho}×${it.alto}</small><br>
      <button class="p" data-t="mapa">+ Mapa</button> <button class="p" data-t="ilustracion">+ Ilustración</button></figcaption></figure>`);
    f.querySelector('img').onclick = () => { const z = g$('zoom'); z.querySelector('img').src = `assets/${it.archivo}`; z.style.display = 'flex'; };
    f.querySelectorAll('button').forEach(b => b.onclick = () => { anadirDeGaleria(it, b.dataset.t); sucio(); pintarImagenes(); aviso(b.dataset.t === 'mapa' ? 'Añadido como mapa' : 'Añadida como ilustración'); });
    gg.appendChild(f); });
  ti2.appendChild(gg);
}

// ---------- escenas (los mapas que se convierten en escenas de Foundry)
const tsc = pestana('esc', 'Escenas', P.imagenes.filter(i => i.tipo === 'mapa' && i.incluir !== false).length);
const ICONOS_PIN = {libro: '📖', puerta: '🚪', cofre: '🧰', calavera: '💀', combate: '⚔', trampa: '🪤', escaleras: '🪜', estrella: '⭐', casa: '🏠', ojo: '👁', fuego: '🔥', agua: '💧', ciudad: '🏙', cueva: '🕳', tienda: '🪙', templo: '⛩'};
function opcPaginas(sel) { return `<option value="">(automática)</option>${P.diario.map((p, j) => `<option value="${j}" ${String(sel) === String(j) ? 'selected' : ''}>${e(p.nombre)}</option>`).join('')}`; }
function pintarEscenas() {
  tsc.innerHTML = '';
  const mapas = P.imagenes.map((x, k) => [x, k]).filter(([x]) => x.tipo === 'mapa');
  tabs.esc[0].querySelector('small').textContent = `${mapas.filter(([x]) => x.incluir !== false).length}`;
  tsc.appendChild($(`<p class="ficha">Cada mapa incluido es una escena de Foundry. Aquí eliges su nombre, iluminación, niebla, la página del diario que abre y los <b>pines</b>: su texto, icono y la entrada del diario a la que llevan. Para añadir mapas, ve a «Imágenes y mapas».</p>`));
  if (!mapas.length) { tsc.appendChild($('<p class="avisos">No hay mapas. Marca alguna imagen como «mapa (escena)» en «Imágenes y mapas» (o añádela desde la galería del PDF).</p>')); return; }
  mapas.forEach(([x, k]) => {
    x.escena ??= {}; x.zonas ??= [];
    const es = x.escena;
    const f = $(`<details class="card esc"><summary><input type="checkbox" class="inc" onclick="event.stopPropagation()"> <i class="i i-map" aria-hidden="true"></i> <b class="en"></b> <small class="ei"></small></summary>
      <div class="esc-cuerpo"><img src="assets/${e(x.archivo)}" loading="lazy" class="esc-img">
      <div><div class="campos"><label style="grid-column:span 2">Nombre de la escena<input type="text" data-k="nombre"></label><label>Nombre en la barra<input type="text" data-k="escena.nombre_nav"></label>
        <label class="chk"><span><input type="checkbox" data-k="escena.navegacion"> en la barra de escenas</span></label>
        <label class="chk"><span><input type="checkbox" data-k="escena.luz_global"> luz global</span></label><label>Oscuridad (0–1)<input type="number" step="0.1" min="0" max="1" data-k="escena.oscuridad"></label>
        <label class="chk"><span><input type="checkbox" data-k="escena.vision"> visión de los tokens</span></label><label class="chk"><span><input type="checkbox" data-k="escena.niebla"> niebla de guerra</span></label>
        <label>Color de fondo<input type="color" data-k="escena.fondo"></label><label>Margen<input type="number" step="0.05" min="0" max="0.5" data-k="escena.padding"></label>
        <label style="grid-column:span 2">Página del diario de la escena<select class="epag">${opcPaginas(es.diario)}</select></label></div>
        <div class="dbot"><button class="p" data-a="mapa"><i class="i i-map-pin" aria-hidden="true"></i> Pines y cuadrícula</button></div>
        <table class="filas pines"><thead><tr><th>Clave</th><th>Texto del pin</th><th>Entrada del diario</th><th>Icono</th><th>Todos</th><th></th></tr></thead><tbody></tbody></table></div></div></details>`);
    // valores por defecto de los ajustes de escena
    if (es.luz_global === undefined) es.luz_global = true; if (es.vision === undefined) es.vision = true; if (es.niebla === undefined) es.niebla = true;
    if (es.fondo === undefined) es.fondo = '#1e1e1e'; if (es.padding === undefined) es.padding = 0.1; if (es.oscuridad === undefined) es.oscuridad = 0;
    enlazar(f, x); incluir(x, f);
    f.querySelector('.epag').onchange = (ev) => { if (ev.target.value === '') delete es.diario; else es.diario = +ev.target.value; };
    const info = () => { f.querySelector('.en').textContent = x.nombre; const c = x.cuadricula && x.cuadricula.detectada;
      f.querySelector('.ei').textContent = `pág. ${x.pag} · ${x.zonas.length} pines · ${c ? 'cuadrícula de ' + x.cuadricula.casilla_px + ' px' : 'sin cuadrícula'}${es.navegacion ? ' · en la barra' : ''}`; };
    const pines = () => { const tb = f.querySelector('tbody'); tb.innerHTML = '';
      if (!x.zonas.length) tb.innerHTML = '<tr><td colspan="6" class="ficha">Sin pines: colócalos con «Pines y cuadrícula…».</td></tr>';
      x.zonas.forEach((z, j) => { const tr = $(`<tr><td><b>${e(z.clave)}</b>${z.dudosa && !z.manual ? ' <span title="Posición dudosa">?</span>' : ''}</td><td><input type="text" placeholder="(clave + título de la zona)" value="${e(z.texto || '')}"></td>
        <td><select>${opcPaginas(z.pagina)}</select></td><td><select>${Object.entries(ICONOS_PIN).map(([v, n]) => `<option value="${v}" ${(z.icono || 'libro') === v ? 'selected' : ''}>${n} ${v}</option>`).join('')}</select></td>
        <td><input type="checkbox" ${z.global ? 'checked' : ''} title="Visible para todos los jugadores"></td><td><button class="p" aria-label="Quitar"><i class="i i-x" aria-hidden="true"></i></button></td></tr>`);
        const [tx, gl] = tr.querySelectorAll('input'), [pg, ic] = tr.querySelectorAll('select');
        tx.oninput = () => { if (tx.value) z.texto = tx.value; else delete z.texto; }; gl.onchange = () => z.global = gl.checked;
        pg.onchange = () => { if (pg.value === '') delete z.pagina; else z.pagina = +pg.value; }; ic.onchange = () => z.icono = ic.value;
        tr.querySelector('button').onclick = () => { x.zonas.splice(j, 1); pines(); info(); sucio(); };
        tb.appendChild(tr); }); };
    f.querySelector('[data-a=mapa]').onclick = () => editarMapa(x, () => { pines(); info(); });
    f.addEventListener('input', info); info(); pines();
    tsc.appendChild(f);
  });
}
tabs.esc[0].addEventListener('click', pintarEscenas);   // al volver a la pestaña, con los cambios hechos en «Imágenes y mapas»

// ---------- diario: editor de páginas y bloques
const td = pestana('dia', 'Diario', P.diario.length);
const D_ = {pag: 0, vista: false, filtro: ''};
const TIPOS = [['p', 'Párrafo'], ['leer', 'Leer en voz alta'], ['li', 'Lista'], ['h1', 'Título 1'], ['h2', 'Título 2'], ['h3', 'Título 3'], ['h4', 'Título 4']];
const tipoDe = (b) => b.t === 'h' ? 'h' + Math.min(4, b.nivel || 2) : b.t;
const plano = (h) => String(h ?? '').replace(/<[^>]+>/g, '');
function limpiar(h) {   // solo negrita, cursiva, subrayado y saltos de línea
  const d = document.createElement('div'); d.innerHTML = h;
  const sal = (n) => [...n.childNodes].map(c => { if (c.nodeType === 3) return e(c.textContent);
    if (c.nodeType !== 1) return ''; const t = c.tagName.toLowerCase(), m = {b: 'strong', strong: 'strong', i: 'em', em: 'em', u: 'u', sup: 'sup', sub: 'sub'}[t];
    if (t === 'br') return '<br>'; const dentro = sal(c); if (m) return `<${m}>${dentro}</${m}>`; return (t === 'div' || t === 'p') && dentro ? '<br>' + dentro : dentro; }).join('');
  return sal(d).replace(/^(<br>)+|(<br>)+$/g, '');
}
const textoPagina = (p) => p.bloques.map(b => b.t === 'h' || b.t === 'ficha' ? b.texto : b.t === 'img' ? (P.imagenes[b.imagen] || {}).nombre : plano(b.html)).join(' ').toLowerCase();
function pintarDiario() {
  D_.pag = Math.max(0, Math.min(D_.pag, P.diario.length - 1));
  td.innerHTML = `<div class="dia"><div class="pags"><input type="text" id="d-busca" placeholder="Buscar en el diario…">
    <ol id="d-lista"></ol><button class="p" id="d-nueva">+ Página nueva</button></div><div class="pagina" id="d-pag"></div></div>`;
  const bus = g$('d-busca'); bus.value = D_.filtro; bus.oninput = () => { D_.filtro = bus.value; pintarLista(); };
  g$('d-nueva').onclick = () => { P.diario.splice(D_.pag + 1, 0, {nombre: 'Página nueva', pag: (P.diario[D_.pag] || {}).pag, bloques: [{t: 'p', html: ''}]}); D_.pag++; sucio(); pintarDiario(); };
  pintarLista(); pintarPagina();
  tabs.dia[0].querySelector('small').textContent = `${P.diario.length}`;
}
function pintarLista() {
  const ol = g$('d-lista'); ol.innerHTML = ''; const f = D_.filtro.trim().toLowerCase();
  P.diario.forEach((p, i) => {
    if (f && !(p.nombre.toLowerCase().includes(f) || textoPagina(p).includes(f))) return;
    const li = $(`<li class="${i === D_.pag ? 'on' : ''}" value="${i + 1}"><span>${e(p.nombre)}</span><small>pág. ${p.pag ?? '—'} · ${p.bloques.length}</small></li>`);
    li.onclick = () => { D_.pag = i; pintarDiario(); }; ol.appendChild(li);
  });
  if (!ol.children.length) ol.appendChild($('<p class="ficha">Ninguna página contiene ese texto.</p>'));
}
function pintarPagina() {
  const cont = g$('d-pag'), p = P.diario[D_.pag]; cont.innerHTML = '';
  if (!p) { cont.innerHTML = '<p>No hay páginas.</p>'; return; }
  const i = D_.pag;
  const cab = $(`<div class="dcab"><input type="text" class="dnom"><div class="dbot">
    <button class="p" data-a="vista">${D_.vista ? ico('pencil') + ' Editar' : ico('eye') + ' Vista previa'}</button>
    <span class="fmt"><button class="p" data-f="bold" title="Negrita"><b>N</b></button><button class="p" data-f="italic" title="Cursiva"><i>C</i></button><button class="p" data-f="underline" title="Subrayado"><u>S</u></button></span>
    <button class="p" data-a="sube" ${i ? '' : 'disabled'}><i class="i i-arrow-up" aria-hidden="true"></i> Subir</button><button class="p" data-a="baja" ${i < P.diario.length - 1 ? '' : 'disabled'}><i class="i i-arrow-down" aria-hidden="true"></i> Bajar</button>
    <button class="p" data-a="fus" ${i < P.diario.length - 1 ? '' : 'disabled'}><i class="i i-combine" aria-hidden="true"></i> Fusionar con la siguiente</button><button class="p" data-a="borra"><i class="i i-trash-2" aria-hidden="true"></i> Borrar página</button></div></div>`);
  const nom = cab.querySelector('.dnom'); nom.value = p.nombre; nom.oninput = () => { p.nombre = nom.value; pintarLista(); };
  cab.querySelectorAll('[data-f]').forEach(b => b.onmousedown = (ev) => { ev.preventDefault(); document.execCommand(b.dataset.f); });
  cab.querySelector('.fmt').style.display = D_.vista ? 'none' : '';
  const acc = {vista: () => { D_.vista = !D_.vista; },
    sube: () => { [P.diario[i - 1], P.diario[i]] = [P.diario[i], P.diario[i - 1]]; D_.pag--; },
    baja: () => { [P.diario[i + 1], P.diario[i]] = [P.diario[i], P.diario[i + 1]]; D_.pag++; },
    fus: () => { const s = P.diario[i + 1]; p.bloques.push({t: 'h', nivel: 2, texto: s.nombre}, ...s.bloques); P.diario.splice(i + 1, 1); aviso('Páginas fusionadas'); },
    borra: () => { quitarDe(P.diario, i, p.nombre, pintarDiario); return false; }};
  cab.querySelectorAll('[data-a]').forEach(b => b.onclick = () => { if (acc[b.dataset.a]() !== false) { if (b.dataset.a !== 'vista') sucio(); pintarDiario(); } });
  cont.appendChild(cab);
  if (D_.vista) { cont.appendChild($(`<div class="vista">${vistaPagina(p)}</div>`)); return; }
  if (!p.bloques.length) p.bloques.push({t: 'p', html: ''});
  p.bloques.forEach((b, j) => cont.appendChild(bloque(p, b, j)));
}
function vistaPagina(p) {
  let h = '', lista = false;
  p.bloques.forEach(b => {
    if (b.t !== 'li' && lista) { h += '</ul>'; lista = false; }
    if (b.t === 'p') h += `<p>${b.html}</p>`;
    else if (b.t === 'leer') h += `<blockquote>${b.html}</blockquote>`;
    else if (b.t === 'li') { if (!lista) { h += '<ul>'; lista = true; } h += `<li>${b.html}</li>`; }
    else if (b.t === 'h') h += `<h${b.nivel}>${e(b.texto)}</h${b.nivel}>`;
    else if (b.t === 'ficha') { const a = P.actores[b.actor]; h += `<div class="vficha"><b>${e(a ? a.datos.nombre : '¿?')}</b><br><em>${e(b.texto)}</em></div>`; }
    else if (b.t === 'tabla') h += tablaHtml(b.grupo);
    else if (b.t === 'img') { const im = P.imagenes[b.imagen]; if (im && im.incluir !== false) h += `${im.tipo === 'mapa' ? `<p><b>Mapa:</b> ${e(im.nombre)}</p>` : ''}<img src="assets/${e(im.archivo)}">`; }
  });
  return h + (lista ? '</ul>' : '');
}
function tablaHtml(grupo) {
  const t = (P.tablas_html || {})[String(grupo)]; const docs = P.tablas.filter(x => x.grupo === grupo);
  let h = t ? `<table><tr><th>${e(t.dado)}</th>${t.columnas.map(c => `<th>${e(c)}</th>`).join('')}</tr>${t.filas.map(f => `<tr><td>${f.rango[0]}${f.rango[1] !== f.rango[0] ? '–' + f.rango[1] : ''}</td>${f.celdas.map(c => `<td>${e(c)}</td>`).join('')}</tr>`).join('')}</table>` : '';
  return h + (docs.length ? `<p class="ficha">Tablas aleatorias: ${docs.map(d => e(d.nombre)).join(', ')}</p>` : '');
}
function opcImagenes(sel) {
  return P.imagenes.map((im, k) => `<option value="${k}" ${k === sel ? 'selected' : ''}>${im.tipo === 'mapa' ? '🗺' : '🖼'} pág. ${im.pag} · ${e(im.nombre)}${im.incluir === false ? ' (excluida)' : ''}</option>`).join('')
    + ((P.galeria || []).some(g => !yaDetectada(g)) ? `<optgroup label="Galería del PDF">${(P.galeria || []).filter(g => !yaDetectada(g)).map(g => `<option value="g:${e(g.archivo)}">pág. ${g.pag} · ${e(g.archivo.split('/').pop())}</option>`).join('')}</optgroup>` : '');
}
function bloque(p, b, j) {
  const tipo = tipoDe(b), fijo = ['ficha', 'tabla', 'img'].includes(b.t);
  const row = $(`<div class="bq t-${b.t}"><div class="bqiz">${fijo ? `<span class="tag">${{ficha: 'ficha', tabla: 'tabla', img: 'imagen'}[b.t]}</span>` : `<select>${TIPOS.map(([v, n]) => `<option value="${v}" ${v === tipo ? 'selected' : ''}>${n}</option>`).join('')}</select>`}</div>
    <div class="bqc"></div><div class="bqde"><button class="p" data-a="sube" title="Subir" ${j ? '' : 'disabled'} aria-label="Subir"><i class="i i-arrow-up" aria-hidden="true"></i></button><button class="p" data-a="baja" title="Bajar" ${j < p.bloques.length - 1 ? '' : 'disabled'} aria-label="Bajar"><i class="i i-arrow-down" aria-hidden="true"></i></button>
    <button class="p" data-a="mas" title="Añadir debajo"><i class="i i-plus" aria-hidden="true"></i></button><button class="p" data-a="corta" title="Empezar una página nueva aquí" ${j ? '' : 'disabled'}><i class="i i-scissors" aria-hidden="true"></i></button><button class="p" data-a="borra" title="Quitar" aria-label="Quitar"><i class="i i-x" aria-hidden="true"></i></button></div></div>`);
  const c = row.querySelector('.bqc');
  if (b.t === 'p' || b.t === 'leer' || b.t === 'li') {
    const ed = $(`<div class="ed" contenteditable="true"></div>`); ed.innerHTML = b.html || ''; ed.oninput = () => { b.html = limpiar(ed.innerHTML); }; c.appendChild(ed);
  } else if (b.t === 'h') {
    const ed = $(`<div class="ed h h${Math.min(4, b.nivel || 2)}" contenteditable="plaintext-only"></div>`); ed.textContent = b.texto || ''; ed.oninput = () => { b.texto = ed.textContent; }; c.appendChild(ed);
  } else if (b.t === 'ficha') {
    const sel = $(`<select>${P.actores.map((a, k) => `<option value="${k}" ${k === b.actor ? 'selected' : ''}>${e(a.datos.nombre)}</option>`).join('')}</select>`);
    sel.onchange = () => { b.actor = +sel.value; }; const ta = $(`<textarea rows="2"></textarea>`); ta.value = b.texto || ''; ta.oninput = () => { b.texto = ta.value; };
    c.append($('<span class="ficha">Bloque de estadísticas enlazado a la ficha: </span>'), sel, ta);
  } else if (b.t === 'tabla') {
    c.innerHTML = tablaHtml(b.grupo) || '<p class="ficha">Tabla sin contenido.</p>';
  } else if (b.t === 'img') {
    const sel = $(`<select style="max-width:100%">${opcImagenes(b.imagen)}</select>`); const im = P.imagenes[b.imagen];
    sel.onchange = () => { let v = sel.value; if (v.startsWith('g:')) { const it = P.galeria.find(g => g.archivo === v.slice(2)); v = anadirDeGaleria(it, 'ilustracion'); if (pintada('img')) pintarImagenes(); } b.imagen = +v; pintarPagina(); };
    c.append(sel); if (im) c.appendChild($(`<img class="bqimg ${im.incluir === false ? 'off' : ''}" src="assets/${e(im.archivo)}" loading="lazy">`));
  }
  const s = row.querySelector('.bqiz select');
  if (s) s.onchange = () => { const v = s.value; const txt = b.t === 'h' ? e(b.texto || '') : b.html || '';
    if (v.startsWith('h')) { b.t = 'h'; b.nivel = +v[1]; b.texto = plano(txt).replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>'); delete b.html; }
    else { b.t = v; b.html = txt; delete b.texto; delete b.nivel; } pintarPagina(); };
  const acc = {sube: () => { [p.bloques[j - 1], p.bloques[j]] = [p.bloques[j], p.bloques[j - 1]]; },
    baja: () => { [p.bloques[j + 1], p.bloques[j]] = [p.bloques[j], p.bloques[j + 1]]; },
    borra: () => { quitarDe(p.bloques, j, (b.t === 'h' ? b.texto : plano(b.html || b.texto || '')).slice(0, 50) || 'bloque', pintarPagina); return false; },
    corta: () => { const resto = p.bloques.splice(j); const nombre = resto[0].t === 'h' ? resto.shift().texto : 'Página nueva';
      P.diario.splice(D_.pag + 1, 0, {nombre, bloques: resto, pag: p.pag}); D_.pag++; aviso('Página dividida'); sucio(); pintarDiario(); return false; },
    mas: () => { menuAnadir(row, p, j); return false; }};
  row.querySelectorAll('.bqde [data-a]').forEach(x => x.onclick = () => { if (acc[x.dataset.a]() !== false) { sucio(); pintarPagina(); } });
  return row;
}
function menuAnadir(row, p, j) {
  row.querySelector('.menu')?.remove();
  const m = $(`<div class="menu">Añadir debajo: <button class="p" data-t="p">Párrafo</button><button class="p" data-t="leer">Leer en voz alta</button><button class="p" data-t="h">Título</button>
    <button class="p" data-t="li">Lista</button>${P.imagenes.length || (P.galeria || []).length ? '<button class="p" data-t="img">Imagen</button>' : ''}${P.actores.length ? '<button class="p" data-t="ficha">Ficha</button>' : ''}<button class="p" data-t="x" aria-label="Quitar"><i class="i i-x" aria-hidden="true"></i></button></div>`);
  m.querySelectorAll('button').forEach(x => x.onclick = () => { const t = x.dataset.t; if (t === 'x') { m.remove(); return; }
    const nb = t === 'h' ? {t: 'h', nivel: 3, texto: 'Título'} : t === 'img' ? {t: 'img', imagen: 0} : t === 'ficha' ? {t: 'ficha', actor: 0, texto: ''} : {t, html: ''};
    if (t === 'img' && !P.imagenes.length) nb.imagen = anadirDeGaleria(P.galeria[0], 'ilustracion');
    p.bloques.splice(j + 1, 0, nb); sucio(); pintarPagina(); const nuevo = g$('d-pag').querySelectorAll('.bq')[j + 1]; nuevo?.querySelector('.ed')?.focus(); });
  row.appendChild(m);
}

// ---------- construir para Aventuras o Crónicas
const sp = document.getElementById('para'); sp.value = P.construir_para || P.juego || 'aventuras';
const etiqConstruir = () => { const c = P.crear || 'modulo', dos = sp.value === 'ambos';
  document.getElementById('bconstruir').innerHTML = ico(c === 'mundo' ? 'globe' : 'hammer') + ' ' + (c === 'mundo' ? (dos ? 'Crear los dos mundos' : 'Crear mundo') : c === 'ambos' ? 'Construir módulo y mundo' : (dos ? 'Construir los dos módulos' : 'Construir módulo')); };
sp.onchange = () => { P.construir_para = sp.value; etiqConstruir(); sucio();
  aviso({cronicas: 'Se construirá para Crónicas de la Marca', aventuras: 'Se construirá para Aventuras en la Marca del Este', ambos: 'Se construirá un módulo para cada reglamento'}[sp.value] + (sp.value !== 'ambos' && sp.value !== ORIGEN ? ' (convirtiendo las fichas con el apéndice)' : ''), 4000); };
etiqConstruir();
// ---------- cambios sin guardar, Ctrl+S
let SUCIO = false;
function sucio(v = true) { SUCIO = v; const s = document.getElementById('est'); s.classList.toggle('sucio', v); s.textContent = v ? 'Cambios sin guardar' : sucio.t ? 'Guardado a las ' + sucio.t : ''; }
document.addEventListener('input', (ev) => { if (ev.target.closest('main,header')) sucio(); });
document.addEventListener('change', (ev) => { if (ev.target.closest('main,header')) sucio(); });
window.addEventListener('beforeunload', (ev) => { if (SUCIO) { ev.preventDefault(); ev.returnValue = ''; } });
window.addEventListener('keydown', (ev) => {
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 's') { ev.preventDefault(); guardar(); }
  if (ev.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName) && !document.activeElement.isContentEditable) {
    const b = document.querySelector('.tab.on .fbus, .tab.on #d-busca'); if (b && !document.querySelector('.modal.on,dialog[open]')) { ev.preventDefault(); b.focus(); } }
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'k') { ev.preventDefault(); paleta(); }
  if (ev.altKey && /^[1-9]$/.test(ev.key)) { const bs = document.querySelectorAll('nav button'); const b = bs[+ev.key - 1]; if (b) { ev.preventDefault(); b.click(); } }
});

// ---------- editor de pines y cuadrícula de un mapa
const AYUDA_MAPA = 'Arrastra un pin para moverlo, o elígelo y usa las flechas (Supr lo quita). Pulsa una clave y luego el mapa para colocarla. Rueda: acercar. Arrastrar el fondo: desplazarse. Pin verde: puesto a mano; naranja: dudoso; rojo: automático.';
const M_ = {x: null, info: null, esc: 1, modo: null, sel: null, medida: []};
const g$ = (id) => document.getElementById(id);
function editarMapa(x, info) {
  M_.x = x; M_.info = info; M_.modo = null; g$('mm-ayuda').textContent = AYUDA_MAPA; M_.sel = null; M_.medida = [];
  x.zonas ??= []; x.cuadricula ??= {tam: 100, escala: 1, opacidad: 0, distancia: 1.5, unidades: 'm', detectada: false};
  g$('mm-t').textContent = `${x.nombre} · pág. ${x.pag}`;
  const img = g$('mm-img'); img.src = `assets/${x.archivo}`;
  const ajustar = () => { const l = g$('mm-l'); M_.esc = Math.min(1, (l.clientWidth - 20) / x.ancho, (l.clientHeight - 20) / x.alto * 1.6); pintarMapa(); };
  g$('mmapa').classList.add('on'); if (img.complete) ajustar(); else img.onload = ajustar;
  const c = x.cuadricula; g$('mm-tiene').checked = !!c.detectada; g$('mm-c').value = c.casilla_px || ''; g$('mm-ox').value = c.offset_x || 0; g$('mm-oy').value = c.offset_y || 0;
  g$('mm-d').value = c.distancia ?? 1.5; g$('mm-u').value = c.unidades || 'm'; g$('mm-op').value = c.opacidad ?? 0;
  pintarMapa();
}
function leerCuadricula() {
  const c = M_.x.cuadricula, cas = parseFloat(g$('mm-c').value);
  c.detectada = g$('mm-tiene').checked && cas >= 4; c.manual = true; c.tam = 100;
  c.distancia = parseFloat(g$('mm-d').value) || 1.5; c.unidades = g$('mm-u').value || 'm'; c.opacidad = Math.max(0, Math.min(1, parseFloat(g$('mm-op').value) || 0));
  if (c.detectada) { c.casilla_px = Math.round(cas * 100) / 100; c.escala = Math.round(100 / cas * 10000) / 10000;
    c.offset_x = ((parseFloat(g$('mm-ox').value) || 0) % cas + cas) % cas; c.offset_y = ((parseFloat(g$('mm-oy').value) || 0) % cas + cas) % cas; }
  else { c.escala = 1; delete c.casilla_px; c.offset_x = 0; c.offset_y = 0; }
  pintarMapa(); M_.info && M_.info();
}
['mm-tiene', 'mm-c', 'mm-ox', 'mm-oy', 'mm-d', 'mm-u', 'mm-op'].forEach(id => g$(id).addEventListener('input', leerCuadricula));
g$('mm-ver').onchange = () => pintarMapa();
function pintarMapa() {
  const x = M_.x; if (!x) return; const s = M_.esc, inn = g$('mm-in'); inn.style.width = (x.ancho * s) + 'px';
  const c = x.cuadricula, rej = g$('mm-rej');
  if (c.detectada && c.casilla_px && g$('mm-ver').checked) { const t = c.casilla_px * s;
    rej.style.backgroundImage = 'linear-gradient(to right,#0ff9 1px,transparent 1px),linear-gradient(to bottom,#0ff9 1px,transparent 1px)';
    rej.style.backgroundSize = `${t}px ${t}px`; rej.style.backgroundPosition = `${(c.offset_x || 0) * s}px ${(c.offset_y || 0) * s}px`; }
  else rej.style.backgroundImage = 'none';
  inn.querySelectorAll('.pin,.punto').forEach(p => p.remove());
  g$('mm-l').classList.toggle('pon', !!M_.modo); const vistos = new Set();
  x.zonas.forEach((z, i) => {
    if (vistos.has(z.clave)) return; vistos.add(z.clave);
    const p = $(`<div class="pin ${z.manual ? 'man' : z.dudosa ? 'dud' : ''} ${M_.sel === i ? 'sel' : ''}" style="left:${z.x * 100}%;top:${z.y * 100}%" title="${e(z.texto || 'Zona ' + z.clave)}">${e(z.clave)}</div>`);
    p.onpointerdown = (ev) => { ev.stopPropagation(); ev.preventDefault(); M_.sel = i; try { p.setPointerCapture(ev.pointerId); } catch (_) {} g$('mm-sel').textContent = z.clave; datosPin();
      inn.querySelectorAll('.pin.sel').forEach(q => q.classList.remove('sel')); p.classList.add('sel');
      p.onpointermove = (m) => { const r = inn.getBoundingClientRect(); z.x = Math.max(0, Math.min(1, (m.clientX - r.left) / r.width)); z.y = Math.max(0, Math.min(1, (m.clientY - r.top) / r.height));
        z.manual = true; z.dudosa = false; z.confianza = 100; p.style.left = z.x * 100 + '%'; p.style.top = z.y * 100 + '%'; p.classList.add('man'); p.classList.remove('dud'); };
      p.onpointerup = () => { p.onpointermove = null; sucio(); pintarClaves(); M_.info && M_.info(); }; };
    inn.appendChild(p);
  });
  M_.medida.forEach(([px, py]) => inn.appendChild($(`<div class="punto" style="left:${px / x.ancho * 100}%;top:${py / x.alto * 100}%"></div>`)));
  g$('mm-sel').textContent = M_.sel !== null && x.zonas[M_.sel] ? x.zonas[M_.sel].clave : '—';
  datosPin();
  pintarClaves();
}
// texto, entrada del diario e icono del pin seleccionado
function datosPin() {
  const z = M_.x && M_.sel !== null ? M_.x.zonas[M_.sel] : null; g$('mm-pin').style.display = z ? '' : 'none'; if (!z) return;
  const tx = g$('mm-ptx'), pg = g$('mm-ppg'), ic = g$('mm-pic'), gl = g$('mm-pgl');
  tx.value = z.texto || ''; pg.innerHTML = opcPaginas(z.pagina); ic.innerHTML = Object.entries(ICONOS_PIN).map(([v, n]) => `<option value="${v}" ${(z.icono || 'libro') === v ? 'selected' : ''}>${n} ${v}</option>`).join(''); gl.checked = !!z.global;
  tx.oninput = () => { if (tx.value) z.texto = tx.value; else delete z.texto; sucio(); }; gl.onchange = () => { z.global = gl.checked; sucio(); };
  pg.onchange = () => { if (pg.value === '') delete z.pagina; else z.pagina = +pg.value; sucio(); }; ic.onchange = () => { z.icono = ic.value; sucio(); };
}
function pintarClaves() {
  const x = M_.x, puestas = new Set(x.zonas.map(z => z.clave)), cl = g$('mm-claves'); cl.innerHTML = '';
  const todas = [...new Set([...(P.claves_zona || []), ...puestas])].sort((a, b) => parseInt(a) - parseInt(b) || String(a).localeCompare(String(b)));
  todas.forEach(k => { const b = $(`<button class="${puestas.has(k) ? 'ok' : 'falta'} ${M_.modo === k ? 'act' : ''}" title="${puestas.has(k) ? 'Recolocar' : 'Colocar'} la zona ${e(k)}">${e(k)}</button>`);
    b.onclick = () => { M_.modo = M_.modo === k ? null : k; M_.medida = []; g$('mm-ayuda').textContent = M_.modo ? `Pulsa en el mapa dónde va la zona ${k}.` : AYUDA_MAPA; pintarMapa(); };
    cl.appendChild(b); });
}
g$('mm-add').onclick = () => { const k = g$('mm-nueva').value.trim(); if (k) { M_.modo = k; g$('mm-nueva').value = ''; g$('mm-ayuda').textContent = `Pulsa en el mapa dónde va la zona ${k}.`; pintarMapa(); } };
g$('mm-del').onclick = () => { if (M_.sel !== null) { const k = M_.x.zonas[M_.sel].clave; M_.x.zonas = M_.x.zonas.filter(z => z.clave !== k); M_.sel = null; sucio(); pintarMapa(); M_.info && M_.info(); } };
g$('mm-medir').onclick = () => { M_.modo = 'medir'; M_.medida = []; g$('mm-ayuda').textContent = 'Pulsa el primer cruce de la cuadrícula…'; pintarClaves(); };
g$('mm-in').addEventListener('click', (ev) => {
  if (ev.target.closest('.pin') && !M_.modo) return;
  const x = M_.x, r = g$('mm-in').getBoundingClientRect(), nx = (ev.clientX - r.left) / r.width, ny = (ev.clientY - r.top) / r.height;
  if (M_.modo === 'medir') {
    M_.medida.push([nx * x.ancho, ny * x.alto]);
    if (M_.medida.length === 2) {
      const [[x1, y1], [x2, y2]] = M_.medida, n = Math.max(1, parseInt(g$('mm-n').value) || 1), cas = Math.max(Math.abs(x2 - x1), Math.abs(y2 - y1)) / n;
      if (cas >= 4) { g$('mm-tiene').checked = true; g$('mm-c').value = cas.toFixed(2); g$('mm-ox').value = (x1 % cas).toFixed(1); g$('mm-oy').value = (y1 % cas).toFixed(1); leerCuadricula(); aviso(`Casilla de ${cas.toFixed(1)} px`); }
      M_.modo = null; M_.medida = []; g$('mm-ayuda').textContent = 'Cuadrícula medida. Afina con los campos si hace falta.';
    } else g$('mm-ayuda').textContent = `Ahora pulsa otro cruce a ${g$('mm-n').value} casillas en la misma fila o columna.`;
    pintarMapa(); return;
  }
  if (M_.modo) {
    const k = M_.modo; x.zonas = x.zonas.filter(z => z.clave !== k);
    x.zonas.push({clave: k, x: Math.round(nx * 10000) / 10000, y: Math.round(ny * 10000) / 10000, confianza: 100, dudosa: false, manual: true});
    M_.sel = x.zonas.length - 1; sucio();
    // si quedan claves por colocar, se sigue con la siguiente
    const p = new Set(x.zonas.map(z => String(z.clave))), t = (P.claves_zona || []).map(String), n = [...t.slice(t.indexOf(String(k)) + 1), ...t].find(c => !p.has(c)); M_.modo = n ?? null;
    g$('mm-ayuda').textContent = n !== undefined ? `Zona ${k} colocada. Ahora pulsa dónde va la ${n} (Esc para parar).` : `Zona ${k} colocada. No falta ninguna.`; pintarMapa(); M_.info && M_.info();
  }
});
g$('mm-zp').onclick = () => { M_.esc *= 1.25; pintarMapa(); }; g$('mm-zm').onclick = () => { M_.esc /= 1.25; pintarMapa(); };
const cerrarMapa = () => { g$('mmapa').classList.remove('on'); M_.x = null; }; g$('mm-ok').onclick = cerrarMapa;
g$('mm-l').addEventListener('wheel', (ev) => { if (!M_.x) return; ev.preventDefault(); const l = g$('mm-l'), i = g$('mm-in'), r = i.getBoundingClientRect(), fx = (ev.clientX - r.left) / r.width, fy = (ev.clientY - r.top) / r.height;
  M_.esc = Math.max(0.05, Math.min(6, M_.esc * (ev.deltaY < 0 ? 1.15 : 1 / 1.15))); pintarMapa(); const n = i.getBoundingClientRect(); l.scrollLeft += n.left + fx * n.width - ev.clientX; l.scrollTop += n.top + fy * n.height - ev.clientY; }, {passive: false});
g$('mm-l').addEventListener('pointerdown', (ev) => { if (M_.modo || ev.button || ev.target.closest('.pin')) return; const l = g$('mm-l'), x0 = ev.clientX + l.scrollLeft, y0 = ev.clientY + l.scrollTop;
  const mv = (m) => { l.scrollLeft = x0 - m.clientX; l.scrollTop = y0 - m.clientY; }, fin = () => { removeEventListener('pointermove', mv); removeEventListener('pointerup', fin); }; addEventListener('pointermove', mv); addEventListener('pointerup', fin); });
window.addEventListener('keydown', (ev) => { const z = M_.x && M_.sel !== null ? M_.x.zonas[M_.sel] : null; if (!z || /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) return;
  const d = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[ev.key];
  if (d) { ev.preventDefault(); const k = ev.shiftKey ? 10 : 1; z.x = Math.max(0, Math.min(1, z.x + d[0] * k / M_.x.ancho / M_.esc)); z.y = Math.max(0, Math.min(1, z.y + d[1] * k / M_.x.alto / M_.esc)); z.manual = true; z.dudosa = false; sucio(); pintarMapa(); }
  else if (ev.key === 'Delete') g$('mm-del').click(); });

// ---------- retrato y token: cualquier imagen del PDF, con recorte
const R_ = {a: null, cb: null, archivo: null, rec: null, w: 0, h: 0};
function elegirRetrato(a, cb, sinRecorte) {
  R_.a = a; R_.cb = cb; R_.archivo = a.retrato || null; R_.rec = a.recorte ? {...a.recorte} : null; R_.sinRecorte = !!sinRecorte;
  g$('mr-t').textContent = sinRecorte ? `Elige ${a.datos.nombre}` : `Retrato de ${a.datos.nombre} · elige una imagen y ajusta el círculo del token (arrástralo; esquina o rueda del ratón para el tamaño)`;
  const pag = a.datos.pag || 0, vistos = new Set();
  const gl = P.galeria || [];
  // las ilustraciones ya extraídas que también están en la galería (misma página y proporción) no se repiten
  const dup = (i) => gl.some(q => q.pag === i.pag && Math.abs(q.ancho / q.alto - i.ancho / i.alto) < 0.05 * (i.ancho / i.alto));
  const items = [...gl, ...P.imagenes.filter(i => i.tipo !== 'mapa' && !dup(i)).map(i => ({archivo: i.archivo, min: i.archivo, pag: i.pag}))]
    .filter(i => !vistos.has(i.archivo) && vistos.add(i.archivo)).sort((p, q) => Math.abs(p.pag - pag) - Math.abs(q.pag - pag) || p.pag - q.pag);
  const gal = g$('mr-gal'); gal.innerHTML = items.length ? '' : '<p>No hay imágenes. Vuelve a extraer el PDF para tener la galería.</p>';
  items.forEach(it => { const f = $(`<figure class="${it.archivo === R_.archivo ? 'sel' : ''}"><img src="assets/${e(it.min)}" loading="lazy"><small>pág. ${it.pag}</small></figure>`);
    f.onclick = () => { gal.querySelectorAll('.sel').forEach(z => z.classList.remove('sel')); f.classList.add('sel'); R_.archivo = it.archivo; R_.rec = null; cargarRecorte(); }; gal.appendChild(f); });
  g$('mret').classList.add('on'); cargarRecorte();
}
function cargarRecorte() {
  const img = g$('mr-img'), rec = g$('mr-rec');
  if (!R_.archivo) { img.removeAttribute('src'); rec.style.display = 'none'; return; }
  rec.style.display = R_.sinRecorte ? 'none' : 'block';
  img.onload = () => { R_.w = img.naturalWidth; R_.h = img.naturalHeight;
    if (!R_.rec || R_.rec.w !== R_.w) { const l = Math.min(R_.w, R_.h); R_.rec = {x: Math.round((R_.w - l) / 2), y: R_.h > R_.w * 1.15 ? Math.round(Math.min(R_.h - l, R_.h * 0.04)) : 0, lado: l, w: R_.w, h: R_.h}; }
    pintarRecorte(); };
  img.src = `assets/${R_.archivo}`;
}
function pintarRecorte() { const img = g$('mr-img'), k = img.clientWidth / R_.w, r = R_.rec, rec = g$('mr-rec');
  Object.assign(rec.style, {left: r.x * k + 'px', top: r.y * k + 'px', width: r.lado * k + 'px', height: r.lado * k + 'px'}); }
g$('mr-rec').onpointerdown = (ev) => {
  ev.preventDefault(); const rec = g$('mr-rec'), k = g$('mr-img').clientWidth / R_.w, r = R_.rec, x0 = ev.clientX, y0 = ev.clientY, ini = {...r};
  const tam = ev.target.tagName === 'I'; rec.setPointerCapture(ev.pointerId);
  rec.onpointermove = (m) => { const dx = (m.clientX - x0) / k, dy = (m.clientY - y0) / k;
    if (tam) r.lado = Math.max(16, Math.round(ini.lado + Math.max(dx, dy))); else { r.x = Math.round(ini.x + dx); r.y = Math.round(ini.y + dy); }
    pintarRecorte(); };
  rec.onpointerup = () => { rec.onpointermove = null; };
};
g$('mr-in').addEventListener('wheel', (ev) => { if (!R_.rec) return; ev.preventDefault(); const r = R_.rec, d = Math.round(r.lado * (ev.deltaY > 0 ? 0.08 : -0.08));
  r.x -= Math.round(d / 2); r.y -= Math.round(d / 2); r.lado = Math.max(16, r.lado + d); pintarRecorte(); }, {passive: false});
const cerrarRet = () => g$('mret').classList.remove('on');
g$('mr-no').onclick = cerrarRet;
g$('mr-sin').onclick = () => { const a = R_.a; a.retrato = null; a.token = null; a.recorte = null; a.retrato_cambiado = true; cerrarRet(); R_.cb && R_.cb(); };
g$('mr-ok').onclick = () => { const a = R_.a; if (!R_.archivo) { cerrarRet(); return; } a.retrato = R_.archivo; a.recorte = R_.rec; a.token = null; a.retrato_cambiado = true;
  cerrarRet(); R_.cb && R_.cb(); aviso(R_.sinRecorte ? 'Imagen elegida' : 'Retrato elegido: el token se recortará al construir'); };
window.addEventListener('keydown', (ev) => { if (ev.key !== 'Escape' || document.querySelector('dialog[open]')) return; if (g$('zoom').style.display === 'flex') g$('zoom').style.display = 'none'; else if (M_.x && M_.modo) { M_.modo = null; g$('mm-ayuda').textContent = AYUDA_MAPA; pintarMapa(); } else { cerrarMapa(); cerrarRet(); } });

alAbrir('img', pintarImagenes); alAbrir('dia', pintarDiario);
// qué se crea: módulo, mundo o los dos
(() => { const c = g$('crear'); c.value = P.crear || 'modulo'; c.onchange = () => { P.crear = c.value; sucio(); etiqConstruir(); aviso({modulo: 'Se creará el módulo', mundo: 'Se creará un mundo de Foundry con la aventura cargada', ambos: 'Se crearán el módulo y un mundo'}[c.value]); }; })();
// resumen: presentación, lo que conviene revisar y fichas en cada reglamento
(() => {
  r.innerHTML = `${P.codex ? `<p class="ficha">Del <a href="${e(P.codex.url)}" target="_blank" rel="noopener">Códex de la Marca</a>: <b>${e(P.codex.titulo)}</b>. Se ha convertido «${e(P.codex.pdf || '')}», descargado el ${e(P.codex.fecha || '')}.${(P.codex.otros || []).length ? ` Los otros PDF del paquete están en la carpeta «extras» del proyecto: ${P.codex.otros.map(e).join(', ')}.` : ''}</p>` : ''}
    ${SERV ? '' : '<p class="avisos">Has abierto el editor como archivo. «Guardar» descarga un proyecto.json: ponlo en la carpeta del proyecto, en lugar del anterior, y ejecuta <code>python3 marca2foundry.py construir &lt;carpeta&gt;</code>.</p>'}
    <div class="res2"><div><h3>Presentación</h3><div class="prs"><div><div id="pp"></div><button class="p" id="pp-elegir">${ico('image')} Elegir</button> <button class="p" id="pp-auto" title="La del Códex o la primera página del PDF">Automática</button></div>
      <div id="pp-c"><label>Descripción<textarea id="pp-desc" rows="8" placeholder="Si la dejas vacía se usa ${P.codex ? 'el resumen del Códex' : 'el primer párrafo largo de la aventura'}."></textarea></label></div></div>
      <p class="ficha">El título, la portada y la descripción se usan en el módulo y en el mundo; en el mundo, la portada es la imagen de fondo.</p>
      <div id="fr"></div></div><div><h3>Por revisar</h3><ul class="revision"></ul><h3>Teclas</h3><p class="ficha"><kbd>Ctrl</kbd> <kbd>K</kbd> busca en toda la aventura. <kbd>Ctrl</kbd> <kbd>S</kbd> guarda. <kbd>/</kbd> filtra la lista abierta. <kbd>Alt</kbd> <kbd>1</kbd> a <kbd>8</kbd> cambia de parte. Los cambios sin guardar se conservan en el navegador.</p></div></div>
    ${(P.avisos || []).length ? `<h3>Avisos de la extracción</h3><ul class="avisos">${P.avisos.map(a => `<li><b>${e(a.etapa)}</b>: ${e(a.mensaje)}</li>`).join('')}</ul>` : ''}`;
  const li = g$('l-id'); li.hidden = false; g$('pp-c').appendChild(li);
  const pinta = () => { g$('pp').style.backgroundImage = P.portada ? `url("assets/${P.portada}")` : SERV ? `url("/api/portada/${encodeURIComponent(window.M2F_PROYECTO)}")` : (P.galeria && P.galeria[0] ? `url("assets/${P.galeria[0].min}")` : 'none'); };
  const d = g$('pp-desc'); d.value = P.descripcion || ''; d.oninput = () => { P.descripcion = d.value; };
  g$('pp-elegir').onclick = () => { const f = {datos: {nombre: 'la portada'}, retrato: P.portada}; elegirRetrato(f, () => { P.portada = f.retrato || null; pinta(); sucio(); }, true); };
  g$('pp-auto').onclick = async () => { if (!P.portada) return; P.portada = null; sucio(); if (SERV) { await guardar(true); } pinta(); };
  pinta();
})();
const ir = (tab, filtro = '') => { tabs[tab][0].click(); const t = tabs[tab][1], sel = t.querySelector('.ffil'), b = t.querySelector('.fbus'); if (b) b.value = ''; if (sel) { sel.value = filtro; sel.dispatchEvent(new Event('change', {bubbles: false})); } window.scrollTo(0, 0); };
function repasar() {
  const act = P.actores.filter(a => a.incluir !== false), mapas = P.imagenes.filter(x => x.tipo === 'mapa' && x.incluir !== false), tes = P.tesoros.filter(t => t.incluir !== false);
  const dudosos = mapas.reduce((n, x) => n + (x.zonas || []).filter(z => z.dudosa && !z.manual).length, 0);
  const items = [[P.tablas.filter(t => t.incluir !== false && !cobertura(t).ok).length, 'tablas con huecos o resultados repetidos', () => ir('tab', 'mal')], [mapas.filter(x => !(x.cuadricula && x.cuadricula.detectada)).length, 'mapas sin cuadrícula', () => ir('esc')],
    [mapas.filter(x => !(x.zonas || []).length).length, 'mapas sin pines', () => ir('esc')], [dudosos, 'pines en una posición dudosa', () => ir('esc')], [act.filter(a => !a.retrato).length, 'fichas sin retrato', () => ir('act', 'sinret')],
    [P.objetos.filter(o => o.incluir !== false && !o.uuid_ref).length, 'objetos que no están en el compendio', () => ir('obj', 'nuevo')], [tes.length, !tes.length ? 'tesoros' : `tesoros, que suman unas ${Math.round(tes.reduce((v, t) => v + valorTesoro(t), 0)).toLocaleString('es')} mo`, () => ir('tes')]];
  const ul = r.querySelector('ul.revision'); ul.innerHTML = '';
  items.forEach(([n, txt, f]) => { if (n === 1) txt = txt.replace(/^tablas/, 'tabla').replace(/^mapas/, 'mapa').replace(/^pines/, 'pin').replace(/^fichas/, 'ficha').replace(/^objetos que no están/, 'objeto que no está').replace(/^tesoros, que suman/, 'tesoro, que suma'); const li = $(`<li class="${n ? '' : 'ok'}">${ico(n ? 'triangle-alert' : 'check')}<span>${n ? `<b>${n}</b> ` : 'Sin '}${txt}</span>${n ? '<button class="p">Ver</button>' : ''}</li>`); const b = li.querySelector('button'); if (b) b.onclick = f; ul.appendChild(li); });
  const filas = ['aventuras', 'cronicas'].map(j => { const best = act.filter(a => usaBest(a, j)).length, man = act.filter(a => Object.keys(((a.sistemas || {})[j]) || {}).some(k => k !== 'bestiario')).length;
    return `<tr><td><b>${NJ[j]}</b></td><td>${j === ORIGEN ? 'texto del PDF' : 'apéndice de conversión'}</td><td>${j === ORIGEN ? '—' : best}</td><td>${j === ORIGEN ? act.length : act.length - best}</td><td>${man}</td></tr>`; }).join('');
  g$('fr').innerHTML = `<h3>Fichas en cada reglamento</h3><table><tr><th>Reglamento</th><th>De dónde salen los valores</th><th>Del bestiario</th><th>Del texto o convertidas</th><th>Cambiadas a mano</th></tr>${filas}</table><p class="ficha">Elige arriba, junto a «Construir», para qué reglamento se hace. Cada ficha tiene un panel por reglamento con sus valores.</p>`;
}
repasar(); tabs.res[0].addEventListener('click', repasar); tabs.res[0].click();

// ---------- buscar en toda la aventura (Ctrl+K)
const llano = (t) => String(t ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
function mostrar(tab, sel) { ir(tab); const x = tabs[tab][1].querySelector(sel); if (!x) return; if (x.tagName === 'DETAILS') x.open = true; requestAnimationFrame(() => { x.style.scrollMarginTop = '130px'; x.scrollIntoView({block: 'start'}); x.classList.add('flash'); setTimeout(() => x.classList.remove('flash'), 1700); }); }
function indice() {
  const l = Object.entries(tabs).map(([k, [b]]) => ({i: ICO_TAB[k], t: b.childNodes[1].textContent.trim(), c: 'ir a', f: () => b.click()}));
  if (SERV) l.push({i: 'hammer', t: g$('bconstruir').textContent.trim(), c: 'acción', f: construir}); l.push({i: 'save', t: 'Guardar', c: 'acción', f: () => guardar()});
  P.actores.forEach((a, i) => l.push({i: 'users', t: a.datos.nombre, c: a.carpeta || 'ficha', f: () => mostrar('act', `[data-i="${i}"]`)}));
  P.objetos.forEach((o, i) => l.push({i: 'sword', t: o.doc.name, c: 'objeto', f: () => mostrar('obj', `[data-i="${i}"]`)}));
  P.tablas.forEach((t, i) => l.push({i: 'dices', t: t.nombre, x: t.filas.map(q => q.texto).join('. '), c: 'tabla', f: () => mostrar('tab', `[data-i="${i}"]`)}));
  P.tesoros.forEach((t, i) => l.push({i: 'coins', t: t.seccion || 'Tesoro', x: t.frase, c: 'tesoro', f: () => mostrar('tes', `[data-i="${i}"]`)}));
  P.imagenes.filter(x => x.tipo === 'mapa').forEach((x, i) => l.push({i: 'map', t: x.nombre, c: 'escena', f: () => mostrar('esc', `details:nth-of-type(${i + 1})`)}));
  P.diario.forEach((p, i) => l.push({i: 'scroll-text', t: p.nombre, x: p.bloques.map(b => b.texto || plano(b.html)).join(' '), c: 'diario', f: () => { D_.pag = i; D_.filtro = ''; if (pintada('dia')) pintarDiario(); tabs.dia[0].click(); }}));
  l.forEach(o => { o.lt = llano(o.t); o.lx = llano(o.x || ''); }); return l;
}
function paleta() {
  if (document.querySelector('dialog[open]')) return; const l = indice(), d = document.createElement('dialog'); d.className = 'pal'; d.setAttribute('aria-label', 'Buscar en la aventura');
  d.innerHTML = '<input type="text" placeholder="Busca una ficha, un objeto, una página o cualquier texto del diario" aria-label="Buscar"><ul></ul>'; document.body.appendChild(d);
  const inp = d.firstChild, ul = d.lastChild; let res = [], k = 0;
  const marca = (t, q) => { const p = llano(t).indexOf(q); return p < 0 || !q || llano(t).length !== t.length ? e(t) : e(t.slice(0, p)) + '<mark>' + e(t.slice(p, p + q.length)) + '</mark>' + e(t.slice(p + q.length)); };
  const pinta = () => { const q = llano(inp.value.trim()); res = !q ? l.slice(0, 10) : l.map(o => [o, o.lt.startsWith(q) ? 0 : o.lt.includes(q) ? 1 : o.lx.includes(q) ? 2 : 9]).filter(x => x[1] < 9).sort((a, b) => a[1] - b[1]).slice(0, 40).map(x => x[0]); k = 0;
    ul.innerHTML = res.map((o, i) => { let trozo = ''; if (q && !o.lt.includes(q)) { const t = o.x.normalize('NFC'), p = o.lx.indexOf(q); trozo = `<small>…${marca(t.slice(Math.max(0, p - 45), p + 75), q)}…</small>`; } return `<li data-k="${i}" class="${i ? '' : 'on'}">${ico(o.i)}<span>${marca(o.t, q)}${trozo}</span><small>${e(o.c)}</small></li>`; }).join('') || '<li>No hay nada con ese texto.</li>'; };
  const el = (n) => { if (!res[n]) return; d.close(); res[n].f(); };
  inp.oninput = pinta; ul.onclick = (ev) => { const x = ev.target.closest('[data-k]'); if (x) el(+x.dataset.k); };
  d.onkeydown = (ev) => { if (ev.key === 'Enter') { ev.preventDefault(); el(k); } else if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); if (!res.length) return; ul.children[k].classList.remove('on'); k = (k + (ev.key === 'ArrowDown' ? 1 : -1) + res.length) % res.length; ul.children[k].classList.add('on'); ul.children[k].scrollIntoView({block: 'nearest'}); } };
  d.onclick = (ev) => { if (ev.target === d) d.close(); }; d.onclose = () => d.remove(); pinta(); d.showModal(); inp.focus();
}
g$('b-pal').onclick = paleta; g$('b-tema').onclick = () => ponerTema(document.documentElement.dataset.tema === 'oscuro' ? 'claro' : 'oscuro');
new ResizeObserver(() => document.documentElement.style.setProperty('--alto', document.querySelector('header').offsetHeight + 'px')).observe(document.querySelector('header'));
if (RECUPERADO) { sucio(); aviso('Se han recuperado los cambios sin guardar.', 5000); }
else if (BORRADOR) dialogo({titulo: 'Hay cambios sin guardar', texto: `La última vez se cerró el editor sin guardar (${new Date(BORRADOR.t).toLocaleString('es')}). ¿Quieres recuperar esos cambios?`, aceptar: 'Recuperar', cancelar: 'Descartar'}).then(v => { try { if (v) { sessionStorage.setItem(CLAVE_BORRADOR, '1'); location.reload(); } else localStorage.removeItem(CLAVE_BORRADOR); } catch (_) {} });

// ---------- guardar / construir
setInterval(() => { if (!SUCIO) return; try { localStorage.setItem(CLAVE_BORRADOR, JSON.stringify({base: P._guardado || 0, t: Date.now(), P})); } catch (_) {} }, 15000);
async function guardar(callado) {
  P._guardado = Date.now(); const json = JSON.stringify(P, null, 1), hecho = () => { try { localStorage.removeItem(CLAVE_BORRADOR); } catch (_) {} sucio.t = new Date().toLocaleTimeString('es', {hour: '2-digit', minute: '2-digit'}); sucio(false); };
  if (!SERV) { hecho(); const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([json], {type: 'application/json'})); a.download = 'proyecto.json'; a.click(); return true; }
  const url = `/api/proyecto/${encodeURIComponent(window.M2F_PROYECTO)}?base=${window.M2F_BASE || ''}`; let d = await post(url, json, 'application/json');
  if (d.conflicto) { if (!await dialogo({titulo: 'El proyecto ha cambiado fuera de este editor', texto: 'Se ha guardado desde otra pestaña, se ha vuelto a extraer o se han actualizado sus enlaces después de abrir esta página.\n\nSi sobrescribes, esos cambios se pierden. Si cancelas, recarga la página para verlos (perderás los de aquí).', aceptar: 'Sobrescribir', peligro: true})) return false; d = await post(url + '&forzar=1', json, 'application/json'); }
  if (d.error) { aviso('No se ha guardado: ' + d.error, 12000, {tipo: 'mal'}); return false; }
  window.M2F_BASE = d.base; hecho(); if (callado !== true) aviso('Guardado', 1800, {tipo: 'bien'}); return true;
}
async function construir() {
  const b = g$('bconstruir'); if (b.disabled || !await guardar(true)) return; const id = encodeURIComponent(window.M2F_PROYECTO);
  const d = await ocupado(b, P.crear === 'mundo' ? 'Creando el mundo…' : 'Construyendo…', () => post('/api/construir/' + id)); etiqConstruir(); if (d.error) { aviso(d.error, 12000, {tipo: 'mal'}); return; }
  aviso(P.crear === 'mundo' ? 'Mundo creado.' : P.crear === 'ambos' ? 'Módulo y mundo listos.' : P.construir_para === 'ambos' ? 'Los dos módulos están listos.' : 'Módulo listo.', 15000, {tipo: 'bien', acciones: [['Instalar en Foundry', () => instalarEn('/api/instalar/' + id)], ['Descargar .zip', () => location.href = '/api/descargar/' + id]]});
}
</script></html>"""


def marca(ruta):
    """Identifica el estado de un archivo en el disco (para no pisar cambios hechos desde otro sitio)."""
    return str(os.stat(ruta).st_mtime_ns)


def pdf_de(carpeta, pr):
    """El PDF del proyecto: donde estaba o, si se ha movido la carpeta, dentro de ella."""
    f = pr.get("fuente") or ""
    for r in (f, os.path.join(carpeta, os.path.basename(f.replace("\\", "/")))):
        if f and os.path.isfile(r):
            return r
    return None


def asegurar_galeria(carpeta, pr, progreso=lambda *a, **k: None):
    """Proyectos extraídos con versiones anteriores: se crea la galería de imágenes del PDF si el PDF sigue donde estaba."""
    if "galeria" in pr or not pr.get("fuente") or not os.path.exists(pr["fuente"]):
        return pr
    from .imagenes import galeria
    try:
        pr["galeria"] = galeria(pr["fuente"], os.path.join(carpeta, "assets"), progreso=progreso)
    except Exception as e:  # noqa: BLE001
        progreso(f"  ⚠ no se ha podido crear la galería de imágenes: {e}")
        return pr
    ruta = os.path.join(carpeta, "proyecto.json")
    with open(ruta + ".tmp", "w", encoding="utf-8") as f:
        json.dump(pr, f, ensure_ascii=False, indent=1)
    os.replace(ruta + ".tmp", ruta)
    return pr


def generar(carpeta, servidor_id=None):
    with open(os.path.join(carpeta, "proyecto.json"), encoding="utf-8") as f:
        pr = json.load(f)
    pr = asegurar_galeria(carpeta, pr)
    try:
        from .sistema import cargar_referencia
        from .cronicas import resumen_bestiarios
        resumen_bestiarios(pr, cargar_referencia())
    except Exception:  # noqa: BLE001  (sin referencia el editor funciona igual)
        pass
    datos = json.dumps(pr, ensure_ascii=False).replace("</", "<\\/")
    pagina = PLANTILLA.replace("__TITULO__", html.escape(pr["titulo"])).replace("__TEMA__", JS_TEMA).replace("__BASE__", CSS).replace("__JS__", JS).replace("__DATOS__", datos)
    if servidor_id:
        pagina = pagina.replace("<script id=\"datos\"", f"<script>window.M2F_PROYECTO = {json.dumps(servidor_id)}; window.M2F_BASE = '{marca(os.path.join(carpeta, 'proyecto.json'))}';</script><script id=\"datos\"", 1)
        return pagina
    ruta = os.path.join(carpeta, "revision.html")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(pagina)
    return ruta
