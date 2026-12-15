// Pasarela mínima de la sonda (T-292): ejecuta en D1 lo que pide probe.py. No desplegar:
// acepta SQL arbitrario sin autenticación.
export default {
  async fetch(request, env) {
    if (request.method === "GET") return new Response("ok");
    const { statements, mode } = await request.json();
    try {
      const prepared = statements.map(({ sql, params = [] }) =>
        env.DB.prepare(sql).bind(...params),
      );
      let results;
      if (mode === "batch") {
        results = await env.DB.batch(prepared);
      } else {
        results = [];
        for (const statement of prepared) results.push(await statement.all());
      }
      return Response.json({
        ok: true,
        results: results.map(({ results: rows, meta }) => ({ rows, changes: meta.changes })),
      });
    } catch (error) {
      return Response.json({ ok: false, error: String(error.message ?? error) });
    }
  },
};
