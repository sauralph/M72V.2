import { tool } from "@opencode-ai/plugin"
import path from "node:path"

// El modelo ve esta descripción y los args; nunca ve muestras.fasta.
const SCRIPT = path.join(import.meta.dir, "../../tools_py/secuencias.py")

export default tool({
  description:
    "Analiza las secuencias proteicas SELLADAS (guardadas fuera del repo). " +
    "Devuelve solo métricas: longitudes, composición, identidad y mutaciones vs la referencia. " +
    "Nunca devuelve la secuencia. Acciones: listar | resumen | mutaciones | motivo.",
  args: {
    accion: tool.schema.enum(["listar", "resumen", "mutaciones", "motivo"]).describe("Qué calcular"),
    muestra: tool.schema.string().optional().describe("ID de la muestra, p. ej. AISL-03 (resumen, mutaciones)"),
    patron: tool.schema.string().optional().describe("Regex de aminoácidos (motivo). Devuelve solo conteos."),
  },
  async execute(args) {
    const extra: string[] = []
    if (args.muestra) extra.push("--muestra", args.muestra)
    if (args.patron) extra.push("--patron", args.patron)
    const r = await Bun.$`python3 ${SCRIPT} ${args.accion} ${extra}`.quiet().nothrow()
    return r.exitCode === 0 ? r.stdout.toString() : `ERROR: ${r.stderr.toString()}`
  },
})
