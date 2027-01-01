import fs from 'node:fs';
// Foundry de mentira: dos carpetas con el mismo nombre, como tras reconstruir con un compendio más
const mk = (id, name, parent = null) => ({id, name, type: 'Compendium', folder: parent, deleted: false, async delete() { this.deleted = true; G.folders = G.folders.filter(f => f !== this); }});
const A = mk('a', 'Aventura'), B = mk('b', 'Aventura'), C = mk('c', 'Mis cosas');
const pack = (n, pkg, folder) => ({metadata: {packageName: pkg, name: n}, folder, async setFolder(f) { this.folder = f; }});
const G = {folders: [A, B, C], packs: [pack('diarios', 'marca-x', A), pack('actores', 'marca-x', A), pack('escenas', 'marca-x', B), pack('tablas', 'marca-x', C), pack('otro', 'otro-mod', null)]};
const yo = {}; let listo;
globalThis.game = {users: {activeGM: yo}, user: yo, modules: new Map([['marca-x', {title: 'Aventura', packFolders: new Set([{name: 'Aventura'}])}]]), get packs() { return G.packs; }, get folders() { return G.folders; }};
globalThis.Hooks = {once: (n, f) => { listo = f; }};
const src = fs.readFileSync(process.argv[2], 'utf8').replace('import.meta.url', JSON.stringify('http://localhost:30000/modules/marca-x/scripts/carpeta.mjs'));
await import('data:text/javascript,' + encodeURIComponent(src)); await listo();
const r = G.packs.map(p => p.metadata.name + ':' + (p.folder?.id ?? '-')).join(' ');
console.log(r, '| carpetas', G.folders.map(f => f.id).join(''));
if (r !== 'diarios:a actores:a escenas:a tablas:c otro:-' || G.folders.map(f => f.id).join('') !== 'ac') { console.error('MAL'); process.exit(1); }
// sin duplicados no toca nada; si no es el GM activo, tampoco
G.folders = [A, C]; await listo(); game.users.activeGM = null; G.folders = [A, mk('d', 'Aventura'), C]; await listo(); console.log('sin GM no toca:', G.folders.length === 3);
