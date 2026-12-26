"""Editor · quitar el fondo de una imagen (solo y a mano) y hacer el token de cada criatura o personaje."""

CSS = r"""
#mfon .caja,#mret .caja{max-width:none;height:100%}#mfon .lienzo{touch-action:none;cursor:crosshair}#mf-m{min-width:100%;min-height:100%;width:max-content;display:grid;place-items:center;padding:20px;box-sizing:border-box}#mf-c{display:block;outline:1px solid #ffffff40}
.lienzo.cuadros,#mf-l.cuadros{background:#fff repeating-conic-gradient(#d3dbe1 0 25%,#fff 0 50%) 0 0/20px 20px}#mf-l.vivo{background:#1f9d55}#mf-l.oscuro{background:#14191d}#mf-l.vivo #mf-c,#mf-l.cuadros #mf-c{outline-color:#0b1f3055}
#mf-p{position:absolute;border:1.5px solid #fff;box-shadow:0 0 0 1.5px #000a;border-radius:50%;pointer-events:none;left:0;top:0;display:none}#mfon.brocha #mf-l{cursor:none}#mfon.brocha #mf-l:hover #mf-p{display:block}#mfon .seg,#mret .seg{display:flex;margin:4px 0 8px}#mfon .seg button,#mret .seg button{flex:1;justify-content:center}
#mret .gal{flex:.8;min-width:0}#mr-in{background:#fff repeating-conic-gradient(#d3dbe1 0 25%,#fff 0 50%) 0 0/20px 20px}#mt-v{width:100%;max-width:230px;aspect-ratio:1;display:block;margin:4px auto 6px;border-radius:4px;background:var(--papel2) repeating-conic-gradient(var(--linea2) 0 25%,transparent 0 50%) 0 0/16px 16px}#mret input[type=color],dialog.tokens input[type=color]{width:54px;height:32px;padding:2px}
dialog.tokens .opc{display:grid;gap:10px;padding:0 18px 6px}dialog.tokens .opc label{display:flex;gap:10px;align-items:center}dialog.tokens .opc label>select{margin-left:auto}dialog.tokens .mues{display:flex;gap:10px;padding:4px 18px 12px}dialog.tokens .mues canvas{width:92px;height:92px}
@media (max-width:1000px){#mret .gal{max-height:22vh}#mt-v{max-width:150px}}
"""

HTML = r"""<div class="modal" id="mret" role="dialog" aria-labelledby="mr-t"><div class="caja"><h3><span id="mr-t"></span><button id="mr-sin">Sin retrato</button><button id="mr-no">Cancelar</button><button class="pri" id="mr-ok">Usar</button></h3>
<div class="cuerpo"><div class="gal" id="mr-gal"></div><div class="lienzo" id="mr-l" style="display:flex;align-items:center;justify-content:center">
<div style="position:relative;overflow:hidden;touch-action:none" id="mr-in"><img id="mr-img" alt="" style="display:block;max-width:100%;max-height:80vh"><div class="rec" id="mr-rec" tabindex="0" role="group" aria-label="Zona del token: flechas para moverla, más y menos para el tamaño"><i></i></div></div></div>
<div class="lado" id="mt-o"><canvas id="mt-v" width="512" height="512" role="img" aria-label="Así queda el token"></canvas><button class="p" id="mt-fon">__I:scissors__ Quitar el fondo…</button>
<label>Marco<select id="mt-marco"><option value="liso">liso</option><option value="doble">doble</option><option value="remaches">con remaches</option><option value="puntas">con puntas</option><option value="">sin marco</option></select></label><button class="p" id="mt-mio">__I:upload__ Usar un marco mío…</button>
<label>Color del marco<input type="color" id="mt-color"></label><label><span><input type="checkbox" id="mt-cf"> Color de fondo</span><input type="color" id="mt-fondo" aria-label="Color de fondo"></label>
<label><span><input type="checkbox" id="mt-sale"> Sobresale del marco por arriba</span></label><label class="r">Girar <output></output><input type="range" id="mt-giro" min="-180" max="180" step="1"></label><label><span><input type="checkbox" id="mt-esp"> Espejo</span></label>
<p class="ficha">Arrastra el círculo sobre la imagen. Con la rueda o la esquina cambia de tamaño.</p></div></div></div></div>
<div class="modal" id="mfon" role="dialog" aria-labelledby="mf-t"><div class="caja"><h3><span id="mf-t"></span><button id="mf-no">Cancelar</button><button class="pri" id="mf-ok">Guardar</button></h3>
<div class="cuerpo"><div class="lienzo cuadros" id="mf-l"><div id="mf-m"><canvas id="mf-c"></canvas></div><div id="mf-p"></div></div><div class="lado">
<div class="dbot"><button class="p" id="mf-un" title="Ctrl+Z">__I:undo-2__ Deshacer</button><button class="p" id="mf-re" title="Ctrl+Y">__I:redo-2__ Rehacer</button></div>
<h4>Quitar solo</h4><button class="p" id="mf-auto">__I:wand-sparkles__ Quitar el fondo</button><p class="ficha" id="mf-av" role="status"></p>
<label class="r">Tolerancia <output></output><input type="range" id="mf-tol" min="2" max="120" step="1"></label><label class="r">Cerrar huecos del dibujo <output></output><input type="range" id="mf-hue" min="0" max="20" step="1"></label>
<h4>Repasar a mano</h4><div class="seg" role="group" aria-label="Herramienta"><button data-h="varita" title="V">Varita</button><button data-h="borra" title="B">Borrar</button><button data-h="pon" title="R">Restaurar</button></div><p class="ficha" id="mf-ay"></p>
<label class="r">Tamaño del pincel <output></output><input type="range" id="mf-tam" min="2" max="300" step="1"></label>
<h4>Ver</h4><div class="dbot"><button class="p" data-z="menos" aria-label="Alejar">−</button><button class="p" data-z="mas" aria-label="Acercar">+</button><button class="p" data-z="cabe">Encajar</button></div>
<label>Detrás<select id="mf-tras"><option value="cuadros">cuadros</option><option value="oscuro">oscuro</option><option value="vivo">verde, para ver restos</option></select></label><p class="ficha">La imagen original se conserva.</p></div></div></div></div>"""

