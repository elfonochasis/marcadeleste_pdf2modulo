"""revision.html: editor del proyecto. Funciona abierto como archivo (descarga el proyecto.json corregido) y dentro de la
interfaz gráfica (guarda directamente y construye el módulo)."""
import html, json, os, re

from .biblioteca import ajustes
from . import ed_diario, ed_imagenes, ed_mapas, ed_tokens, ed_unir
from .estilo import CSS, JS, JS_TEMA

PLANTILLA = r"""<!doctype html><html lang="es"><link rel="icon" href="/favicon.svg"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Editar: __TITULO__</title>
<script>__TEMA__</script><style>__BASE__body{font-size:14.5px;display:grid;grid-template-columns:228px minmax(0,1fr);min-height:100vh}
aside{z-index:6}
aside .volver{color:#fff;font:600 21px/1.1 var(--titulo);text-decoration:none;display:flex;gap:9px;align-items:center;padding:18px 16px 22px}aside .volver:hover{color:var(--luz)}
.salas button{padding:7px 10px;font-size:14.5px}.salas button small{margin-left:auto;color:inherit;opacity:.85;font-weight:400}
.pag{min-width:0}header{position:sticky;top:0;background:var(--fondo);border-bottom:1px solid var(--linea);padding:10px 22px;display:flex;gap:8px 12px;align-items:center;z-index:5;flex-wrap:wrap}
#titulo{font:600 25px/1.2 var(--titulo);border-color:transparent;background:none;flex:1 1 150px;min-width:140px;padding:3px 8px;margin-left:-8px;text-overflow:ellipsis}#titulo:hover,#titulo:focus{border-color:var(--linea);background:var(--papel)}
header label{font-size:13.5px;color:var(--tinta2);white-space:nowrap}#est{font-size:13px;color:var(--tinta2)}#est.sucio{color:var(--ambar)}#est.sucio::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--luz);margin-right:6px}
main{padding:20px 22px 90px;max-width:1420px}.tab{display:none}.tab.on{display:block}h3{margin:18px 0 8px}h4{margin:10px 0 4px}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid var(--linea);padding:4px 7px;vertical-align:top;text-align:left}th{background:var(--papel2);font-weight:600}
tr.off>td,.off{opacity:.5}input[type=text],input[type=number],textarea{width:100%}.mini{width:62px!important}input,select{padding:4px 7px}
button.p,select.addmag{padding:3px 9px;font-size:13.5px}button.p.solo{padding:4px 6px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}
figure{margin:0;border:1px solid var(--linea);padding:8px;border-radius:4px;background:var(--papel)}
figure img{width:100%;height:160px;object-fit:contain;background:var(--papel2);cursor:zoom-in;margin-bottom:6px}figcaption{display:grid;gap:5px;justify-items:start}figcaption select{width:100%}
.ficha{color:var(--tinta2);font-size:13.5px;max-width:95ch}details>.ficha{margin-top:8px}.frg summary{color:var(--tinta2);font-size:13px;cursor:pointer}.avisos{color:var(--ambar);background:var(--ambar-f);padding:9px 13px;max-width:95ch}ul.avisos{padding-left:30px}
.tag.n{background:var(--verde-f);color:var(--verde)}.tag.s{background:var(--violeta-f);color:var(--violeta)}.tag.av{background:var(--rojo-f);color:var(--rojo)}.tag.cr{background:var(--azul-f);color:var(--azul-h)}.tag a{color:inherit;text-decoration:none}
#zoom{position:fixed;inset:0;background:#000c;display:none;align-items:center;justify-content:center;z-index:9;cursor:zoom-out}#zoom img{max-width:95vw;max-height:95vh}
.campos{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:9px 14px;margin:10px 0;align-items:end}.campos label{display:flex;flex-direction:column;gap:2px;font-size:13px;color:var(--tinta2)}
.campos label input:not([type=checkbox]),.campos label select{width:100%;color:var(--tinta)}.campos input[type=color]{height:31px;padding:2px}.ataque{display:flex;gap:6px;margin:4px 0;max-width:560px}.ataque input:first-child{flex:1}
.efecto{display:grid;grid-template-columns:minmax(90px,1fr) 92px 84px minmax(120px,1.2fr) 118px auto;gap:6px;margin:2px 0 8px 18px;padding-left:10px;border-left:2px solid var(--ambar);max-width:760px}.efecto [data-c=effect]{grid-column:1/-1}.efecto>*{min-width:0}
@media (max-width:700px){.efecto{grid-template-columns:1fr 1fr}.efecto button{justify-self:start}.ataque{flex-wrap:wrap}.ataque input:first-child{flex-basis:100%}}
h3 small,legend small{font-family:var(--texto);font-weight:400;font-size:13px}.retr,.mret{width:46px;height:46px;border-radius:50%;background:var(--papel2) no-repeat;vertical-align:middle}.retr{object-fit:cover}.retr.tk{border-radius:0;background:none;object-fit:contain}.mret{display:inline-block}
.bloques{font-size:13px;color:var(--tinta2);max-height:260px;overflow:auto;border:1px solid var(--linea);padding:6px;margin-top:4px}
details.actor,details.card{border:1px solid var(--linea);border-radius:4px;margin:6px 0;background:var(--papel);padding:0 14px}details[open].actor,details[open].card{padding-bottom:14px;border-color:var(--azul)}
details.actor>summary,details.card>summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:8px;line-height:1.4;min-height:44px;padding:6px 0}details.actor>summary::-webkit-details-marker,details.card>summary::-webkit-details-marker{display:none}
details.actor>summary::before,details.card>summary::before{content:"";flex:none;width:0;height:0;border:5px solid transparent;border-left:7px solid var(--tinta2);margin-right:4px}details[open].actor>summary::before,details[open].card>summary::before{border:5px solid transparent;border-top:7px solid var(--azul);margin-right:6px;margin-left:-2px}
details>summary .res,details>summary .fil{flex:1;min-width:0}
.fil{display:grid;gap:2px 14px;align-items:center;font-size:14px;font-variant-numeric:tabular-nums}.fil>span{min-width:0;overflow-wrap:anywhere}.fil b{font-size:15.5px}.fil small{display:block}.fil .d{text-align:right}.fil .cla{color:var(--rojo)}.fil .cro{color:var(--azul)}.f-act{grid-template-columns:minmax(150px,2fr) 64px 64px minmax(110px,1fr) minmax(110px,1fr) 76px 98px}.f-obj{grid-template-columns:minmax(170px,2fr) minmax(120px,1fr) minmax(120px,1.4fr) 90px 98px}.f-tab{grid-template-columns:minmax(170px,2fr) 80px minmax(130px,1fr) 110px 98px}.f-tes{grid-template-columns:minmax(150px,1.1fr) minmax(170px,2fr) 110px 98px}
summary>.mr{flex:none;width:46px}.cabl{padding:4px 15px;color:var(--tinta2);font-size:13px;display:flex;gap:8px}.cabl .hue{flex:none;width:var(--hue,50px)}.cabl .fil{flex:1;font-size:13px}.cotejo{width:min(1320px,calc(100vw - 32px));max-width:none;height:min(900px,calc(100vh - 32px));max-height:none;padding:0;grid-template-columns:minmax(320px,430px) 1fr;overflow:hidden}.cotejo[open]{display:grid}.cj-d{padding:16px 20px;overflow:auto;display:flex;flex-direction:column;min-height:0}.cj-c{display:flex;gap:12px;align-items:center}.cj-b{flex:1;height:8px;background:var(--linea2)}.cj-b i{display:block;height:100%;background:var(--verde)}.cotejo h2{margin:14px 0 4px}.cotejo .campos{display:grid;grid-template-columns:repeat(3,1fr);gap:8px 12px}.cotejo .campos .an{grid-column:1/-1}.cotejo .campos label{min-width:0}.cotejo .campos input,.cotejo .campos select{width:100%}.cj-a{font-size:14px;margin:12px 0 6px}.cj-t{font-size:13.5px;color:var(--tinta2);overflow-wrap:anywhere;margin:6px 0}.cj-p{display:flex;gap:8px;flex-wrap:wrap;margin-top:auto;padding-top:14px}.cj-h{overflow:auto;background:var(--papel2);border-left:1px solid var(--linea)}.cj-h img{width:100%;display:block;background:#fff}@media(max-width:820px){.cotejo[open]{display:block;overflow:auto}.cj-h{border:0}}.cel{display:flex;gap:4px;align-items:center}.ojo{padding:3px 6px;color:var(--tinta2);border-color:transparent;background:none}.ojo.visible,.ojo.limitado{color:var(--azul);background:var(--azul-f)}#pver{max-width:460px;margin-bottom:26px}.k-l{display:block!important;margin-top:12px}.k-l small{display:block;margin-left:22px}.verp{padding:1px 6px;font-size:13px;gap:4px;min-width:64px;font-variant-numeric:tabular-nums}
@media (max-width:1000px){.fil{grid-template-columns:repeat(auto-fit,minmax(86px,auto))!important;justify-content:start}.fil>:first-child{grid-column:1/-1}.fil .d{text-align:left}.cabl{display:none}
 .verp{min-width:0}.fil>*::before{color:var(--tinta2);font-size:13px}.f-act>:nth-child(2)::before{content:"DG "}.f-act>:nth-child(3)::before{content:"PG "}.f-act>:nth-child(4)::before{content:"Aventuras "}.f-act>:nth-child(5)::before{content:"Crónicas "}.f-act>:nth-child(6)::before{content:"PX "}}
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

.claves{display:flex;flex-wrap:wrap;gap:5px}.claves button{padding:2px 9px;font-size:13px}.claves button.ok{background:var(--verde-f);color:var(--verde);border-color:transparent}.claves button.falta{background:var(--rojo-f);color:var(--rojo);border-color:transparent}.claves button.act{outline:3px solid var(--luz)}

.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px;padding:12px;overflow:auto;flex:1;align-content:start}.gal figure{cursor:pointer;padding:5px}.gal figure img{height:110px;cursor:pointer}.gal figure.sel{border-color:var(--azul);box-shadow:0 0 0 2px var(--azul)}.gal small{display:block;text-align:center}
.rec{position:absolute;border:2px solid #ff0;box-shadow:0 0 0 9999px #0008;cursor:move;touch-action:none;border-radius:50%}.rec i{position:absolute;right:-7px;bottom:-7px;width:14px;height:14px;background:#ff0;border-radius:3px;cursor:nwse-resize}
.vista{max-width:76ch;font-size:16px;line-height:1.65}.vista img{max-width:100%}.vista blockquote{background:var(--azul-f);border-radius:4px;margin:10px 0;padding:10px 14px}.vficha{background:var(--violeta-f);padding:8px 12px;margin:8px 0;font-size:14.5px}.vista table{width:auto;margin:8px 0}
.campos.tipo{background:var(--papel2);border:1px solid var(--linea2);padding:8px 12px}table.filas{margin:6px 0}table.filas td{padding:3px}table.filas th{border-width:0 0 1px;background:none;font-size:13px;color:var(--tinta2)}table.filas td{border:0}table.filas select{width:100%}table.filas textarea{min-height:30px;resize:vertical}table.filas td:last-child{white-space:nowrap;width:1%}
table.filas tr.sel td{background:var(--ambar-f)}.tirada{align-self:center;margin-left:8px}.modf{display:inline-flex;gap:3px;margin:3px 8px 3px 0}details.tbl table.filas td:nth-child(-n+2){width:76px}details.tbl table.filas td:nth-child(4){width:210px}
details.tes table.filas td:nth-child(1){width:76px}details.tes table.filas td:nth-child(3){width:120px}details.tes table.filas td:nth-child(4){width:140px}
.res2{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(300px,1fr);gap:30px 44px;align-items:start}.res2>div>h3{margin-top:30px}.res2>div>h3:first-child{margin-top:0}#p-copias h3{margin-top:30px}.pp-b{display:flex;gap:6px}.pp-b button{flex:1;justify-content:center;padding-inline:4px}.prs{display:grid;grid-template-columns:172px minmax(0,1fr);gap:18px}.prs label{display:grid;gap:3px;font-size:13.5px;color:var(--tinta2);margin-bottom:12px}#pp{width:172px;height:228px;background:var(--papel2) center/cover no-repeat;border:1px solid var(--linea);margin-bottom:7px}
ul.revision{list-style:none;padding:0;margin:0}ul.revision li{display:flex;gap:10px;align-items:center;padding:7px 0;border-bottom:1px solid var(--linea2)}ul.revision li>span{flex:1}ul.revision li>.i{color:var(--ambar)}ul.revision li.ok{color:var(--tinta2)}ul.revision li.ok>.i{color:var(--verde)}
kbd{font:12.5px ui-monospace,Consolas,monospace;border:1px solid var(--linea);border-bottom-width:2px;border-radius:3px;padding:0 5px;background:var(--papel)}
dialog.pal{width:min(660px,calc(100vw - 32px));margin-top:10vh}dialog.pal input{width:100%;border:0;border-bottom:1px solid var(--linea);border-radius:0;padding:15px 18px;font-size:17px;outline:0}dialog.pal ul{list-style:none;margin:0;padding:6px;max-height:56vh;overflow:auto}dialog.pal li{padding:7px 12px;cursor:pointer;display:flex;gap:10px;align-items:baseline;border-radius:3px}dialog.pal li.on{background:var(--azul-f)}dialog.pal li span{min-width:0;overflow-wrap:anywhere}dialog.pal li small{display:block}dialog.pal li>small{margin-left:auto;white-space:nowrap}dialog.pal mark{background:var(--ambar-f);color:var(--ambar)}
@media (min-width:1280px){body.conorig{grid-template-columns:228px minmax(0,1fr) clamp(340px,34vw,680px)}}@media (min-width:1280px) and (max-width:1800px){body.conorig .fil{grid-template-columns:repeat(auto-fit,minmax(86px,auto))!important;justify-content:start}body.conorig .fil>:first-child{grid-column:1/-1}body.conorig .fil .d{text-align:left}body.conorig .cabl{display:none}body.conorig .verp{min-width:0}body.conorig .fil>*::before{color:var(--tinta2);font-size:13px}body.conorig .f-act>:nth-child(2)::before{content:"DG "}body.conorig .f-act>:nth-child(3)::before{content:"PG "}body.conorig .f-act>:nth-child(4)::before{content:"Aventuras "}body.conorig .f-act>:nth-child(5)::before{content:"Crónicas "}body.conorig .f-act>:nth-child(6)::before{content:"PX "}body.conorig .dos{grid-template-columns:minmax(0,1fr)}body.conorig details.tbl table.filas td:nth-child(4){width:130px}}
.orig{position:sticky;top:0;height:100vh;display:flex;flex-direction:column;min-width:0;border-left:1px solid var(--linea);background:var(--papel2)}.orig[hidden]{display:none}
.ob{display:flex;gap:6px;align-items:center;padding:10px 12px;border-bottom:1px solid var(--linea);background:var(--fondo)}.ob b{min-width:12ch;text-align:center;font-variant-numeric:tabular-nums}.ob [aria-pressed=true]{background:var(--azul-f);border-color:var(--azul);color:var(--azul)}.orig .on{margin:0;padding:6px 12px;border-bottom:1px solid var(--linea2);overflow-wrap:anywhere}.orig .on:empty{display:none}.orig .on button{padding:0 6px;text-decoration:underline}
.oh{flex:1;min-height:0;overflow:auto}.ol{position:relative;width:100%}.ol img{width:100%;display:block;background:#fff}.oh.carga .ol{opacity:.45}.oz{position:absolute;box-sizing:content-box;margin:-3px -4px;padding:3px 4px;background:rgba(255,200,40,.3);box-shadow:0 0 0 2px #c98a00;border-radius:2px;mix-blend-mode:multiply;pointer-events:none}
details.enorig>summary{box-shadow:inset 3px 0 0 var(--ambar)}
@media (max-width:1279px){.orig{position:fixed;top:0;right:0;bottom:0;width:min(600px,100vw);height:auto;z-index:40;box-shadow:var(--sombra)}}
@media (max-width:1000px){body{display:block}aside{height:auto;position:static}.salas{flex-direction:row;overflow:auto;gap:4px;padding:0 10px}.salas::before{display:none}.salas button,.salas button.on{margin:0;flex:none}aside .volver{padding:10px 14px;min-height:52px}aside .bajo{position:absolute;right:0;top:0;padding:4px 10px}.dos,.dia,.esc-cuerpo,.res2{grid-template-columns:minmax(0,1fr)}#fr{overflow-x:auto}.pags{position:static;max-height:240px}.cuerpo{flex-direction:column}.lado{width:auto;max-height:40vh;border-left:0}}@media (max-width:560px){header,.barra,.ibar,.dbar{position:static}.barra .fbus,.ibar .fbus{width:100%}.barra select,.ibar select{flex:1}header{padding:10px 16px}header label{flex:1 1 42%;min-width:0;display:flex;align-items:center;gap:6px}header select{flex:1;min-width:0}header>button:not(#b-pal){flex:1 1 42%;justify-content:center}#est:not(:empty){order:1;flex-basis:100%}main{padding-inline:16px}.prs{grid-template-columns:minmax(0,1fr)}.pp-b{max-width:172px}.tab{overflow-x:clip}}
__ED_CSS__</style>
<aside><a class="volver" href="/" id="volver"><i class="i i-arrow-left" aria-hidden="true"></i> Proyectos</a><nav id="nav" class="salas" aria-label="Partes de la aventura"></nav>
<div class="bajo"><button id="b-tema" title="Cambiar entre claro y oscuro" aria-label="Cambiar entre claro y oscuro"><i class="i i-moon" aria-hidden="true"></i></button></div></aside><div class="pag">
<header><h1 class="oculto">Editor de la aventura</h1><input id="titulo" aria-label="Título de la aventura" title="Título de la aventura"><span id="est" role="status"></span><button id="b-des" aria-label="Deshacer" title="Deshacer (Ctrl+Z)" disabled><i class="i i-undo-2" aria-hidden="true"></i></button><button id="b-reh" aria-label="Rehacer" title="Rehacer (Ctrl+Y)" disabled><i class="i i-redo-2" aria-hidden="true"></i></button><button id="b-pal" title="Buscar en toda la aventura (Ctrl+K)"><i class="i i-search" aria-hidden="true"></i> Buscar</button>
<label>Crear <select id="crear"><option value="modulo">módulo</option><option value="mundo">mundo</option><option value="ambos">módulo y mundo</option></select></label>
<label>para <select id="para"><option value="aventuras">Aventuras</option><option value="cronicas">Crónicas</option><option value="ambos">los dos reglamentos</option></select></label>
<button onclick="guardar()" id="bguardar" title="Ctrl+S"><i class="i i-save" aria-hidden="true"></i> <span>Guardar proyecto.json</span></button><button class="pri" id="bconstruir" style="display:none" onclick="construir()"></button></header>
<main id="cont"></main></div><div id="orig" class="orig" role="complementary" aria-label="Página del PDF de la que sale" hidden><div class="ob"><button data-o="-1" aria-label="Página anterior"><i class="i i-arrow-left" aria-hidden="true"></i></button><b></b><button data-o="1" aria-label="Página siguiente"><i class="i i-arrow-right" aria-hidden="true"></i></button>
<button data-o="zoom" aria-pressed="true" title="Acercar al texto señalado o ver la página entera"><i class="i i-search" aria-hidden="true"></i> Acercar</button><button data-o="x" class="mudo" aria-label="Cerrar el PDF" title="Cerrar (Esc)" style="margin-left:auto"><i class="i i-x" aria-hidden="true"></i></button></div>
<p class="on ficha" role="status"></p><div class="oh" tabindex="0" aria-label="Página del PDF"><div class="ol"><img alt=""></div></div></div><label id="l-id" hidden>Identificador en Foundry<input type="text" id="idmod"></label>
__ED_HTML__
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
const PEND = {}; const g$ = (id) => document.getElementById(id); const alAbrir = (id, f) => { PEND[id] = f; }; const pintada = (id) => !PEND[id];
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
  if (a.token_hecho && a.token) return `<img class="retr tk" alt="" loading="lazy" src="${mini(a.token)}">`;
  if (!a.retrato) return '';
  const r = a.recorte;
  if (r && r.lado && r.w) { const k = 46 / r.lado; return `<span class="mret" style="background-image:url('assets/${e(a.retrato)}');background-size:${r.w * k}px ${r.h * k}px;background-position:${-r.x * k}px ${-r.y * k}px"></span>`; }
  return `<img class="retr" alt="" src="assets/${e(a.retrato_cambiado ? a.retrato : (a.token || a.retrato))}">`;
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
// de dónde ha salido un elemento y, si una corrección anterior lo ha cambiado, cuál
const fragmento = (x, texto, pag) => (x.aprendido ? `<div class="ficha">${x.aprendido.ia ? 'Repaso con IA' : 'Aprendido de tus correcciones'}: ${e(x.aprendido.por)}.</div>` : '') + (texto ? `<div class="ficha">Texto del PDF${pag ? ` (pág. ${e(pag)})` : ''}: ${e(texto)}</div>` : '');
const botPag = (n) => n ? (window.M2F_PROYECTO && window.M2F_PDF ? `<button class="verp" data-verp="${n}" title="Ver la página ${n} del PDF"><i class="i i-book-open" aria-hidden="true"></i> ${n}</button>` : `<small>pág. ${n}</small>`) : '';
// el ojo de cada fila: lo suyo o, si no se ha tocado, lo de su tipo
const VBASE = {...VER_BASE, ...(window.M2F_VER || {})}; P.visibilidad ??= {};
const verDe = (x, t) => [x.ver, P.visibilidad[t], VBASE[t]].find(v => VER[v]) || 'oculto', VER_L = {actores: () => P.actores, objetos: () => P.objetos, tablas: () => P.tablas, laminas: () => P.imagenes, escenas: () => P.imagenes, diario: () => P.diario};
const botVer = (x, t, i) => { const v = verDe(x, t); return `<button class="ojo ${v}" data-ojo="${t}:${i}" title="Jugadores: ${VER[v].toLowerCase()}${x.ver ? '' : ', como el resto'}" aria-label="Lo que ven los jugadores: ${VER[v].toLowerCase()}" aria-haspopup="menu">${ico(VER_ICO[v])}</button>`; };
function menuVer(b, x, t, hecho) { const lim = VER_TIPOS.find(q => q[0] === t)[2], gen = P.visibilidad[t] || VBASE[t], pon = (v) => () => { if (v) x.ver = v; else delete x.ver; sucio(); hecho(); };
  menu(b, [[x.ver ? 'undo-2' : 'check', `Como el resto (${VER[gen].toLowerCase()})`, pon(null)], '-', ...Object.entries(VER).filter(([v]) => v !== 'limitado' || lim).map(([v, n]) => [x.ver === v ? 'check' : VER_ICO[v], v === 'limitado' ? 'Limitado: nombre e imagen' : n + ' a los jugadores', pon(v)])]); }
document.addEventListener('click', (ev) => { const b = ev.target.closest('[data-ojo]'); if (!b) return; ev.preventDefault(); ev.stopPropagation(); const [t, i] = b.dataset.ojo.split(':'), x = VER_L[t]()[+i], q = `[data-ojo="${t}:${i}"]`; menuVer(b, x, t, () => { document.querySelectorAll(q).forEach(y => { y.outerHTML = botVer(x, t, i); }); document.querySelector(q)?.focus(); }); }, true);
const repintaOjos = () => document.querySelectorAll('[data-ojo]').forEach(b => { const [t, i] = b.dataset.ojo.split(':'), x = VER_L[t]()[+i]; if (x) b.outerHTML = botVer(x, t, i); });
const cabLista = (cl, hue, l) => $(`<div class="cabl" style="--hue:${hue}px"><span class="hue"></span><span class="fil ${cl}">${l.map(([t, d]) => `<span class="${d ? 'd' : ''}">${t}</span>`).join('')}</span></div>`);
// ---------- el PDF al lado: la página de la que ha salido lo que se está mirando, con el punto señalado
const PDFOK = SERV && !!window.M2F_PDF, og = document.getElementById('orig'), ORG = {n: 0, m: null, t: '', nombre: '', de: null, el: null, cerca: true, auto: true};
try { ORG.auto = localStorage.getItem('m2f-origen') !== '0'; } catch (_) {}
// pinta en `c` (.oh > .ol > img) la página `n` y, encima, dónde está `texto`; `cerca` amplía hasta que la columna del texto llena el ancho
async function hoja(c, n, texto, cerca) {
  const vez = c._vez = (c._vez || 0) + 1, ol = c.querySelector('.ol'), im = ol.querySelector('img'), pid = encodeURIComponent(window.M2F_PROYECTO); let r = null;
  c.classList.add('carga');
  if (texto) try { r = await (await fetch(`/api/donde/${pid}/${n}?t=${encodeURIComponent(texto.slice(0, 2500))}`)).json(); } catch (_) {}
  if (c._vez !== vez) return null;
  if (!r || !Array.isArray(r.zonas)) r = {pag: n, zonas: []};
  const u = `/api/pagina/${pid}/${r.pag}?ancho=1600`;
  if (im.getAttribute('src') !== u) { const ok = await new Promise(f => { im.onload = () => f(true); im.onerror = () => f(false); im.src = u; }); if (c._vez !== vez) return null; r.rota = !ok; }
  im.alt = `Página ${r.pag} del PDF`; ol.querySelectorAll('.oz').forEach(z => z.remove()); c.classList.remove('carga');
  const z = r.zonas, x0 = Math.min(...z.map(q => q[0])), an = Math.max(...z.map(q => q[0] + q[2])) - x0, W = c.clientWidth;
  ol.style.width = z.length && cerca ? Math.round(Math.max(W, Math.min(1500, 2.6 * W, .92 * W / Math.max(an, .05)))) + 'px' : '';
  z.forEach(q => { const i = document.createElement('i'); i.className = 'oz'; i.style.cssText = `left:${q[0] * 100}%;top:${q[1] * 100}%;width:${q[2] * 100}%;height:${q[3] * 100}%`; ol.appendChild(i); });
  if (z.length) c.scrollTo(x0 * ol.offsetWidth - (W - an * ol.offsetWidth) / 2, Math.min(...z.map(q => q[1])) * ol.offsetHeight - c.clientHeight * .18); else c.scrollTo(0, 0);
  return r;
}
async function pintaOrigen() { const N = P.paginas_pdf || 9999, m = ORG.m == null ? ORG.n : (ORG.m = Math.max(1, Math.min(N, ORG.m))), suya = ORG.m == null || ORG.m === ORG.hallada;
  const r = await hoja(og.querySelector('.oh'), m, suya ? ORG.t : '', ORG.cerca); if (!r) return;
  if (ORG.m == null) ORG.hallada = r.pag; ORG.m = r.pag;
  og.querySelector('.ob b').textContent = `Página ${r.pag}${P.paginas_pdf ? ' de ' + P.paginas_pdf : ''}`; og.querySelector('[data-o="-1"]').disabled = r.pag <= 1; og.querySelector('[data-o="1"]').disabled = r.pag >= N;
  const z = og.querySelector('[data-o=zoom]'); z.setAttribute('aria-pressed', ORG.cerca); z.disabled = !r.zonas.length;
  og.querySelector('.on').innerHTML = r.rota ? 'No se ha podido cargar la página.' : (ORG.nombre ? `<b>${e(ORG.nombre)}</b>` : '') + (!suya && ORG.nombre ? ` <button class="mudo" data-o="vuelve">volver a la pág. ${ORG.hallada}</button>` : suya && ORG.t && !r.zonas.length ? (ORG.nombre ? ': ' : '') + 'no se ha localizado el texto exacto; está en esta página o junto a ella.' : ''); }
function origen(n, texto, nombre, de, el) { if (!PDFOK || !n) return; Object.assign(ORG, {n: +n, m: null, t: texto || '', nombre: nombre || '', de, hallada: +n});
  document.querySelectorAll('.enorig').forEach(x => x.classList.remove('enorig')); ORG.el = el || null; if (el) el.classList.add('enorig');
  og.hidden = false; document.body.classList.add('conorig'); pintaOrigen(); }
function cierraOrigen() { const dentro = og.contains(document.activeElement); og.hidden = true; document.body.classList.remove('conorig'); document.querySelectorAll('.enorig').forEach(x => x.classList.remove('enorig')); ORG.el = null; ORG.auto = false; try { localStorage.setItem('m2f-origen', 0); } catch (_) {} if (dentro && ORG.de?.isConnected) ORG.de.focus(); }
const sinHtml = (t) => String(t ?? '').replace(/<[^>]+>/g, ' ');
// → [página, texto del PDF, nombre] de la ficha, el objeto, la tabla o el tesoro de una fila
function origenDe(f) { if (!f) return null; const i = +f.dataset.i;
  if (f.matches('.actor')) { const a = P.actores[i]; return a && [a.datos.pag, a.datos.ficha || a.frase || (a.datos.descripcion || []).join(' '), a.datos.nombre]; }
  if (f.matches('.obj')) { const o = P.objetos[i]; return o && [o.pag, o.frase, o.doc?.name]; }
  if (f.matches('.tbl')) { const t = P.tablas[i]; return t && [t.pag, (t.filas || []).slice(0, 4).map(x => sinHtml(x.texto)).join(' '), t.nombre]; }
  if (f.matches('.tes')) { const t = P.tesoros[i]; return t && [t.pag, t.frase, t.seccion]; } return null; }
const CON_ORIGEN = 'details.actor,details.obj,details.tbl,details.tes';
if (og) { og.onclick = (ev) => { const o = ev.target.closest('[data-o]')?.dataset.o; if (!o) return; if (o === 'x') return cierraOrigen(); if (o === 'zoom') ORG.cerca = !ORG.cerca; else if (o === 'vuelve') ORG.m = null; else ORG.m += +o; pintaOrigen(); };
  og.onkeydown = (ev) => { if (ev.key === 'Escape') { ev.stopPropagation(); cierraOrigen(); } }; }
document.addEventListener('click', (ev) => { const b = ev.target.closest('[data-verp]'); if (!b) return; ev.preventDefault(); ev.stopPropagation(); const f = b.closest(CON_ORIGEN), o = origenDe(f), n = +b.dataset.verp;
  ORG.auto = true; try { localStorage.setItem('m2f-origen', 1); } catch (_) {} origen(n, o && +o[0] === n ? o[1] : '', o ? o[2] : '', b, f); }, true);
// al desplegar una fila (o al ponerse a editarla) el panel la sigue; se abre solo si cabe al lado (y no se ha cerrado antes)
const sigueOrigen = (f, de) => { if (!PDFOK || !f || !f.open || f === ORG.el && !og.hidden) return; const o = origenDe(f); if (o && o[0] && (!og.hidden || ORG.auto && innerWidth >= 1280)) origen(o[0], o[1], o[2], de, f); };
document.addEventListener('click', (ev) => { const s = ev.target.closest('summary'), f = s?.parentElement; if (f?.matches(CON_ORIGEN) && !ev.target.closest('input,button,select,a,label')) setTimeout(() => sigueOrigen(f, s), 0); });
document.addEventListener('focusin', (ev) => { if (!og.hidden) sigueOrigen(ev.target.closest?.(CON_ORIGEN), ev.target); });
const SALVA_EF = [['', 'sin salvación'], ['veneno', 'TS veneno o muerte'], ['paralisis', 'TS parálisis o petrificación'], ['varitas', 'TS varitas'], ['aliento', 'TS aliento'], ['conjuros', 'TS conjuros'], ['fue', 'FUE (Crónicas)'], ['des', 'DES (Crónicas)'], ['con', 'CON (Crónicas)'], ['int', 'INT (Crónicas)'], ['sab', 'SAB (Crónicas)'], ['car', 'CAR (Crónicas)']];
// «Mordisco (1d6 + veneno)»
const atqTxt = (x) => `${e(x[0])} (${e(x[1] || '—')}${(x[3] || []).map(f => ' + ' + e(((f.damage ? f.damage + ' ' : '') + (f.label || f.type || 'efecto')).toLowerCase())).join('')})`;
// ---------- deshacer y rehacer en las listas (fichas, objetos, tablas y tesoros); el diario lleva su propia historia
const HL = {actores: ['actor', 'PNJ y criaturas'], objetos: ['obj', 'Objetos'], tablas: ['tbl', 'Tablas'], tesoros: ['tes', 'Tesoros']};
const fotoH = (antes) => Object.fromEntries(Object.keys(HL).map(k => { const s = JSON.stringify(P[k] || []); return [k, antes && antes[k] === s ? antes[k] : s]; }));
const H = {pila: [], fut: [], ult: fotoH(), t: null, tecla: 0};
document.addEventListener('input', (ev) => { if (/^(?:text|number|search|)$/.test(ev.target.type || '') || ev.target.tagName === 'TEXTAREA') H.tecla = Date.now(); }, true);
// abrir una tarjeta o cambiar de pestaña rellena valores por defecto sin que nadie haya tocado nada: que no cuenten como un cambio
const asientaH = () => setTimeout(() => { if (!H.t) H.ult = fotoH(H.ult); }, 0);
document.addEventListener('toggle', asientaH, true);
const enDiario = () => !!tabs.dia && tabs.dia[1].classList.contains('on');
function botonesH() { const d = g$('b-des'), r = g$('b-reh'); let hay = H.pila.length || H.t, fut = H.fut.length; try { if (enDiario()) { hay = D_.hist.length || _dT; fut = D_.fut.length; } } catch (_) {} d.disabled = !hay; r.disabled = !fut; }
function anotaH() { clearTimeout(H.t); H.t = null; const n = fotoH(H.ult); if (Object.keys(HL).some(k => n[k] !== H.ult[k])) { H.pila.push(H.ult); if (H.pila.length > 40) H.pila.shift(); H.ult = n; H.fut = []; } botonesH(); }
function volverH(de, a, dicho) { if (H.t) anotaH(); if (!de.length) return; const n = de.pop(), cambia = Object.keys(HL).filter(k => n[k] !== H.ult[k]); a.push(H.ult); H.ult = n;
  cambia.forEach(k => { P[k] = JSON.parse(n[k]); }); if (cambia.includes('objetos') && !cambia.includes('tesoros')) cambia.push('tesoros');      // los tesoros listan los objetos
  const y = scrollY; cambia.forEach(k => repintaLista(HL[k][0])); const vista = cambia.find(k => LISTAS[HL[k][0]].t.classList.contains('on')) || cambia[0];
  if (vista && !LISTAS[HL[vista][0]].t.classList.contains('on')) tabs[LISTAS[HL[vista][0]].id][0].click(); else scrollTo(0, y);
  H.ult = fotoH(n); sucio(); clearTimeout(H.t); H.t = null; botonesH(); aviso(`${dicho} un cambio en ${HL[vista][1]}.`, 2500); }
// las cuatro listas de tarjetas: repintarlas dejando abiertas las que lo estaban, y mover una tarjeta
const LISTAS = {};
function repintaLista(k, abrir) { const L = LISTAS[k]; if (!pintada(L.id)) return; const l = L.l(), sel = `details.${k}`;
  const ab = abrir || new Set(); if (!abrir) L.t.querySelectorAll(sel + '[open]').forEach(x => ab.add(x.dataset.i)); L.rep();
  L.t.querySelectorAll(sel).forEach(x => { if (abrir ? abrir.has(l[+x.dataset.i]) : ab.has(x.dataset.i)) x.open = true; }); }
document.addEventListener('click', (ev) => { const b = ev.target.closest('[data-mv]'), f = b?.closest('details[data-i]'), k = f && Object.keys(LISTAS).find(c => f.classList.contains(c)); if (!k) return;
  const L = LISTAS[k], l = L.l(), i = +f.dataset.i, d = +b.dataset.mv; let v = d < 0 ? f.previousElementSibling : f.nextElementSibling;
  while (v && (!v.matches(`details.${k}`) || v.style.display === 'none')) v = d < 0 ? v.previousElementSibling : v.nextElementSibling;      // salta las que el filtro esconde
  if (!v) return aviso(d < 0 ? 'Ya es la primera.' : 'Ya es la última.', 2500);
  const abiertas = new Set([...L.t.querySelectorAll(`details.${k}[open]`)].map(x => l[+x.dataset.i])), x = l[i]; l.splice(i, 1); l.splice(+v.dataset.i, 0, x);
  repintaLista(k, abiertas); sucio(); const nuevo = [...L.t.querySelectorAll(`details.${k}`)].find(e2 => l[+e2.dataset.i] === x); nuevo?.querySelector(`[data-mv="${d}"]`)?.focus(); nuevo?.scrollIntoView({block: 'nearest'}); });
// los registros empiezan por mayúscula, como al extraer: se corrige al salir del campo
const mayus = (t) => { if (/^\s*(?:[mp][opec]|pp|px|pg|dg|ca|n\/a)\.?\s*$/i.test(t)) return t; const m = /^((?:<[^>]+>|[\s«"'“‘(\[¡¿*•·–—-])*)([a-záéíóúüñ])(?!\d)/.exec(t); return m ? t.slice(0, m[1].length) + m[2].toUpperCase() + t.slice(m[1].length + 1) : t; };
document.addEventListener('change', (ev) => { const x = ev.target; if (!x.matches?.('[data-may],[data-k="datos.nombre"],[data-k="doc.name"],[data-k="nombre"],[data-k="seccion"]')) return;
  const v = mayus(x.value); if (v !== x.value) { x.value = v; x.dispatchEvent(new Event('input', {bubbles: true})); } }, true);
function resumenActor(a) {
  const d = a.datos, b = a._bestiario || {}, de = (j) => usaBest(a, j) ? `<small title="Se usa la ficha del bestiario">${e(b[j].nombre)}</small>` : '';
  return `<span class="fil f-act"><span><b>${e(d.nombre)}</b> ${d.numero ? '× ' + e(d.numero) : ''}<small>${a.revisada ? '<span class="ok" title="Comprobada con el PDF">' + ico('check') + '</span> ' : ''}${e(a.carpeta === 'PNJ' ? 'PNJ' : 'Criatura')}, ${a.sin_ficha ? 'sin ficha en el módulo' + (a.oficio ? ` (${e(a.oficio)})` : '') : a.citada ? 'citada en el texto; se usa la del sistema' : a.en_sistema ? 'en el sistema como ' + e(a.en_sistema.name) : '<span class="ok">nueva</span>'}</small></span>
    <span class="d">${e(d.dg)}${d.dg_bonus ? (d.dg_bonus > 0 ? '+' : '') + e(d.dg_bonus) : ''}</span><span class="d">${e(d.pg)}</span>
    <span><span class="cla">${e(efectivo(a, 'aventuras', 'ca'))} [${e(efectivo(a, 'aventuras', 'ca_asc'))}]</span><small>${e(efectivo(a, 'aventuras', 'ts_clase') || '')} ${e(efectivo(a, 'aventuras', 'ts_nivel') ?? '')}</small>${de('aventuras')}</span>
    <span><span class="cro">${e(efectivo(a, 'cronicas', 'ca'))}</span><small>${efectivo(a, 'cronicas', 'ts_cat') === 'M' ? 'Mentales' : 'Físicas'}</small>${de('cronicas')}</span>
    <span class="d">${e(d.px)}${d.px_estimado ? '<small title="No venían en el PDF: son una estimación">estimados</small>' : ''}</span><span class="cel">${botPag(d.pag)}${botVer(a, 'actores', P.actores.indexOf(a))}</span></span>`;
}
ta.appendChild($(`<datalist id="al-av"><option>Legal</option><option>Neutral</option><option>Caótico</option></datalist>`));
const barra = $(`<div class="barra"><input type="text" placeholder="Buscar por nombre…" class="fbus" aria-label="Buscar por nombre"><select class="ffil" aria-label="Qué fichas se ven"><option value="">todas</option><option value="nueva">nuevas frente al sistema</option>
  <option value="sistema">en el sistema</option><option value="bcr">en el bestiario de Crónicas</option><option value="pnj">PNJ</option><option value="cri">criaturas</option><option value="exc">excluidas</option><option value="sinret">sin retrato</option><option value="sinrev">sin comprobar</option><option value="cita">sin ficha en el módulo</option></select>
  <button class="p pri" data-a="coteja"><i class="i i-list-checks" aria-hidden="true"></i> Comprobar con el PDF</button><button class="p" data-a="nueva"><i class="i i-plus" aria-hidden="true"></i> Ficha nueva</button>${SERV ? `<button class="p" data-a="tokens">${ico('users')} Hacer los tokens</button>` : ''}<button class="p" data-a="abre">Abrir todas</button><button class="p" data-a="cierra">Cerrar todas</button><span class="fcuenta ficha"></span></div>`);
ta.appendChild(barra);
const filtrarActores = () => { const q = barra.querySelector('.fbus').value.trim().toLowerCase(), f = barra.querySelector('.ffil').value; let n = 0;
  ta.querySelectorAll('details.actor').forEach(el => { const a = P.actores[+el.dataset.i];
    const ok = (!q || a.datos.nombre.toLowerCase().includes(q)) && (!f || (f === 'nueva' && !a.en_sistema) || (f === 'sistema' && a.en_sistema) || (f === 'bcr' && (a._bestiario || {}).cronicas)
      || (f === 'pnj' && a.carpeta === 'PNJ') || (f === 'cri' && a.carpeta !== 'PNJ') || (f === 'exc' && a.incluir === false) || (f === 'sinret' && !a.retrato) || (f === 'cita' && (a.citada || a.sin_ficha)) || (f === 'sinrev' && !a.revisada && a.incluir !== false));
    el.style.display = ok ? '' : 'none'; n += ok; });
  barra.querySelector('.fcuenta').textContent = `${n} de ${P.actores.length}`; };
barra.querySelector('.fbus').oninput = filtrarActores; barra.querySelector('.ffil').onchange = filtrarActores;
barra.querySelector('[data-a=abre]').onclick = () => ta.querySelectorAll('details.actor').forEach(x => { if (x.style.display !== 'none') x.open = true; });
barra.querySelector('[data-a=coteja]').onclick = () => cotejar();
if (SERV) barra.querySelector('[data-a=tokens]').onclick = generarTokens;
barra.querySelector('[data-a=nueva]').onclick = () => { P.actores.push({incluir: true, carpeta: 'PNJ', notas_html: '', equipo: [], conjuros: [], datos: {nombre: 'Ficha nueva', numero: '', ca: 9, ca_asc: 10, dg: 1, caras: 8, dg_bonus: 0, pg: 4, mov: 9, mov_texto: '9 m', ataques: [], ba: 0, ts_clase: 'Guerrero', ts_nivel: 1, ts_cat: 'F', ts_texto: 'G1', moral: 7, tesoro: '', alineamiento: 'Neutral', px: 5, px_estimado: true, inteligencia: '', tamano: '', conjuros: '', especial: '', equipo: '', caracteristicas: {}, ficha: '', pnj: true, pag: null, descripcion: []}});
  barra.querySelector('.fbus').value = barra.querySelector('.ffil').value = ''; repintarActores(); tabs.act[0].querySelector('small').textContent = P.actores.length; const f = ta.querySelector('details.actor:last-of-type'); f.open = true; sucio(); const n = f.querySelector('[data-k="datos.nombre"]'); n.focus(); n.select(); };
// de una en una: la página del PDF a un lado y los datos leídos al otro
function cotejar() {
  const todas = P.actores.filter(a => a.incluir !== false), quedan = () => todas.filter(a => !a.revisada && a.incluir !== false), vistas = [];
  if (!quedan().length) { aviso('Ya están todas comprobadas. Se vuelve a empezar desde la primera.', 5000); todas.forEach(a => { a.revisada = false; }); }
  let a = quedan()[0]; if (!a) return;
  const n = document.createElement('dialog'), conPdf = window.M2F_PROYECTO && window.M2F_PDF, tocadas = new Set(); n.className = 'cotejo'; n.setAttribute('aria-label', 'Comprobar las fichas con el PDF');
  const cam = (t, k, tipo = 'number', cl = '') => `<label class="${cl}">${t}<input type="${tipo}" data-k="${k}"></label>`;
  function ve() { const d = a.datos, hechas = todas.length - quedan().length; tocadas.add(a);
    n.innerHTML = `<div class="cj-d"><div class="cj-c"><b>${hechas} de ${todas.length}</b><div class="cj-b"><i style="width:${hechas / todas.length * 100}%"></i></div><button class="mudo" data-x="cerrar" aria-label="Cerrar">${ico('x')}</button></div>
      <h2>${e(d.nombre)}</h2><div class="campos">${cam('Nombre', 'datos.nombre', 'text', 'an')}${cam('Cuántos hay', 'datos.numero', 'text')}<label>Carpeta<select data-k="carpeta"><option>PNJ</option><option>Criaturas</option></select></label>${cam('DG', 'datos.dg')}${cam('Bonif. DG', 'datos.dg_bonus')}${cam('PG', 'datos.pg')}${cam('CA', 'datos.ca')}${cam('CA ascendente', 'datos.ca_asc')}${cam('Movimiento (m)', 'datos.mov')}${cam('Moral', 'datos.moral')}${cam('PX', 'datos.px')}${cam('Tesoro', 'datos.tesoro', 'text', 'an')}</div>
      <p class="cj-a"><b>Ataques</b> ${(d.ataques || []).map(atqTxt).join('; ') || 'ninguno'}</p><details open><summary>Lo que se ha leído</summary><p class="cj-t">${e(d.ficha || a.frase || (d.descripcion || []).join(' '))}</p></details>
      <div class="cj-p"><button class="pri" data-x="bien" title="Ctrl+Intro">${ico('check')} Está bien, siguiente</button><button data-x="luego">${ico('arrow-right')} Luego</button><button data-x="fuera">${ico('ban')} No incluir</button>${vistas.length ? `<button class="mudo" data-x="antes">${ico('arrow-left')} Anterior</button>` : ''}</div></div>
      ${conPdf && d.pag ? `<div class="cj-h oh"><div class="ol"><img alt=""></div></div>` : ''}`;
    if (conPdf && d.pag) hoja(n.querySelector('.cj-h'), d.pag, d.ficha || a.frase || '', false);
    enlazar(n, a); n.querySelector('.pri').focus({preventScroll: true}); }
  function pasa(marca) { vistas.push(a); marca?.(); sucio(); const l = todas.filter(x => !x.revisada && x.incluir !== false), i = todas.indexOf(a), s = l.find(x => todas.indexOf(x) > i) || l.find(x => x !== a) || l[0]; if (!s) { n.close(); return aviso('Todas las fichas están comprobadas.', 5000); } a = s; ve(); }
  n.addEventListener('input', sucio); n.onclick = (ev) => { const x = ev.target.closest('[data-x]')?.dataset.x; if (x === 'cerrar') n.close(); else if (x === 'bien') pasa(() => { a.revisada = true; }); else if (x === 'luego') pasa(); else if (x === 'fuera') pasa(() => { a.incluir = false; }); else if (x === 'antes') { a = vistas.pop(); a.incluir = true; a.revisada = false; ve(); } };
  n.onkeydown = (ev) => { if ((ev.ctrlKey || ev.metaKey) && ev.key === 'Enter') { ev.preventDefault(); pasa(() => { a.revisada = true; }); } };
  n.onclose = () => { n.remove(); tocadas.forEach(x => { const f = ta.querySelector(`details.actor[data-i="${P.actores.indexOf(x)}"]`); if (!f) return; f.querySelectorAll('[data-k]').forEach(el => { const v = el.dataset.k.split('.').reduce((o, k) => o?.[k], x); if (el.type === 'checkbox') el.checked = !!v; else if (v !== undefined && v !== null) el.value = v; }); const c = f.querySelector('.inc'); c.checked = x.incluir !== false; f.classList.toggle('off', !c.checked); f.dispatchEvent(new Event('change')); }); filtrarActores(); };
  document.body.appendChild(n); ve(); n.showModal();
}
barra.querySelector('[data-a=cierra]').onclick = () => ta.querySelectorAll('details.actor').forEach(x => x.open = false);
ta.appendChild(cabLista('f-act', 104, [['Nombre'], ['DG', 1], ['PG', 1], ['CA y salvación, Aventuras'], ['CA y salvación, Crónicas'], ['PX', 1], ['Página']]));
function pintarActores() { P.actores.forEach((a, i) => {
  const d = a.datos;
  const f = $(`<details class="actor" data-i="${i}"><summary>
    <input type="checkbox" class="inc" aria-label="Incluir en Foundry" title="Incluir en Foundry" onclick="event.stopPropagation()"> <span class="mr">${miniRetrato(a)}</span> <span class="res"></span></summary>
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
    <div class="campos"><label>Retrato / token<button class="p retsel" type="button"><i class="i i-image" aria-hidden="true"></i> Elegir el retrato y hacer el token</button></label>
    ${a.en_sistema ? `<label class="chk" style="grid-column:span 3"><span><input type="checkbox" data-k="usar_sistema"> en el módulo de ${NJ[ORIGEN]}, enlazar la ficha del sistema («${e(a.en_sistema.name)}») en vez de crear una</span></label>` : ''}</div>
    <div class="dbot"><button class="p" data-mv="-1" aria-label="Subir en la lista" title="Subir en la lista"><i class="i i-arrow-up" aria-hidden="true"></i></button><button class="p" data-mv="1" aria-label="Bajar en la lista" title="Bajar en la lista"><i class="i i-arrow-down" aria-hidden="true"></i></button><button class="p" data-a="dupf"><i class="i i-copy" aria-hidden="true"></i> Duplicar</button><button class="p" data-a="borraf"><i class="i i-trash-2" aria-hidden="true"></i> Quitar</button></div>
    ${fragmento(a, (d.ficha || '').replace(/^Citada en la pág\. \d+: /, '') || a.frase || (d.descripcion || []).join(' '), d.pag)}</details>`);
  f.querySelector('[data-a=dupf]').onclick = () => { const c = JSON.parse(JSON.stringify(a)); c.datos.nombre += ' (copia)'; delete c.revisada; P.actores.splice(i + 1, 0, c); repintaLista('actor', new Set([c])); sucio(); };
  f.querySelector('[data-a=borraf]').onclick = () => { const ab = new Set([...ta.querySelectorAll('details.actor[open]')].map(x => P.actores[+x.dataset.i])); quitarDe(P.actores, i, d.nombre, () => repintaLista('actor', ab)); };
  const res = f.querySelector('.res'), pinta = () => { res.innerHTML = resumenActor(a); };
  // los paneles se crean al abrir la ficha (hay módulos con muchas)
  f.addEventListener('toggle', () => { if (f.open && !f._paneles) { f._paneles = ['aventuras', 'cronicas'].map(j => panelSistema(a, j)); f.querySelector('.dos').append(...f._paneles); } });
  f.addEventListener('input', () => { pinta(); (f._paneles || []).forEach(p => p._ph()); }); f.addEventListener('change', () => { pinta(); (f._paneles || []).forEach(p => p._ph()); });
  enlazar(f, a); incluir(a, f); pinta();
  const atq = f.querySelector('.ataques');
  // cada ataque: nombre, daño y, debajo, sus efectos añadidos (veneno, parálisis…): x[3] = [{label, damage, type, save, onSave, effect}]
  const pintar = (foco) => { atq.innerHTML = ''; d.ataques.forEach((x, j) => { const fila = $(`<div class="ataque"><input type="text" value="${e(x[0])}" aria-label="Nombre del ataque" data-may><input type="text" value="${e(x[1])}" style="width:110px" aria-label="Daño"><button class="p" data-a="sube" aria-label="Subir el ataque" title="Subir" ${j ? '' : 'disabled'}><i class="i i-arrow-up" aria-hidden="true"></i></button><button class="p" data-a="baja" aria-label="Bajar el ataque" title="Bajar" ${j < d.ataques.length - 1 ? '' : 'disabled'}><i class="i i-arrow-down" aria-hidden="true"></i></button><button class="p" data-a="dupa" aria-label="Duplicar el ataque" title="Duplicar"><i class="i i-copy" aria-hidden="true"></i></button><button class="p" data-a="ef" title="Veneno, parálisis, daño de fuego… que se suma al ataque">${ico('plus')} Efecto</button><button class="p" data-a="quita" aria-label="Quitar el ataque"><i class="i i-x" aria-hidden="true"></i></button></div>`);
    const [n, dm] = fila.querySelectorAll('input'); n.oninput = () => x[0] = n.value; dm.oninput = () => x[1] = dm.value; fila.querySelector('[data-a=quita]').onclick = () => { d.ataques.splice(j, 1); pintar(); pinta(); sucio(); };
    const tras = (o, b) => { pintar(); pinta(); sucio(); const q = atq.querySelectorAll('.ataque')[o]?.querySelector(`[data-a=${b}]`); (q && !q.disabled ? q : atq.querySelectorAll('.ataque')[o]?.querySelector('input'))?.focus(); };
    fila.querySelector('[data-a=sube]').onclick = () => { [d.ataques[j - 1], d.ataques[j]] = [d.ataques[j], d.ataques[j - 1]]; tras(j - 1, 'sube'); };
    fila.querySelector('[data-a=baja]').onclick = () => { [d.ataques[j + 1], d.ataques[j]] = [d.ataques[j], d.ataques[j + 1]]; tras(j + 1, 'baja'); };
    fila.querySelector('[data-a=dupa]').onclick = () => { d.ataques.splice(j + 1, 0, JSON.parse(JSON.stringify(x))); tras(j + 1, 'dupa'); };
    fila.querySelector('[data-a=ef]').onclick = () => { while (x.length < 3) x.push(''); (x[3] = x[3] || []).push({label: '', damage: '', type: '', save: '', onSave: '', effect: ''}); pintar([j, x[3].length - 1]); pinta(); sucio(); }; atq.appendChild(fila);
    (x[3] || []).forEach((ef, k) => { const fe = $(`<div class="efecto"><input type="text" data-c="label" value="${e(ef.label)}" placeholder="Veneno" aria-label="Nombre del efecto" data-may><input type="text" data-c="damage" value="${e(ef.damage)}" placeholder="daño: 1d6" aria-label="Daño extra"><input type="text" data-c="type" value="${e(ef.type)}" placeholder="tipo" aria-label="Tipo de daño">
      <select data-c="save" aria-label="Salvación">${SALVA_EF.map(([v, t]) => `<option value="${v}"${v === (ef.save || '') ? ' selected' : ''}>${t}</option>`).join('')}</select><select data-c="onSave" aria-label="Si se supera la salvación"><option value="negates">la niega</option><option value="half"${ef.onSave === 'half' ? ' selected' : ''}>mitad de daño</option></select>
      <button class="p" aria-label="Quitar el efecto"><i class="i i-x" aria-hidden="true"></i></button><input type="text" data-c="effect" value="${e(ef.effect)}" placeholder="Qué ocurre: paralizada 2d4 asaltos…" aria-label="Qué ocurre"></div>`);
      const on = fe.querySelector('[data-c=onSave]'), ve = () => { on.disabled = !ef.save; }; ve();
      fe.querySelectorAll('[data-c]').forEach(c => { const f2 = () => { ef[c.dataset.c] = c.value; if (c.dataset.c === 'save') { ef.onSave = ef.save ? on.value : ''; ve(); } }; c.oninput = f2; c.onchange = f2; });
      fe.querySelector('button').onclick = () => { x[3].splice(k, 1); if (!x[3].length) x.length = 3; pintar(); pinta(); sucio(); }; atq.appendChild(fe);
      if (foco && foco[0] === j && foco[1] === k) fe.querySelector('input').focus(); }); }); };
  pintar(); f.querySelector('[data-a=add]').onclick = () => { d.ataques.push(['Ataque', '1d6', '']); pintar(); sucio(); };
  const cj = f.querySelector('.conj'); const pc = () => { cj.innerHTML = (a.conjuros || []).map((c, j) => `<span class="tag ${c.uuid_ref ? 's' : 'n'}">${e(c.nombre)} <a href="#" data-j="${j}">${ico('x')}</a></span>`).join(' ') || '<small>—</small>';
    cj.querySelectorAll('a').forEach(x => x.onclick = (ev) => { ev.preventDefault(); a.conjuros.splice(+x.dataset.j, 1); pc(); sucio(); }); }; pc();
  f.querySelector('.retsel').onclick = () => elegirRetrato(a, () => { f.querySelector('.mr').innerHTML = miniRetrato(a); sucio(); });
  ta.appendChild(f);
});
  filtrarActores(); }
alAbrir('act', pintarActores);
const repintarActores = () => { if (!pintada('act')) return; const abiertas = new Set([...ta.querySelectorAll('details.actor[open]')].map(x => x.dataset.i)); ta.querySelectorAll('details.actor').forEach(x => x.remove()); pintarActores(); ta.querySelectorAll('details.actor').forEach(x => { if (abiertas.has(x.dataset.i)) x.open = true; }); };

// ---------- utilidades de listas con tarjetas
function barraLista(t, opciones, onFiltro, botones) {
  const b = $(`<div class="barra"><input type="text" class="fbus" placeholder="Buscar…" aria-label="Buscar"><select class="ffil" aria-label="Qué se ve"><option value="">todos</option>${opciones.map(([v, n]) => `<option value="${v}">${n}</option>`).join('')}</select>
    ${botones.map(([id, n]) => `<button class="p" data-b="${id}">${ico('plus')} ${n}</button>`).join('')}<button class="p" data-b="abre">Abrir todos</button><button class="p" data-b="cierra">Cerrar todos</button><span class="fcuenta ficha"></span></div>`);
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
  v = v.replace(/^\s*·\s*/, '').replace(/ · /g, ', ').trim();
  return `<span class="fil f-obj"><span>${OBJ_ICO[t] || ''} <b>${e(o.doc.name)}</b> ${(s.quantity || 1) > 1 ? '× ' + e(s.quantity) : ''}<small>${o.uuid_ref ? 'del compendio' : '<span class="ok">nuevo</span>'}</small></span><span>${OBJ_TIPOS[t] || t}</span><span>${e(v)}${s.weight ? `<small>${e(s.weight)} kg</small>` : ''}</span><span class="d">${s.cost ? Number(s.cost).toLocaleString('es') + ' mo' : ''}</span><span class="cel">${botPag(o.pag)}${botVer(o, 'objetos', P.objetos.indexOf(o))}</span></span>`; }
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
  const f = $(`<details class="card obj" data-i="${i}"><summary><input type="checkbox" class="inc" aria-label="Incluir en Foundry" title="Incluir en Foundry" onclick="event.stopPropagation()"> <span class="res"></span></summary>
    <div class="campos"><b class="sub">Común</b><label style="grid-column:span 2">Nombre<input type="text" data-k="doc.name"></label>
      <label>Tipo<select class="otipo">${Object.entries(OBJ_TIPOS).map(([v, n]) => `<option value="${v}" ${v === o.doc.type ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
      <label>Carpeta<input type="text" data-k="carpeta" list="dl-carp" placeholder="(según el tipo)"></label>
      <label>Cantidad<input type="number" data-k="doc.system.quantity" min="0"></label><label>Coste (mo)<input type="number" data-k="doc.system.cost" step="0.01"></label>
      <label>Peso (kg)<input type="number" data-k="doc.system.weight" step="0.1"></label><label>Icono<input type="text" data-k="doc.img" placeholder="icons/…"></label></div>
    <div class="campos tipo"><b class="sub">${OBJ_TIPOS[o.doc.type] || ''}</b>${camposTipo(o)}</div>
    <label style="font-size:13px">Descripción (HTML)<textarea rows="4" data-k="doc.system.description"></textarea></label>
    <div class="dbot" style="margin-top:4px"><button class="p" data-mv="-1" aria-label="Subir en la lista" title="Subir en la lista"><i class="i i-arrow-up" aria-hidden="true"></i></button><button class="p" data-mv="1" aria-label="Bajar en la lista" title="Bajar en la lista"><i class="i i-arrow-down" aria-hidden="true"></i></button><button class="p" data-a="dup"><i class="i i-copy" aria-hidden="true"></i> Duplicar</button><button class="p" data-a="borra"><i class="i i-trash-2" aria-hidden="true"></i> Quitar</button></div>
    ${o.uuid_ref ? `<p class="ficha">Basado en el compendio del sistema (${e(o.uuid_ref.split('.').slice(-3, -2)[0] || '')}): los cambios de aquí se guardan en el objeto del módulo.</p>` : ''}
    ${fragmento(o, (o.frase || '').slice(0, 400), o.pag)}</details>`);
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
  [['nuevo', 'Objeto nuevo']]);
barraObj.querySelector('[data-b=nuevo]').onclick = () => { P.objetos.unshift({incluir: true, clave: 'nuevo-' + Date.now(), doc: {name: 'Objeto nuevo', type: 'equipment', system: {}}, uuid_ref: null, pag: null, frase: '', puntos: 3});
  pintarObjetos(); to.querySelector('details.obj').open = true; sucio(); };
to.appendChild($(`<datalist id="dl-carp">${CARPETAS.map(c => `<option>${c}</option>`).join('')}</datalist>`));
to.appendChild($(`<datalist id="dl-conj">${[...new Set(P.actores.flatMap(a => (a.conjuros || []).map(c => c.nombre)))].map(c => `<option>${e(c)}</option>`).join('')}</datalist>`));
to.appendChild(cabLista('f-obj', 38, [['Nombre'], ['Tipo'], ['Efecto'], ['Precio', 1], ['Página']])); const listaObj = $('<div></div>'); to.appendChild(listaObj);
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
  const f = $(`<details class="card tbl" data-i="${i}"><summary><input type="checkbox" class="inc" aria-label="Incluir en Foundry" title="Incluir en Foundry" onclick="event.stopPropagation()"> <span class="fil f-tab"><b class="tn"></b><span class="td"></span><span><span class="tag cob"></span></span><span class="nf"></span><span class="tp"></span></span></summary>
    <div class="campos"><label style="grid-column:span 3">Nombre<input type="text" data-k="nombre"></label><label>Dado / fórmula<input type="text" data-k="dado" placeholder="1d20"></label>
      <label style="grid-column:span 2">Descripción<input type="text" data-k="descripcion"></label></div>
    <table class="filas"><thead><tr><th>Desde</th><th>Hasta</th><th>Resultado</th><th>Enlace</th><th><span class="oculto">Acciones</span></th></tr></thead><tbody></tbody></table>
    <div class="dbot"><button class="p" data-a="add">+ Resultado</button><button class="p" data-a="renum" title="Rangos seguidos desde el mínimo del dado, uno por resultado">1, 2, 3… renumerar</button>
      <button class="p" data-a="tira"><i class="i i-dices" aria-hidden="true"></i> Probar tirada</button><button class="p" data-mv="-1" aria-label="Subir en la lista" title="Subir en la lista"><i class="i i-arrow-up" aria-hidden="true"></i></button><button class="p" data-mv="1" aria-label="Bajar en la lista" title="Bajar en la lista"><i class="i i-arrow-down" aria-hidden="true"></i></button><button class="p" data-a="dup"><i class="i i-copy" aria-hidden="true"></i> Duplicar</button><button class="p" data-a="borra"><i class="i i-trash-2" aria-hidden="true"></i> Quitar</button><span class="tirada"></span></div>${fragmento(t, t.frase, t.pag)}</details>`);
  const tb = f.querySelector('tbody');
  const pinta = () => { f.querySelector('.tn').textContent = t.nombre; f.querySelector('.td').textContent = t.dado; f.querySelector('.nf').textContent = `${t.filas.length} ${t.filas.length === 1 ? 'resultado' : 'resultados'}`; f.querySelector('.tp').innerHTML = `<span class="cel">${botPag(t.pag)}${botVer(t, 'tablas', P.tablas.indexOf(t))}</span>`;
    const c = cobertura(t), cb = f.querySelector('.cob'); cb.textContent = c.txt; cb.className = 'tag cob ' + (c.ok ? 'ver' : 'amb'); };
  const filas = () => { tb.innerHTML = ''; t.filas.forEach((r, j) => {
    const tr = $(`<tr><td><input type="number" value="${r.rango[0]}" class="mini"></td><td><input type="number" value="${r.rango[1]}" class="mini"></td>
      <td><textarea rows="1" data-may>${e(r.texto)}</textarea></td><td><select>${opcVinculo(r.vinculo)}</select></td>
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
    el.style.display = ok ? '' : 'none'; n += ok; }); cnt.textContent = `${n} de ${P.tablas.length}`; }, [['nueva', 'Tabla nueva']]);
barraTab.querySelector('[data-b=nueva]').onclick = () => { P.tablas.unshift({incluir: true, nombre: 'Tabla nueva', dado: '1d6', filas: [1, 2, 3, 4, 5, 6].map(v => ({rango: [v, v], texto: ''})), pag: null, grupo: null});
  pintarTablas(); tt.querySelector('details.tbl').open = true; sucio(); };
tt.appendChild(cabLista('f-tab', 38, [['Nombre'], ['Dado'], ['Rangos'], ['Resultados'], ['Página']])); const listaTab = $('<div></div>'); tt.appendChild(listaTab);
function pintarTablas() { listaTab.innerHTML = ''; P.tablas.forEach((t, i) => listaTab.appendChild(tarjetaTabla(t, i))); tabs.tab[0].querySelector('small').textContent = `${P.tablas.length}`; barraTab._filtrar(); }
alAbrir('tab', pintarTablas);

// ---------- tesoros
const ts = pestana('tes', 'Tesoros', (P.tesoros || []).length); P.tesoros ??= [];
const MONEDAS = [['platino', 'mpt', 5], ['oro', 'mo', 1], ['electro', 'me', 0.5], ['plata', 'mp', 0.1], ['cobre', 'mc', 0.01]];
const TIPO_VAL = {gema: 'gema', joya: 'joya', arte: 'obra de arte', objeto: 'objeto', magico: 'objeto mágico'};
const OTRAS_MON = {dinar: 1, corona: 1, ducado: 1, florin: 1, 'florín': 1, dirham: .1, 'dírham': .1, real: .1};
function valorTesoro(t) { let v = 0; Object.entries(OTRAS_MON).forEach(([k, r]) => { const c = (t.monedas || {})[k]; if (c) v += mediaDados(String(c).split('+')[0]) * r; }); MONEDAS.forEach(([k, , r]) => { const c = (t.monedas || {})[k]; if (c !== undefined && c !== '') v += mediaDados(String(c).split('+')[0]) * r; });
  (t.objetos || []).forEach(o => v += num(o.valor_unidad) * num(o.cantidad || 1)); return Math.round(v * 100) / 100; }
function tarjetaTesoro(t, i) {
  t.monedas ??= {}; t.objetos ??= []; t.notas ??= []; t.magicos ??= [];
  const f = $(`<details class="card tes" data-i="${i}"><summary><input type="checkbox" class="inc" aria-label="Incluir en Foundry" title="Incluir en Foundry" onclick="event.stopPropagation()"> <span class="fil f-tes"><span><b class="tn"></b><small class="to"></small></span><span class="tr"></span><span class="d tv"></span><span class="tp"></span></span></summary>
    <div class="campos"><label style="grid-column:span 3">Dónde<input type="text" data-k="seccion"></label><label>Página<input type="number" data-k="pag"></label></div>
    <div class="campos"><b class="sub">Monedas (número o dados: 2d20, 3d6x10)</b>${MONEDAS.map(([k, ab]) => `<label>${k} (${ab})<input type="text" data-m="${k}"></label>`).join('')}</div>
    <b style="font-size:13px">Objetos de valor</b><table class="filas"><thead><tr><th>Cant.</th><th>Qué</th><th>Valor c/u (mo)</th><th>Tipo</th><th><span class="oculto">Acciones</span></th></tr></thead><tbody></tbody></table>
    <button class="p" data-a="add">+ Objeto de valor</button>
    <div style="margin-top:6px"><b style="font-size:13px">Objetos mágicos del tesoro</b> <span class="mag"></span> <select class="addmag"><option value="">+ añadir…</option>${P.objetos.map(o => `<option value="${e(o.clave)}">${e(o.doc.name)}</option>`).join('')}</select></div>
    <label style="font-size:13px">Notas (una por línea: «30% de posibilidades de…»)<textarea rows="2" class="notas"></textarea></label>
    <div class="dbot"><button class="p" data-mv="-1" aria-label="Subir en la lista" title="Subir en la lista"><i class="i i-arrow-up" aria-hidden="true"></i></button><button class="p" data-mv="1" aria-label="Bajar en la lista" title="Bajar en la lista"><i class="i i-arrow-down" aria-hidden="true"></i></button><button class="p" data-a="dup"><i class="i i-copy" aria-hidden="true"></i> Duplicar</button><button class="p" data-a="borra"><i class="i i-trash-2" aria-hidden="true"></i> Quitar</button></div>
    ${fragmento(t, t.frase, t.pag)}</details>`);
  const pinta = () => { f.querySelector('.tn').textContent = t.seccion || 'Tesoro'; t.valor_mo = valorTesoro(t);
    f.querySelector('.tv').textContent = `${t.valor_mo.toLocaleString('es')} mo`; f.querySelector('.tp').innerHTML = botPag(t.pag); f.querySelector('.to').textContent = /recompensa|ofrece|pagar[áa]|paga\b/i.test(t.frase || '') ? 'parece un pago, no un hallazgo' : t.origen === 'ficha' ? 'lo que lleva encima' : '';
    f.querySelector('.tr').textContent = [Object.entries(t.monedas).filter(([, v]) => v !== '' && v !== 0).map(([k, v]) => `${v} ${(MONEDAS.find(m => m[0] === k) || [, k])[1]}`).join(', '),
      t.objetos.map(o => o.cantidad === 1 ? o.que : `${o.cantidad} × ${o.que}`).join(', '), t.magicos.length ? `${t.magicos.length} ${t.magicos.length === 1 ? 'objeto mágico' : 'objetos mágicos'}` : ''].filter(Boolean).join(', '); };
  f.querySelectorAll('[data-m]').forEach(x => { const k = x.dataset.m; if (t.monedas[k] !== undefined) x.value = t.monedas[k];
    x.oninput = () => { const v = x.value.trim(); if (!v) delete t.monedas[k]; else t.monedas[k] = /^\d+$/.test(v) ? +v : v; pinta(); }; });
  const tb = f.querySelector('tbody');
  const filas = () => { tb.innerHTML = ''; t.objetos.forEach((o, j) => { const tr = $(`<tr><td><input type="number" class="mini" value="${o.cantidad ?? 1}"></td><td><input type="text" value="${e(o.que)}" data-may aria-label="Qué"></td>
      <td><input type="number" class="mini" style="width:90px!important" value="${o.valor_unidad ?? ''}"></td><td><select>${Object.entries(TIPO_VAL).map(([v, n]) => `<option value="${v}" ${v === o.tipo ? 'selected' : ''}>${n}</option>`).join('')}</select></td><td style="white-space:nowrap"><button class="p" data-x="sube" ${j ? '' : 'disabled'} aria-label="Subir"><i class="i i-arrow-up" aria-hidden="true"></i></button><button class="p" data-x="baja" ${j < t.objetos.length - 1 ? '' : 'disabled'} aria-label="Bajar"><i class="i i-arrow-down" aria-hidden="true"></i></button><button class="p" data-x="dup" aria-label="Duplicar"><i class="i i-copy" aria-hidden="true"></i></button><button class="p" data-x="borra" aria-label="Quitar"><i class="i i-x" aria-hidden="true"></i></button></td></tr>`);
    const [c, q, v] = tr.querySelectorAll('input'), s = tr.querySelector('select');
    c.oninput = () => { o.cantidad = +c.value || 1; pinta(); }; q.oninput = () => o.que = q.value; v.oninput = () => { o.valor_unidad = v.value === '' ? null : +v.value; o.valor = num(o.valor_unidad) * num(o.cantidad); o.unidad = 'mo'; pinta(); };
    s.onchange = () => o.tipo = s.value;
    tr.querySelectorAll('[data-x]').forEach(x => x.onclick = () => { const k = x.dataset.x, a = k === 'sube' ? j - 1 : j + 1;
      if (k === 'borra') t.objetos.splice(j, 1); else if (k === 'dup') t.objetos.splice(a, 0, JSON.parse(JSON.stringify(o))); else [t.objetos[a], t.objetos[j]] = [t.objetos[j], t.objetos[a]];
      filas(); pinta(); sucio(); if (k !== 'borra') { const b = tb.rows[a]?.querySelector(`[data-x=${k}]`); (b && !b.disabled ? b : tb.rows[a]?.querySelector('input'))?.focus(); } });
    tb.appendChild(tr); }); };
  const mag = () => { const c = f.querySelector('.mag'); c.innerHTML = t.magicos.map((k, j) => { const o = P.objetos.find(x => x.clave === k); return `<span class="tag s">${e(o ? o.doc.name : k)} <a href="#" data-j="${j}">${ico('x')}</a></span>`; }).join(' ') || '<small>—</small>';
    c.querySelectorAll('a').forEach(a => a.onclick = (ev) => { ev.preventDefault(); t.magicos.splice(+a.dataset.j, 1); mag(); pinta(); sucio(); }); };
  f.querySelector('.addmag').onchange = (ev) => { if (ev.target.value && !t.magicos.includes(ev.target.value)) t.magicos.push(ev.target.value); ev.target.value = ''; mag(); pinta(); };
  const nt = f.querySelector('.notas'); nt.value = t.notas.join('\n'); nt.oninput = () => t.notas = nt.value.split('\n').map(x => x.trim()).filter(Boolean);
  enlazar(f, t); incluir(t, f); filas(); mag(); pinta(); f.addEventListener('input', pinta);
  const acc = {add: () => { t.objetos.push({cantidad: 1, que: 'Gema', valor_unidad: 100, valor: 100, unidad: 'mo', tipo: 'gema'}); filas(); },
    dup: () => { const c = JSON.parse(JSON.stringify(t)); c.seccion += ' (copia)'; P.tesoros.splice(i + 1, 0, c); pintarTesoros(); },
    borra: () => { quitarDe(P.tesoros, i, t.seccion || 'Tesoro', pintarTesoros); return false; }};
  f.querySelectorAll('[data-a]').forEach(b => b.onclick = () => { if (acc[b.dataset.a]() !== false) { pinta(); sucio(); } });
  return f;
}
const barraTes = barraLista(ts, [['texto', 'del texto'], ['ficha', 'de las fichas'], ['exc', 'excluidos']], (q, fl, cnt) => { let n = 0, v = 0;
  ts.querySelectorAll('details.tes').forEach(el => { const t = P.tesoros[+el.dataset.i];
    const ok = (!q || (t.seccion + ' ' + (t.frase || '')).toLowerCase().includes(q)) && (!fl || t.origen === fl || (fl === 'exc' && t.incluir === false));
    el.style.display = ok ? '' : 'none'; n += ok; if (ok && t.incluir !== false) v += valorTesoro(t); }); cnt.textContent = `${n} de ${P.tesoros.length} · ≈ ${Math.round(v).toLocaleString('es')} mo`; }, [['nuevo', 'Tesoro nuevo']]);
barraTes.querySelector('[data-b=nuevo]').onclick = () => { P.tesoros.unshift({seccion: 'Tesoro nuevo', pag: null, frase: '', monedas: {}, objetos: [], notas: [], magicos: [], valor_mo: 0, origen: 'editor', incluir: true});
  pintarTesoros(); ts.querySelector('details.tes').open = true; sucio(); };
ts.appendChild(cabLista('f-tes', 38, [['Dónde'], ['Qué hay'], ['Valor', 1], ['Página']])); const listaTes = $('<div></div>'); ts.appendChild(listaTes);
function pintarTesoros() { listaTes.innerHTML = ''; P.tesoros.forEach((t, i) => listaTes.appendChild(tarjetaTesoro(t, i))); tabs.tes[0].querySelector('small').textContent = `${P.tesoros.length}`; barraTes._filtrar(); }
alAbrir('tes', pintarTesoros);
Object.assign(LISTAS, {actor: {id: 'act', t: ta, l: () => P.actores, rep: () => { ta.querySelectorAll('details.actor').forEach(x => x.remove()); pintarActores(); }}, obj: {id: 'obj', t: to, l: () => P.objetos, rep: pintarObjetos},
  tbl: {id: 'tab', t: tt, l: () => P.tablas, rep: pintarTablas}, tes: {id: 'tes', t: ts, l: () => P.tesoros, rep: pintarTesoros}});
g$('b-des').onclick = () => enDiario() ? volverDia(D_.hist, D_.fut) : volverH(H.pila, H.fut, 'Deshecho'); g$('b-reh').onclick = () => enDiario() ? volverDia(D_.fut, D_.hist) : volverH(H.fut, H.pila, 'Rehecho');
nav.addEventListener('click', () => { asientaH(); setTimeout(botonesH, 0); });

__ED_JS__
// ---------- construir para Aventuras o Crónicas
const sp = document.getElementById('para'); sp.value = P.construir_para || P.juego || 'aventuras';
const etiqConstruir = () => { const c = P.crear || 'modulo', dos = sp.value === 'ambos';
  document.getElementById('bconstruir').innerHTML = ico(c === 'mundo' ? 'globe' : 'hammer') + ' ' + (c === 'mundo' ? (dos ? 'Crear los dos mundos' : 'Crear mundo') : c === 'ambos' ? 'Construir módulo y mundo' : (dos ? 'Construir los dos módulos' : 'Construir módulo')); };
sp.onchange = () => { P.construir_para = sp.value; etiqConstruir(); sucio();
  aviso({cronicas: 'Se construirá para Crónicas de la Marca', aventuras: 'Se construirá para Aventuras en la Marca del Este', ambos: 'Se construirá un módulo para cada reglamento'}[sp.value] + (sp.value !== 'ambos' && sp.value !== ORIGEN ? ' (convirtiendo las fichas con el apéndice)' : ''), 4000); };
etiqConstruir();
// ---------- cambios sin guardar, Ctrl+S
let SUCIO = false;
// al teclear, un paso de deshacer por pausa; un botón, un paso
function sucio(v = true) { SUCIO = v; if (v) { clearTimeout(H.t); H.t = setTimeout(anotaH, Date.now() - H.tecla < 80 ? 500 : 0); botonesH(); } const s = document.getElementById('est'); s.classList.toggle('sucio', v); s.textContent = v ? 'Cambios sin guardar' : sucio.t ? 'Guardado a las ' + sucio.t : ''; }
document.addEventListener('input', (ev) => { if (ev.target.closest('main,header')) sucio(); });
document.addEventListener('change', (ev) => { if (ev.target.closest('main,header')) sucio(); });
window.addEventListener('beforeunload', (ev) => { if (SUCIO) { ev.preventDefault(); ev.returnValue = ''; } });
window.addEventListener('keydown', (ev) => {
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 's') { ev.preventDefault(); guardar(); }
  if (ev.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName) && !document.activeElement.isContentEditable) {
    const b = document.querySelector('.tab.on .fbus, .tab.on #d-busca'); if (b && !document.querySelector('.modal.on,dialog[open]')) { ev.preventDefault(); b.focus(); } }
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'k') { ev.preventDefault(); paleta(); }
  // deshacer en las listas: dentro de un campo manda el deshacer del propio campo, y en el diario, el suyo
  if ((ev.ctrlKey || ev.metaKey) && /^[zy]$/i.test(ev.key) && !enDiario() && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName) && !document.activeElement.isContentEditable && !document.querySelector('.modal.on,dialog[open]')) {
    ev.preventDefault(); (ev.key.toLowerCase() === 'y' || ev.shiftKey) ? volverH(H.fut, H.pila, 'Rehecho') : volverH(H.pila, H.fut, 'Deshecho'); }
  if (ev.altKey && /^[1-9]$/.test(ev.key)) { const bs = document.querySelectorAll('nav button'); const b = bs[+ev.key - 1]; if (b) { ev.preventDefault(); b.click(); } }
});

alAbrir('img', pintarImagenes);
// qué se crea: módulo, mundo o los dos
(() => { const c = g$('crear'); c.value = P.crear || 'modulo'; c.onchange = () => { P.crear = c.value; sucio(); etiqConstruir(); aviso({modulo: 'Se creará el módulo', mundo: 'Se creará un mundo de Foundry con la aventura cargada', ambos: 'Se crearán el módulo y un mundo'}[c.value]); }; })();
let pintarPortada = () => {};
// resumen: presentación, lo que conviene revisar y fichas en cada reglamento
(() => {
  r.innerHTML = `${P.codex ? `<p class="ficha">Del <a href="${e(web(P.codex.url))}" target="_blank" rel="noopener">Códex de la Marca</a>: <b>${e(P.codex.titulo)}</b>. Se ha convertido «${e(P.codex.pdf || '')}», descargado el ${e(P.codex.fecha || '')}.${(P.codex.otros || []).length ? ` Los otros PDF del paquete están en la carpeta «extras» del proyecto: ${P.codex.otros.map(e).join(', ')}.` : ''}</p>` : ''}
    ${SERV ? '' : '<p class="avisos">Has abierto el editor como archivo. «Guardar» descarga un proyecto.json: ponlo en la carpeta del proyecto, en lugar del anterior, y ejecuta <code>python3 marca2foundry.py construir &lt;carpeta&gt;</code>.</p>'}
    <div class="res2"><div><h3>Presentación</h3><div class="prs"><div><div id="pp"></div><div class="pp-b"><button class="p" id="pp-elegir">${ico('image')} Elegir</button> <button class="p" id="pp-auto" title="La del Códex o la primera página del PDF">Automática</button></div></div>
      <div id="pp-c"><label>Descripción<textarea id="pp-desc" rows="8" placeholder="Si la dejas vacía se usa ${P.codex ? 'el resumen del Códex' : 'el primer párrafo largo de la aventura'}."></textarea></label></div></div>
      <label class="k-l"><input type="checkbox" id="pp-esc"> Crear una escena con la portada<small>En un mundo es la que se abre al empezar.</small></label>
      <h3>Lo que ven los jugadores</h3><p class="ficha">Se aplica a todo lo de cada tipo. Para cambiar un solo elemento, usa el ojo de su fila.</p><div id="pver"></div><div id="fr" tabindex="0" role="region" aria-label="Cómo lo ven los jugadores"></div></div><div><h3>Por revisar</h3><ul class="revision"></ul><div id="p-copias" hidden><h3>Copias anteriores</h3><p class="ficha">El proyecto se guarda aparte cada vez que empiezas a cambiarlo. Puedes volver a como estaba.</p><button id="b-copias">${ico('history')} Ver las copias</button></div><h3>Teclas</h3><p class="ficha"><kbd>Ctrl</kbd> <kbd>K</kbd> busca en toda la aventura. <kbd>Ctrl</kbd> <kbd>S</kbd> guarda. <kbd>/</kbd> filtra la lista abierta. <kbd>Alt</kbd> <kbd>1</kbd> a <kbd>8</kbd> cambia de parte. Los cambios sin guardar se conservan en el navegador.</p></div></div>
    ${(P.avisos || []).length ? `<h3>Avisos de la extracción</h3><ul class="avisos">${P.avisos.map(a => `<li><b>${e(a.etapa)}</b>: ${e(a.mensaje)}</li>`).join('')}</ul>` : ''}`;
  const li = g$('l-id'); li.hidden = false; g$('pp-c').appendChild(li);
  const pinta = () => { g$('pp').style.backgroundImage = P.portada ? `url("assets/${P.portada}")` : SERV ? `url("/api/portada/${encodeURIComponent(window.M2F_PROYECTO)}")` : (P.galeria && P.galeria[0] ? `url("assets/${P.galeria[0].min}")` : 'none'); };
  const d = g$('pp-desc'); d.value = P.descripcion || ''; d.oninput = () => { P.descripcion = d.value; };
  const pe = g$('pp-esc'); pe.checked = P.escena_portada !== false; pe.onchange = () => { P.escena_portada = pe.checked; sucio(); };
  listaVer(g$('pver'), P.visibilidad, VBASE, (k, v) => { if (v) P.visibilidad[k] = v; else delete P.visibilidad[k]; sucio(); repintaOjos(); });
  g$('pp-elegir').onclick = () => { const f = {datos: {nombre: 'la portada'}, retrato: P.portada}; elegirRetrato(f, () => { P.portada = f.retrato || null; pinta(); sucio(); }, true); };
  g$('pp-auto').onclick = async () => { if (!P.portada) return; P.portada = null; sucio(); if (SERV) { await guardar(true); } pinta(); };
  pintarPortada = pinta; pinta();
})();
const ir = (tab, filtro = '') => { tabs[tab][0].click(); const t = tabs[tab][1], sel = t.querySelector('.ffil'), b = t.querySelector('.fbus'); if (b) b.value = ''; if (sel) { sel.value = filtro; sel.dispatchEvent(new Event('change', {bubbles: false})); } window.scrollTo(0, 0); };
function repasar() {
  const act = P.actores.filter(a => a.incluir !== false), mapas = P.imagenes.filter(x => x.tipo === 'mapa' && x.incluir !== false), tes = P.tesoros.filter(t => t.incluir !== false);
  const dudosos = mapas.reduce((n, x) => n + (x.zonas || []).filter(z => z.dudosa && !z.manual).length, 0);
  const items = [[P.tablas.filter(t => t.incluir !== false && !cobertura(t).ok).length, 'tablas con huecos o resultados repetidos', () => ir('tab', 'mal')], [mapas.filter(x => !(x.cuadricula && x.cuadricula.detectada)).length, 'mapas sin cuadrícula', () => ir('esc')],
    [mapas.filter(x => !(x.zonas || []).length).length, 'mapas sin pines', () => ir('esc')], [dudosos, 'pines en una posición dudosa', () => ir('esc')], [act.filter(a => !a.revisada && !a.citada && !a.sin_ficha).length, 'fichas sin comprobar con el PDF', () => { ir('act'); setTimeout(() => barra.querySelector('[data-a=coteja]').click(), 60); }], [act.filter(a => a.sin_ficha || a.citada).length, 'criaturas o personajes sin ficha en el módulo', () => ir('act', 'cita')], [act.filter(a => !a.retrato).length, 'fichas sin retrato', () => ir('act', 'sinret')],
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
  P.imagenes.filter(x => x.tipo === 'mapa').forEach((x, i) => l.push({i: 'map', t: x.nombre, c: 'escena', f: () => editarMapa(x)}));
  P.diario.forEach((p, i) => l.push({i: 'scroll-text', t: p.nombre, x: p.bloques.map(b => b.texto || plano(b.html)).join(' '), c: 'diario', f: (q) => irAPagina(i, q ? (j => j < 0 ? undefined : j)(p.bloques.findIndex(b => llano(b.texto || plano(b.html)).includes(q))) : undefined)}));
  l.forEach(o => { o.lt = llano(o.t); o.lx = llano(o.x || ''); }); return l;
}
function paleta() {
  if (document.querySelector('dialog[open]')) return; const l = indice(), d = document.createElement('dialog'); d.className = 'pal'; d.setAttribute('aria-label', 'Buscar en la aventura');
  d.innerHTML = '<input type="text" placeholder="Busca una ficha, un objeto, una página o cualquier texto del diario" aria-label="Buscar"><ul></ul>'; document.body.appendChild(d);
  const inp = d.firstChild, ul = d.lastChild; let res = [], k = 0;
  const marca = (t, q) => { const p = llano(t).indexOf(q); return p < 0 || !q || llano(t).length !== t.length ? e(t) : e(t.slice(0, p)) + '<mark>' + e(t.slice(p, p + q.length)) + '</mark>' + e(t.slice(p + q.length)); };
  const pinta = () => { const q = llano(inp.value.trim()); res = !q ? l.slice(0, 10) : l.map(o => [o, o.lt.startsWith(q) ? 0 : o.lt.includes(q) ? 1 : o.lx.includes(q) ? 2 : 9]).filter(x => x[1] < 9).sort((a, b) => a[1] - b[1]).slice(0, 40).map(x => x[0]); k = 0;
    ul.innerHTML = res.map((o, i) => { let trozo = ''; if (q && !o.lt.includes(q)) { const t = o.x.normalize('NFC'), p = o.lx.indexOf(q); trozo = `<small>…${marca(t.slice(Math.max(0, p - 45), p + 75), q)}…</small>`; } return `<li data-k="${i}" class="${i ? '' : 'on'}">${ico(o.i)}<span>${marca(o.t, q)}${trozo}</span><small>${e(o.c)}</small></li>`; }).join('') || '<li>No hay nada con ese texto.</li>'; };
  const el = (n) => { if (!res[n]) return; const q = llano(inp.value.trim()); d.close(); res[n].f(q); };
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
async function verCopias() {
  if (SUCIO && !await guardar(true)) return;
  copiasDe(window.M2F_PROYECTO, P.titulo, () => { try { localStorage.removeItem(CLAVE_BORRADOR); } catch (_) {} SUCIO = false; location.reload(); });
}
if (SERV) { g$('p-copias').hidden = false; g$('b-copias').onclick = verCopias; }
async function construir() {
  const b = g$('bconstruir'); if (b.disabled || !await guardar(true)) return; const id = encodeURIComponent(window.M2F_PROYECTO);
  const d = await ocupado(b, P.crear === 'mundo' ? 'Creando el mundo…' : 'Construyendo…', () => post('/api/construir/' + id)); etiqConstruir(); if (d.error) { aviso(d.error, 12000, {tipo: 'mal'}); return; }
  aviso(P.crear === 'mundo' ? 'Mundo creado.' : P.crear === 'ambos' ? 'Módulo y mundo listos.' : P.construir_para === 'ambos' ? 'Los dos módulos están listos.' : 'Módulo listo.', 15000, {tipo: 'bien', acciones: [...(d.avisos?.length ? [[d.avisos.length === 1 ? '1 aviso' : d.avisos.length + ' avisos', () => verAvisos(d.avisos)]] : []), ['Instalar en Foundry', () => instalarEn('/api/instalar/' + id)], ['Descargar .zip', () => location.href = '/api/descargar/' + id]]});
}
</script></html>"""


