// Una sola carpeta de compendios por módulo.
// Foundry crea la carpeta de «packFolders» para los compendios que todavía no tienen sitio en el mundo. Si el módulo se reconstruye con un
// compendio más (escenas, tablas…) o con otro título, aparece una segunda carpeta con el mismo nombre. Esto lo junta todo en una: la que ya
// tenía más compendios del módulo. No toca los compendios que se hayan llevado a otra carpeta a propósito.
const ID = decodeURIComponent(new URL(import.meta.url).pathname.split("/modules/")[1]?.split("/")[0] ?? "");

Hooks.once("ready", async () => {
  try {
    if (!ID || game.users.activeGM !== game.user) return;
    const mod = game.modules.get(ID), packs = game.packs.filter(p => p.metadata.packageName === ID);
    if (!mod || !packs.length) return;
    const nombres = new Set([mod.title, ...Array.from(mod.packFolders ?? [], f => f.name)]);
    const cuantos = f => packs.filter(p => p.folder?.id === f.id).length;
    const suyas = game.folders.filter(f => f.type === "Compendium" && nombres.has(f.name)).sort((a, b) => cuantos(b) - cuantos(a));
    const destino = suyas[0];
    if (!destino || suyas.length < 2) return;
    for (const p of packs) if (p.folder && p.folder.id !== destino.id && nombres.has(p.folder.name)) await p.setFolder(destino);
    for (const f of suyas.slice(1)) {
      const vacia = !game.packs.some(p => p.folder?.id === f.id) && !game.folders.some(x => x.folder?.id === f.id);
      if (vacia) await f.delete();
    }
  } catch (e) {
    console.warn(`${ID} | no se han podido unir las carpetas de compendios`, e);
  }
});
