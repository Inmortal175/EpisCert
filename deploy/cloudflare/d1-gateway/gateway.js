// Pasarela entre el contenedor y D1 (RNF-47, ADR-029). Solo tiene dos operaciones: una
// consulta suelta y un lote atómico. Ejecuta el SQL que recibe: nunca debe tener una ruta
// pública; en producción se llega a ella por el outbound handler del contenedor.
export async function handle(request, env) {
  if (request.method === "GET") return new Response("ok");
  const path = new URL(request.url).pathname;
  const body = await request.json();
  const prepare = ({ sql, params = [] }) => env.DB.prepare(sql).bind(...params);
  try {
    if (path === "/batch") {
      await env.DB.batch(body.statements.map(prepare));
      return Response.json({ ok: true });
    }
    if (path === "/query") {
      if (body.read) {
        // raw(): filas como listas, así un JOIN con columnas homónimas no pierde ninguna.
        const [columns, ...rows] = await prepare(body).raw({ columnNames: true });
        return Response.json({ ok: true, columns, rows });
      }
      const { meta } = await prepare(body).run();
      return Response.json({ ok: true, changes: meta.changes, lastRowId: meta.last_row_id });
    }
    return new Response("not found", { status: 404 });
  } catch (error) {
    return Response.json({ ok: false, error: String(error.message ?? error) });
  }
}

export default { fetch: handle };
