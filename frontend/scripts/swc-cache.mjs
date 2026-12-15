// @swc/core rechaza cargar su binario si alguna carpeta de la ruta de su caché es escribible
// por otros usuarios sin el bit "sticky" (caso de /opt/buildhome y /tmp en Cloudflare Builds).
// Este paso busca una ruta segura, repara permisos de carpetas propias si hace falta e
// imprime en stdout la ruta elegida (vacía si no encuentra ninguna). El detalle va a stderr.
import { chmodSync, mkdirSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join, resolve } from "node:path";

const log = (message) => process.stderr.write(`[swc-cache] ${message}\n`);
const uid = process.getuid?.() ?? -1;
const unsafe = (stats) => (stats.mode & 0o022) !== 0 && (stats.mode & 0o1000) === 0;

function chain(path) {
  const parts = [];
  for (let current = resolve(path); ; current = dirname(current)) {
    parts.push(current);
    if (current === dirname(current)) break;
  }
  return parts;
}

function unsafeParents(path) {
  return chain(path).filter((dir) => {
    try {
      return unsafe(statSync(dir));
    } catch {
      return false;
    }
  });
}

function tryCandidate(path) {
  try {
    mkdirSync(path, { recursive: true, mode: 0o700 });
    chmodSync(path, 0o700);
  } catch (error) {
    log(`${path}: no se pudo crear (${error.code})`);
    return false;
  }
  for (const dir of unsafeParents(path)) {
    const stats = statSync(dir);
    if (stats.uid === uid || uid === 0) {
      try {
        chmodSync(dir, stats.mode & ~0o022);
        log(`${dir}: se quitó el permiso de escritura a grupo y otros`);
      } catch (error) {
        log(`${dir}: no se pudo corregir (${error.code})`);
      }
    }
  }
  const remaining = unsafeParents(path);
  log(`${path}: ${remaining.length === 0 ? "segura" : `insegura por ${remaining.join(", ")}`}`);
  return remaining.length === 0;
}

log(`uid=${uid} home=${homedir()} cwd=${process.cwd()}`);
for (const dir of ["/", "/tmp", "/opt", homedir(), join(homedir(), ".cache"), process.cwd()]) {
  try {
    log(`permisos ${dir}: ${(statSync(dir).mode & 0o7777).toString(8)} uid=${statSync(dir).uid}`);
  } catch {
    log(`permisos ${dir}: (no existe)`);
  }
}

const candidates = [
  join(homedir(), ".cache"),
  join(process.cwd(), "node_modules", ".cache", "swc-native"),
  "/opt/swc-native-cache",
  "/var/tmp/swc-native-cache",
  "/tmp/swc-native-cache",
];
const chosen = candidates.find(tryCandidate) ?? "";
log(`elegida: ${chosen || "(ninguna)"}`);
process.stdout.write(chosen);
