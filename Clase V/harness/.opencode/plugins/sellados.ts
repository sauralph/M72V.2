// Herramientas selladas para opencode 2.x (API de plugins v2).
// En v1 vivían en .opencode/tools/*.ts; v2 ya no lee esa carpeta.
// El modelo ve la descripción y los argumentos; nunca ve los archivos sellados.
import { Plugin } from "@opencode/plugin"
import { Schema } from "effect"
import { execFile } from "node:child_process"
import path from "node:path"
import { fileURLToPath } from "node:url"

const TOOLS_PY = path.join(path.dirname(fileURLToPath(import.meta.url)), "../../tools_py")

function python(script: string, args: string[]): Promise<string> {
  return new Promise((resolve) => {
    // execFile, no shell: los argumentos del modelo no se interpretan.
    execFile("python3", [path.join(TOOLS_PY, script), ...args], { timeout: 60_000 }, (err, stdout, stderr) => {
      resolve(err ? `ERROR: ${stderr || err.message}` : stdout)
    })
  })
}

const flags = (pares: Record<string, string | number | undefined>) =>
  Object.entries(pares).flatMap(([k, v]) => (v === undefined ? [] : [k, String(v)]))

const Salida = Schema.Struct({ text: Schema.String })
const responder = async (p: Promise<string>) => {
  const text = await p
  return { output: { text }, content: text }
}

export default Plugin.define({
  id: "harness.sellados",
  setup: async (ctx) => {
    await ctx.tool.transform((tools) => {
      tools.add({
        name: "secuencias",
        options: { codemode: false },
        description:
          "Analiza las secuencias proteicas SELLADAS (guardadas fuera del repo). " +
          "Devuelve solo métricas: longitudes, composición, identidad y mutaciones vs la referencia. " +
          "Nunca devuelve la secuencia. Acciones: listar | resumen | mutaciones | motivo. " +
          "muestra: ID, p. ej. AISL-03 (resumen, mutaciones). patron: regex de aminoácidos (motivo), devuelve solo conteos.",
        input: Schema.Struct({
          accion: Schema.Literals(["listar", "resumen", "mutaciones", "motivo"]),
          muestra: Schema.optional(Schema.String),
          patron: Schema.optional(Schema.String),
        }),
        output: Salida,
        execute: ({ accion, muestra, patron }) =>
          responder(python("secuencias.py", [accion, ...flags({ "--muestra": muestra, "--patron": patron })])),
      })

      tools.add({
        name: "energias",
        options: { codemode: false },
        description:
          "Resume energías de unión tipo MM/PBSA de las dinámicas SELLADAS (fuera del repo). " +
          "Devuelve medias por complejo y comparaciones (Welch sobre medias por réplica). " +
          "Nunca devuelve frames individuales. Acciones: resumen | comparar (con a y b = complejos).",
        input: Schema.Struct({
          accion: Schema.Literals(["resumen", "comparar"]),
          a: Schema.optional(Schema.String),
          b: Schema.optional(Schema.String),
        }),
        output: Salida,
        execute: ({ accion, a, b }) =>
          responder(python("energias.py", [accion, ...flags({ "--a": a, "--b": b })])),
      })

      tools.add({
        name: "literatura",
        options: { codemode: false },
        description:
          "Busca en la literatura PUBLICADA del corpus local (BM25 sobre SQLite FTS5). " +
          "Devuelve fragmentos con el archivo de origen para citar. " +
          "consulta: términos, idealmente en inglés. k: cantidad de fragmentos (1-10, default 5).",
        input: Schema.Struct({
          consulta: Schema.String,
          k: Schema.optional(Schema.Number),
        }),
        output: Salida,
        execute: ({ consulta, k }) =>
          responder(python("literatura.py", [consulta, "-k", String(Math.min(Math.max(Math.trunc(k ?? 5), 1), 10))])),
      })
    })
  },
})