JS = r"""
// ---------- quitar el fondo: S = la imagen, M = cuánto se ve cada punto (0–255; +256 si el borde lleva mezcla del fondo que hay que descontar)
const F_ = {S: null, M: null, W: 0, H: 0, col: [], h: 'borra', z: 1, un: [], re: [], ult: null, cb: null, archivo: '', turno: 0};
const abreImg = (src) => new Promise((ok, mal) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => mal(new Error('No se ha podido abrir la imagen.')); i.src = src; });
const lienzoDe = (w, h) => Object.assign(document.createElement('canvas'), {width: w, height: h});
function puntos(im) { const c = lienzoDe(im.naturalWidth || im.width, im.naturalHeight || im.height), x = c.getContext('2d', {willReadFrequently: true}); x.drawImage(im, 0, 0); return x.getImageData(0, 0, c.width, c.height); }
// los colores que dominan en el borde de la imagen y qué parte del borde ocupan
function colorFondo(S, M, W, H) {
  const g = new Map(); let n = 0; const ve = (i) => { n++; if ((M[i] & 255) < 200) return; const k = (S[i * 4] >> 4) << 8 | (S[i * 4 + 1] >> 4) << 4 | S[i * 4 + 2] >> 4, v = g.get(k) || [0, 0, 0, 0]; v[0]++; for (let c = 0; c < 3; c++) v[c + 1] += S[i * 4 + c]; g.set(k, v); };
  for (let m = 0; m < 2; m++) { for (let x = 0; x < W; x++) { ve(m * W + x); ve((H - 1 - m) * W + x); } for (let y = 0; y < H; y++) { ve(y * W + m); ve(y * W + W - 1 - m); } }
  const out = []; let cub = 0; for (const [c, r, v, a] of [...g.values()].sort((p, q) => q[0] - p[0])) { const q = [r / c, v / c, a / c], ya = out.some(o => Math.max(...o.map((z, i) => Math.abs(z - q[i]))) < 24); if (ya) cub += c; else if (c > n * .08 && out.length < 4) { out.push(q); cub += c; } }
  return {col: out, parte: cub / n};
}
// quita lo que se parece a `col` y toca el borde (o la semilla). `cierra`: no se cuela por huecos del dibujo más estrechos que el doble de esos píxeles
function quitaColor(S, M, W, H, col, tol, cierra = 0, semilla = null) {
  const N = W * H, d = new Uint8Array(N), R = new Uint8Array(M), hecho = new Uint8Array(N), pila = new Int32Array(N); let p = 0;
  for (let i = 0, j = 0; i < N; i++, j += 4) { if (!(M[i] & 255)) continue; let m = 255; for (const c of col) { const a = Math.max(Math.abs(S[j] - c[0]), Math.abs(S[j + 1] - c[1]), Math.abs(S[j + 2] - c[2])); if (a < m) m = a; } d[i] = m; }
  let lejos = null; if (cierra) { lejos = new Uint8Array(N); const at = (x, y) => x < 0 || y < 0 || x >= W || y >= H ? 255 : lejos[y * W + x];
    for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i++) lejos[i] = d[i] >= tol ? 0 : Math.min(254, Math.min(at(x - 1, y), at(x, y - 1), at(x - 1, y - 1), at(x + 1, y - 1)) + 1);
    for (let y = H - 1, i = N - 1; y >= 0; y--) for (let x = W - 1; x >= 0; x--, i--) { const v = Math.min(at(x + 1, y), at(x, y + 1), at(x + 1, y + 1), at(x - 1, y + 1)) + 1; if (v < lejos[i]) lejos[i] = v; } }
  const mete = (i) => { if (!hecho[i] && d[i] < tol && (!lejos || lejos[i] > cierra)) { hecho[i] = 1; pila[p++] = i; } };
  if (semilla !== null) { hecho[semilla] = 1; pila[p++] = semilla; } else { for (let x = 0; x < W; x++) { mete(x); mete(N - 1 - x); } for (let y = 0; y < H; y++) { mete(y * W); mete(y * W + W - 1); } }
  const lados = (i, f) => { const x = i % W; if (x) f(i - 1); if (x < W - 1) f(i + 1); if (i >= W) f(i - W); if (i < N - W) f(i + W); };
  while (p) lados(pila[--p], mete);
  if (cierra) { let cerca = []; for (let i = 0; i < N; i++) if (hecho[i] && lejos[i] === cierra + 1) cerca.push(i); for (let k = 0; k < cierra * 2 && cerca.length; k++) { const sig = []; for (const i of cerca) lados(i, q => { if (!hecho[q] && d[q] < tol) { hecho[q] = 1; sig.push(q); } }); cerca = sig; } }
  let n = 0; for (let i = 0; i < N; i++) if (hecho[i]) { if (M[i] & 255) n++; M[i] = 0; }
  // el borde suavizado lleva parte del fondo: se ve en proporción a lo que se aleja de él
  for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i++) { if (hecho[i] || (M[i] & 255) !== 255) continue; let toca = false, m = 0;
    for (let b = -2; b <= 2; b++) for (let a = -2; a <= 2; a++) { const X = x + a, Y = y + b; if (X < 0 || Y < 0 || X >= W || Y >= H) continue; const q = Y * W + X; if (hecho[q]) { if (Math.abs(a) < 2 && Math.abs(b) < 2) toca = true; } else if (d[q] > m) m = d[q]; }
    if (toca && d[i] < m * .92) M[i] = Math.max(1, Math.round(255 * d[i] / m)) | 256; }
  return n;
}
function compon(S, M, W, H, col, x0 = 0, y0 = 0, x1 = W, y1 = H) { const D = new ImageData(x1 - x0, y1 - y0), o = D.data;
  for (let y = y0, k = 0; y < y1; y++) for (let x = x0; x < x1; x++, k += 4) { const i = y * W + x, j = i * 4, a = M[i] & 255; o[k + 3] = a; if (!a) continue; o[k] = S[j]; o[k + 1] = S[j + 1]; o[k + 2] = S[j + 2];
    if (M[i] > 255 && col.length) { let B = col[0], m = 1e9; for (const c of col) { const v = Math.abs(S[j] - c[0]) + Math.abs(S[j + 1] - c[1]) + Math.abs(S[j + 2] - c[2]); if (v < m) { m = v; B = c; } } for (let c = 0; c < 3; c++) o[k + c] = B[c] + (S[j + c] - B[c]) * 255 / a; } }
  return D; }
const alfaDe = (D) => { const M = new Uint16Array(D.width * D.height); for (let i = 0; i < M.length; i++) M[i] = D.data[i * 4 + 3]; return M; };
async function subeLienzo(c, nombre) { const b = await new Promise(r => c.toBlob(r, 'image/png')); return post(`/api/imagen/${PID}/subir?nombre=` + encodeURIComponent(nombre + '.png'), b); }
// sin preguntar: solo si casi todo el borde es del mismo color (una escena con paisaje se queda como está). → lienzo o null
function sinFondoSolo(im) { const D = puntos(im), M = alfaDe(D), W = D.width, H = D.height, f = colorFondo(D.data, M, W, H); if (f.parte < .8 || f.col.length !== 1) return null; const n = quitaColor(D.data, M, W, H, f.col, 30, 2); if (n < W * H * .03 || n > W * H * .97) return null; const c = lienzoDe(W, H); c.getContext('2d').putImageData(compon(D.data, M, W, H, f.col), 0, 0); return c; }

const pintaF = (...r) => { const x0 = r[0] || 0, y0 = r[1] || 0; g$('mf-c').getContext('2d').putImageData(compon(F_.S, F_.M, F_.W, F_.H, F_.col, ...r), x0, y0); };
const guardaF = () => { F_.un.push(F_.M.slice()); F_.re = []; const max = Math.max(4, Math.min(40, Math.floor(3e8 / (F_.W * F_.H * 2)))); while (F_.un.length > max) F_.un.shift(); botF(); };
const botF = () => { g$('mf-un').disabled = !F_.un.length; g$('mf-re').disabled = !F_.re.length; };
function pasoF(de, a) { if (!de.length) return; a.push(F_.M); F_.M = de.pop(); F_.ult = null; pintaF(); botF(); }
const HERR_F = {varita: 'Pulsa sobre una zona para quitar ese color y lo que tiene pegado. La tolerancia de arriba decide cuánto.', borra: 'Pasa el pincel por lo que sobra.', pon: 'Pasa el pincel por lo que se ha quitado de más.'};
function herrF(h) { F_.h = h; document.querySelectorAll('#mfon [data-h]').forEach(b => b.setAttribute('aria-pressed', b.dataset.h === h)); g$('mf-ay').textContent = HERR_F[h]; g$('mfon').classList.toggle('brocha', h !== 'varita'); }
function zoomF(z) { const l = g$('mf-l'), k = z / F_.z, cx = l.scrollLeft + l.clientWidth / 2, cy = l.scrollTop + l.clientHeight / 2; F_.z = z; Object.assign(g$('mf-c').style, {width: F_.W * z + 'px', height: F_.H * z + 'px'}); l.scrollLeft = cx * k - l.clientWidth / 2; l.scrollTop = cy * k - l.clientHeight / 2; }
const cabeF = () => { const l = g$('mf-l'); zoomF(Math.min(4, (l.clientWidth - 44) / F_.W, (l.clientHeight - 44) / F_.H)); };
const numF = () => ['tol', 'hue', 'tam'].forEach(k => { const i = g$('mf-' + k); i.parentNode.querySelector('output').textContent = i.value + (k === 'tol' ? '' : ' px'); });
// la última pasada se repite sobre lo que había antes: así la tolerancia se ajusta viendo el resultado
function repiteF() { const u = F_.ult; if (!u) return; F_.M = u.antes.slice(); const n = quitaColor(F_.S, F_.M, F_.W, F_.H, u.col, +g$('mf-tol').value, u.semilla === null ? +g$('mf-hue').value : 0, u.semilla); pintaF(); const p = 100 * n / (F_.W * F_.H); if (u.semilla === null) g$('mf-av').textContent = n ? `Se ha quitado el ${p < 1 ? p.toFixed(1).replace('.', ',') : Math.round(p)} % de la imagen.` + (p > 90 ? ' Parece demasiado: baja la tolerancia.' : '') : 'No hay nada de ese color en el borde.'; }
function autoF() { const f = colorFondo(F_.S, F_.M, F_.W, F_.H); if (!f.col.length) { g$('mf-av').textContent = 'El borde ya es transparente. Si queda algo, usa la varita o el pincel.'; return; }
  guardaF(); F_.col = f.col; F_.ult = {antes: F_.M.slice(), col: f.col, semilla: null}; repiteF(); if (f.parte < .8 || f.col.length > 1) g$('mf-av').textContent += ' El fondo no es de un solo color: repásalo a mano.'; }
// `de`: la imagen de antes de quitarle el fondo, para poder restaurar trozos
async function editarFondo(archivo, nombre, de, cb) {
  let D, O; try { D = puntos(await abreImg('assets/' + archivo)); O = de ? puntos(await abreImg('assets/' + de).catch(() => abreImg('assets/' + archivo))) : D; } catch (er) { return aviso(er.message, 6000, {tipo: 'mal'}); }
  if (O.width !== D.width || O.height !== D.height) O = D; Object.assign(F_, {S: O.data, M: alfaDe(D), W: D.width, H: D.height, col: [], un: [], re: [], ult: null, cb, archivo, nombre}); const c = g$('mf-c'); c.width = F_.W; c.height = F_.H;
  g$('mf-t').textContent = `Quitar el fondo: ${nombre}`; g$('mf-tol').value = 30; g$('mf-hue').value = 2; g$('mf-tam').max = Math.max(60, Math.round(Math.max(F_.W, F_.H) / 4)); g$('mf-tam').value = Math.round(Math.max(F_.W, F_.H) / 30); g$('mf-av').textContent = ''; numF(); botF(); herrF('borra'); g$('mfon').classList.add('on'); cabeF(); pintaF(); autoF(); g$('mf-ok').focus({preventScroll: true});
}
async function cierraF() { if (F_.un.length > 1 && !await dialogo({titulo: '¿Descartar lo que has hecho?', texto: 'La imagen se queda como estaba.', aceptar: 'Descartar', peligro: true})) return; g$('mfon').classList.remove('on'); F_.S = F_.M = F_.ult = null; F_.un = []; F_.re = []; }
g$('mf-no').onclick = cierraF; g$('mf-un').onclick = () => pasoF(F_.un, F_.re); g$('mf-re').onclick = () => pasoF(F_.re, F_.un); g$('mf-auto').onclick = autoF;
g$('mf-ok').onclick = async (ev) => { const d = await ocupado(ev.currentTarget, 'Guardando…', () => subeLienzo(g$('mf-c'), F_.archivo.split('/').pop().replace(/\.\w+$/, ''))); if (d.error) return aviso(d.error, 9000, {tipo: 'mal'}); const cb = F_.cb; F_.un = []; cierraF(); cb(d); };
['tol', 'hue'].forEach(k => g$('mf-' + k).addEventListener('input', () => { numF(); cancelAnimationFrame(F_.turno); F_.turno = requestAnimationFrame(repiteF); })); g$('mf-tam').addEventListener('input', numF);
document.querySelectorAll('#mfon [data-h]').forEach(b => b.onclick = () => herrF(b.dataset.h)); document.querySelectorAll('#mfon [data-z]').forEach(b => b.onclick = () => b.dataset.z === 'cabe' ? cabeF() : zoomF(Math.max(.05, Math.min(16, F_.z * (b.dataset.z === 'mas' ? 1.4 : 1 / 1.4)))));
g$('mf-tras').onchange = (ev) => { ev.stopPropagation(); g$('mf-l').className = 'lienzo ' + ev.target.value; };
(() => { const l = g$('mf-l'), c = g$('mf-c'), donde = (ev) => { const r = c.getBoundingClientRect(); return [(ev.clientX - r.left) / F_.z, (ev.clientY - r.top) / F_.z]; };
  const marca = (ev) => { const r = l.getBoundingClientRect(), t = +g$('mf-tam').value * F_.z; Object.assign(g$('mf-p').style, {width: t + 'px', height: t + 'px', transform: `translate(${ev.clientX - r.left + l.scrollLeft - t / 2}px,${ev.clientY - r.top + l.scrollTop - t / 2}px)`}); };
  const pinta = ([x, y]) => { const r = +g$('mf-tam').value / 2, x0 = Math.max(0, Math.floor(x - r - 1)), y0 = Math.max(0, Math.floor(y - r - 1)), x1 = Math.min(F_.W, Math.ceil(x + r + 1)), y1 = Math.min(F_.H, Math.ceil(y + r + 1)); if (x1 <= x0 || y1 <= y0) return;
    for (let Y = y0; Y < y1; Y++) for (let X = x0; X < x1; X++) { const k = Math.max(0, Math.min(1, r + .5 - Math.hypot(X + .5 - x, Y + .5 - y))); if (!k) continue; const i = Y * F_.W + X, a = F_.M[i] & 255; if (F_.h === 'pon') { const v = Math.round(k * 255); if (v > a) F_.M[i] = v; else if (k === 1) F_.M[i] = 255; } else { const v = Math.round((1 - k) * 255); if (v < a) F_.M[i] = v | (F_.M[i] & 256); } }
    pintaF(x0, y0, x1, y1); };
  l.addEventListener('pointermove', marca); l.addEventListener('wheel', (ev) => { ev.preventDefault(); zoomF(Math.max(.05, Math.min(16, F_.z * (ev.deltaY < 0 ? 1.15 : 1 / 1.15)))); marca(ev); }, {passive: false});
  l.onpointerdown = (ev) => { if (ev.button === 1 || ev.button === 2) { const x = ev.clientX + l.scrollLeft, y = ev.clientY + l.scrollTop; l.setPointerCapture(ev.pointerId); l.onpointermove = (m) => { l.scrollLeft = x - m.clientX; l.scrollTop = y - m.clientY; }; l.onpointerup = l.onpointercancel = () => { l.onpointermove = null; }; ev.preventDefault(); return; }
    const R = l.getBoundingClientRect(); if (ev.button || ev.clientX - R.left > l.clientWidth || ev.clientY - R.top > l.clientHeight) return; let p = donde(ev); if (F_.h === 'varita') { const x = Math.floor(p[0]), y = Math.floor(p[1]); if (x < 0 || y < 0 || x >= F_.W || y >= F_.H) return; const i = y * F_.W + x; if (!(F_.M[i] & 255)) return; const col = [[F_.S[i * 4], F_.S[i * 4 + 1], F_.S[i * 4 + 2]]]; guardaF(); F_.col = [...F_.col, ...col].slice(-6); F_.ult = {antes: F_.M.slice(), col, semilla: i}; repiteF(); return; }
    ev.preventDefault(); l.setPointerCapture(ev.pointerId); guardaF(); F_.ult = null; pinta(p);
    l.onpointermove = (m) => { for (const q of m.getCoalescedEvents?.().length ? m.getCoalescedEvents() : [m]) { const n = donde(q), paso = Math.max(1, +g$('mf-tam').value / 5), v = Math.ceil(Math.hypot(n[0] - p[0], n[1] - p[1]) / paso); for (let k = 1; k <= v; k++) pinta([p[0] + (n[0] - p[0]) * k / v, p[1] + (n[1] - p[1]) * k / v]); p = n; } };
    l.onpointerup = l.onpointercancel = () => { l.onpointermove = null; }; };
  l.oncontextmenu = (ev) => ev.preventDefault(); })();
addEventListener('keydown', (ev) => { if (!g$('mfon').classList.contains('on') || document.querySelector('dialog[open]')) return; const k = ev.key.toLowerCase(), c = ev.ctrlKey || ev.metaKey; let f = null;
  if (k === 'escape') f = cierraF; else if (c && k === 'z') f = () => ev.shiftKey ? pasoF(F_.re, F_.un) : pasoF(F_.un, F_.re); else if (c && k === 'y') f = () => pasoF(F_.re, F_.un); else if (c && 'skf'.includes(k)) f = () => {}; else if (!c && !ev.altKey) f = {v: () => herrF('varita'), b: () => herrF('borra'), r: () => herrF('pon')}[k];
  if (f) { ev.preventDefault(); ev.stopImmediatePropagation(); f(); } }, true);
function quitarFondo(x, cb) { editarFondo(x.archivo, x.nombre, x.fondo_de, (d) => { sinFondoEn(x, d); sucio(); cb(); aviso('Imagen guardada sin fondo.', 2500, {tipo: 'bien'}); }); }
function sinFondoEn(x, d) { const de = x.fondo_de || x.archivo; aplicarEdicion(x, d, 0, [0, 0, 1, 1], false); x.fondo_de = de; }
async function quitarFondos(ks) { let n = 0; const no = []; for (const k of ks) { const x = P.imagenes[k]; aviso(`Quitando el fondo de «${x.nombre}»…`, 0); try { const c = sinFondoSolo(await abreImg('assets/' + x.archivo)); if (!c) { no.push(x.nombre); continue; } const d = await subeLienzo(c, x.archivo.split('/').pop().replace(/\.\w+$/, '')); if (d.error) throw new Error(d.error); sinFondoEn(x, d); n++; } catch (er) { no.push(x.nombre); } }
  if (n) sucio(); pintarImagenes(); aviso(`${n === 1 ? 'Una imagen se ha quedado' : `${n} imágenes se han quedado`} sin fondo.` + (no.length ? ` Sin cambios, porque ya no tienen o no es de un solo color: ${no.join(', ')}.` : ''), 12000, {tipo: n ? 'bien' : ''}); }

// ---------- token: se dibuja aquí y se guarda como imagen; los ajustes se quedan en `token_hecho` para volver a cambiarlo
const COL_T = {PNJ: '#2f6fa3', Criaturas: '#a3302a'}, LADO_T = 512;
const ajusteT = (a) => ({marco: 'liso', fondo: '#e8dcc0', sale: false, giro: 0, espejo: false, ...(() => { try { return JSON.parse(localStorage.getItem('m2f-token')) || {}; } catch (_) { return {}; } })(), color: COL_T[a.carpeta] || COL_T.PNJ});
const tono = (h, k) => '#' + [1, 3, 5].map(i => Math.round(Math.max(0, Math.min(255, k > 0 ? parseInt(h.slice(i, i + 2), 16) + (255 - parseInt(h.slice(i, i + 2), 16)) * k : parseInt(h.slice(i, i + 2), 16) * (1 + k)))).toString(16).padStart(2, '0')).join('');
function marcoT(x, t, col, cx, cy, R) {
  const aro = (r, w, g) => { x.lineWidth = w; x.strokeStyle = g; x.beginPath(); x.arc(cx, cy, r, 0, 7); x.stroke(); }, luz = (r, k) => { const g = x.createLinearGradient(cx - r, cy - r, cx + r, cy + r); g.addColorStop(0, tono(col, .55 * k)); g.addColorStop(.45, col); g.addColorStop(1, tono(col, -.6 * k)); return g; };
  if (t === 'puntas') { x.fillStyle = luz(R, 1); x.strokeStyle = tono(col, -.7); x.lineWidth = 2; for (let i = 0; i < 16; i++) { const a = i * Math.PI / 8; x.beginPath(); x.moveTo(cx + Math.cos(a) * R, cy + Math.sin(a) * R); [-.1, .1].forEach(q => x.lineTo(cx + Math.cos(a + q) * (R - 26), cy + Math.sin(a + q) * (R - 26))); x.closePath(); x.fill(); x.stroke(); } R -= 20; }
  if (t === 'doble') { aro(R - 7, 14, luz(R, 1)); aro(R - 18, 8, tono(col, -.75)); aro(R - 26, 8, luz(R, -1)); } else { aro(R - 14, 28, luz(R, 1)); aro(R - 14, 10, luz(R, -.8)); }
  aro(R - 1, 2, tono(col, -.8)); aro(R - (t === 'doble' ? 30 : 28), 3, tono(col, -.8));
  if (t === 'remaches') for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6, X = cx + Math.cos(a) * (R - 14), Y = cy + Math.sin(a) * (R - 14), g = x.createRadialGradient(X - 3, Y - 3, 1, X, Y, 10); g.addColorStop(0, tono(col, .85)); g.addColorStop(1, tono(col, -.55)); x.fillStyle = g; x.beginPath(); x.arc(X, Y, 9, 0, 7); x.fill(); }
}
// lo que tapa un marco propio: todo menos lo transparente que se ve desde las esquinas
const MASC = new Map(); async function marcoMio(archivo) { if (MASC.has(archivo)) return MASC.get(archivo); const im = await abreImg('assets/' + archivo), c = lienzoDe(LADO_T, LADO_T), x = c.getContext('2d', {willReadFrequently: true}), k = LADO_T / Math.max(im.naturalWidth, im.naturalHeight), w = im.naturalWidth * k, h = im.naturalHeight * k; x.drawImage(im, (LADO_T - w) / 2, (LADO_T - h) / 2, w, h);
  const D = x.getImageData(0, 0, LADO_T, LADO_T), S = new Uint8ClampedArray(D.data.length), M = new Uint16Array(LADO_T * LADO_T).fill(255); for (let i = 0; i < M.length; i++) S[i * 4] = D.data[i * 4 + 3]; quitaColor(S, M, LADO_T, LADO_T, [[0, 0, 0]], 128); const m = lienzoDe(LADO_T, LADO_T); m.getContext('2d').putImageData(compon(S, M, LADO_T, LADO_T, []), 0, 0); const r = {marco: c, dentro: m}; MASC.set(archivo, r); return r; }
// `im`: la imagen, o un texto (las iniciales). `t`: {x, y, lado} en px de la imagen, giro, espejo, marco, color, fondo, sale
function dibujaT(im, t, mio) {
  const c = lienzoDe(LADO_T, LADO_T), x = c.getContext('2d'), sale = t.sale && typeof im !== 'string', cx = LADO_T / 2, cy = sale ? 300 : cx, R = sale ? 208 : t.marco === 'puntas' ? 254 : 250, dentro = R - (t.marco === 'puntas' ? 34 : 14); x.imageSmoothingQuality = 'high';
  const foto = (q) => { if (typeof im === 'string') { q.fillStyle = t.fondo && parseInt(t.fondo.slice(1, 3), 16) * .3 + parseInt(t.fondo.slice(3, 5), 16) * .59 + parseInt(t.fondo.slice(5, 7), 16) * .11 > 140 ? '#26323b' : '#fff'; q.textAlign = 'center'; q.textBaseline = 'middle'; q.font = `600 ${im.length > 1 ? 190 : 240}px ${getComputedStyle(document.documentElement).getPropertyValue('--titulo') || 'serif'}`; q.fillText(im, cx, cy + 12); return; }
    q.save(); q.translate(cx, cy); q.rotate((t.giro || 0) * Math.PI / 180); const k = 2 * (t.marco && !mio ? dentro + 6 : R + (sale ? 0 : 6)) / t.lado; q.scale(t.espejo ? -k : k, k); q.drawImage(im, -(t.x + t.lado / 2), -(t.y + t.lado / 2)); q.restore(); };
  const fondo = (q) => { if (t.fondo) { q.fillStyle = t.fondo; q.fillRect(0, 0, LADO_T, LADO_T); } };
  if (!t.marco) { fondo(x); foto(x); return c; }
  if (mio) { const q = lienzoDe(LADO_T, LADO_T), y = q.getContext('2d'); y.imageSmoothingQuality = 'high'; fondo(y); foto(y); y.globalCompositeOperation = 'destination-in'; y.drawImage(mio.dentro, 0, 0); x.drawImage(q, 0, 0); x.drawImage(mio.marco, 0, 0); }
  else { x.save(); x.beginPath(); x.arc(cx, cy, dentro, 0, 7); x.clip(); fondo(x); foto(x); x.restore(); marcoT(x, t.marco, t.color, cx, cy, R); }
  if (sale) { x.save(); x.beginPath(); x.rect(0, 0, LADO_T, cy - 40); x.clip(); foto(x); x.restore(); }
  return c;
}
// el cuadro de partida: en un retrato de cuerpo entero, la cabeza
function encuadre(im) { const W = im.naturalWidth || im.width, H = im.naturalHeight || im.height, k = Math.min(1, 200 / Math.max(W, H)), c = lienzoDe(Math.max(1, Math.round(W * k)), Math.max(1, Math.round(H * k))), q = c.getContext('2d'); q.drawImage(im, 0, 0, c.width, c.height); const d = q.getImageData(0, 0, c.width, c.height).data; let x0 = c.width, y0 = c.height, x1 = 0, y1 = 0;
  for (let y = 0, i = 3; y < c.height; y++) for (let x = 0; x < c.width; x++, i += 4) if (d[i] > 40) { x0 = Math.min(x0, x); x1 = Math.max(x1, x + 1); y0 = Math.min(y0, y); y1 = Math.max(y1, y + 1); } if (x1 <= x0) { x0 = y0 = 0; x1 = c.width; y1 = c.height; }
  const w = (x1 - x0) / k, h = (y1 - y0) / k, l = Math.min(w, h); return {x: Math.round(x0 / k + (w - l) / 2), y: Math.round(y0 / k + (h > w * 1.15 ? Math.min(h - l, h * .04) : 0)), lado: Math.max(16, Math.round(l)), w: W, h: H}; }
const iniciales = (n) => { const l = String(n).split(/\s+/).filter(p => /^[\p{L}\d]/u.test(p) && !/^(de|del|la|las|el|los|y|al|bin|ibn|bent)$/i.test(p)); return (l.length > 1 ? l[0][0] + l[1][0] : (l[0] || '?').slice(0, 1)).toUpperCase(); };
async function guardaT(a, im, t) { const mio = (t.marco || '').includes('/') ? await marcoMio(t.marco) : null, d = await subeLienzo(dibujaT(im, t, mio), 'token-' + a.datos.nombre); if (d.error) throw new Error(d.error); a.token = d.archivo; a.token_hecho = t; }

const R_ = {a: null, cb: null, archivo: null, rec: null, w: 0, h: 0, t: {}, im: null, mio: null, turno: 0};
const fuenteT = (archivo) => [...P.imagenes].reverse().find(i => i.archivo === archivo);
function elegirRetrato(a, cb, sinRecorte, archivo) {
  const h = !archivo && a.token_hecho && a.retrato ? a.token_hecho : null; Object.assign(R_, {a, cb, archivo: archivo || h?.archivo || a.retrato || null, rec: h ? {x: h.x, y: h.y, lado: h.lado, w: h.w, h: h.h} : !archivo && a.recorte ? {...a.recorte} : null, sinRecorte: !!sinRecorte, t: {...ajusteT(a), ...(a.token_hecho || {})}, mio: null}); if (archivo) delete R_.t.fondo_de;
  g$('mr-t').textContent = sinRecorte ? `Elige ${a.datos.nombre}` : `Retrato y token: ${a.datos.nombre}`; g$('mt-o').hidden = !!sinRecorte || !SERV;
  const pag = a.datos.pag || 0, vistos = new Set(), gl = P.galeria || [];
  // las ilustraciones ya extraídas que también están en la galería (misma página y proporción) no se repiten, salvo que se hayan retocado
  const dup = (i) => !i.original && gl.some(q => q.pag === i.pag && Math.abs(q.ancho / q.alto - i.ancho / i.alto) < 0.05 * (i.ancho / i.alto));
  const items = [...(R_.archivo ? [{archivo: R_.archivo, min: gl.find(q => q.archivo === R_.archivo)?.min || R_.archivo, pag: fuenteT(R_.archivo)?.pag ?? gl.find(q => q.archivo === R_.archivo)?.pag, ahora: true}] : []), ...gl, ...P.imagenes.filter(i => i.tipo !== 'mapa' && !dup(i)).map(i => ({archivo: i.archivo, min: i.archivo, pag: i.pag}))]
    .filter(i => !vistos.has(i.archivo) && vistos.add(i.archivo)).sort((p, q) => !!q.ahora - !!p.ahora || Math.abs((p.pag || 0) - pag) - Math.abs((q.pag || 0) - pag) || (p.pag || 0) - (q.pag || 0));
  const gal = g$('mr-gal'); gal.innerHTML = items.length ? '' : '<p>No hay imágenes. Vuelve a extraer el PDF para tener la galería.</p>';
  items.forEach(it => { const f = $(`<figure class="${it.archivo === R_.archivo ? 'sel' : ''}"><img src="assets/${e(it.min)}" loading="lazy" alt="Imagen ${it.pag ? 'de la página ' + it.pag : 'propia'}"><small>${it.pag ? 'pág. ' + it.pag : 'propia'}</small></figure>`);
    f.onclick = () => { gal.querySelectorAll('.sel').forEach(z => z.classList.remove('sel')); f.classList.add('sel'); R_.archivo = it.archivo; R_.rec = null; delete R_.t.fondo_de; cargarRecorte(); }; gal.appendChild(f); });
  controlesT(); g$('mret').classList.add('on'); cargarRecorte();
}
function controlesT() { const t = R_.t, s = g$('mt-marco'); s.querySelectorAll('[data-mio]').forEach(o => o.remove()); [...new Set([...(P.marcos || []), ...((t.marco || '').includes('/') ? [t.marco] : [])])].forEach((m, i) => s.insertAdjacentHTML('beforeend', `<option data-mio value="${e(m)}">mío${i ? ' ' + (i + 1) : ''}</option>`));
  s.value = t.marco; g$('mt-color').value = t.color; g$('mt-color').disabled = !t.marco || t.marco.includes('/'); g$('mt-cf').checked = !!t.fondo; g$('mt-fondo').value = t.fondo || '#e8dcc0'; g$('mt-sale').checked = !!t.sale; g$('mt-sale').disabled = !t.marco; g$('mt-giro').value = t.giro || 0; g$('mt-esp').checked = !!t.espejo; g$('mt-giro').parentNode.querySelector('output').textContent = (t.giro || 0) + '°'; }
const leeT = () => { const t = R_.t; t.marco = g$('mt-marco').value; t.color = g$('mt-color').value; t.fondo = g$('mt-cf').checked ? g$('mt-fondo').value : ''; t.sale = g$('mt-sale').checked; t.giro = +g$('mt-giro').value; t.espejo = g$('mt-esp').checked; controlesT(); vistaT(); };
['marco', 'color', 'cf', 'fondo', 'sale', 'giro', 'esp'].forEach(k => g$('mt-' + k).addEventListener('input', leeT));
function vistaT() { cancelAnimationFrame(R_.turno); R_.turno = requestAnimationFrame(async () => { const v = g$('mt-v').getContext('2d'); v.clearRect(0, 0, LADO_T, LADO_T); if (R_.sinRecorte) return; const t = {...R_.t}, im = R_.archivo ? R_.im : iniciales(R_.a.datos.nombre); if (!im || R_.archivo && !R_.rec) return;
  try { const mio = (t.marco || '').includes('/') ? await marcoMio(t.marco) : null; v.clearRect(0, 0, LADO_T, LADO_T); v.drawImage(dibujaT(im, {...t, ...(R_.rec || {})}, mio), 0, 0); } catch (er) { aviso('No se ha podido abrir ese marco.', 6000, {tipo: 'mal'}); R_.t.marco = 'liso'; controlesT(); } }); }
function cargarRecorte() {
  const img = g$('mr-img'), rec = g$('mr-rec'); R_.im = null; g$('mt-fon').disabled = !R_.archivo;
  if (!R_.archivo) { img.removeAttribute('src'); rec.style.display = 'none'; vistaT(); return; }
  rec.style.display = R_.sinRecorte ? 'none' : 'block';
  img.onload = () => { R_.w = img.naturalWidth; R_.h = img.naturalHeight; R_.im = img; if (!R_.rec || R_.rec.w !== R_.w || R_.rec.h !== R_.h) R_.rec = encuadre(img); pintarRecorte(); };
  img.src = `assets/${R_.archivo}`;
}
function pintarRecorte() { const img = g$('mr-img'), k = img.clientWidth / R_.w, r = R_.rec, rec = g$('mr-rec'); if (!r) return;
  Object.assign(rec.style, {left: r.x * k + 'px', top: r.y * k + 'px', width: r.lado * k + 'px', height: r.lado * k + 'px'}); vistaT(); }
addEventListener('resize', () => { if (g$('mret').classList.contains('on')) pintarRecorte(); });
const creceT = (d) => { const r = R_.rec, n = Math.max(16, r.lado + d); r.x -= Math.round((n - r.lado) / 2); r.y -= Math.round((n - r.lado) / 2); r.lado = n; pintarRecorte(); };
g$('mr-rec').onpointerdown = (ev) => {
  ev.preventDefault(); const rec = g$('mr-rec'), k = g$('mr-img').clientWidth / R_.w, r = R_.rec, x0 = ev.clientX, y0 = ev.clientY, ini = {...r}; rec.focus({preventScroll: true});
  const tam = ev.target.tagName === 'I'; rec.setPointerCapture(ev.pointerId);
  rec.onpointermove = (m) => { const dx = (m.clientX - x0) / k, dy = (m.clientY - y0) / k;
    if (tam) r.lado = Math.max(16, Math.round(ini.lado + Math.max(dx, dy))); else { r.x = Math.round(ini.x + dx); r.y = Math.round(ini.y + dy); }
    pintarRecorte(); };
  rec.onpointerup = rec.onpointercancel = () => { rec.onpointermove = null; };
};
g$('mr-rec').onkeydown = (ev) => { const r = R_.rec, p = Math.max(1, Math.round(r.lado / (ev.shiftKey ? 10 : 50))), f = {ArrowLeft: () => r.x -= p, ArrowRight: () => r.x += p, ArrowUp: () => r.y -= p, ArrowDown: () => r.y += p, '+': () => creceT(p * 2), '-': () => creceT(-p * 2)}[ev.key]; if (f) { ev.preventDefault(); f(); pintarRecorte(); } };
g$('mr-in').addEventListener('wheel', (ev) => { if (!R_.rec) return; ev.preventDefault(); creceT(Math.round(R_.rec.lado * (ev.deltaY > 0 ? 0.08 : -0.08))); }, {passive: false});
const cerrarRet = () => g$('mret').classList.remove('on');
g$('mr-no').onclick = cerrarRet;
g$('mr-sin').onclick = () => { const a = R_.a; a.retrato = null; a.token = null; a.recorte = null; delete a.token_hecho; a.retrato_cambiado = true; cerrarRet(); R_.cb && R_.cb(); };
g$('mr-ok').onclick = async (ev) => { const a = R_.a; if (R_.sinRecorte || !SERV) { if (R_.archivo) { a.retrato = R_.archivo; a.recorte = R_.rec; a.token = null; delete a.token_hecho; a.retrato_cambiado = true; R_.cb && R_.cb(); } return cerrarRet(); }
  if (R_.archivo && !R_.im) return; const igual = a.token_hecho && a.retrato && a.token_hecho.archivo === R_.archivo, t = {...R_.t, ...(R_.rec || {}), archivo: R_.archivo};
  try { await ocupado(ev.currentTarget, 'Guardando…', () => guardaT(a, R_.archivo ? R_.im : iniciales(a.datos.nombre), t)); } catch (er) { return aviso(er.message, 9000, {tipo: 'mal'}); }
  if (!igual) a.retrato = R_.archivo; a.recorte = igual ? a.recorte : R_.rec; a.retrato_cambiado = true; try { localStorage.setItem('m2f-token', JSON.stringify({marco: t.marco.includes('/') ? 'liso' : t.marco, fondo: t.fondo, sale: t.sale})); } catch (_) {}
  cerrarRet(); R_.cb && R_.cb(); aviso('Token guardado.', 2500, {tipo: 'bien'}); };
g$('mt-fon').onclick = () => { const x = fuenteT(R_.archivo); editarFondo(R_.archivo, R_.a.datos.nombre, x?.fondo_de || R_.t.fondo_de, (d) => { const de = x?.fondo_de || R_.t.fondo_de || R_.archivo; R_.t.fondo_de = de; R_.archivo = d.archivo; g$('mr-gal').querySelector('.sel img')?.setAttribute('src', 'assets/' + d.archivo); cargarRecorte(); }); };
g$('mt-mio').onclick = () => pedirArchivos(async (l) => { const d = l[0] && await post(`/api/imagen/${PID}/subir?nombre=` + encodeURIComponent('marco-' + l[0].name), l[0]); if (!d) return; if (d.error) return aviso(d.error, 9000, {tipo: 'mal'}); (P.marcos ??= []).push(d.archivo); R_.t.marco = d.archivo; sucio(); controlesT(); vistaT(); });
window.addEventListener('keydown', (ev) => { if (ev.key !== 'Escape' || M_.x || document.querySelector('dialog[open]')) return; if (g$('mimg').classList.contains('on')) g$('mimg').classList.remove('on'); else cerrarRet(); });

// ----- los de todos a la vez
function generarTokens() {
  const l = P.actores.filter(a => a.incluir !== false), con = l.filter(a => a.retrato), sin = l.filter(a => !a.retrato && !(a.usar_sistema && a.en_sistema)), t0 = ajusteT({}), d = document.createElement('dialog'); d.className = 'tokens'; d.setAttribute('aria-label', 'Hacer los tokens');
  const n = (k, u, v) => `${k} ${k === 1 ? u : v}`;
  d.innerHTML = `<form method="dialog"><h3 style="padding:14px 18px 6px;margin:0">Hacer los tokens</h3><div class="mues"><canvas width="512" height="512"></canvas><canvas width="512" height="512"></canvas></div><div class="opc"><label>Marco<select name="marco">${[...g$('mt-marco').options].filter(o => !o.dataset.mio).map(o => `<option value="${o.value}" ${o.value === t0.marco ? 'selected' : ''}>${o.text}</option>`).join('')}${(P.marcos || []).map((m, i) => `<option value="${e(m)}">mío${i ? ' ' + (i + 1) : ''}</option>`).join('')}</select></label>
    <label><input type="color" name="PNJ" value="${COL_T.PNJ}"> Personajes</label><label><input type="color" name="Criaturas" value="${COL_T.Criaturas}"> Criaturas</label><label><input type="color" name="fondo" value="${t0.fondo || '#e8dcc0'}"> Fondo</label>
    <label><input type="checkbox" name="quita" checked> Quitar antes el fondo de la imagen, si es de un solo color</label><label><input type="checkbox" name="ini" checked> Con sus iniciales los que no tienen retrato (${sin.length})</label><label><input type="checkbox" name="todos"> Rehacer también los tokens que ya hiciste (${l.filter(a => a.token_hecho).length})</label>
    <p class="ficha">${n(con.length, 'tiene', 'tienen')} retrato. Los que usan la ficha del compendio y no tienen retrato conservan su icono.</p></div><div class="pie"><button value="no">Cancelar</button><button class="pri" value="si">Hacer los tokens</button></div></form>`;
  const f = d.querySelector('form'), op = () => Object.fromEntries([...f.elements].filter(x => x.name).map(x => [x.name, x.type === 'checkbox' ? x.checked : x.value]));
  const muestra = async () => { const o = op(), mio = o.marco.includes('/') ? await marcoMio(o.marco).catch(() => null) : null; d.querySelectorAll('canvas').forEach((c, i) => { const q = c.getContext('2d'); q.clearRect(0, 0, 512, 512); q.drawImage(dibujaT(i ? 'C' : 'PJ', {marco: o.marco, color: o[i ? 'Criaturas' : 'PNJ'], fondo: o.fondo}, mio), 0, 0); }); };
  f.addEventListener('input', muestra); d.onclose = () => { d.remove(); if (d.returnValue === 'si') hazTokens(op(), con, sin); }; document.body.appendChild(d); d.showModal(); muestra();
}
async function hazTokens(o, con, sin) {
  const l = [...con, ...(o.ini ? sin : [])].filter(a => o.todos || !a.token_hecho), mal = []; let n = 0;
  for (const a of l) { aviso(`Haciendo los tokens: ${n + mal.length + 1} de ${l.length}…`, 0); const h = a.token_hecho && a.retrato ? a.token_hecho : {};
    try { const t = {marco: o.marco, color: o[a.carpeta] || o.PNJ, fondo: o.fondo, sale: false, giro: h.giro || 0, espejo: !!h.espejo, archivo: a.retrato || null}; let im = iniciales(a.datos.nombre);
      if (a.retrato) { t.archivo = h.archivo || a.retrato; im = await abreImg('assets/' + t.archivo); let r = h.lado ? {x: h.x, y: h.y, lado: h.lado, w: h.w, h: h.h} : a.recorte?.lado && a.recorte.w === im.naturalWidth ? {...a.recorte} : null; if (h.fondo_de) t.fondo_de = h.fondo_de;
        const c = o.quita && !h.archivo && sinFondoSolo(im); if (c) { const d = await subeLienzo(c, 'sin-fondo-' + a.datos.nombre); if (d.error) throw new Error(d.error); t.fondo_de = t.archivo; t.archivo = d.archivo; im = c; } Object.assign(t, r || encuadre(im)); }
      await guardaT(a, im, t); a.retrato_cambiado = a.retrato_cambiado || !!a.retrato; n++; } catch (er) { mal.push(a.datos.nombre); } }
  if (n) sucio(); repintarActores(); aviso(!l.length ? 'Todos tienen ya su token.' : `${n === 1 ? 'Un token hecho' : `${n} tokens hechos`}.` + (mal.length ? ` No se han podido hacer: ${mal.join(', ')}.` : ''), 9000, {tipo: mal.length ? 'mal' : 'bien'});
}
"""
