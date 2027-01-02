import fs from "node:fs";
// Un Foundry de mentira con lo justo para probar data/aventura.mjs. Uso: node aventura.prueba.mjs <aventura.mjs>
const igual = (a, b, que) => { if (JSON.stringify(a) !== JSON.stringify(b)) { console.error("MAL:", que, "\n ", JSON.stringify(a), "\n ", JSON.stringify(b)); process.exit(1); } };
const on = {}, yo = {id: "yo"};
class Col extends Array { has(id) { return this.some(x => x.id === id); } get(id) { return this.find(x => x.id === id); } }
globalThis.Hooks = {on: (n, f) => { on[n] = f; }, once: (n, f) => { on[n] = f; }};
const carpeta = (id, name) => ({id, name, type: "Compendium", folder: null, async delete() { game.folders = Col.from(game.folders.filter(f => f !== this)); }});
const A = carpeta("a", "Aventura"), B = carpeta("b", "Aventura"), C = carpeta("c", "Mis cosas");
const DE = {D1: "CJ", A1: "CA"}, CARP = {RJ: null, CJ: "RJ", RA: null, CA: "RA"};      // carpetas del compendio: hija → madre
const pack = (n, pkg, folder) => ({index: {get: id => ({folder: DE[id]})}, folders: {get: id => id in CARP ? {id, _source: {folder: CARP[id]}, toObject: () => ({_id: id, folder: CARP[id]})} : undefined}, id: `${pkg}.${n}`, metadata: {packageName: pkg, name: n}, folder, async setFolder(f) { this.folder = f; }});
const importa = col => Object.assign(new Col(), {async importFromCompendium(p, id, _, o) { const d = {id: o.keepId ? id : "nuevo"}; this.push(d); traidos.push(`${p.id}/${id}`); return d; }});
const traidos = [];
globalThis.Folder = {implementation: {async createDocuments(l, o) { for (const x of l) { hechas.push(`${x._id}<${x.folder ?? "-"}`); game.folders.push({id: o.keepId && x._id, type: "Actor"}); } }}}; const hechas = [];
globalThis.game = {users: {activeGM: yo}, user: yo, modules: new Map([["marca-x", {title: "Aventura", packFolders: new Set([{name: "Aventura"}])}]]), scenes: [], journal: importa(), actors: importa(),
  folders: Col.from([A, B, C]), packs: Col.from([pack("diarios", "marca-x", A), pack("actores", "marca-x", A), pack("escenas", "marca-x", B), pack("tablas", "marca-x", C), pack("otro", "otro-mod", null)])};
const carga = async url => { await import("data:text/javascript," + encodeURIComponent(fs.readFileSync(process.argv[2], "utf8").replace("import.meta.url", JSON.stringify(url)))); };
await carga("http://localhost:30000/modules/marca-x/scripts/aventura.mjs");

// una sola carpeta de compendios, sin tocar el que se movió a propósito
await on.ready();
igual(game.packs.map(p => `${p.metadata.name}:${p.folder?.id ?? "-"}`).join(" "), "diarios:a actores:a escenas:a tablas:c otro:-", "compendios en su carpeta");
igual(game.folders.map(f => f.id), ["a", "c"], "la carpeta repetida se borra");

// una escena importada suelta trae su diario y sus criaturas; si ya había una copia con otro id, se enlaza a ella
const escena = fuente => ({_stats: {compendiumSource: fuente}, cambios: [], notes: [{id: "n1", entryId: "D1"}, {id: "n2", entryId: null}], tokens: [{id: "t1", actorId: "A1"}, {id: "t2", actorId: "A2"}], async updateEmbeddedDocuments(t, c) { this.cambios.push([t, c]); }});
game.actors.push({id: "mio", _stats: {compendiumSource: "Compendium.marca-x.actores.Actor.A2"}});
const e1 = escena("Compendium.marca-x.escenas.Scene.E1"); await on.createScene(e1, {}, "yo");
igual(traidos, ["marca-x.diarios/D1", "marca-x.actores/A1"], "trae lo que falta"); igual(hechas, ["RJ<-", "CJ<RJ", "RA<-", "CA<RA"], "con sus carpetas, de fuera adentro"); igual(e1.cambios, [["Token", [{_id: "t2", actorId: "mio"}]]], "enlaza lo que ya estaba");
const e2 = escena("Compendium.otro.escenas.Scene.E1"); await on.createScene(e2, {}, "yo"); await on.createScene(escena("Compendium.marca-x.escenas.Scene.E1"), {}, "otra persona");
igual(traidos.length, 2, "las escenas ajenas no se tocan");

// el pin baja hasta su apartado: «3. Cripta» o «Cripta (3)»
const visto = [], parrafo = t => ({textContent: t, scrollIntoView() { visto.push(t); }});
for (const [textos, clave, apartado, sale] of [[["1. Patio", "3. La Cripta", "La cripta está cerrada"], "3", "La Cripta", "3. La Cripta"], [["Patio (1)", "Vestíbulo central (2)"], "2", "Vestíbulo central", "Vestíbulo central (2)"]]) {
  globalThis.document = {querySelector: () => ({querySelectorAll: () => textos.map(parrafo)})};
  on.activateNote({document: {pageId: "p", entry: {sheet: {}}, flags: {marca2foundry: {clave, apartado}}}}); await new Promise(r => setTimeout(r, 120));
  igual(visto.pop(), sale, "apartado del pin");
}
on.activateNote({document: {pageId: "p", flags: {}}});      // un pin que no es de la aventura: nada

// quien no es el narrador activo no cambia nada, y en un mundo no hay compendios que juntar
game.users.activeGM = null; game.folders = Col.from([A, carpeta("d", "Aventura")]); await on.ready(); igual(game.folders.length, 2, "sin ser narrador no toca");
game.users.activeGM = yo; delete on.createScene; await carga("http://localhost:30000/worlds/marca-x/scripts/aventura.mjs"); await on.ready(); igual(game.folders.length, 2, "en un mundo no toca las carpetas"); igual(on.createScene, undefined, "ni engancha las escenas");
delete on.activateNote; await carga("http://localhost:30000/modules/marca-y/scripts/aventura.mjs"); igual(on.activateNote, undefined, "los pines se atienden una sola vez");
console.log("bien");
