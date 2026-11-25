import { tool } from "@opencode-ai/plugin"
import path from "node:path"

const SCRIPT = path.join(import.meta.dir, "../../tools_py/energias.py")

export default tool({
  description:
    "Resume energías de unión tipo MM/PBSA de las dinámicas SELLADAS (fuera del repo). " +
    "Devuelve medias por complejo y comparaciones (Welch sobre medias por réplica). " +
    "Nunca devuelve frames individuales. Acciones: resumen | comparar.",
  args: {
    accion: tool.schema.enum(["resumen", "comparar"]),
    a: tool.schema.string().optional().describe("Complejo A (comparar)"),
    b: tool.schema.string().optional().describe("Complejo B (comparar)"),
  },
  async execute(args) {
    const extra: string[] = []
    if (args.a) extra.push("--a", args.a)
    if (args.b) extra.push("--b", args.b)
    const r = await Bun.$`python3 ${SCRIPT} ${args.accion} ${extra}`.quiet().nothrow()
    return r.exitCode === 0 ? r.stdout.toString() : `ERROR: ${r.stderr.toString()}`
  },
})