def _ico(t):
    return re.sub(r"__I:([a-z0-9-]+)__", r'<i class="i i-\1" aria-hidden="true"></i>', t)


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
    from .almacen import escribir
    escribir(ruta, pr, indent=1)
    return pr


def generar(carpeta, servidor_id=None):
    with open(os.path.join(carpeta, "proyecto.json"), encoding="utf-8") as f:
        pr = json.load(f)
    pr = asegurar_galeria(carpeta, pr)
    from .extraer import registros_con_mayuscula
    registros_con_mayuscula(pr)
    from .imagenes import reescalar
    for im in pr.get("imagenes") or []:
        try:
            reescalar(os.path.join(carpeta, "assets"), im)
        except Exception:  # noqa: BLE001  (una imagen dañada no impide abrir el editor)
            pass
    try:
        from .sistema import cargar_referencia
        from .cronicas import resumen_bestiarios
        resumen_bestiarios(pr, cargar_referencia())
    except Exception:  # noqa: BLE001  (sin referencia el editor funciona igual)
        pass
    from .sanear import proyecto as sanear
    datos = json.dumps(sanear(pr), ensure_ascii=False).replace("<", "\\u003c")      # ni «</script» ni «<!--» pueden cortar la página
    pagina = PLANTILLA.replace("__TITULO__", html.escape(pr["titulo"])).replace("__ED_CSS__", ed_imagenes.CSS + ed_mapas.CSS + ed_tokens.CSS + ed_unir.CSS + ed_diario.CSS).replace("__ED_HTML__", _ico(ed_mapas.HTML + ed_imagenes.HTML + ed_tokens.HTML + ed_unir.HTML)).replace("__ED_JS__", ed_imagenes.JS + ed_mapas.JS + ed_tokens.JS + ed_unir.JS + ed_diario.JS).replace("__TEMA__", JS_TEMA).replace("__BASE__", CSS).replace("__JS__", JS).replace("__DATOS__", datos)
    if servidor_id:
        pagina = pagina.replace("<script id=\"datos\"", f"<script>window.M2F_PROYECTO = {json.dumps(servidor_id)}; window.M2F_PDF = {json.dumps(bool(pdf_de(carpeta, pr)))}; window.M2F_VER = {json.dumps(ajustes().get('visibilidad') or {})}; window.M2F_BASE = '{marca(os.path.join(carpeta, 'proyecto.json'))}';</script><script id=\"datos\"", 1)
        return pagina
    ruta = os.path.join(carpeta, "revision.html")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(pagina)
    return ruta
