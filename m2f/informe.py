"""revision.html: editor del proyecto. Funciona abierto como archivo (descarga el proyecto.json corregido) y dentro de la
interfaz gráfica (guarda directamente y construye el módulo)."""
import html, json, os

PLANTILLA = r"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Revisión: __TITULO__</title>
<style>
:root{--r:#8a2a22;--f:#faf8f5;--b:#e2dcd3}
body{font:14px/1.45 system-ui,sans-serif;margin:0;color:#222;background:var(--f)}
header{position:sticky;top:0;background:var(--r);color:#fff;padding:8px 16px;display:flex;gap:12px;align-items:center;z-index:5;flex-wrap:wrap}
header h1{font-size:16px;margin:0;flex:1;min-width:160px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}header button{background:#fff;color:var(--r);border:0;border-radius:4px;padding:7px 12px;font-weight:600;cursor:pointer}
header button.sec{background:#ffffff22;color:#fff}header input{padding:4px 6px;border-radius:3px;border:0;min-width:140px;width:180px}
nav{display:flex;gap:4px;padding:8px 16px 0;max-width:1250px;margin:0 auto;flex-wrap:wrap}nav button{border:1px solid var(--b);border-bottom:0;background:#eee;padding:6px 12px;border-radius:6px 6px 0 0;cursor:pointer}
nav button.on{background:#fff;font-weight:600;color:var(--r)}
main{max-width:1250px;margin:0 auto;padding:0 16px 80px}.tab{display:none;background:#fff;border:1px solid var(--b);padding:12px}.tab.on{display:block}
table{border-collapse:collapse;width:100%;font-size:13px}td,th{border:1px solid var(--b);padding:4px 6px;vertical-align:top;text-align:left}th{background:#f1ebe3}
tr.off>td,.off{opacity:.45}input[type=text],input[type=number],select,textarea{box-sizing:border-box;border:1px solid #ccc;border-radius:3px;padding:2px 4px;font:inherit}
input[type=text],textarea{width:100%}input[type=number]{width:62px}.mini{width:48px!important}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px}
figure{margin:0;border:2px solid #ddd;padding:6px;border-radius:6px;background:#fff}figure.mapa{border-color:#2a6a22}
figure img{width:100%;height:150px;object-fit:contain;background:#eee;cursor:zoom-in}
.ficha{color:#666;font-size:12px}.avisos li{color:#8a4b00}.tag{display:inline-block;padding:0 6px;border-radius:8px;background:#eee;font-size:12px}.tag.n{background:#e3f1dd}.tag.s{background:#e7e3f4}
details summary{cursor:pointer}#zoom{position:fixed;inset:0;background:#000c;display:none;align-items:center;justify-content:center;z-index:9}#zoom img{max-width:95vw;max-height:95vh}
.campos{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:6px 12px;margin:8px 0}.campos label{display:flex;flex-direction:column;font-size:12px;color:#555}
.campos label input,.campos label select{width:100%}.ataque{display:flex;gap:6px;margin:3px 0}.ataque input:first-child{flex:1}
button.p{border:1px solid #ccc;background:#f6f6f6;border-radius:3px;cursor:pointer;padding:1px 7px}.retr{width:46px;height:46px;object-fit:cover;border-radius:50%;background:#eee;vertical-align:middle}
.bloques{font-size:12px;color:#555;max-height:260px;overflow:auto;border:1px solid var(--b);padding:4px;margin-top:4px}.bloques div{padding:1px 0}
details.actor{border-bottom:1px solid var(--b);padding:6px 0}.dos{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:6px 0}
@media (max-width:900px){.dos{grid-template-columns:1fr}.dia{grid-template-columns:1fr}}
fieldset.sis{border:1px solid var(--b);border-radius:6px;padding:4px 10px 8px;margin:0}fieldset.sis legend{font-weight:600;font-size:13px;padding:0 4px}
.sis-aventuras{background:#fbf8f2}.sis-aventuras legend{color:#8a2a22}.sis-cronicas{background:#f3f6fb}.sis-cronicas legend{color:#1f4e8c}
.sis .campos{grid-template-columns:repeat(auto-fill,minmax(130px,1fr))}.sis input::placeholder{color:#aaa}.best{font-size:12px;display:block;margin:4px 0}
.tag.av{background:#f6e7e4;color:#7a2a22}.tag.cr{background:#e1eaf7;color:#1f4e8c}.sub{grid-column:1/-1;font-size:12px;color:#555}.campos label.chk{flex-direction:row;align-items:center;justify-content:flex-start}
.barra{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-bottom:6px;position:sticky;top:52px;background:#fff;z-index:2;padding:4px 0}.barra .fbus{max-width:260px}
#bguardar.sucio::after{content:" •";color:#e67e22}
.modal{position:fixed;inset:0;background:#000b;display:none;z-index:8;align-items:stretch;justify-content:center;padding:2vh 2vw}.modal.on{display:flex}
.caja{background:#fff;border-radius:8px;display:flex;flex-direction:column;width:100%;max-width:1500px;overflow:hidden}.caja>h3{margin:0;padding:8px 12px;background:var(--r);color:#fff;font-size:15px;display:flex;gap:8px;align-items:center}
.caja>h3 span{flex:1}.caja>h3 button{background:#fff;color:var(--r);border:0;border-radius:4px;padding:4px 10px;font-weight:600;cursor:pointer}
.cuerpo{display:flex;flex:1;min-height:0}.lienzo{flex:1;overflow:auto;background:#333;position:relative}.lado{width:300px;overflow:auto;padding:8px 10px;border-left:1px solid var(--b);font-size:13px}
.lado h4{margin:10px 0 4px;font-size:13px;color:var(--r)}.lado label{display:flex;justify-content:space-between;align-items:center;gap:6px;margin:3px 0}.lado input[type=number]{width:80px}
.mapa-in{position:relative;margin:0 auto;user-select:none}.mapa-in img{width:100%;display:block;pointer-events:none}.rejilla{position:absolute;inset:0;pointer-events:none}
.pin{position:absolute;transform:translate(-50%,-50%);min-width:24px;height:24px;border-radius:12px;background:#c0392b;color:#fff;font:bold 13px/24px sans-serif;text-align:center;padding:0 4px;
 box-shadow:0 0 0 2px #fff,0 1px 4px #000;cursor:grab;touch-action:none}.pin.dud{background:#d68910}.pin.man{background:#1e8449}.pin.sel{box-shadow:0 0 0 3px #ff0,0 1px 6px #000}
.claves{display:flex;flex-wrap:wrap;gap:4px}.claves button{border:1px solid #bbb;background:#fafafa;border-radius:12px;padding:1px 8px;cursor:pointer;font-size:12px}
.claves button.ok{background:#e3f1dd;border-color:#8bc37a}.claves button.falta{background:#fde2e0;border-color:#e3928a}.claves button.act{outline:2px solid var(--r)}
.punto{position:absolute;width:10px;height:10px;margin:-5px 0 0 -5px;border-radius:50%;background:#0ff;box-shadow:0 0 0 2px #000;pointer-events:none}
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px;padding:10px;overflow:auto;flex:1;align-content:start}.gal figure{cursor:pointer;padding:4px}.gal figure img{height:110px;cursor:pointer}
.gal figure.sel{border-color:var(--r)}.gal small{display:block;text-align:center;color:#666}
.rec{position:absolute;border:2px solid #ff0;box-shadow:0 0 0 9999px #0008;cursor:move;touch-action:none;border-radius:50%}.rec i{position:absolute;right:-7px;bottom:-7px;width:14px;height:14px;background:#ff0;border-radius:3px;cursor:nwse-resize}
.mret{display:inline-block;width:46px;height:46px;border-radius:50%;background:#eee no-repeat;vertical-align:middle}
.dia{display:grid;grid-template-columns:270px 1fr;gap:12px;min-height:70vh}.pags{border-right:1px solid var(--b);padding-right:8px;max-height:80vh;overflow:auto;position:sticky;top:60px}
.pags ol{padding-left:26px;margin:6px 0}.pags li{cursor:pointer;padding:3px 4px;border-radius:4px;margin:1px 0}.pags li:hover{background:#f3eee8}.pags li.on{background:#f1ddd9;font-weight:600}
.pags li small{display:block;color:#888;font-weight:400}.dcab{position:sticky;top:52px;background:#fff;z-index:3;padding:6px 0;border-bottom:1px solid var(--b);margin-bottom:6px}
.dnom{font-size:18px!important;font-weight:600;margin-bottom:6px}.dbot{display:flex;flex-wrap:wrap;gap:4px}
.bq{display:grid;grid-template-columns:120px 1fr auto;gap:6px;padding:3px 0;border-bottom:1px dashed #eee;position:relative}.bq:hover{background:#fcfaf7}
.bqiz select{width:100%;font-size:12px}.bqde{opacity:.25;white-space:nowrap}.bq:hover .bqde{opacity:1}.bqde button{padding:0 5px}
.ed{outline:none;padding:3px 6px;border-radius:3px;min-height:1.4em}.ed:focus{background:#fff;box-shadow:0 0 0 1px #c9b8a6}.t-leer .ed{background:#f5efe3;border-left:4px solid #b08a50;font-style:italic}
.t-li .ed::before{content:"• ";color:#999}.ed.h{font-weight:700;color:var(--r)}.ed.h1{font-size:22px}.ed.h2{font-size:19px}.ed.h3{font-size:16px}.ed.h4{font-size:14px}
.t-ficha .bqc{background:#f4f4f8;padding:4px;border-radius:4px}.t-ficha textarea{font-style:italic;font-size:12px}.bqimg{max-width:100%;max-height:260px;display:block;margin-top:4px}
.menu{grid-column:1/-1;background:#f6f1ea;padding:4px;border-radius:4px;display:flex;gap:4px;flex-wrap:wrap;align-items:center;font-size:12px}
.vista{max-width:760px;font-family:Georgia,serif;font-size:15px;line-height:1.55}.vista img{max-width:100%}.vista blockquote{background:#f5efe3;border-left:4px solid #b08a50;margin:8px 0;padding:6px 12px;font-style:italic}
.vista h1,.vista h2,.vista h3,.vista h4{color:var(--r);font-family:system-ui,sans-serif}.vficha{background:#f4f4f8;padding:6px 10px;border-radius:4px;margin:6px 0;font-size:13px}
.vista table{width:auto;margin:6px 0}
#estado{position:fixed;bottom:12px;right:12px;background:#222;color:#fff;padding:8px 14px;border-radius:6px;display:none;z-index:10}
</style>
<header><h1>Revisión: <span id="t"></span></h1>
<label>Título <input id="titulo"></label><label>Id. <input id="idmod"></label>
<label>Módulo para <select id="para"><option value="aventuras">Aventuras</option><option value="cronicas">Crónicas</option><option value="ambos">Los dos reglamentos</option></select></label>
<button onclick="guardar()" id="bguardar">💾 Guardar proyecto.json</button><button class="sec" id="bconstruir" style="display:none" onclick="construir()">⚙ Construir módulo</button></header>
<nav id="nav"></nav><main id="cont"></main><div id="zoom" onclick="this.style.display='none'"><img></div><div id="estado"></div>
<div class="modal" id="mmapa"><div class="caja"><h3><span id="mm-t"></span><button id="mm-zm">−</button><button id="mm-zp">+</button><button id="mm-ok">Hecho</button></h3>
<div class="cuerpo"><div class="lienzo" id="mm-l"><div class="mapa-in" id="mm-in"><img id="mm-img"><div class="rejilla" id="mm-rej"></div></div></div>
<div class="lado"><h4>📍 Pines de zona</h4><p class="ficha" id="mm-ayuda">Arrastra un pin para moverlo. Pulsa una clave y luego el mapa para colocarla (o recolocarla). Verde: colocado a mano · naranja: dudoso · rojo: falta.</p>
<div class="claves" id="mm-claves"></div><label>Otra clave <input type="text" id="mm-nueva" style="width:80px"><button class="p" id="mm-add">colocar</button></label>
<label><span>Pin seleccionado: <b id="mm-sel">—</b></span><button class="p" id="mm-del">🗑 quitar</button></label>
<h4>▦ Cuadrícula</h4><label><span><input type="checkbox" id="mm-ver" checked> ver cuadrícula</span></label>
<label><span><input type="checkbox" id="mm-tiene"> el mapa tiene cuadrícula</span></label>
<label>Casilla (px del mapa)<input type="number" id="mm-c" step="0.1" min="4"></label>
<label>Desplazamiento X<input type="number" id="mm-ox" step="0.5"></label><label>Desplazamiento Y<input type="number" id="mm-oy" step="0.5"></label>
<label>Cada casilla mide<input type="number" id="mm-d" step="0.5" min="0"></label><label>Unidades<input type="text" id="mm-u" style="width:80px"></label>
<label>Opacidad en Foundry<input type="number" id="mm-op" step="0.1" min="0" max="1"></label>
<p class="ficha">📏 <b>Medir</b>: pulsa dos cruces de la cuadrícula del mapa que estén en la misma fila (o columna) y di cuántas casillas hay entre ellas.</p>
<label>Casillas entre los puntos<input type="number" id="mm-n" value="5" min="1"></label><button class="p" id="mm-medir">📏 Medir</button>
<p class="ficha">En Foundry la casilla medirá 100 px: el mapa se escala y se desplaza para que su cuadrícula coincida con la de la escena.</p></div></div></div></div>
<div class="modal" id="mret"><div class="caja"><h3><span id="mr-t"></span><button id="mr-sin">Sin retrato</button><button id="mr-no">Cancelar</button><button id="mr-ok">Usar</button></h3>
<div class="cuerpo"><div class="gal" id="mr-gal"></div><div class="lienzo" id="mr-l" style="flex:1.2;display:flex;align-items:center;justify-content:center">
<div style="position:relative;overflow:hidden" id="mr-in"><img id="mr-img" style="display:block;max-width:100%;max-height:80vh"><div class="rec" id="mr-rec"><i></i></div></div></div></div></div></div>
<script id="datos" type="application/json">__DATOS__</script>
<script>
const P = JSON.parse(document.getElementById('datos').textContent);
const SERV = window.location.protocol.startsWith('http') && window.M2F_PROYECTO !== undefined;
const e = (t) => String(t ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const $ = (h) => { const d = document.createElement('div'); d.innerHTML = h.trim(); return d.firstElementChild; };
const aviso = (t, ms = 2500) => { const s = document.getElementById('estado'); s.textContent = t; s.style.display = 'block'; clearTimeout(s._t); if (ms) s._t = setTimeout(() => s.style.display = 'none', ms); };
document.getElementById('t').textContent = P.titulo;
const ti = document.getElementById('titulo'); ti.value = P.titulo; ti.oninput = () => { P.titulo = ti.value; document.getElementById('t').textContent = ti.value; };
const im = document.getElementById('idmod'); im.value = P.id_modulo; im.oninput = () => P.id_modulo = im.value;
if (SERV) { document.getElementById('bguardar').textContent = '💾 Guardar'; document.getElementById('bconstruir').style.display = ''; }
const cont = document.getElementById('cont'), nav = document.getElementById('nav'); const tabs = {};
function pestana(id, titulo, n) {
  const b = $(`<button>${titulo}${n !== undefined ? ` <small>(${n})</small>` : ''}</button>`); const t = $(`<div class="tab"></div>`);
  b.onclick = () => { Object.values(tabs).forEach(([bb, tt]) => { bb.classList.remove('on'); tt.classList.remove('on'); }); b.classList.add('on'); t.classList.add('on'); };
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
const r = pestana('res', 'Resumen'); tabs.res[0].click();
r.innerHTML = `<p>Corrige lo que haga falta en cada pestaña y pulsa <b>${SERV ? 'Guardar' : 'Guardar proyecto.json'}</b>.${SERV ? ' Después, <b>Construir módulo</b>.' : ' Pon el archivo descargado en la carpeta del proyecto (sustituyendo el anterior) y ejecuta <code>python3 marca2foundry.py construir &lt;carpeta&gt;</code>.'}</p>
<ul><li>${P.actores.length} PNJ y criaturas (${P.actores.filter(a => !a.en_sistema).length} nuevos frente al sistema)</li><li>${P.objetos.length} objetos</li><li>${P.tablas.length} tablas aleatorias</li>
<li>${P.imagenes.length} imágenes (${P.imagenes.filter(i => i.tipo === 'mapa').length} mapas, ${P.imagenes.reduce((s, i) => s + (i.zonas || []).length, 0)} pines de zona)</li><li>${(P.tesoros || []).length} tesoros</li><li>${P.diario.length} páginas de diario</li></ul>
${(P.avisos || []).length ? '<h3>⚠ Avisos de la extracción</h3><ul class="avisos">' + P.avisos.map(a => `<li><b>${e(a.etapa)}</b>: ${e(a.mensaje)}</li>`).join('') + '</ul>' : ''}`;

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
    t.push(`<span class="tag ${j === 'cronicas' ? 'cr' : 'av'}" title="${NJ[j]}">${j === 'cronicas' ? 'CR' : 'AEM'} CA ${e(efectivo(a, j, 'ca'))}${j === 'aventuras' ? ' [' + e(efectivo(a, j, 'ca_asc')) + ']' : ''} · ${j === 'cronicas' ? (efectivo(a, j, 'ts_cat') === 'M' ? 'Mentales' : 'Físicas') : 'TS ' + e(efectivo(a, j, 'ts_clase') || '') + ' ' + e(efectivo(a, j, 'ts_nivel') ?? '')}${usaBest(a, j) ? ' · 📖 ' + e(b.nombre) : ''}</span>`); });
  return `<b>${e(d.nombre)}</b> ${d.numero ? '(' + e(d.numero) + ')' : ''} <span class="tag">${e(a.carpeta)}</span> ${a.en_sistema ? `<span class="tag s">en el sistema: ${e(a.en_sistema.name)}</span>` : '<span class="tag n">nueva</span>'}
    ${t.join(' ')} <small>DG ${d.dg} · PG ${d.pg} · PX ${d.px}${d.px_estimado ? '*' : ''} · pág. ${d.pag ?? ''}</small>`;
}
ta.appendChild($(`<datalist id="al-av"><option>Legal</option><option>Neutral</option><option>Caótico</option></datalist>`));
const barra = $(`<div class="barra"><input type="text" placeholder="🔍 buscar por nombre…" class="fbus"><select class="ffil"><option value="">todas</option><option value="nueva">nuevas frente al sistema</option>
  <option value="sistema">en el sistema</option><option value="bcr">en el bestiario de Crónicas</option><option value="pnj">PNJ</option><option value="cri">criaturas</option><option value="exc">excluidas</option><option value="sinret">sin retrato</option></select>
  <button class="p" data-a="abre">▾ abrir todas</button><button class="p" data-a="cierra">▸ cerrar todas</button><span class="fcuenta ficha"></span></div>`);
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
P.actores.forEach((a, i) => {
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
    <b style="font-size:12px">Ataques</b> <small class="ficha">(con el bestiario del otro reglamento se usan los suyos)</small><div class="ataques"></div><button class="p" data-a="add">+ ataque</button>
    <div style="margin-top:6px"><b style="font-size:12px">Conjuros</b> <span class="conj"></span></div>
    <label style="font-size:12px">Especial<textarea rows="2" data-k="datos.especial"></textarea></label>
    <div class="campos"><label>Retrato / token<button class="p retsel" type="button">🖼 Elegir retrato y recorte del token…</button></label>
    ${a.en_sistema ? `<label class="chk" style="grid-column:span 3"><span><input type="checkbox" data-k="usar_sistema"> en el módulo de ${NJ[ORIGEN]}, enlazar la ficha del sistema («${e(a.en_sistema.name)}») en vez de crear una</span></label>` : ''}</div>
    <div class="ficha">Texto del PDF: ${e(d.ficha)}</div></details>`);
  const res = f.querySelector('.res'), pinta = () => { res.innerHTML = resumenActor(a); };
  // los paneles se crean al abrir la ficha (hay módulos con muchas)
  f.addEventListener('toggle', () => { if (f.open && !f._paneles) { f._paneles = ['aventuras', 'cronicas'].map(j => panelSistema(a, j)); f.querySelector('.dos').append(...f._paneles); } });
  f.addEventListener('input', () => { pinta(); (f._paneles || []).forEach(p => p._ph()); }); f.addEventListener('change', () => { pinta(); (f._paneles || []).forEach(p => p._ph()); });
  enlazar(f, a); incluir(a, f); pinta();
  const atq = f.querySelector('.ataques');
  const pintar = () => { atq.innerHTML = ''; d.ataques.forEach((x, j) => { const fila = $(`<div class="ataque"><input type="text" value="${e(x[0])}"><input type="text" value="${e(x[1])}" style="width:110px"><button class="p">✕</button></div>`);
    const [n, dm] = fila.querySelectorAll('input'); n.oninput = () => x[0] = n.value; dm.oninput = () => x[1] = dm.value; fila.querySelector('button').onclick = () => { d.ataques.splice(j, 1); pintar(); sucio(); }; atq.appendChild(fila); }); };
  pintar(); f.querySelector('[data-a=add]').onclick = () => { d.ataques.push(['Ataque', '1d6', '']); pintar(); sucio(); };
  const cj = f.querySelector('.conj'); const pc = () => { cj.innerHTML = (a.conjuros || []).map((c, j) => `<span class="tag ${c.uuid_ref ? 's' : 'n'}">${e(c.nombre)} <a href="#" data-j="${j}">✕</a></span>`).join(' ') || '<small>—</small>';
    cj.querySelectorAll('a').forEach(x => x.onclick = (ev) => { ev.preventDefault(); a.conjuros.splice(+x.dataset.j, 1); pc(); sucio(); }); }; pc();
  f.querySelector('.retsel').onclick = () => elegirRetrato(a, () => { f.querySelector('.mr').innerHTML = miniRetrato(a); sucio(); });
  ta.appendChild(f);
});
filtrarActores();

// ---------- tablas genéricas (objetos, tablas, tesoros)
function lista(id, titulo, datos, cab, fila) {
  const t = pestana(id, titulo, datos.length);
  const tb = $(`<table><thead><tr><th>✓</th>${cab.map(c => `<th>${c}</th>`).join('')}</tr></thead><tbody></tbody></table>`);
  datos.forEach((x, i) => { const tr = $(`<table><tbody><tr><td><input type="checkbox" class="inc"></td>${fila(x, i)}</tr></tbody></table>`).querySelector('tr'); enlazar(tr, x); incluir(x, tr); tb.tBodies[0].appendChild(tr); });
  t.appendChild(tb); return t;
}
lista('obj', 'Objetos', P.objetos, ['Nombre', 'Tipo', 'Sistema', 'Frase del módulo', 'Pág.'], (o) => `<td><input type="text" data-k="doc.name"></td>
  <td><select data-k="doc.type"><option value="weapon">arma</option><option value="armor">armadura</option><option value="equipment">equipo</option><option value="consumable">consumible</option></select></td>
  <td>${o.en_sistema ? '<span class="tag s">existe</span>' : '<span class="tag n">nuevo</span>'}</td><td class="ficha">${e((o.frase || '').slice(0, 220))}</td><td>${o.pag ?? ''}</td>`);
lista('tab', 'Tablas', P.tablas, ['Nombre', 'Dado', 'Resultados'], (t) => `<td><input type="text" data-k="nombre"></td><td><input type="text" data-k="dado" class="mini" style="width:60px!important"></td>
  <td><details><summary>${t.filas.length} resultados</summary>${t.filas.map(f => `<div>${f.rango[0]}${f.rango[1] !== f.rango[0] ? '–' + f.rango[1] : ''}: ${e(f.texto)}</div>`).join('')}</details></td>`);
lista('tes', 'Tesoros', P.tesoros || [], ['Dónde', 'Tesoro', 'Valor (mo)', 'Pág.'], (t) => `<td><input type="text" data-k="seccion"><div class="ficha">${e(t.frase.slice(0, 200))}</div></td>
  <td>${e(Object.entries(t.monedas).map(([k, v]) => v + ' ' + k).concat(t.objetos.map(o => o.cantidad + ' × ' + o.que + ' (' + o.valor_unidad + ' ' + o.unidad + ')')).join(', '))}</td><td><input type="number" data-k="valor_mo"></td><td>${t.pag ?? ''}</td>`);

// ---------- imágenes: las detectadas y la galería con todas las imágenes del PDF
const ti2 = pestana('img', 'Imágenes y mapas', P.imagenes.length);
function anadirDeGaleria(it, tipo) {
  let k = P.imagenes.findIndex(i => i.archivo === it.archivo);
  if (k < 0) { P.imagenes.push({archivo: it.archivo, pag: it.pag, ancho: it.ancho, alto: it.alto, tipo, incluir: true, zonas: [],
      nombre: tipo === 'mapa' ? `Mapa (pág. ${it.pag})` : `Ilustración (pág. ${it.pag})`, manual: true}); k = P.imagenes.length - 1; }
  else { P.imagenes[k].tipo = tipo; P.imagenes[k].incluir = true; }
  tabs.img[0].querySelector('small').textContent = `(${P.imagenes.length})`; return k;
}
// imágenes de la galería que ya están entre las detectadas (otro archivo, misma página y proporción)
const yaDetectada = (g) => P.imagenes.some(i => i.archivo === g.archivo || (i.pag === g.pag && i.ancho && Math.abs(g.ancho / g.alto - i.ancho / i.alto) < 0.05 * (i.ancho / i.alto)));
function pintarImagenes() {
  ti2.innerHTML = ''; const g = $('<div class="grid"></div>');
  if (!P.imagenes.length) ti2.appendChild($(`<p class="avisos"><b>No se ha detectado ninguna ilustración ni mapa.</b> Añádelos desde la galería del PDF de abajo.</p>`));
  P.imagenes.forEach(x => {
  const fz = $(`<figure><img src="assets/${e(x.archivo)}" loading="lazy"><figcaption><label><input type="checkbox" class="inc"> incluir</label>
    <select data-k="tipo"><option value="mapa">mapa (escena)</option><option value="ilustracion">ilustración</option></select>
    <input type="text" data-k="nombre"><small class="inf"></small><button class="p bmapa" type="button" style="margin-top:4px">📍 Pines y cuadrícula…</button></figcaption></figure>`);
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
  ti2.appendChild($(`<h3>Galería del PDF <small>(${gal.length} imágenes más)</small></h3>`));
  ti2.appendChild($(`<p class="ficha">Todas las imágenes del PDF. Añade como <b>mapa</b> (crea una escena) o como <b>ilustración</b> (va al diario de ilustraciones) las que falten.${P.galeria ? '' : ' Este proyecto no tiene galería: se crea al abrir el editor si el PDF sigue en su sitio.'}</p>`));
  const gg = $('<div class="grid"></div>');
  gal.forEach(it => { const f = $(`<figure><img src="assets/${e(it.min)}" loading="lazy"><figcaption><small>pág. ${it.pag} · ${it.ancho}×${it.alto}</small><br>
      <button class="p" data-t="mapa">+ mapa</button> <button class="p" data-t="ilustracion">+ ilustración</button></figcaption></figure>`);
    f.querySelector('img').onclick = () => { const z = g$('zoom'); z.querySelector('img').src = `assets/${it.archivo}`; z.style.display = 'flex'; };
    f.querySelectorAll('button').forEach(b => b.onclick = () => { anadirDeGaleria(it, b.dataset.t); pintarImagenes(); aviso(b.dataset.t === 'mapa' ? 'Añadido como mapa' : 'Añadida como ilustración'); });
    gg.appendChild(f); });
  ti2.appendChild(gg);
}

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
  td.innerHTML = `<div class="dia"><div class="pags"><input type="text" id="d-busca" placeholder="🔍 buscar en el diario…">
    <ol id="d-lista"></ol><button class="p" id="d-nueva">+ página nueva</button></div><div class="pagina" id="d-pag"></div></div>`;
  const bus = g$('d-busca'); bus.value = D_.filtro; bus.oninput = () => { D_.filtro = bus.value; pintarLista(); };
  g$('d-nueva').onclick = () => { P.diario.splice(D_.pag + 1, 0, {nombre: 'Página nueva', pag: (P.diario[D_.pag] || {}).pag, bloques: [{t: 'p', html: ''}]}); D_.pag++; pintarDiario(); };
  pintarLista(); pintarPagina();
  tabs.dia[0].querySelector('small').textContent = `(${P.diario.length})`;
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
    <button class="p" data-a="vista">${D_.vista ? '✎ Editar' : '👁 Vista previa'}</button>
    <span class="fmt"><button class="p" data-f="bold" title="Negrita"><b>N</b></button><button class="p" data-f="italic" title="Cursiva"><i>C</i></button><button class="p" data-f="underline" title="Subrayado"><u>S</u></button></span>
    <button class="p" data-a="sube" ${i ? '' : 'disabled'}>↑ subir página</button><button class="p" data-a="baja" ${i < P.diario.length - 1 ? '' : 'disabled'}>↓ bajar</button>
    <button class="p" data-a="fus" ${i < P.diario.length - 1 ? '' : 'disabled'}>⤓ fusionar con la siguiente</button><button class="p" data-a="borra">🗑 borrar página</button></div></div>`);
  const nom = cab.querySelector('.dnom'); nom.value = p.nombre; nom.oninput = () => { p.nombre = nom.value; pintarLista(); };
  cab.querySelectorAll('[data-f]').forEach(b => b.onmousedown = (ev) => { ev.preventDefault(); document.execCommand(b.dataset.f); });
  cab.querySelector('.fmt').style.display = D_.vista ? 'none' : '';
  const acc = {vista: () => { D_.vista = !D_.vista; },
    sube: () => { [P.diario[i - 1], P.diario[i]] = [P.diario[i], P.diario[i - 1]]; D_.pag--; },
    baja: () => { [P.diario[i + 1], P.diario[i]] = [P.diario[i], P.diario[i + 1]]; D_.pag++; },
    fus: () => { const s = P.diario[i + 1]; p.bloques.push({t: 'h', nivel: 2, texto: s.nombre}, ...s.bloques); P.diario.splice(i + 1, 1); aviso('Páginas fusionadas'); },
    borra: () => { if (!confirm(`¿Borrar la página «${p.nombre}» y su contenido?`)) return false; P.diario.splice(i, 1); aviso('Página borrada'); }};
  cab.querySelectorAll('[data-a]').forEach(b => b.onclick = () => { if (acc[b.dataset.a]() !== false) pintarDiario(); });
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
    <div class="bqc"></div><div class="bqde"><button class="p" data-a="sube" title="Subir" ${j ? '' : 'disabled'}>↑</button><button class="p" data-a="baja" title="Bajar" ${j < p.bloques.length - 1 ? '' : 'disabled'}>↓</button>
    <button class="p" data-a="mas" title="Añadir debajo">＋</button><button class="p" data-a="corta" title="Empezar una página nueva aquí" ${j ? '' : 'disabled'}>✂</button><button class="p" data-a="borra" title="Quitar">✕</button></div></div>`);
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
    sel.onchange = () => { let v = sel.value; if (v.startsWith('g:')) { const it = P.galeria.find(g => g.archivo === v.slice(2)); v = anadirDeGaleria(it, 'ilustracion'); pintarImagenes(); } b.imagen = +v; pintarPagina(); };
    c.append(sel); if (im) c.appendChild($(`<img class="bqimg ${im.incluir === false ? 'off' : ''}" src="assets/${e(im.archivo)}" loading="lazy">`));
  }
  const s = row.querySelector('.bqiz select');
  if (s) s.onchange = () => { const v = s.value; const txt = b.t === 'h' ? e(b.texto || '') : b.html || '';
    if (v.startsWith('h')) { b.t = 'h'; b.nivel = +v[1]; b.texto = plano(txt).replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>'); delete b.html; }
    else { b.t = v; b.html = txt; delete b.texto; delete b.nivel; } pintarPagina(); };
  const acc = {sube: () => { [p.bloques[j - 1], p.bloques[j]] = [p.bloques[j], p.bloques[j - 1]]; },
    baja: () => { [p.bloques[j + 1], p.bloques[j]] = [p.bloques[j], p.bloques[j + 1]]; },
    borra: () => { p.bloques.splice(j, 1); },
    corta: () => { const resto = p.bloques.splice(j); const nombre = resto[0].t === 'h' ? resto.shift().texto : 'Página nueva';
      P.diario.splice(D_.pag + 1, 0, {nombre, bloques: resto, pag: p.pag}); D_.pag++; aviso('Página dividida'); pintarDiario(); return false; },
    mas: () => { menuAnadir(row, p, j); return false; }};
  row.querySelectorAll('.bqde [data-a]').forEach(x => x.onclick = () => { if (acc[x.dataset.a]() !== false) pintarPagina(); });
  return row;
}
function menuAnadir(row, p, j) {
  row.querySelector('.menu')?.remove();
  const m = $(`<div class="menu">Añadir debajo: <button class="p" data-t="p">Párrafo</button><button class="p" data-t="leer">Leer en voz alta</button><button class="p" data-t="h">Título</button>
    <button class="p" data-t="li">Lista</button>${P.imagenes.length || (P.galeria || []).length ? '<button class="p" data-t="img">Imagen</button>' : ''}${P.actores.length ? '<button class="p" data-t="ficha">Ficha</button>' : ''}<button class="p" data-t="x">✕</button></div>`);
  m.querySelectorAll('button').forEach(x => x.onclick = () => { const t = x.dataset.t; if (t === 'x') { m.remove(); return; }
    const nb = t === 'h' ? {t: 'h', nivel: 3, texto: 'Título'} : t === 'img' ? {t: 'img', imagen: 0} : t === 'ficha' ? {t: 'ficha', actor: 0, texto: ''} : {t, html: ''};
    if (t === 'img' && !P.imagenes.length) nb.imagen = anadirDeGaleria(P.galeria[0], 'ilustracion');
    p.bloques.splice(j + 1, 0, nb); pintarPagina(); const nuevo = g$('d-pag').querySelectorAll('.bq')[j + 1]; nuevo?.querySelector('.ed')?.focus(); });
  row.appendChild(m);
}

// ---------- construir para Aventuras o Crónicas
const sp = document.getElementById('para'); sp.value = P.construir_para || P.juego || 'aventuras';
const etiqConstruir = () => { document.getElementById('bconstruir').textContent = sp.value === 'ambos' ? '⚙ Construir los dos módulos' : '⚙ Construir módulo'; };
sp.onchange = () => { P.construir_para = sp.value; etiqConstruir(); sucio();
  aviso({cronicas: 'Se construirá para Crónicas de la Marca', aventuras: 'Se construirá para Aventuras en la Marca del Este', ambos: 'Se construirá un módulo para cada reglamento'}[sp.value] + (sp.value !== 'ambos' && sp.value !== ORIGEN ? ' (convirtiendo las fichas con el apéndice)' : ''), 4000); };
etiqConstruir();
// ---------- cambios sin guardar, Ctrl+S
let SUCIO = false;
function sucio(v = true) { SUCIO = v; const b = document.getElementById('bguardar'); b.classList.toggle('sucio', v); b.title = v ? 'Hay cambios sin guardar' : ''; }
document.addEventListener('input', (ev) => { if (ev.target.closest('main,header')) sucio(); });
document.addEventListener('change', (ev) => { if (ev.target.closest('main,header')) sucio(); });
window.addEventListener('beforeunload', (ev) => { if (SUCIO) { ev.preventDefault(); ev.returnValue = ''; } });
window.addEventListener('keydown', (ev) => { if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 's') { ev.preventDefault(); guardar(); } });

// ---------- editor de pines y cuadrícula de un mapa
const M_ = {x: null, info: null, esc: 1, modo: null, sel: null, medida: []};
const g$ = (id) => document.getElementById(id);
function editarMapa(x, info) {
  M_.x = x; M_.info = info; M_.modo = null; M_.sel = null; M_.medida = [];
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
  const vistos = new Set();
  x.zonas.forEach((z, i) => {
    if (vistos.has(z.clave)) return; vistos.add(z.clave);
    const p = $(`<div class="pin ${z.manual ? 'man' : z.dudosa ? 'dud' : ''} ${M_.sel === i ? 'sel' : ''}" style="left:${z.x * 100}%;top:${z.y * 100}%" title="Zona ${e(z.clave)}">${e(z.clave)}</div>`);
    p.onpointerdown = (ev) => { ev.stopPropagation(); ev.preventDefault(); M_.sel = i; p.setPointerCapture(ev.pointerId); g$('mm-sel').textContent = z.clave;
      inn.querySelectorAll('.pin.sel').forEach(q => q.classList.remove('sel')); p.classList.add('sel');
      p.onpointermove = (m) => { const r = inn.getBoundingClientRect(); z.x = Math.max(0, Math.min(1, (m.clientX - r.left) / r.width)); z.y = Math.max(0, Math.min(1, (m.clientY - r.top) / r.height));
        z.manual = true; z.dudosa = false; z.confianza = 100; p.style.left = z.x * 100 + '%'; p.style.top = z.y * 100 + '%'; p.classList.add('man'); p.classList.remove('dud'); };
      p.onpointerup = () => { p.onpointermove = null; pintarClaves(); M_.info && M_.info(); }; };
    inn.appendChild(p);
  });
  M_.medida.forEach(([px, py]) => inn.appendChild($(`<div class="punto" style="left:${px / x.ancho * 100}%;top:${py / x.alto * 100}%"></div>`)));
  g$('mm-sel').textContent = M_.sel !== null && x.zonas[M_.sel] ? x.zonas[M_.sel].clave : '—';
  pintarClaves();
}
function pintarClaves() {
  const x = M_.x, puestas = new Set(x.zonas.map(z => z.clave)), cl = g$('mm-claves'); cl.innerHTML = '';
  const todas = [...new Set([...(P.claves_zona || []), ...puestas])].sort((a, b) => parseInt(a) - parseInt(b) || String(a).localeCompare(String(b)));
  todas.forEach(k => { const b = $(`<button class="${puestas.has(k) ? 'ok' : 'falta'} ${M_.modo === k ? 'act' : ''}" title="${puestas.has(k) ? 'Recolocar' : 'Colocar'} la zona ${e(k)}">${e(k)}</button>`);
    b.onclick = () => { M_.modo = M_.modo === k ? null : k; M_.medida = []; g$('mm-ayuda').textContent = M_.modo ? `Pulsa en el mapa dónde va la zona ${k}.` : 'Arrastra un pin para moverlo. Pulsa una clave y luego el mapa para colocarla (o recolocarla).'; pintarClaves(); };
    cl.appendChild(b); });
}
g$('mm-add').onclick = () => { const k = g$('mm-nueva').value.trim(); if (k) { M_.modo = k; g$('mm-ayuda').textContent = `Pulsa en el mapa dónde va la zona ${k}.`; } };
g$('mm-del').onclick = () => { if (M_.sel !== null) { const k = M_.x.zonas[M_.sel].clave; M_.x.zonas = M_.x.zonas.filter(z => z.clave !== k); M_.sel = null; pintarMapa(); M_.info && M_.info(); } };
g$('mm-medir').onclick = () => { M_.modo = 'medir'; M_.medida = []; g$('mm-ayuda').textContent = 'Pulsa el primer cruce de la cuadrícula…'; pintarClaves(); };
g$('mm-in').addEventListener('click', (ev) => {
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
    M_.sel = x.zonas.length - 1; M_.modo = null; g$('mm-ayuda').textContent = `Zona ${k} colocada.`; pintarMapa(); M_.info && M_.info();
  }
});
g$('mm-zp').onclick = () => { M_.esc *= 1.25; pintarMapa(); }; g$('mm-zm').onclick = () => { M_.esc /= 1.25; pintarMapa(); };
g$('mm-ok').onclick = () => { g$('mmapa').classList.remove('on'); M_.x = null; };

// ---------- retrato y token: cualquier imagen del PDF, con recorte
const R_ = {a: null, cb: null, archivo: null, rec: null, w: 0, h: 0};
function elegirRetrato(a, cb) {
  R_.a = a; R_.cb = cb; R_.archivo = a.retrato || null; R_.rec = a.recorte ? {...a.recorte} : null;
  g$('mr-t').textContent = `Retrato de ${a.datos.nombre} · elige una imagen y ajusta el círculo del token (arrástralo; esquina o rueda del ratón para el tamaño)`;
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
  rec.style.display = 'block';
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
  cerrarRet(); R_.cb && R_.cb(); aviso('Retrato elegido: el token se recortará al construir'); };
window.addEventListener('keydown', (ev) => { if (ev.key === 'Escape') { g$('mmapa').classList.remove('on'); cerrarRet(); } });

pintarImagenes();
pintarDiario();
// resumen por reglamento
(() => { const filas = ['aventuras', 'cronicas'].map(j => { const inc = P.actores.filter(a => a.incluir !== false);
    const best = inc.filter(a => usaBest(a, j)).length, man = inc.filter(a => Object.keys(((a.sistemas || {})[j]) || {}).some(k => k !== 'bestiario')).length;
    return `<tr><td><b>${NJ[j]}</b></td><td>${j === ORIGEN ? 'del texto del PDF' : 'convertidas con el apéndice'}</td><td>${j === ORIGEN ? '—' : best}</td><td>${j === ORIGEN ? inc.length : inc.length - best}</td><td>${man}</td></tr>`; }).join('');
  r.appendChild($(`<div><h3>Fichas en cada reglamento</h3><table style="width:auto"><tr><th>Módulo para</th><th>Origen de los valores</th><th>Del bestiario</th><th>Del texto / convertidas</th><th>Con cambios a mano</th></tr>${filas}</table>
  <p class="ficha">El PDF es de <b>${NJ[ORIGEN]}</b>. Elige en la cabecera para qué reglamento se construye («Los dos» crea un módulo para cada uno). En cada ficha, los paneles de los dos reglamentos muestran los valores que tendrá en cada módulo y permiten cambiarlos por separado.</p>
  <p class="ficha">Atajos: <b>Ctrl+S</b> guarda · <b>Esc</b> cierra las ventanas.</p></div>`)); })();

// ---------- guardar / construir
async function guardar() {
  const json = JSON.stringify(P, null, 1);
  if (SERV) { const r = await fetch(`/api/proyecto/${window.M2F_PROYECTO}`, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: json}); aviso(r.ok ? 'Guardado' : 'Error al guardar'); if (r.ok) sucio(false); return r.ok; }
  sucio(false); const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([json], {type: 'application/json'})); a.download = 'proyecto.json'; a.click(); return true;
}
async function construir() {
  if (!await guardar()) return; aviso(P.construir_para === 'ambos' ? 'Construyendo los dos módulos…' : 'Construyendo el módulo…', 0);
  const r = await fetch(`/api/construir/${window.M2F_PROYECTO}`, {method: 'POST'}); const d = await r.json();
  if (d.error) { aviso('Error: ' + d.error, 8000); return; }
  aviso(P.construir_para === 'ambos' ? 'Módulos listos: se descarga un .zip con los dos' : 'Módulo listo'); window.location.href = `/api/descargar/${window.M2F_PROYECTO}`;
}
</script></html>"""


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
    pagina = PLANTILLA.replace("__TITULO__", html.escape(pr["titulo"])).replace("__DATOS__", datos)
    if servidor_id:
        pagina = pagina.replace("<script id=\"datos\"", f"<script>window.M2F_PROYECTO = {json.dumps(servidor_id)};</script><script id=\"datos\"", 1)
        return pagina
    ruta = os.path.join(carpeta, "revision.html")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(pagina)
    return ruta
