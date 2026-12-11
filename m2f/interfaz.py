"""Interfaz gráfica: una página local (http://127.0.0.1) donde se arrastra el PDF, se sigue el progreso, se revisa en el editor
y se descarga o instala el módulo. Solo usa la biblioteca estándar de Python; no expone nada fuera del propio ordenador."""
import json, os, re, shutil, threading, time, traceback, urllib.parse, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

from . import extraer as ex, construir as co, informe, sistema, aplicacion, enriquecer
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
details.dif summary{cursor:pointer}details.dif li{font-size:13px}.ok{color:#2a6a22}.err{color:#a00}small{color:#666}table{width:100%;border-collapse:collapse}td{padding:4px;border-bottom:1px solid #eee}
</style>
<header><h1>marca2foundry</h1><p>Aventuras de la Marca del Este en PDF → módulo de Foundry VTT</p></header>
<main>
<div id="zona"><b>Arrastra aquí el PDF de la aventura</b><br><small>o haz clic para elegirlo (puedes soltar varios)</small>
<input type="file" id="fich" accept="application/pdf" multiple hidden>
<div class="opc"><label>PDF → módulo <select id="juego"><option value="aventuras">Aventuras → Aventuras</option><option value="cronicas">Crónicas → Crónicas</option><option value="aventuras>cronicas">Aventuras → Crónicas (conversión)</option><option value="aventuras>ambos">Aventuras → los dos</option><option value="cronicas>aventuras">Crónicas → Aventuras (conversión)</option><option value="cronicas>ambos">Crónicas → los dos</option></select></label>
<label>OCR <select id="ocr"><option value="auto">automático</option><option value="siempre">siempre</option><option value="nunca">nunca</option></select></label>
<label><input type="checkbox" id="sinimg"> sin imágenes (más rápido)</label></div></div>
<div id="trabajos"></div>
<div id="aviso-app"></div>
<div class="card"><h3>Proyectos <input id="busca" placeholder="🔍 buscar…" style="float:right;font:inherit;padding:3px 8px;border:1px solid #ccc;border-radius:5px"></h3><div id="proy"><small>Cargando…</small></div></div>
<div class="card"><h3>Actualizaciones</h3>
<div class="dos"><div><h4>Aplicación</h4><div id="app"><small>Comprobando…</small></div></div>
<div><h4>Compendios del sistema La Marca del Este</h4><div id="sis"><small>Comprobando…</small></div></div></div></div>
<div class="card"><h3>Sistema y requisitos</h3><div id="diag"><small>Comprobando…</small></div>
<button class="s" onclick="if(confirm('¿Cerrar marca2foundry? La página dejará de funcionar hasta que lo vuelvas a abrir.'))fetch('/api/cerrar',{method:'POST'}).then(()=>document.body.innerHTML='<main><h2>marca2foundry se ha cerrado.</h2></main>')">⏻ Cerrar la aplicación</button></div>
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
  card.querySelector('.est').textContent = d.fase; const log = card.querySelector('.log'); log.textContent = d.mensajes.join('\n'); log.scrollTop = 1e9;
  if (d.error) { card.querySelector('.est').innerHTML = `<span class="err">✘ ${e(d.error)}</span>`; cargar(); return; }
  if (!d.terminado) { setTimeout(() => seguir(id, card), 1000); return; }
  card.querySelector('.est').innerHTML = '<span class="ok">✔ Extracción terminada</span>';
  card.querySelector('.acc').innerHTML = acciones(id); cargar();
}
function acciones(id) {
  return `<a class="b" href="/editor/${id}/" target="_blank">✎ Revisar y editar</a><button onclick="construir('${id}', this)">⚙ Construir módulo</button>
    <a class="b s" href="/api/descargar/${id}">⬇ Descargar .zip</a><button class="s" onclick="instalar('${id}', this)">⤓ Instalar en Foundry</button>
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
async function construir(id, b) { b.disabled = true; b.textContent = 'Construyendo…'; const d = await (await fetch('/api/construir/' + id, {method: 'POST'})).json();
  b.disabled = false; b.textContent = '⚙ Construir módulo'; if (d.error) alert('Error: ' + d.error); else { alert('Módulo construido: ' + d.modulo); location.href = '/api/descargar/' + id; } }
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
cargar(); diag(); estadoSistema(false); estadoApp(false); setTimeout(() => estadoSistema(true), 300);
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
                with CANDADO:
                    destino, z = co.construir(c, progreso=lambda *a, **k: None)
                nombres = [os.path.basename(x) for x in (destino if isinstance(destino, list) else [destino])]
                return self._json({"ok": True, "modulo": ", ".join(nombres), "zip": os.path.basename(z or "")})
            if partes[:2] == ["api", "instalar"] and len(partes) == 3:
                c = self._carpeta(partes[2])
                destinos = self._modulos(c) if c else []
                if not destinos:
                    return self._json({"error": "Primero construye el módulo"}, 404)
                ruta = (q.get("ruta", [""])[0] or "auto").strip()
                return self._json({"ok": True, "ruta": ", ".join(co.instalar_modulo(d, ruta) for d in destinos)})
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

    def _modulos(self, c):
        """Los módulos de la última construcción (dos si se construyó para los dos reglamentos)."""
        ms = [os.path.join(c, d) for d in os.listdir(c) if d.startswith("marca-") and os.path.isfile(os.path.join(c, d, "module.json"))]
        if not ms:
            return []
        t = max(os.path.getmtime(os.path.join(m, "module.json")) for m in ms)
        return [m for m in ms if t - os.path.getmtime(os.path.join(m, "module.json")) < 120]

    def _zip(self, c):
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
            out.append({"id": d, "titulo": p.get("titulo"), "carpeta": os.path.join(base, d), "actores": len(p.get("actores", [])),
                        "para": {"cronicas": "Crónicas", "ambos": "los dos", "aventuras": "Aventuras"}.get(p.get("construir_para") or p.get("juego") or "aventuras"),
                        "referencia": f"{ref_p.get('version', '')} {ref_p.get('commit', '')}".strip(),
                        "mapas": sum(1 for i in p.get("imagenes", []) if i.get("tipo") == "mapa"), "zip": bool(self._zip(os.path.join(base, d)))})
        return out


def _lanzar(pid, pdf, carpeta, opciones):
    estado = {"fase": "Extrayendo…", "mensajes": [], "terminado": False, "error": None}
    TRABAJOS[pid] = estado
    def salida(*a, **k):
        t = " ".join(str(x) for x in a).strip()
        if t:
            if k.get("end") == "\r" and estado["mensajes"] and estado["mensajes"][-1].startswith("…"):
                estado["mensajes"][-1] = "…" + t
            else:
                estado["mensajes"].append(("…" if k.get("end") == "\r" else "") + t)
    def trabajo():
        reg = Registro(os.path.join(carpeta, "registro.txt"), salida=salida)
        reg.tty = True     # para ver el progreso página a página
        try:
            with CANDADO:
                ex.extraer(pdf, carpeta, juego=opciones["juego"], ocr=opciones["ocr"], imagenes_on=opciones["imagenes_on"],
                           ref=sistema.cargar_referencia(), progreso=reg, forzar=True)
                if opciones.get("para"):          # que el editor y «Construir módulo» recuerden la elección
                    import json as _j
                    rp = os.path.join(carpeta, "proyecto.json"); pj = _j.load(open(rp, encoding="utf-8")); pj["construir_para"] = opciones["para"]
                    with open(rp, "w", encoding="utf-8") as f:
                        _j.dump(pj, f, ensure_ascii=False, indent=1)
                informe.generar(carpeta)
                estado["fase"] = "Construyendo el módulo…"
                co.construir(carpeta, progreso=salida, para=opciones.get("para"))
            estado["fase"] = "Listo"
        except Exception as e:  # noqa: BLE001
            estado["error"] = str(e).splitlines()[0]
            reg.lineas.append(traceback.format_exc()); reg.guardar()
        estado["terminado"] = True
    threading.Thread(target=trabajo, daemon=True).start()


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
