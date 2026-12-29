"""Editor · imágenes: rejilla con filtros y acciones en grupo, visor, recorte/giro/ajustes, subida y recortes de páginas del PDF."""

CSS = r"""
.ibar{display:flex;gap:7px;align-items:center;flex-wrap:wrap;position:sticky;top:var(--alto,58px);background:var(--fondo);z-index:2;margin:-20px 0 8px;padding:14px 0 9px}.ibar .fbus{width:220px}.ibar label{font-size:13.5px;color:var(--tinta2);display:inline-flex;align-items:center;gap:6px}
.igrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(var(--tam,220px),1fr));gap:14px}.im{background:var(--papel);border:1px solid var(--linea);border-radius:4px;display:flex;flex-direction:column;position:relative;min-width:0}.im.sel{border-color:var(--azul);box-shadow:0 0 0 2px var(--azul)}
.im .v{height:calc(var(--tam,220px)*.78);background:var(--papel2) repeating-conic-gradient(var(--linea2) 0 25%,transparent 0 50%) 0 0/16px 16px;display:block;border:0;border-radius:3px 3px 0 0;padding:0;cursor:zoom-in;width:100%;position:relative}.im .v img{width:100%;height:100%;object-fit:contain;display:block}
.im.off .v img{opacity:.3}.im .v .m{position:absolute;right:6px;bottom:6px;background:var(--roca);color:#fff;font-size:12px;padding:1px 7px;border-radius:3px}.im .marcar{position:absolute;left:8px;top:8px;width:20px;height:20px;z-index:1;opacity:0}.im:hover .marcar,.im .marcar:checked,.im .marcar:focus-visible{opacity:1}
.im .d{padding:8px 10px 10px;display:grid;gap:6px;align-content:start}.im .d input[type=text]{border-color:transparent;background:none;padding:2px 4px;margin:0 -5px;font-weight:600;width:calc(100% + 10px)}.im .d input[type=text]:hover,.im .d input[type=text]:focus{border-color:var(--linea);background:var(--papel)}.im small{line-height:1.4}
.im .a{display:flex;gap:5px;align-items:center}.im .a>:last-child{margin-left:auto}.seg{display:inline-flex}.seg button{padding:3px 9px;font-size:13px;border-radius:0;margin-left:-1px}.seg button:first-child{border-radius:4px 0 0 4px;margin:0}.seg button:last-child{border-radius:0 4px 4px 0}.seg button[aria-pressed=true]{background:var(--azul);color:var(--sobre-azul);border-color:var(--azul);position:relative}
.isep{display:flex;gap:10px;align-items:baseline;margin:26px 0 10px;border-top:2px solid var(--linea);padding-top:14px}.isep h3{margin:0}
#visor{position:fixed;inset:0;background:#0a141bf2;z-index:30;display:none;flex-direction:column;color:#fff}#visor.on{display:flex}#visor .c{display:flex;gap:8px;align-items:center;padding:9px 14px}#visor .c b{flex:1;font:600 20px var(--titulo);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#visor button{background:none;border-color:#ffffff55;color:#fff}#visor button:hover{border-color:#fff}
#visor .z{flex:1;overflow:hidden;position:relative;cursor:grab;touch-action:none}#visor .z img{position:absolute;transform-origin:0 0;max-width:none}
#mimg .caja,#mmapa .caja{max-width:none;height:100%}#mimg .lienzo{display:grid;place-items:center;overflow:hidden;padding:16px}#ie-c{position:relative;touch-action:none;line-height:0}#ie-c canvas,#ie-c>img{display:block;user-select:none;-webkit-user-drag:none}
#ie-r{position:absolute;box-shadow:0 0 0 9999px #000a;outline:2px solid #fff;cursor:move}#ie-r::before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,transparent 33.2%,#fff6 33.2% 33.5%,transparent 33.5% 66.5%,#fff6 66.5% 66.8%,transparent 66.8%),linear-gradient(transparent 33.2%,#fff6 33.2% 33.5%,transparent 33.5% 66.5%,#fff6 66.5% 66.8%,transparent 66.8%)}
#ie-r i{position:absolute;width:16px;height:16px;background:#fff;border:2px solid var(--roca);margin:-8px}#ie-c.recto #ie-r{display:none}#ie-c.recto{cursor:crosshair}#ie-c svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.lado label.r{display:grid;grid-template-columns:1fr auto;gap:0 8px}.lado label.r input{grid-column:1/-1;width:100%;padding:0}
dialog.elige{width:min(720px,calc(100vw - 32px))}dialog.elige.img{width:min(1050px,calc(100vw - 32px))}dialog.elige .cab2{padding:14px 18px 10px;display:grid;gap:10px;border-bottom:1px solid var(--linea)}dialog.elige .cab2 h3{margin:0}dialog.elige ul{list-style:none;margin:0;padding:6px;max-height:55vh;overflow:auto}
dialog.elige li{padding:7px 12px;cursor:pointer;display:flex;gap:10px;align-items:center;border-radius:3px}dialog.elige li.on{background:var(--azul-f)}dialog.elige li small{margin-left:auto}dialog.elige li img{width:34px;height:34px;object-fit:cover;border-radius:50%}dialog.elige.img ul{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:8px;padding:12px}
dialog.elige.img li{flex-direction:column;align-items:stretch;gap:4px;border:1px solid var(--linea);padding:6px;font-size:13px}dialog.elige.img li img{width:100%;height:110px;object-fit:contain;border-radius:0;background:var(--papel2)}dialog.varias li{padding:0;position:relative}dialog.varias li label{display:grid;gap:4px;padding:6px;cursor:pointer;grid-template-columns:auto 1fr}dialog.varias li img{grid-column:1/-1;grid-row:1}dialog.varias li span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}dialog.varias li small{grid-column:2;margin:0}dialog.varias li.on{outline:2px solid var(--azul)}dialog.varias li b{position:absolute;right:10px;top:10px;background:var(--azul);color:var(--sobre-azul);border-radius:4px;padding:0 7px}dialog.varias li b:empty{display:none}dialog.elige .pie{padding:10px 18px;margin:0;border-top:1px solid var(--linea)}
body.suelta-img::after{content:"Suelta las imágenes para añadirlas";position:fixed;inset:0;z-index:70;background:#174e7ceb;color:#fff;display:grid;place-items:center;font:600 38px var(--titulo);pointer-events:none;border:10px dashed #ffffff80}
"""

