# M72V.2 13 - 7027 - Laboratorio interdisciplinario de inteligencia artificial en organizaciones - PARTE I

Para generar las presentaciones en PDF, ejecutá:

```bash
npx @marp-team/marp-cli "Clase III.md" -o "Clase III.pdf" --theme ./style/uba.css --allow-local-files
npx @marp-team/marp-cli "Clase I.md"  -o "Clase I.pdf"  --theme ./style/uba.css --allow-local-files
npx @marp-team/marp-cli "Clase II.md" -o "Clase II.pdf" --theme ./style/uba.css --allow-local-files
npx @marp-team/marp-cli "Clase IV.md" -o "Clase IV.pdf" --theme ./style/uba.css --allow-local-files
npx @marp-team/marp-cli "Clase V.md"  -o "Clase V.pdf"  --theme ./style/uba.css --allow-local-files
```

---

## RAG con Ollama - Sistema de Preguntas sobre PDFs

Sistema minimalista de Retrieval-Augmented Generation (RAG) que permite hacer preguntas sobre documentos PDF usando modelos locales con Ollama.

### Requisitos

- Python 3.10+
- Ollama instalado y corriendo

### Instalación

1. Crear entorno virtual e instalar dependencias:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install requests numpy pypdf
   ```

2. Descargar los modelos necesarios en Ollama:

   ```bash
   # Modelo de embeddings (obligatorio)
   ollama pull nomic-embed-text

   # Modelo LLM (elegir uno)
   ollama pull llama3.1      # Por defecto
   ollama pull deepseek-r1   # Alternativa con razonamiento
   ```

### Uso

**Comando básico:**

```bash
python rag_ollama_min.py --pdf documento.pdf --q "Tu pregunta aquí"
```

**Con múltiples PDFs:**

```bash
python rag_ollama_min.py --pdf tesis1.pdf tesis2.pdf --q "¿Cuál es el tema principal?"
```

**Cambiar modelo LLM:**

```bash
OLLAMA_LLM_MODEL=deepseek-r1 python rag_ollama_min.py --pdf documento.pdf --q "Tu pregunta"
```

### Opciones

| Argumento | Descripción |
|---|---|
| `--pdf` | Rutas a uno o más archivos PDF (requerido) |
| `--q` | Pregunta a realizar (requerido) |
| `--topk` | Cantidad de fragmentos de contexto a usar (default: 5) |

### Variables de entorno

| Variable | Default | Descripción |
|---|---|---|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | URL del servidor Ollama |
| `OLLAMA_LLM_MODEL` | `llama3.1` | Modelo para generar respuestas |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | Modelo para embeddings |

### Ejemplo completo

```bash
source .venv/bin/activate
OLLAMA_LLM_MODEL=deepseek-r1 python rag_ollama_min.py \
  --pdf tesis1.pdf tesis2.pdf \
  --q "¿Cuáles son las principales conclusiones?" \
  --topk 5
```

### Cómo funciona

1. **Extracción**: Lee el texto de los PDFs.
2. **Chunking**: Divide el texto en fragmentos de ~1200 caracteres con overlap de 200.
3. **Embeddings**: Genera vectores semánticos de cada fragmento usando `nomic-embed-text`.
4. **Búsqueda**: Ante una pregunta, busca los fragmentos más similares (cosine similarity).
5. **Generación**: El LLM responde usando solo el contexto recuperado.

### Solución de problemas

- **Error 500 / EOF**: Reiniciar Ollama y volver a intentar.

  ```bash
  pkill ollama && ollama serve
  ```

- **"Ignoring wrong pointing object"**: Son warnings de `pypdf` sobre PDFs mal formados, se pueden ignorar.

---

## Agente SQL con Ollama - Consultas en lenguaje natural sobre SQLite

Agente mínimo que traduce preguntas en español a SQL, las ejecuta sobre `Clase II/real_estate.db` (sólo lectura) y devuelve una **respuesta en lenguaje natural**, una **tabla** y un **gráfico** cuando aplica.

### Requisitos

- Python 3.9+
- Ollama instalado y corriendo

### Instalación

```bash
cd "Clase II"
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

ollama pull deepseek-r1   # default del script. También sirve llama3.1
```

### Preparación de datos (recomendado, una sola vez)

La tabla `real_estate` original guarda precios como TEXT (`'USD 65.000'`) y reparte features en varias tablas con duplicados. El script `clean_real_estate.py` consolida todo en `real_estate_clean` con tipos numéricos correctos:

```bash
python clean_real_estate.py
```

Crea/refresca la tabla `real_estate_clean(id, price_raw, currency, price_usd,
address, rooms, bedrooms, bathrooms, parking, total_m2, price_per_m2,
latitude, longitude, description, link)` e índices sobre `price_usd`,
`total_m2`, `bedrooms` y `(latitude, longitude)`. El agente la prefiere
automáticamente para consultas de venta.

### Uso

```bash
python sql_agent_ollama.py \
  --db real_estate.db \
  --q "¿Cuál es el alquiler promedio en USD por cantidad de dormitorios?"
