import { tool } from "@opencode-ai/plugin"
import path from "node:path"

const SCRIPT = path.join(import.meta.dir, "../../tools_py/literatura.py")

export default tool({
  description:
    "Busca en la literatura PUBLICADA del corpus local (BM25 sobre SQLite FTS5). " +
    "Devuelve fragmentos con el archivo de origen para citar.",
  args: {
    consulta: tool.schema.string().describe("Términos de búsqueda, idealmente en inglés"),
    k: tool.schema.number().int().min(1).max(10).optional().describe("Cantidad de fragmentos (default 5)"),
  },
  async execute(args) {
    const r = await Bun.$`python3 ${SCRIPT} ${args.consulta} -k ${String(args.k ?? 5)}`.quiet().nothrow()
    return r.exitCode === 0 ? r.stdout.toString() : `ERROR: ${r.stderr.toString()}`
  },
})
