# Opción extrema: el modelo en un droplet GPU propio

Con la inferencia serverless de DigitalOcean los prompts **llegan** a DO
(que no los guarda ni entrena con ellos, según su política). Si eso no
alcanza, el siguiente paso es que el modelo corra en una máquina tuya:
los prompts viajan cifrados por SSH a un servidor que controlás vos.

```text
opencode ──HTTP──► 127.0.0.1:11434 ══ túnel SSH ══► droplet GPU: Ollama (127.0.0.1:11434)
 (tu PC)            (tu PC)                          firewall: solo SSH
```

## Pasos

```bash
# 1. Elegir tamaño e imagen GPU disponibles en tu región
doctl compute size list | grep -i gpu
doctl compute image list --public | grep -iE 'gpu|ai/ml'

# 2. Crear el droplet (completar <...>)
doctl compute droplet create lab-ia-gpu \
  --region <region> --size <slug-gpu> --image <imagen-gpu> \
  --ssh-keys <id-de-tu-clave> --user-data-file gpu/cloud-init.yaml --wait

# 3. Esperar a que termine cloud-init (baja ~20 GB de pesos)
ssh root@<IP> 'cloud-init status --wait && ls /root/LISTO'

# 4. Abrir el túnel (dejarlo corriendo en otra terminal)
ssh -N -L 11434:127.0.0.1:11434 root@<IP>

# 5. Usar el modelo propio desde el harness
cd harness && opencode -m gpu-propio/qwen3:32b

# 6. Al terminar: BORRAR el droplet (apagado sigue facturando)
doctl compute droplet delete lab-ia-gpu
```

## Costos de referencia (DigitalOcean, on-demand, nov-2026)

| GPU | VRAM | USD/hora | Alcanza para |
|---|---|---|---|
| L40S | 48 GB | 1,57 | Qwen3 32B cuantizado (~20 GB) + contexto |
| H100 | 80 GB | 4,41 | Modelos más grandes, más usuarios |

Fuente: https://digitalocean.com/pricing/gpu-droplets (verificar antes de clase).
Se factura por segundo, con un mínimo de 5 minutos.

## Qué cambia y qué no

- **Cambia:** ningún tercero procesa los prompts. Vos sos el proveedor.
- **No cambia:** el harness. Mismo `opencode.json`, mismas herramientas, misma
  auditoría. Solo cambia el `-m`.
- **Se paga:** un modelo de 32B es menos capaz que GLM-5.3 o DeepSeek V4, y
  ahora vos administrás el servidor: parches, claves SSH, borrar el disco.
