// next-intl/plugin hace `require("@swc/core")` al cargar la configuración, solo para su
// extractor experimental de mensajes (que este proyecto no usa). En Cloudflare Builds ese
// binario nativo no se puede cargar (validación de permisos de su caché), y rompe todo el
// build con "Failed to load native binding". Aquí se sustituye por un módulo vacío, pero
// únicamente cuando lo pide next-intl; el resto de las herramientas no se ven afectadas.
const Module = require("node:module");

const load = Module._load;
Module._load = function patched(request, parent, ...rest) {
  if (request === "@swc/core" && parent?.filename?.includes("next-intl")) {
    return {};
  }
  return load.call(this, request, parent, ...rest);
};
