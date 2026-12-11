"""revision.html: editor del proyecto. Funciona abierto como archivo (descarga el proyecto.json corregido) y dentro de la
interfaz gráfica (guarda directamente y construye el módulo)."""
import html, json, os

PLANTILLA = r"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Revisión: __TITULO__</title>
<style>
:root{--r:#8a2a22;--f:#faf8f5;--b:#e2dcd3}
body{font:14px/1.45 system-ui,sans-serif;margin:0;color:#222;background:var(--f)}
header{position:sticky;top:0;background:var(--r);color:#fff;padding:8px 16px;display:flex;gap:12px;align-items:center;z-index:5;flex-wrap:wrap}
header h1{font-size:17px;margin:0;flex:1;min-width:200px}header button{background:#fff;color:var(--r);border:0;border-radius:4px;padding:7px 12px;font-weight:600;cursor:pointer}
header button.sec{background:#ffffff22;color:#fff}header input{padding:4px 6px;border-radius:3px;border:0;min-width:200px}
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
#estado{position:fixed;bottom:12px;right:12px;background:#222;color:#fff;padding:8px 14px;border-radius:6px;display:none;z-index:10}
</style>
<header><h1>Revisión: <span id="t"></span></h1>
<label>Título <input id="titulo"></label><label>Id. <input id="idmod"></label>
<button onclick="guardar()" id="bguardar">💾 Guardar proyecto.json</button><button class="sec" id="bconstruir" style="display:none" onclick="construir()">⚙ Construir módulo</button></header>
<nav id="nav"></nav><main id="cont"></main><div id="zoom" onclick="this.style.display='none'"><img></div><div id="estado"></div>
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
const opcImg = (sel) => '<option value="">— sin retrato —</option>' + P.imagenes.filter(i => i.tipo !== 'mapa').map(i => `<option value="${e(i.archivo)}" ${sel === i.archivo ? 'selected' : ''}>pág. ${i.pag} · ${e(i.archivo)}</option>`).join('');
P.actores.forEach((a, i) => {
  const d = a.datos; d.salvaciones ??= {};
  const f = $(`<details style="border-bottom:1px solid var(--b);padding:6px 0"><summary>
    <input type="checkbox" class="inc" onclick="event.stopPropagation()"> ${a.retrato ? `<img class="retr" src="assets/${e(a.token || a.retrato)}">` : ''}
    <b>${e(d.nombre)}</b> ${d.numero ? '(' + e(d.numero) + ')' : ''} <span class="tag">${e(a.carpeta)}</span> ${a.en_sistema ? `<span class="tag s">en el sistema: ${e(a.en_sistema.name)}</span>` : '<span class="tag n">nueva</span>'}
    <small>CA ${d.ca} · DG ${d.dg} · PG ${d.pg} · PX ${d.px}${d.px_estimado ? '*' : ''} · pág. ${d.pag ?? ''}</small></summary>
    <div class="campos">
      <label>Nombre<input type="text" data-k="datos.nombre"></label><label>Carpeta<select data-k="carpeta"><option>PNJ</option><option>Criaturas</option></select></label>
      <label>Número<input type="text" data-k="datos.numero"></label><label>CA<input type="number" data-k="datos.ca"></label><label>CA ascendente<input type="number" data-k="datos.ca_asc"></label>
      <label>DG<input type="number" data-k="datos.dg"></label><label>Caras del DG<input type="number" data-k="datos.caras"></label><label>Bonif. DG<input type="number" data-k="datos.dg_bonus"></label>
      <label>PG<input type="number" data-k="datos.pg"></label><label>BA<input type="number" data-k="datos.ba"></label><label>Movimiento<input type="number" data-k="datos.mov"></label>
      <label>Mov. (texto)<input type="text" data-k="datos.mov_texto"></label><label>Salva como<select data-k="datos.ts_clase">${CLASES.map(c => `<option>${c}</option>`).join('')}</select></label>
      <label>Nivel de salvación<input type="number" data-k="datos.ts_nivel"></label><label>Física/Mental<select data-k="datos.ts_cat"><option value="F">Física</option><option value="M">Mental</option></select></label>
      <label>Moral<input type="number" data-k="datos.moral"></label><label>PX<input type="number" data-k="datos.px"></label><label>Alineamiento<input type="text" data-k="datos.alineamiento"></label>
      <label>Tesoro<input type="text" data-k="datos.tesoro"></label><label>Inteligencia<input type="text" data-k="datos.inteligencia"></label><label>Tamaño<input type="text" data-k="datos.tamano"></label>
    </div>
    <div class="campos"><b style="grid-column:1/-1;font-size:12px">Salvaciones (vacío = las de la clase y nivel)</b>${SK.map(([k, n]) => `<label>${n}<input type="number" data-k="datos.salvaciones.${k}"></label>`).join('')}</div>
    <b style="font-size:12px">Ataques</b><div class="ataques"></div><button class="p" data-a="add">+ ataque</button>
    <div style="margin-top:6px"><b style="font-size:12px">Conjuros</b> <span class="conj"></span></div>
    <label style="font-size:12px">Especial<textarea rows="2" data-k="datos.especial"></textarea></label>
    <div class="campos"><label>Retrato / token<select class="retsel">${opcImg(a.retrato)}</select></label>
    ${a.en_sistema ? `<label><span><input type="checkbox" data-k="usar_sistema"> usar la ficha del sistema («${e(a.en_sistema.name)}») en vez de crear una</span></label>` : ''}</div>
    <div class="ficha">${e(d.ficha)}</div></details>`);
  enlazar(f, a); incluir(a, f);
  const atq = f.querySelector('.ataques');
  const pintar = () => { atq.innerHTML = ''; d.ataques.forEach((x, j) => { const fila = $(`<div class="ataque"><input type="text" value="${e(x[0])}"><input type="text" value="${e(x[1])}" style="width:110px"><button class="p">✕</button></div>`);
    const [n, dm] = fila.querySelectorAll('input'); n.oninput = () => x[0] = n.value; dm.oninput = () => x[1] = dm.value; fila.querySelector('button').onclick = () => { d.ataques.splice(j, 1); pintar(); }; atq.appendChild(fila); }); };
  pintar(); f.querySelector('[data-a=add]').onclick = () => { d.ataques.push(['Ataque', '1d6', '']); pintar(); };
  const cj = f.querySelector('.conj'); const pc = () => { cj.innerHTML = (a.conjuros || []).map((c, j) => `<span class="tag ${c.uuid_ref ? 's' : 'n'}">${e(c.nombre)} <a href="#" data-j="${j}">✕</a></span>`).join(' ') || '<small>—</small>';
    cj.querySelectorAll('a').forEach(x => x.onclick = (ev) => { ev.preventDefault(); a.conjuros.splice(+x.dataset.j, 1); pc(); }); }; pc();
  f.querySelector('.retsel').onchange = (ev) => { a.retrato = ev.target.value || null; a.token = null; a.retrato_cambiado = true; };
  ta.appendChild(f);
});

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

// ---------- imágenes
const ti2 = pestana('img', 'Imágenes y mapas', P.imagenes.length); const g = $('<div class="grid"></div>');
P.imagenes.forEach(x => {
  const c = x.cuadricula && x.cuadricula.detectada ? ` · cuadrícula ${x.cuadricula.casilla_px}px` : '';
  const fz = $(`<figure><img src="assets/${e(x.archivo)}" loading="lazy"><figcaption><label><input type="checkbox" class="inc"> incluir</label>
    <select data-k="tipo"><option value="mapa">mapa (escena)</option><option value="ilustracion">ilustración</option></select>
    <input type="text" data-k="nombre"><small>pág. ${x.pag}${c}${(x.zonas || []).length ? ' · ' + x.zonas.length + ' pines' : ''}${x.retrato_de ? ' · retrato de ' + e(x.retrato_de) : ''}</small></figcaption></figure>`);
  enlazar(fz, x); const upd = () => { fz.classList.toggle('mapa', x.tipo === 'mapa'); fz.classList.toggle('off', x.incluir === false); };
  const cb = fz.querySelector('.inc'); cb.checked = x.incluir !== false; cb.onchange = () => { x.incluir = cb.checked; upd(); }; fz.querySelector('select').addEventListener('change', upd); upd();
  fz.querySelector('img').onclick = () => { const z = document.getElementById('zoom'); z.querySelector('img').src = fz.querySelector('img').src; z.style.display = 'flex'; };
  g.appendChild(fz);
}); ti2.appendChild(g);

// ---------- diario: renombrar, fusionar, dividir
const td = pestana('dia', 'Diario', P.diario.length);
function pintarDiario() {
  td.innerHTML = '<p>Renombra las páginas, <b>fusiona</b> una página con la siguiente o <b>divide</b> una página por uno de sus subtítulos.</p>';
  const ol = document.createElement('ol'); td.appendChild(ol);
  P.diario.forEach((p, i) => {
    const li = $(`<li style="margin-bottom:6px"><input type="text" style="width:55%"> <small>${p.bloques.length} bloques · pág. ${p.pag}</small>
      ${i < P.diario.length - 1 ? '<button class="p" data-a="fus">⤓ fusionar con la siguiente</button>' : ''} <details style="display:inline-block"><summary class="p">dividir…</summary><div class="bloques"></div></details></li>`);
    const inp = li.querySelector('input'); inp.value = p.nombre; inp.oninput = () => p.nombre = inp.value;
    const bf = li.querySelector('[data-a=fus]'); if (bf) bf.onclick = () => { const s = P.diario[i + 1]; p.bloques.push({t: 'h', nivel: 2, texto: s.nombre}, ...s.bloques); P.diario.splice(i + 1, 1); pintarDiario(); aviso('Páginas fusionadas'); };
    const bl = li.querySelector('.bloques');
    p.bloques.forEach((b, j) => { if (j === 0) return; const txt = b.t === 'h' ? '<b>' + e(b.texto) + '</b>' : e((b.html || b.texto || ('[' + b.t + ']')).replace(/<[^>]+>/g, '').slice(0, 90));
      const row = $(`<div>${b.t === 'h' ? '<button class="p">✂ nueva página aquí</button> ' : ''}${txt}</div>`); const bt = row.querySelector('button');
      if (bt) bt.onclick = () => { const resto = p.bloques.splice(j); const h = resto.shift(); P.diario.splice(i + 1, 0, {nombre: h.texto, bloques: resto, pag: p.pag}); pintarDiario(); aviso('Página dividida'); };
      bl.appendChild(row); });
    ol.appendChild(li);
  });
}
pintarDiario();

// ---------- guardar / construir
async function guardar() {
  const json = JSON.stringify(P, null, 1);
  if (SERV) { const r = await fetch(`/api/proyecto/${window.M2F_PROYECTO}`, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: json}); aviso(r.ok ? 'Guardado' : 'Error al guardar'); return r.ok; }
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([json], {type: 'application/json'})); a.download = 'proyecto.json'; a.click(); return true;
}
async function construir() {
  if (!await guardar()) return; aviso('Construyendo el módulo…', 0);
  const r = await fetch(`/api/construir/${window.M2F_PROYECTO}`, {method: 'POST'}); const d = await r.json();
  if (d.error) { aviso('Error: ' + d.error, 8000); return; }
  aviso('Módulo listo'); window.location.href = `/api/descargar/${window.M2F_PROYECTO}`;
}
</script></html>"""


def generar(carpeta, servidor_id=None):
    with open(os.path.join(carpeta, "proyecto.json"), encoding="utf-8") as f:
        pr = json.load(f)
    datos = json.dumps(pr, ensure_ascii=False).replace("</", "<\\/")
    pagina = PLANTILLA.replace("__TITULO__", html.escape(pr["titulo"])).replace("__DATOS__", datos)
    if servidor_id:
        pagina = pagina.replace("<script id=\"datos\"", f"<script>window.M2F_PROYECTO = {json.dumps(servidor_id)};</script><script id=\"datos\"", 1)
        return pagina
    ruta = os.path.join(carpeta, "revision.html")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(pagina)
    return ruta
