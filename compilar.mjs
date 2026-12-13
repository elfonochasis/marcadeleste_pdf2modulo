// Compila los compendios del módulo generado (src/packs/* → packs/*, LevelDB) con la CLI oficial de Foundry.
// Uso: node compilar.mjs <carpeta> [origen destino]   (un mundo: node compilar.mjs <carpeta del mundo> src/data data)
// Las fuentes pueden estar en subcarpetas (la biblioteca guarda cada aventura en la suya).
import { compilePack } from "@foundryvtt/foundryvtt-cli";
import fs from "fs";
import path from "path";

const destino = path.resolve(process.argv[2] ?? ".");
const src = path.join(destino, process.argv[3] ?? path.join("src", "packs"));
const dst = path.join(destino, process.argv[4] ?? "packs");
fs.rmSync(dst, { recursive: true, force: true });
fs.mkdirSync(dst, { recursive: true });
for (const d of fs.readdirSync(src)) {
  if (!fs.statSync(path.join(src, d)).isDirectory()) continue;
  await compilePack(path.join(src, d), path.join(dst, d), { log: false, recursive: true });
  console.log("compendio", d);
}