```

### Opciones

| Argumento | Descripción |
|---|---|
| `--db` | Ruta al archivo SQLite (default: `real_estate.db`) |
| `--q` | Pregunta en lenguaje natural (requerido) |
| `--chart-out` | Ruta para guardar el gráfico, si el agente decide dibujarlo (default: `chart.png`) |

### Variables de entorno

| Variable | Default | Descripción |
|---|---|---|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | URL del servidor Ollama |
| `OLLAMA_LLM_MODEL` | `deepseek-r1` | Modelo para planificar SQL y resumir resultados |

### Ejemplos de preguntas

```bash
python sql_agent_ollama.py --q "Mostrame los 10 alquileres más caros en USD"
python sql_agent_ollama.py --q "Distribución de propiedades en venta por cantidad de dormitorios"
python sql_agent_ollama.py --q "Precio promedio de venta en USD por barrio aproximado (los primeros 15)"
python sql_agent_ollama.py --q "¿Cuántas propiedades tienen geolocalización registrada?"
```

### Cómo funciona

1. **Introspección**: lee `sqlite_master` + `PRAGMA table_info` + 2 filas de muestra por tabla.
2. **Planificación**: el LLM devuelve un JSON `{"sql": ..., "chart": null | {...}}`.
3. **Ejecución segura**: conexión `?mode=ro` + whitelist de `SELECT`/`WITH` + cap de filas.
4. **Auto-reparación**: si SQLite falla, se reenvía el SQL fallido + el error al LLM (hasta 2 reintentos).
5. **Visualización**: `matplotlib` (`bar`/`line`/`hist`/`scatter`) sólo si el plan lo pidió.
6. **Resumen**: una segunda llamada al LLM produce la respuesta en español, anclada a la tabla.

### Bonus · GUI con Streamlit

Hay una interfaz web mínima sobre el mismo agente en `Clase II/bonus/`:

```bash
cd "Clase II"
pip install -r bonus/requirements.txt
streamlit run bonus/streamlit_app.py
```

Abre `http://localhost:8501` con: ejemplos de preguntas, textarea libre, tabla con descarga CSV, SQL ejecutado y gráfico en pestañas separadas. Más detalles en `Clase II/bonus/README.md`.

---

## Clase III — Toy production del bonus

Versión mínima desplegable del bonus Streamlit: **FastAPI + UI estática + Docker + Terraform (DigitalOcean)**. Incluye presentación sobre CLI-LLM (Grok / Claude Code), MCP y despliegue IaC.

```bash
cd "Clase III"
pip install -r requirements.txt
ollama pull llama3.1
uvicorn app.api:app --port 8000
# → http://localhost:8000
```

Ver `Clase III/README.md` y `Clase III.md`.

---

## Clase IV — Conectándose con sistemas que no cooperan

MCP **stdio** + extensión Chrome (**ML Price Bridge**) para que Grok CLI lea listings de Mercado Libre con **tu sesión**, no con una API de partner. El MCP oficial suele fallar el handshake; el puente local no manda cookies al modelo.

```bash
# 1) Load unpacked: Clase IV/ml-bridge/extension
# 2) Log into mercadolibre.com.ar, Reconnect to Grok
# 3) ~/.grok/config.toml → [mcp_servers.ml-bridge]
python3 "Clase IV/ml-bridge/server/ml_bridge.py"   # lo lanza Grok al iniciar sesión
```

Ver `Clase IV/README.md`, `Clase IV/ml-bridge/README.md` y `Clase IV.md`.

---

## Clase V — Investigar sin filtrar

Harness propio con **opencode**, modelos abiertos en **DigitalOcean** (serverless, sin retención) y tus tokens, para analizar datos de investigación no publicados. El modelo ve **resultados, no datos**: los datos viven fuera del proyecto y solo se acceden con herramientas selladas que devuelven agregados y quedan auditadas. Opción extrema: modelo propio en un droplet GPU por túnel SSH.

Requiere **opencode 2.x** (`brew install opencode`); con 1.x las herramientas selladas no cargan.

```bash
cd "Clase V"
python3 harness/generar_datos_demo.py          # datos sintéticos → ~/datos_sellados_demo
cp -r harness ~/harness-lab && cd ~/harness-lab && git init
(cd .opencode && npm install)                  # dependencias del plugin sellado
export DIGITALOCEAN_INFERENCE_KEY=...
opencode debug agents && opencode
```

Ver `Clase V/README.md`, `Clase V/gpu/README.md` y `Clase V.md`.
