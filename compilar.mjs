// Compila los compendios del módulo generado (src/packs/* → packs/*, LevelDB) con la CLI oficial de Foundry.
// Uso: node compilar.mjs <carpeta del módulo>
import { compilePack } from "@foundryvtt/foundryvtt-cli";
import fs from "fs";
import path from "path";

const destino = path.resolve(process.argv[2] ?? ".");
const src = path.join(destino, "src", "packs");
fs.rmSync(path.join(destino, "packs"), { recursive: true, force: true });
fs.mkdirSync(path.join(destino, "packs"), { recursive: true });
for (const d of fs.readdirSync(src)) {
  await compilePack(path.join(src, d), path.join(destino, "packs", d), { log: false });
  console.log("compendio", d);
}