HTML = r"""<div id="visor" role="dialog" aria-label="Visor de imágenes"><div class="c"><b></b><button data-v="menos" aria-label="Alejar">−</button><button data-v="mas" aria-label="Acercar">+</button><button data-v="cabe">Encajar</button><button data-v="ant" aria-label="Anterior">__I:arrow-left__</button><button data-v="sig" aria-label="Siguiente">__I:arrow-right__</button><button data-v="x" aria-label="Cerrar">__I:x__</button></div><div class="z"><img alt="" draggable="false"></div></div>
<div class="modal" id="mimg" role="dialog" aria-label="Editar imagen"><div class="caja"><h3><span id="ie-t"></span><button id="ie-no">Cancelar</button><button id="ie-copia">Guardar como copia</button><button class="pri" id="ie-ok">Guardar</button></h3>
<div class="cuerpo"><div class="lienzo" id="ie-l"><div id="ie-c"><canvas id="ie-v"></canvas><svg id="ie-s"></svg><div id="ie-r"><i data-h="nw" style="left:0;top:0;cursor:nwse-resize"></i><i data-h="ne" style="left:100%;top:0;cursor:nesw-resize"></i><i data-h="sw" style="left:0;top:100%;cursor:nesw-resize"></i><i data-h="se" style="left:100%;top:100%;cursor:nwse-resize"></i></div></div></div>
<div class="lado"><div id="ie-pag"><h4>Página del PDF</h4><div class="dbot"><button class="p" id="ie-pa" aria-label="Página anterior">__I:arrow-left__</button><input type="number" id="ie-pn" min="1" aria-label="Página"><button class="p" id="ie-ps" aria-label="Página siguiente">__I:arrow-right__</button></div>
<p class="ficha">Arrastra para marcar la zona que quieres. Sirve para mapas que el PDF dibuja por trozos o que no se detectaron.</p><label>Guardar como<select id="ie-pt"><option value="mapa">mapa</option><option value="ilustracion">ilustración</option></select></label></div>
<div id="ie-aj"><h4>Recortar</h4><p class="ficha" id="ie-m"></p><button class="p" id="ie-todo">Quitar el recorte</button>
<h4>Girar</h4><div class="dbot"><button class="p" id="ie-gi">90° a la izquierda</button><button class="p" id="ie-gd">90° a la derecha</button><button class="p" id="ie-es" aria-pressed="false">Espejo</button></div>
<label class="r">Enderezar <output id="ie-ao"></output><input type="range" id="ie-a" min="-15" max="15" step="0.1" value="0"></label><button class="p" id="ie-rec">Enderezar con una línea</button><p class="ficha" id="ie-ra" hidden>Traza una línea sobre algo que debería estar recto, en horizontal o en vertical.</p>
<h4>Ajustar</h4><label class="r">Brillo <output></output><input type="range" id="ie-b" min="0.4" max="2" step="0.05" value="1"></label><label class="r">Contraste <output></output><input type="range" id="ie-k" min="0.4" max="2.6" step="0.05" value="1"></label><label class="r">Nitidez al guardar <output></output><input type="range" id="ie-n" min="1" max="3" step="0.25" value="1"></label>
<label><span><input type="checkbox" id="ie-g"> blanco y negro</span></label><label><span><input type="checkbox" id="ie-i"> invertir los colores</span></label><button class="p" id="ie-cero">Deshacer los ajustes</button><p class="ficha" id="ie-av"></p></div></div></div></div></div>
<input type="file" id="ie-fich" accept="image/*" multiple hidden>"""

