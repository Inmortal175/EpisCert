// Los cargadores de binarios nativos (napi-rs: @swc/core, Tailwind) deciden entre glibc y
// musl leyendo /usr/bin/ldd. Si ese archivo menciona "musl" en un sistema glibc, cargan el
// binario equivocado y la compilación falla con "Failed to load native binding".
// Este precargador corrige solo esa lectura cuando el proceso corre sobre glibc.
const fs = require("node:fs");

const glibc = Boolean(process.report?.getReport?.().header?.glibcVersionRuntime);
if (process.platform === "linux" && glibc) {
  const original = fs.readFileSync;
  fs.readFileSync = function patched(path, ...rest) {
    const data = original.call(this, path, ...rest);
    if (path === "/usr/bin/ldd" && typeof data === "string") {
      return data.replaceAll("musl", "glibc");
    }
    return data;
  };
}
