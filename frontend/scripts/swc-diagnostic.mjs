// Diagnóstico del binario nativo de Next (SWC) en el entorno de compilación de Cloudflare.
// Solo imprime información; nunca falla la compilación.
import { createRequire } from "node:module";
import { execSync } from "node:child_process";
import { readdirSync } from "node:fs";

const require = createRequire(import.meta.url);
const run = (command) => {
  try {
    return execSync(command, { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
  } catch (error) {
    return `(no disponible: ${error.message.split("\n")[0]})`;
  }
};

console.log("[swc-diagnostic] node", process.version, process.platform, process.arch);
console.log("[swc-diagnostic] glibc:", run("ldd --version | head -1"));
console.log("[swc-diagnostic] os:", run("grep PRETTY_NAME /etc/os-release"));
console.log("[swc-diagnostic] ldd menciona musl:", run("grep -c musl /usr/bin/ldd"));
console.log("[swc-diagnostic] cpus:", run("nproc"), "memoria:", run("free -m | sed -n 2p"));
try {
  console.log("[swc-diagnostic] paquetes @next:", readdirSync("node_modules/@next").join(", "));
} catch (error) {
  console.log("[swc-diagnostic] sin node_modules/@next:", error.message);
}
for (const name of ["@next/swc-linux-x64-gnu", "@next/swc-linux-x64-musl"]) {
  try {
    require(name);
    console.log(`[swc-diagnostic] ${name}: carga bien`);
  } catch (error) {
    console.log(`[swc-diagnostic] ${name}: ${error.code ?? ""} ${error.message.split("\n")[0]}`);
  }
}

// El error "Failed to load native binding" también lo lanza @swc/core (usado por next-intl).
const detail = (error) => {
  const causes = Array.isArray(error.cause) ? error.cause : [error.cause];
  return causes
    .filter(Boolean)
    .map((cause) => `${cause.code ?? ""} ${String(cause.message).split("\n")[0]}`)
    .join(" | ");
};
for (const name of [
  "next-intl/node_modules/@swc/core",
  "@swc/core-linux-x64-gnu",
  "@swc/core-linux-x64-musl",
]) {
  try {
    require(`${process.cwd()}/node_modules/${name}`);
    console.log(`[swc-diagnostic] ${name}: carga bien`);
  } catch (error) {
    console.log(`[swc-diagnostic] ${name}: ${error.message.split("\n")[0]} :: ${detail(error)}`);
  }
}
console.log("[swc-diagnostic] swc dentro de node_modules/@swc:", run("ls node_modules/@swc"));
console.log("[swc-diagnostic] version core:", run("cat node_modules/next-intl/node_modules/@swc/core/package.json | grep '\"version\"'"));
