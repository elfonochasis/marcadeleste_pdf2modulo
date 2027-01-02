// Lo que necesita en Foundry una aventura hecha con marca2foundry (módulo, biblioteca o mundo):
//  1. Al abrir un pin, el diario baja hasta el apartado de esa zona (Foundry solo abre la página, por arriba).
//  2. Una escena importada suelta trae también su diario y sus criaturas: sin ellos los pines no abren nada.
//  3. Una sola carpeta de compendios por módulo: Foundry crea otra igual si el módulo se reconstruye con un compendio más.
const [, TIPO, ID] = decodeURIComponent(new URL(import.meta.url).pathname).match(/\/(modules|worlds)\/([^/]+)\//) ?? [];
const llano = t => String(t ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
const soyNarrador = () => game.users.activeGM === game.user;

// ---------- 1. pines
function irAlApartado(nota, clave, titulo, intentos = 20) {
  const id = nota.pageId, busca = [llano(`${clave} ${titulo}`), llano(titulo)].filter(Boolean);      // «3. Cripta» o «Cripta (3)»
  const hojas = [nota.entry?.sheet?.element, document].map(h => h?.querySelector ? h : h?.[0]).filter(Boolean);
  const pagina = hojas.map(h => h.querySelector(`[data-page-id="${id}"] .journal-page-content, article[data-page-id="${id}"], .journal-entry-page[data-page-id="${id}"]`)).find(Boolean);
  const el = pagina && [...pagina.querySelectorAll("h1,h2,h3,h4,h5,h6,p,li,td")].find(x => { const t = llano(x.textContent); return busca.some(b => t.startsWith(b)); });
  if (!el) return intentos > 0 ? void setTimeout(() => irAlApartado(nota, clave, titulo, intentos - 1), 100) : undefined;
  el.scrollIntoView({block: "start"});
  el.animate?.([{backgroundColor: "rgba(255, 200, 40, .55)"}, {backgroundColor: "transparent"}], 1600);
}
// con varias aventuras instaladas, este archivo se carga una vez por cada una: los pines los atiende solo el primero
const yaHay = globalThis.marca2foundryPines; globalThis.marca2foundryPines = true;
if (!yaHay) Hooks.on("activateNote", nota => {
  const doc = nota.document ?? nota, de = doc.flags?.marca2foundry;
  if (de?.apartado && doc.pageId) setTimeout(() => irAlApartado(doc, de.clave ?? "", de.apartado), 50);
});

// ---------- 2. escenas importadas sueltas
const esNuestra = escena => String(escena._stats?.compendiumSource ?? "").startsWith(`Compendium.${ID}.escenas.`);
// Trae un documento del compendio con las carpetas en las que está: Foundry conserva el id de la carpeta, pero no la crea.
async function traer(coleccion, compendio, id) {
  const pack = game.packs.get(`${ID}.${compendio}`), faltan = [];
  for (let c = pack.folders.get(pack.index.get(id)?.folder); c && !game.folders.has(c.id); c = pack.folders.get(c._source.folder)) faltan.unshift(c.toObject());
  if (faltan.length) await Folder.implementation.createDocuments(faltan, {keepId: true});
  return coleccion.importFromCompendium(pack, id, {}, {keepId: true});
}
async function enlazar(escena, importar) {
  const notas = [], fichas = [];
  for (const n of escena.notes) {
    if (!n.entryId || game.journal.has(n.entryId)) continue;
    const uuid = `Compendium.${ID}.diarios.JournalEntry.${n.entryId}`;
    let d = game.journal.find(j => j._stats?.compendiumSource === uuid);
    if (!d && importar) d = await traer(game.journal, "diarios", n.entryId);
    if (d && d.id !== n.entryId) notas.push({_id: n.id, entryId: d.id});
  }
  for (const t of escena.tokens) {
    if (!t.actorId || game.actors.has(t.actorId)) continue;
    const uuid = `Compendium.${ID}.actores.Actor.${t.actorId}`;
    let a = game.actors.find(x => x._stats?.compendiumSource === uuid);
    if (!a && importar) a = await traer(game.actors, "actores", t.actorId);
    if (a && a.id !== t.actorId) fichas.push({_id: t.id, actorId: a.id});
  }
  if (notas.length) await escena.updateEmbeddedDocuments("Note", notas);
  if (fichas.length) await escena.updateEmbeddedDocuments("Token", fichas);
}
const sinRomper = f => async (...a) => { try { await f(...a); } catch (e) { console.warn(`${ID} |`, e); } };
if (TIPO === "modules") Hooks.on("createScene", sinRomper(async (escena, _, usuario) => {
  if (usuario === game.user.id && esNuestra(escena)) await enlazar(escena, true);
}));

// ---------- 3. carpeta de compendios
async function unirCarpetas() {
  const mod = game.modules.get(ID), packs = game.packs.filter(p => p.metadata.packageName === ID);
  if (!mod || !packs.length) return;
  const nombres = new Set([mod.title, ...Array.from(mod.packFolders ?? [], f => f.name)]);
  const cuantos = f => packs.filter(p => p.folder?.id === f.id).length;
  const suyas = game.folders.filter(f => f.type === "Compendium" && nombres.has(f.name)).sort((a, b) => cuantos(b) - cuantos(a));
  const destino = suyas[0];
  if (!destino || suyas.length < 2) return;
  for (const p of packs) if (p.folder && p.folder.id !== destino.id && nombres.has(p.folder.name)) await p.setFolder(destino);
  for (const f of suyas.slice(1)) {
    if (!game.packs.some(p => p.folder?.id === f.id) && !game.folders.some(x => x.folder?.id === f.id)) await f.delete();
  }
}
Hooks.once("ready", sinRomper(async () => {
  if (TIPO !== "modules" || !soyNarrador()) return;
  await unirCarpetas();
  for (const e of game.scenes) if (esNuestra(e)) await enlazar(e, false);      // las que ya estaban: se enlazan con lo que haya, sin traer nada que se borrara a propósito
}));