JS = r"""
// ---------- imágenes: rejilla, visor, edición y subida
const ti2 = pestana('img', 'Imágenes', P.imagenes.length);
const PID = encodeURIComponent(window.M2F_PROYECTO || ''), mini = (a) => `assets/${e(a)}${SERV ? '?mini' : ''}`;
const imgApi = (accion, datos) => post(`/api/imagen/${PID}/${accion}`, JSON.stringify(datos), 'application/json');
const I_ = {sel: new Set(), q: '', f: '', tam: 220};
try { I_.tam = +localStorage.getItem('m2f-tam-img') || 220; } catch (_) {}
function nuevaImagen(it, tipo, nombre) {
  P.imagenes.push({archivo: it.archivo, pag: it.pag ?? null, ancho: it.ancho, alto: it.alto, tipo, incluir: true, zonas: [], nombre: nombre || (tipo === 'mapa' ? 'Mapa' : 'Ilustración') + (it.pag ? ` (pág. ${it.pag})` : ''), manual: true});
  tabs.img[0].querySelector('small').textContent = P.imagenes.length; contarMapas(); return P.imagenes.length - 1;
}
function anadirDeGaleria(it, tipo) { const k = P.imagenes.findIndex(i => i.archivo === it.archivo); if (k < 0) return nuevaImagen(it, tipo); P.imagenes[k].tipo = tipo; P.imagenes[k].incluir = true; return k; }
const contarMapas = () => { tabs.esc[0].querySelector('small').textContent = P.imagenes.filter(x => x.tipo === 'mapa' && x.incluir !== false).length; };
// imágenes de la galería que ya están entre las detectadas (otro archivo, misma página y proporción)
const yaDetectada = (q) => P.imagenes.some(i => { const o = i.original || i; return o.archivo === q.archivo || i.archivo === q.archivo || (i.pag === q.pag && o.ancho && Math.abs(q.ancho / q.alto - o.ancho / o.alto) < 0.05 * (o.ancho / o.alto)); });
function usosImagen(k) { const x = P.imagenes[k], u = []; P.diario.forEach(p => { if (p.bloques.some(b => b.t === 'img' && b.imagen === k)) u.push('diario: ' + p.nombre); });
  P.actores.forEach(a => { if (a.retrato && a.retrato === x.archivo) u.push('retrato de ' + a.datos.nombre); }); if (P.portada === x.archivo) u.push('portada'); return u; }
function pintarImagenes() {
  const gal = (P.galeria || []).filter(i => !yaDetectada(i));
  ti2.innerHTML = `<div class="ibar"><input type="text" class="fbus" placeholder="Buscar por nombre o página…" aria-label="Buscar imagen"><select class="ffil" aria-label="Qué imágenes se ven"><option value="">Todas</option><option value="mapa">Mapas</option><option value="ilustracion">Ilustraciones</option><option value="libre">Sin usar en el diario</option><option value="exc">Excluidas</option></select>
    <label>Tamaño <input type="range" class="tam" min="140" max="420" step="20" value="${I_.tam}" style="width:110px;padding:0"></label>${SERV ? `<button class="p" data-a="subir">${ico('upload')} Añadir imágenes</button>${window.M2F_PDF ? `<button class="p" data-a="pagina">${ico('scan')} Sacar de una página del PDF</button>` : ''}` : ''}<span class="fcuenta ficha"></span></div>
    <div class="ibar lote" hidden style="top:calc(var(--alto,58px) + 50px);margin:0 0 8px"><b class="n"></b><button class="p" data-l="mapa">Son mapas</button><button class="p" data-l="ilustracion">Son ilustraciones</button><button class="p" data-l="si">Incluir</button><button class="p" data-l="no">Excluir</button>${SERV ? '<button class="p" data-l="unir">Unir en un mapa…</button><button class="p" data-l="fondo">Quitar el fondo</button>' : ''}<button class="p" data-l="diario">Insertar en el diario…</button><button class="p" data-l="todas">Elegir todas</button><button class="p" data-l="nada">Cancelar</button></div>
    <div class="igrid g1"></div>${(P.galeria || []).length ? `<div class="isep"><h3>Más imágenes del PDF</h3><small>${gal.length ? 'No están en el módulo. Añade las que falten como mapa o como ilustración.' : 'Ya están todas en el módulo.'}</small></div><div class="igrid g2"></div>` : ''}`;
  const q = (s) => ti2.querySelector(s); ti2.style.setProperty('--tam', I_.tam + 'px'); q('.fbus').value = I_.q; q('.ffil').value = I_.f;
  q('.fbus').oninput = () => { I_.q = q('.fbus').value; filtrarImg(); }; q('.ffil').onchange = () => { I_.f = q('.ffil').value; filtrarImg(); };
  q('.tam').oninput = () => { I_.tam = +q('.tam').value; ti2.style.setProperty('--tam', I_.tam + 'px'); try { localStorage.setItem('m2f-tam-img', I_.tam); } catch (_) {} };
  ['.fbus', '.ffil', '.tam'].forEach(s => ['input', 'change'].forEach(t => q(s).addEventListener(t, ev => ev.stopPropagation())));
  if (SERV) { q('[data-a=subir]').onclick = () => pedirArchivos(l => subirImagenes(l)); if (window.M2F_PDF) q('[data-a=pagina]').onclick = () => sacarDePagina(1); }
  P.imagenes.forEach((x, k) => q('.g1').appendChild(tarjetaImagen(x, k)));
  if (!P.imagenes.length) q('.g1').innerHTML = '<p class="avisos" style="grid-column:1/-1">No se ha detectado ninguna imagen. Añádelas desde «Más imágenes del PDF», súbelas o sácalas de una página.</p>';
  gal.forEach(it => { const f = $(`<div class="im" data-n="pag. ${it.pag}"><button class="v" title="Ver en grande"><img src="${mini(it.min)}" loading="lazy" alt="Imagen de la página ${it.pag}"></button><div class="d"><small>Pág. ${it.pag}, ${it.ancho} × ${it.alto}</small><div class="a"><button class="p" data-t="mapa">${ico('plus')} Mapa</button><button class="p" data-t="ilustracion">${ico('plus')} Ilustración</button></div></div></div>`);
    f.querySelector('.v').onclick = () => abrirVisor(gal.map(g => ({archivo: g.archivo, nombre: `Página ${g.pag}`})), gal.indexOf(it));
    f.querySelectorAll('[data-t]').forEach(b => b.onclick = () => { anadirDeGaleria(it, b.dataset.t); sucio(); pintarImagenes(); aviso(b.dataset.t === 'mapa' ? 'Añadida como mapa.' : 'Añadida como ilustración.'); }); q('.g2').appendChild(f); });
  ti2.querySelectorAll('[data-l]').forEach(b => b.onclick = () => loteImg(b.dataset.l)); filtrarImg();
}
function filtrarImg() { const q = llano(I_.q.trim()), usadas = new Set(P.diario.flatMap(p => p.bloques.filter(b => b.t === 'img').map(b => b.imagen))); let n = 0;
  ti2.querySelectorAll('.g1 .im').forEach(f => { const k = +f.dataset.k, x = P.imagenes[k], ok = (!q || llano(x.nombre + ' pag. ' + x.pag).includes(q)) && (!I_.f || (I_.f === 'exc' ? x.incluir === false : I_.f === 'libre' ? !usadas.has(k) && x.incluir !== false : x.tipo === I_.f)); f.hidden = !ok; n += ok; });
  ti2.querySelectorAll('.g2 .im').forEach(f => f.hidden = !!(I_.f || (q && !llano(f.dataset.n).includes(q)))); const c = ti2.querySelector('.fcuenta'); if (c) c.textContent = `${n} de ${P.imagenes.length}`;
  const l = ti2.querySelector('.lote'); if (l) { l.hidden = !I_.sel.size; l.querySelector('.n').textContent = I_.sel.size === 1 ? '1 elegida' : I_.sel.size + ' elegidas'; } }
function tarjetaImagen(x, k) {
  const f = $(`<div class="im" data-k="${k}"><input type="checkbox" class="marcar" aria-label="Elegir"><button class="v" title="Ver en grande"><img src="${mini(x.archivo)}" loading="lazy" alt=""></button>
    <div class="d"><input type="text" aria-label="Nombre de la imagen"><small></small><div class="a"><span class="seg"><button data-t="mapa">Mapa</button><button data-t="ilustracion">Ilustración</button></span><button class="p" data-a="mas" aria-label="Más acciones" title="Más acciones" aria-haspopup="menu">${ico('ellipsis')}</button></div>${x.texto_cerca ? `<details class="frg"><summary>Texto del PDF</summary><div class="ficha">${e(x.texto_cerca)}</div></details>` : ''}</div></div>`);
  const nom = f.querySelector('input[type=text]'); nom.value = x.nombre; nom.oninput = () => { x.nombre = nom.value; };
  const pinta = () => { f.classList.toggle('off', x.incluir === false); f.classList.toggle('sel', I_.sel.has(k)); f.querySelector('.marcar').checked = I_.sel.has(k); f.querySelector('.v .m')?.remove();
    if (x.incluir === false) f.querySelector('.v').insertAdjacentHTML('beforeend', '<span class="m">Excluida</span>'); f.querySelectorAll('[data-t]').forEach(b => b.setAttribute('aria-pressed', b.dataset.t === x.tipo));
    const u = usosImagen(k), s = f.querySelector('small'); s.textContent = [x.pag ? `Pág. ${x.pag}` : 'Añadida por ti', x.tipo === 'mapa' ? resumenMapa(x) : u.length ? 'en ' + u.slice(0, 2).join(' y ') + (u.length > 2 ? ` y ${u.length - 2} más` : '') : 'sin usar en el diario'].join(', '); s.title = u.join('\n'); };
  pinta(); f.querySelector('.marcar').onchange = (ev) => { ev.stopPropagation(); ev.target.checked ? I_.sel.add(k) : I_.sel.delete(k); pinta(); filtrarImg(); };
  f.querySelector('.v').onclick = (ev) => { if (I_.sel.size && (ev.shiftKey || ev.ctrlKey || ev.metaKey)) { I_.sel.has(k) ? I_.sel.delete(k) : I_.sel.add(k); pinta(); filtrarImg(); return; } const l = [...ti2.querySelectorAll('.g1 .im:not([hidden])')].map(q => +q.dataset.k); abrirVisor(l.map(j => P.imagenes[j]), l.indexOf(k)); };
  f.querySelectorAll('[data-t]').forEach(b => b.onclick = () => { x.tipo = b.dataset.t; if (x.tipo === 'mapa') x.incluir = true; sucio(); pinta(); contarMapas(); });
  f.querySelector('[data-a=mas]').onclick = (ev) => menu(ev.currentTarget, [x.tipo === 'mapa' && ['map', 'Editar el mapa: pines, muros y luces', () => editarMapa(x, pinta)], SERV && ['crop', 'Recortar, girar o ajustar', () => editarImagen(x, () => pintarImagenes())], SERV && Math.max(x.ancho || 0, x.alto || 0) < 3000 && ['wand-sparkles', 'Duplicar la resolución', () => ampliarImagen(x)], SERV && ['scissors', 'Quitar el fondo…', () => quitarFondo(x, () => pintarImagenes())], x.original && ['undo-2', 'Volver a la imagen original', () => { volverOriginal(x); pintarImagenes(); }], '-',
    ['scroll-text', 'Insertar en el diario…', () => insertarEnDiario([k])], ['users', 'Usar como retrato de…', () => elegirDe('¿De quién es este retrato?', P.actores.map((a, i) => ({t: a.datos.nombre, s: a.carpeta, img: a.token || a.retrato, v: i})), (i) => elegirRetrato(P.actores[i], () => { sucio(); repintarActores(); pinta(); }, false, x.archivo))],
    x.tipo !== 'mapa' && [VER_ICO[verDe(x, 'laminas')], `Jugadores: ${VER[verDe(x, 'laminas')].toLowerCase()}…`, () => menuVer(f.querySelector('[data-a=mas]'), x, 'laminas', pinta)],
    ['star', 'Usar como portada', () => { P.portada = x.archivo; sucio(); pintarPortada(); pinta(); aviso('Es la portada del módulo y del mundo.'); }], '-', ['ban', x.incluir === false ? 'Volver a incluirla en el módulo' : 'Excluirla del módulo', () => { x.incluir = x.incluir === false; sucio(); pinta(); contarMapas(); }]]);
  return f;
}
async function ampliarImagen(x) {
  aviso(`Mejorando «${x.nombre}»… Puede tardar un minuto; puedes seguir trabajando.`, 0); const d = await imgApi('nitida', {archivo: x.archivo}); if (d.error) return aviso(d.error, 9000, {tipo: 'mal'});
  const k = d.ancho / (x.ancho || d.ancho), c = x.cuadricula; if (!x.original) x.original = Object.fromEntries(CAPAS.map(n => [n, copia(x[n])]).filter(([, v]) => v !== undefined)); Object.assign(x, {archivo: d.archivo, ancho: d.ancho, alto: d.alto}); delete x.fondo_de;
  if (c) { ['casilla_px', 'offset_x', 'offset_y'].forEach(n => { if (c[n] !== undefined) c[n] *= k; }); if (c.escala) c.escala /= k; }
  sucio(); pintarImagenes(); aviso(`«${x.nombre}» mide ahora ${d.ancho} × ${d.alto} px.`, 5000, {tipo: 'bien'});
}
function loteImg(a) { const l = [...I_.sel]; if (a === 'todas') { ti2.querySelectorAll('.g1 .im:not([hidden])').forEach(f => I_.sel.add(+f.dataset.k)); pintarImagenes(); return; }
  if (a === 'fondo') { I_.sel.clear(); return quitarFondos(l); }
  if (a === 'unir') { I_.sel.clear(); pintarImagenes(); return unirImagenes(l); }
  if (a === 'diario') { insertarEnDiario(l.sort((x, y) => x - y)); I_.sel.clear(); pintarImagenes(); return; }
  if (a !== 'nada') { l.forEach(k => { const x = P.imagenes[k]; if (a === 'si' || a === 'no') x.incluir = a === 'si'; else x.tipo = a; }); sucio(); contarMapas(); } I_.sel.clear(); pintarImagenes(); }
function insertarEnDiario(ks) { elegirDe('¿En qué página del diario?', P.diario.map((p, i) => ({t: p.nombre, s: p.pag ? 'pág. ' + p.pag : '', v: i})), (i) => { ks.forEach(k => { P.imagenes[k].incluir = true; P.diario[i].bloques.push({t: 'img', imagen: k}); }); sucio(); if (pintada('dia')) pintarDiario(); if (pintada('img')) pintarImagenes();
  aviso(`Al final de «${P.diario[i].nombre}».`, 6000, {acciones: [['Ir a la página', () => irAPagina(i, 1e9)]]}); }); }
// ----- subir (botón, soltar o pegar)
function pedirArchivos(cb) { const i = g$('ie-fich'); i.value = ''; i.onchange = () => cb([...i.files]); i.click(); }
async function subirImagenes(l, tipo = 'ilustracion', callado) {
  const out = []; for (const f of l.filter(f => f.type.startsWith('image/') || /\.(png|jpe?g|webp|gif|bmp|tiff?)$/i.test(f.name))) { const d = await post(`/api/imagen/${PID}/subir?nombre=` + encodeURIComponent(f.name || 'imagen'), f); if (d.error) { aviso(d.error, 9000, {tipo: 'mal'}); continue; } out.push(nuevaImagen(d, tipo, (f.name || 'Imagen').replace(/\.\w+$/, '').replace(/[_-]+/g, ' '))); }
  if (out.length) { sucio(); if (pintada('img')) pintarImagenes(); if (!callado) aviso(out.length === 1 ? 'Imagen añadida.' : `${out.length} imágenes añadidas.`, 2500, {tipo: 'bien'}); } return out;
}
if (SERV) { let n = 0; const vale = (ev) => tabs.img[1].classList.contains('on') && !document.querySelector('.modal.on') && [...(ev.dataTransfer?.types || [])].includes('Files');
  addEventListener('dragenter', (ev) => { if (vale(ev)) { n++; document.body.classList.add('suelta-img'); } }); addEventListener('dragleave', (ev) => { if (vale(ev) && --n <= 0) { n = 0; document.body.classList.remove('suelta-img'); } });
  addEventListener('dragover', (ev) => { if ([...(ev.dataTransfer?.types || [])].includes('Files')) ev.preventDefault(); }); addEventListener('drop', (ev) => { n = 0; document.body.classList.remove('suelta-img'); if (![...(ev.dataTransfer?.types || [])].includes('Files')) return; ev.preventDefault(); if (vale(ev)) subirImagenes([...ev.dataTransfer.files]); });
  addEventListener('paste', (ev) => { const f = [...(ev.clipboardData?.files || [])]; if (f.length && tabs.img[1].classList.contains('on') && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { ev.preventDefault(); subirImagenes(f); } }); }
// ----- elegir de una lista (con buscador): fichas, páginas, imágenes…
function elegirDe(titulo, items, cb, {imagenes = false, extra = []} = {}) {
  const d = document.createElement('dialog'); d.className = 'elige' + (imagenes ? ' img' : ''); d.innerHTML = `<div class="cab2"><h3>${e(titulo)}</h3><input type="text" placeholder="Buscar…" aria-label="Buscar"></div><ul></ul><div class="pie"></div>`; document.body.appendChild(d);
  const inp = d.querySelector('input'), ul = d.querySelector('ul'), pie = d.querySelector('.pie'); let l = [], k = 0; items.forEach(o => o._l = llano(o.t + ' ' + (o.s || '')));
  const pinta = () => { const q = llano(inp.value.trim()); l = items.filter(o => !q || o._l.includes(q)).slice(0, 300); k = 0; ul.innerHTML = l.map((o, i) => `<li data-k="${i}" class="${i ? '' : 'on'}">${o.img ? `<img src="${mini(o.img)}" loading="lazy" alt="">` : o.i ? ico(o.i) : ''}<span>${e(o.t)}</span>${o.s ? `<small>${e(o.s)}</small>` : ''}</li>`).join('') || '<p style="padding:0 12px">No hay nada con ese nombre.</p>'; };
  const el = (n) => { if (l[n]) { d.close(); cb(l[n].v, l[n]); } }; inp.oninput = pinta; ul.onclick = (ev) => { const x = ev.target.closest('[data-k]'); if (x) el(+x.dataset.k); };
  inp.onkeydown = (ev) => { if (ev.key === 'Enter') { ev.preventDefault(); el(k); } else if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); if (!l.length) return; ul.children[k].classList.remove('on'); k = (k + (ev.key === 'ArrowDown' ? 1 : -1) + l.length) % l.length; ul.children[k].classList.add('on'); ul.children[k].scrollIntoView({block: 'nearest'}); } };
  extra.forEach(([t, f]) => { const b = document.createElement('button'); b.textContent = t; b.onclick = () => { d.close(); f(); }; pie.appendChild(b); }); const c = document.createElement('button'); c.textContent = 'Cancelar'; c.onclick = () => d.close(); pie.appendChild(c);
  d.addEventListener('input', ev => ev.stopPropagation()); d.onclose = () => d.remove(); pinta(); d.showModal(); inp.focus();
}
function elegirImagen(cb) {
  const its = [...P.imagenes.map((x, k) => ({t: x.nombre, s: x.pag ? 'pág. ' + x.pag : '', img: x.archivo, v: k})), ...(P.galeria || []).filter(q => !yaDetectada(q)).map(q => ({t: 'Página ' + q.pag, s: 'del PDF', img: q.min, v: q}))];
  const fin = (v) => cb(typeof v === 'number' ? v : anadirDeGaleria(v, 'ilustracion'));
  elegirDe('Elige una imagen', its, fin, {imagenes: true, extra: SERV ? [['Subir una imagen…', () => pedirArchivos(async l => { const r = await subirImagenes(l.slice(0, 1), 'ilustracion', true); if (r.length) cb(r[0]); })], ...(window.M2F_PDF ? [['Sacarla de una página…', () => sacarDePagina((P.diario[D_.pag] || {}).pag || 1, 'ilustracion', cb)]] : [])] : []});
}
// ----- visor
const V_ = {l: [], i: 0, z: 1, x: 0, y: 0};
function abrirVisor(l, i) { V_.l = l; V_.i = Math.max(0, i); g$('visor').classList.add('on'); verImg(); }
function verImg() { const o = V_.l[V_.i], v = g$('visor'), im = v.querySelector('.z img'); v.querySelector('b').textContent = `${o.nombre || ''}${V_.l.length > 1 ? `  (${V_.i + 1} de ${V_.l.length})` : ''}`; im.onload = () => cabeImg(); im.src = 'assets/' + o.archivo; }
function cabeImg() { const c = g$('visor').querySelector('.z'), im = c.firstChild; V_.z = Math.min(c.clientWidth / im.naturalWidth, c.clientHeight / im.naturalHeight, 3) * .97; V_.x = (c.clientWidth - im.naturalWidth * V_.z) / 2; V_.y = (c.clientHeight - im.naturalHeight * V_.z) / 2; mueveImg(); }
const mueveImg = () => { g$('visor').querySelector('.z img').style.transform = `translate(${V_.x}px,${V_.y}px) scale(${V_.z})`; };
function zoomImg(f, cx, cy) { const c = g$('visor').querySelector('.z'); cx ??= c.clientWidth / 2; cy ??= c.clientHeight / 2; const z = Math.max(.05, Math.min(12, V_.z * f)); V_.x = cx - (cx - V_.x) * z / V_.z; V_.y = cy - (cy - V_.y) * z / V_.z; V_.z = z; mueveImg(); }
const pasaImg = (d) => { V_.i = (V_.i + d + V_.l.length) % V_.l.length; verImg(); }, cierraVisor = () => g$('visor').classList.remove('on');
g$('visor').onclick = (ev) => { const a = ev.target.closest('[data-v]')?.dataset.v; if (a) ({menos: () => zoomImg(.8), mas: () => zoomImg(1.25), cabe: cabeImg, ant: () => pasaImg(-1), sig: () => pasaImg(1), x: cierraVisor})[a](); };
(() => { const c = g$('visor').querySelector('.z'); c.addEventListener('wheel', (ev) => { ev.preventDefault(); const r = c.getBoundingClientRect(); zoomImg(ev.deltaY < 0 ? 1.15 : 1 / 1.15, ev.clientX - r.left, ev.clientY - r.top); }, {passive: false}); c.ondblclick = cabeImg;
  c.onpointerdown = (ev) => { const x0 = ev.clientX - V_.x, y0 = ev.clientY - V_.y; c.setPointerCapture(ev.pointerId); c.onpointermove = (m) => { V_.x = m.clientX - x0; V_.y = m.clientY - y0; mueveImg(); }; c.onpointerup = () => c.onpointermove = null; }; })();
addEventListener('keydown', (ev) => { if (!g$('visor').classList.contains('on')) return; const f = {ArrowLeft: () => pasaImg(-1), ArrowRight: () => pasaImg(1), Escape: cierraVisor, '+': () => zoomImg(1.25), '-': () => zoomImg(.8), '0': cabeImg}[ev.key]; if (f) { ev.preventDefault(); ev.stopImmediatePropagation(); f(); } }, true);
// ----- recortar, girar y ajustar (o sacar un trozo de una página del PDF)
const E_ = {x: null, cb: null, pag: 0, giro90: 0, rec: [0, 0, 1, 1], esp: false, img: null, w: 0, h: 0};
const giroE = () => E_.giro90 + parseFloat(g$('ie-a').value);
function ceroE() { E_.giro90 = 0; E_.rec = [0, 0, 1, 1]; E_.esp = false; g$('ie-a').value = 0; g$('ie-b').value = g$('ie-k').value = g$('ie-n').value = 1; g$('ie-g').checked = g$('ie-i').checked = false; g$('ie-es').setAttribute('aria-pressed', false); rectoE(false); }
const rectoE = (v) => { g$('ie-c').classList.toggle('recto', v); g$('ie-ra').hidden = !v; g$('ie-s').innerHTML = ''; };
function editarImagen(x, cb) { E_.x = x; E_.cb = cb; E_.pag = 0; ceroE(); g$('ie-t').textContent = x.nombre; g$('ie-pag').hidden = true; g$('ie-aj').hidden = false; g$('ie-copia').hidden = false; g$('ie-ok').textContent = 'Guardar';
  g$('ie-av').textContent = x.tipo === 'mapa' ? 'Los pines, muros, luces y criaturas se recolocan solos. La imagen original se conserva.' : 'La imagen original se conserva.'; g$('mimg').classList.add('on'); cargaE('assets/' + x.archivo); }
function sacarDePagina(pag, tipo = 'mapa', cb) { E_.x = null; E_.cb = cb; ceroE(); g$('ie-pag').hidden = false; g$('ie-aj').hidden = true; g$('ie-copia').hidden = true; g$('ie-ok').textContent = 'Añadir'; g$('ie-t').textContent = 'Sacar una imagen de una página del PDF'; g$('ie-pt').value = tipo; g$('mimg').classList.add('on'); paginaE(pag); }
function paginaE(n) { E_.pag = Math.max(1, Math.min(P.paginas_pdf || 9999, n || 1)); g$('ie-pn').value = E_.pag; g$('ie-pn').max = P.paginas_pdf || ''; E_.rec = [0, 0, 1, 1]; cargaE(`/api/pagina/${PID}/${E_.pag}?ancho=1600`); }
g$('ie-pa').onclick = () => paginaE(E_.pag - 1); g$('ie-ps').onclick = () => paginaE(E_.pag + 1); g$('ie-pn').onchange = () => paginaE(+g$('ie-pn').value);
function cargaE(src) { const i = new Image(); i.onload = () => { E_.img = i; pintaE(); }; i.onerror = () => aviso('No se ha podido abrir la imagen.', 6000, {tipo: 'mal'}); i.src = src; }
function pintaE() {
  if (!E_.img) return; const a = giroE() * Math.PI / 180, c = Math.abs(Math.cos(a)), s = Math.abs(Math.sin(a)), W = E_.img.naturalWidth, H = E_.img.naturalHeight, w = W * c + H * s, h = W * s + H * c, l = g$('ie-l'), k = Math.min((l.clientWidth - 40) / w, (l.clientHeight - 40) / h, 2), v = g$('ie-v');
  E_.w = w; E_.h = h; const dpr = Math.min(2, devicePixelRatio || 1); v.width = Math.round(w * k * dpr); v.height = Math.round(h * k * dpr); v.style.width = w * k + 'px'; v.style.height = h * k + 'px'; const x = v.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, v.width, v.height);
  x.filter = `${g$('ie-g').checked ? 'grayscale(1) ' : ''}${g$('ie-i').checked ? 'invert(1) ' : ''}brightness(${g$('ie-b').value}) contrast(${g$('ie-k').value})`; x.translate(v.width / 2, v.height / 2); x.rotate(a); x.scale(k * dpr * (E_.esp ? -1 : 1), k * dpr); x.drawImage(E_.img, -W / 2, -H / 2);
  document.querySelectorAll('#ie-aj label.r').forEach(q => q.querySelector('output').textContent = q.querySelector('input').id === 'ie-a' ? (+g$('ie-a').value).toFixed(1).replace('.', ',') + '°' : Math.round(q.querySelector('input').value * 100) + ' %'); marcoE();
}
function marcoE() { const [x, y, w, h] = E_.rec; Object.assign(g$('ie-r').style, {left: x * 100 + '%', top: y * 100 + '%', width: w * 100 + '%', height: h * 100 + '%'}); g$('ie-m').textContent = `Arrastra las esquinas o marca una zona. Quedará de ${Math.round(w * E_.w)} × ${Math.round(h * E_.h)} px.`; }
['ie-a', 'ie-b', 'ie-k', 'ie-n', 'ie-g', 'ie-i'].forEach(i => g$(i).addEventListener('input', pintaE)); addEventListener('resize', () => { if (g$('mimg').classList.contains('on')) pintaE(); });
g$('ie-gi').onclick = () => { E_.giro90 = (E_.giro90 + 270) % 360; E_.rec = [0, 0, 1, 1]; pintaE(); }; g$('ie-gd').onclick = () => { E_.giro90 = (E_.giro90 + 90) % 360; E_.rec = [0, 0, 1, 1]; pintaE(); }; g$('ie-es').onclick = () => { E_.esp = !E_.esp; g$('ie-es').setAttribute('aria-pressed', E_.esp); pintaE(); };
g$('ie-todo').onclick = () => { E_.rec = [0, 0, 1, 1]; marcoE(); }; g$('ie-cero').onclick = () => { ceroE(); pintaE(); }; g$('ie-rec').onclick = () => rectoE(g$('ie-ra').hidden); g$('ie-no').onclick = () => g$('mimg').classList.remove('on');
g$('ie-c').onpointerdown = (ev) => {
  ev.preventDefault(); const c = g$('ie-c'), r = c.getBoundingClientRect(), P0 = [(ev.clientX - r.left) / r.width, (ev.clientY - r.top) / r.height], ini = [...E_.rec], h = ev.target.dataset?.h, L = (v) => Math.max(0, Math.min(1, v)); c.setPointerCapture(ev.pointerId);
  const recta = c.classList.contains('recto'), dentro = ev.target.id === 'ie-r' && (ini[2] < .995 || ini[3] < .995); let ult = P0;
  c.onpointermove = (m) => { const p = [L((m.clientX - r.left) / r.width), L((m.clientY - r.top) / r.height)], dx = p[0] - P0[0], dy = p[1] - P0[1]; ult = p;
    if (recta) { g$('ie-s').innerHTML = `<line x1="${P0[0] * 100}%" y1="${P0[1] * 100}%" x2="${p[0] * 100}%" y2="${p[1] * 100}%" stroke="#f2b632" stroke-width="3"/>`; return; }
    if (h) { let [x, y, w, a] = ini, x2 = x + w, y2 = y + a; if (h.includes('w')) x = Math.min(L(x + dx), x2 - .02); if (h.includes('e')) x2 = Math.max(L(x2 + dx), x + .02); if (h.includes('n')) y = Math.min(L(y + dy), y2 - .02); if (h.includes('s')) y2 = Math.max(L(y2 + dy), y + .02); E_.rec = [x, y, x2 - x, y2 - y]; }
    else if (dentro) E_.rec = [Math.max(0, Math.min(1 - ini[2], ini[0] + dx)), Math.max(0, Math.min(1 - ini[3], ini[1] + dy)), ini[2], ini[3]];
    else if (Math.abs(dx) > .01 && Math.abs(dy) > .01) E_.rec = [Math.min(P0[0], p[0]), Math.min(P0[1], p[1]), Math.abs(dx), Math.abs(dy)]; marcoE(); };
  c.onpointerup = () => { c.onpointermove = c.onpointerup = null; if (!recta) return; const dx = (ult[0] - P0[0]) * r.width, dy = (ult[1] - P0[1]) * r.height; if (Math.hypot(dx, dy) < 20) return; let a = Math.atan2(dy, dx) * 180 / Math.PI; a = a - Math.round(a / 90) * 90; rectoE(false); g$('ie-a').value = Math.max(-15, Math.min(15, parseFloat(g$('ie-a').value) - a)); pintaE(); };
};
// un punto (0–1) de la imagen de partida → dónde queda tras espejo, giro y recorte
function trasEditar(W, H, giro, rec, esp) { const a = giro * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), w = Math.abs(W * c) + Math.abs(H * s), h = Math.abs(W * s) + Math.abs(H * c);
  return ([x, y]) => { const dx = ((esp ? 1 - x : x) - .5) * W, dy = (y - .5) * H; return [((dx * c - dy * s) / w + .5 - rec[0]) / rec[2], ((dx * s + dy * c) / h + .5 - rec[1]) / rec[3]]; }; }
const CAPAS = ['archivo', 'ancho', 'alto', 'zonas', 'muros', 'luces', 'fichas', 'cuadricula', 'fondo_de'], copia = (o) => o === undefined ? undefined : JSON.parse(JSON.stringify(o));
function aplicarEdicion(x, d, giro, rec, esp) {
  if (!x.original) x.original = Object.fromEntries(CAPAS.map(k => [k, copia(x[k])]).filter(([, v]) => v !== undefined));
  const t = trasEditar(x.ancho, x.alto, giro, rec, esp), dentro = ([a, b]) => a >= -.001 && a <= 1.001 && b >= -.001 && b <= 1.001, L = (v) => Math.max(0, Math.min(1, v));
  ['zonas', 'luces', 'fichas'].forEach(k => { if (x[k]) x[k] = x[k].map(z => { const p = t([z.x, z.y]); return dentro(p) ? {...z, x: p[0], y: p[1]} : null; }).filter(Boolean); });
  if (x.muros) x.muros = x.muros.map(m => { const p = t([m.x1, m.y1]), q = t([m.x2, m.y2]); return dentro(p) || dentro(q) ? {...m, x1: L(p[0]), y1: L(p[1]), x2: L(q[0]), y2: L(q[1])} : null; }).filter(Boolean);
  const c = x.cuadricula, g = ((giro % 360) + 360) % 360; let volver = false;
  if (c && c.casilla_px) { const m = (v) => ((v % c.casilla_px) + c.casilla_px) % c.casilla_px;
    if (g % 90 === 0) { let ox = c.offset_x || 0, oy = c.offset_y || 0, W = x.ancho, H = x.alto; if (esp) ox = W - ox; if (g === 90) { [ox, oy] = [H - oy, ox]; [W, H] = [H, W]; } else if (g === 180) { ox = W - ox; oy = H - oy; } else if (g === 270) { [ox, oy] = [oy, W - ox]; [W, H] = [H, W]; } c.offset_x = Math.round(m(ox - rec[0] * W) * 100) / 100; c.offset_y = Math.round(m(oy - rec[1] * H) * 100) / 100; }
    else volver = true; }
  x.archivo = d.archivo; x.ancho = d.ancho; x.alto = d.alto; delete x.fondo_de; return volver;
}
function volverOriginal(x) { const o = x.original; if (!o) return; const extra = {}; ['muros', 'luces', 'fichas'].forEach(k => { if ((x[k] || []).length && !(o[k] || []).length) extra[k] = x[k].length; }); CAPAS.forEach(k => { if (o[k] === undefined) delete x[k]; else x[k] = o[k]; }); delete x.original; sucio(); aviso('Se ha recuperado la imagen original' + (Object.keys(extra).length ? ', con las capas que tenía antes de editarla.' : '.')); }
async function guardaE(b, comoCopia) {
  const x = E_.x, rec = E_.rec, todo = rec[2] > .999 && rec[3] > .999;
  if (!x) { const d = await ocupado(b, 'Añadiendo…', () => imgApi('pagina', {pag: E_.pag, recorte: rec})); if (d.error) return aviso(d.error, 9000, {tipo: 'mal'}); const k = nuevaImagen({...d, pag: E_.pag}, g$('ie-pt').value); sucio(); g$('mimg').classList.remove('on'); if (pintada('img')) pintarImagenes(); if (pintada('esc')) pintarEscenas(); if (E_.cb) return E_.cb(k);
    const q = P.imagenes[k]; return aviso(q.tipo === 'mapa' ? 'Mapa añadido.' : 'Ilustración añadida.', 7000, {tipo: 'bien', acciones: q.tipo === 'mapa' ? [['Editar el mapa', () => editarMapa(q)]] : []}); }
  const giro = giroE(), d = await ocupado(b, 'Guardando…', () => imgApi('editar', {archivo: x.archivo, giro, recorte: todo ? null : rec, espejo: E_.esp, brillo: +g$('ie-b').value, contraste: +g$('ie-k').value, nitidez: +g$('ie-n').value, gris: g$('ie-g').checked, invertir: g$('ie-i').checked}));
  if (d.error) return aviso(d.error, 9000, {tipo: 'mal'}); let y = x; if (comoCopia) { y = copia(x); delete y._id; delete y.original; y.nombre += ' (copia)'; y.manual = true; P.imagenes.push(y); }
  const volver = aplicarEdicion(y, d, giro, todo ? [0, 0, 1, 1] : rec, E_.esp); if (comoCopia) delete y.original;
  if (volver) { const c = await imgApi('cuadricula', {archivo: y.archivo, casilla: y.cuadricula.casilla_px}); if (c.detectada) Object.assign(y.cuadricula, {casilla_px: c.casilla_px, offset_x: c.offset_x, offset_y: c.offset_y, escala: 100 / c.casilla_px}); }
  sucio(); contarMapas(); tabs.img[0].querySelector('small').textContent = P.imagenes.length; g$('mimg').classList.remove('on'); if (E_.cb) E_.cb(y); aviso(comoCopia ? 'Copia guardada.' : 'Imagen guardada.', 2500, {tipo: 'bien'});
}
g$('ie-ok').onclick = (ev) => guardaE(ev.currentTarget, false); g$('ie-copia').onclick = (ev) => guardaE(ev.currentTarget, true);
"""
