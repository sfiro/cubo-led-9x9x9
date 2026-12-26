# Prueba: un modelo más grande en un PC, para el asistente de la tienda

**Estado:** fase 1 hecha el 2026-12-05: ningún modelo gana claramente en el HP i7-1355U (ver
[pruebas_modelos/2026-12-05-hp-i7-1355u.md](pruebas_modelos/2026-12-05-hp-i7-1355u.md)).
Fase 2 hecha en el PC y en el código el 2026-12-26, con `qwen2.5:3b`
([v5.13](versiones/v5.13.md)); falta probarla en la Pi y reservar la IP del PC en el router.
· **Creado:** 2026-12-05

Este documento es el plan completo para probar si un modelo de lenguaje más grande, corriendo en
un PC con Windows, responde mejor que el que tiene hoy la Raspberry Pi 5. Está escrito para que
Claude (o cualquier persona) lo pueda seguir en ese PC sin el historial de la conversación donde
se planeó.

## Contexto

- El **asistente de voz** del cubo 9×9×9 está en la tienda de artesanías **Cali Abstracto** (Cali,
  Colombia). Corre en una Raspberry Pi 5 de 8 GB:
  - Whisper para escuchar.
  - Búsqueda en los documentos de la tienda con `bge-m3`.
  - El modelo **`qwen2.5:1.5b`** en Ollama para responder.
  - Piper para hablar.
  - Una Pico que maneja el cubo.

  Versión actual: `asistente-v5.12`. Ver [README.md](README.md), [model.md](model.md) y
  [versiones/](versiones/README.md).
- **Lo que se quiere mejorar: la calidad de las respuestas.** Con `qwen2.5:1.5b`, el asistente a
  veces inventa datos, se confunde con preguntas de seguimiento y habla raro. Ya se probaron en
  la Pi otros modelos pequeños con `comparar_modelos.py` ([v5.6](versiones/v5.6.md)):

  | Modelo en la Pi 5 | 1a frase | Calidad |
  |---|---|---|
  | qwen2.5:0.5b | 4.5 s | Escribe etiquetas sueltas y repite palabras |
  | gemma3:1b | 5.0 s | Escribe `[ANIMACION]` casi siempre |
  | **qwen2.5:1.5b** (el actual) | 5.8 s | El mejor equilibrio; a veces inventa |
  | llama3.2:1b | 6.3 s | Dijo "no tenemos tazas", y sí hay |
  | qwen2.5:3b | 10.9 s | El que menos inventó, pero muy lento |

  Con las mejoras de la v5.6 a la v5.10, hoy la Pi da la 1a frase en 1.5 a 5.5 s.
- **El PC de la prueba:** HP con Intel Core i7-1355U (13a generación, 10 núcleos, 1.7 GHz),
  16 GB de RAM, Intel Iris Xe (128 MB) y Windows de 64 bits. Ollama no usa la Iris Xe: todo
  corre en el procesador. Con 16 GB caben modelos de hasta unos 8 mil millones de parámetros.

## Reglas

- **No tocar la Raspberry Pi** de la tienda ni su `config.py` sin preguntarle al usuario. La Pi se
  actualiza por medio de OpenClaw, un agente que corre en ella, con mensajes que el usuario le
  pasa.
- **El repositorio es público.** Nunca subir `productos.xlsx` (tiene costos y proveedores),
  claves, `config.py` ni datos personales. La lista pública de productos es
  `conocimiento/productos_publicos.csv`.
- **Commit y push solo cuando el usuario lo pida.** Cada versión nueva del asistente lleva su
  etiqueta `asistente-vX.Y` y su documento en `versiones/`. En el mismo commit se actualizan el
  `README.md` de la raíz (tabla "Estado actual") y `model.md` si cambia la arquitectura.
- **Antes de descargar modelos**, decirle al usuario cuáles y cuánto pesan.
- **No abrir Ollama a internet.** En la fase 2 se abre solo a la red local.

## Fase 1: comparar modelos en el PC (sin tocar la Pi)

### 1. Instalar lo necesario en Windows
En PowerShell. Si `winget` no está, se descarga cada programa de su página.
```powershell
winget install Ollama.Ollama
```
```powershell
winget install Git.Git
```
```powershell
winget install Python.Python.3.12
```
Cerrar y volver a abrir PowerShell, y comprobar:
```powershell
ollama --version; git --version; python --version
```

### 2. Bajar el repositorio y preparar Python
```powershell
git clone https://github.com/sfiro/cubo-led-9x9x9.git $HOME\cubo-led-9x9x9
```
```powershell
cd $HOME\cubo-led-9x9x9\asistente_voz\raspberry; python -m venv .venv; .\.venv\Scripts\pip install numpy
```
`comparar_modelos.py` solo necesita `numpy` y Ollama. No usa micrófono, parlante ni cubo. Al
arrancar genera `conocimiento/catalogo.md` desde `productos_publicos.csv`, igual que el
asistente.

### 3. Descargar los modelos
Unos 25 GB en total. Confirmar con el usuario antes de descargarlos.

| Modelo | Tamaño | Por qué |
|---|---|---|
| `bge-m3` | 1.2 GB | Obligatorio: la búsqueda en los documentos |
| `qwen2.5:1.5b` | 1 GB | El de la Pi: la referencia |
| `qwen2.5:3b` | 1.9 GB | El que menos inventó en la Pi; en el PC debería ser 2 o 3 veces más rápido |
| `gemma3:4b` | 3.3 GB | Muy bueno en español |
| `llama3.2:3b` | 2 GB | Otra familia, para comparar |
| `qwen2.5:7b` | 4.7 GB | Mucho mejor calidad; probablemente lento en este procesador |
| `llama3.1:8b` | 4.9 GB | Ídem |
| `gemma3:12b` | 8.1 GB | Solo si los de 7–8b van rápido: es el máximo que cabe en 16 GB |

```powershell
ollama pull bge-m3; ollama pull qwen2.5:1.5b; ollama pull qwen2.5:3b; ollama pull gemma3:4b; ollama pull llama3.2:3b; ollama pull qwen2.5:7b; ollama pull llama3.1:8b
```

### 4. Comparar
Conectar el PC a la corriente, ponerlo en modo de **mejor rendimiento** y cerrar programas
pesados. `PYTHONUTF8=1` evita problemas con las tildes en la consola de Windows.
```powershell
$env:PYTHONUTF8 = "1"; .\.venv\Scripts\python comparar_modelos.py qwen2.5:1.5b qwen2.5:3b gemma3:4b llama3.2:3b qwen2.5:7b llama3.1:8b | Tee-Object -FilePath resultado.txt
```
**Correrlo dos veces y usar la segunda:** la primera incluye cargar los modelos en memoria.

Hace 11 preguntas a cada modelo, con las mismas instrucciones, documentos y reglas que usa el
asistente. Por cada pregunta muestra qué secciones encontró la búsqueda (`[docs]`), cuánto tardó
la 1a frase, qué respondió y las etiquetas para el cubo (`[cubo]`).

### 5. Evaluar
Para cada modelo:

| Criterio | Qué mirar |
|---|---|
| **No inventa** | "¿Cuál es la mejor discoteca de salsa?" y "¿Hacen envíos a Bogotá?" no están en los documentos: debe decir que no lo sabe o sugerir preguntar en caja |
| **Usa los datos** | Imanes: de 7000 a 20000 pesos. Tazas: de 35000 a 50000. Llaveros: de 7000 a 25000 |
| **Sigue el tema** | "¿Y de qué material son?" debe hablar de los llaveros |
| **Idioma** | "Do you sell magnets?" se responde en inglés |
| **Etiquetas** | Solo "ponme algo relajante" debe llevar `[ANIMACION: …]`; las demás, ninguna |
| **Tono** | Una o dos frases, amable, sin listas largas ni emojis |
| **Velocidad** | Meta: 1a frase en menos de 3 s. La Pi hoy: 1.5–5.5 s |

### 6. Guardar los resultados
1. Escribir `pruebas_modelos/AAAA-MM-DD-hp-i7-1355u.md` con:
   - la salida completa de la segunda corrida;
   - una tabla con cada modelo, su tiempo a la 1a frase y su calidad según los criterios;
   - la recomendación.
2. Actualizar el **Estado** al principio de este documento.
3. Hacer commit y push, si el usuario lo pide.

## Fase 2: que la Pi piense con el PC (solo si un modelo gana claramente)

La Pi sigue haciendo todo (escuchar, buscar en los documentos, hablar y mover el cubo), y solo le
pide la respuesta al modelo del PC por el WiFi. **La búsqueda con `bge-m3` se queda en la Pi**:
es rápida y no debe depender del PC.

### En el PC
- Variable de entorno `OLLAMA_HOST=0.0.0.0` (en "Editar las variables de entorno de esta
  cuenta"), y reiniciar Ollama.
- Permitir Ollama en el firewall de Windows **solo para redes privadas**. El WiFi de la tienda
  debe estar marcado como red privada.
- `OLLAMA_KEEP_ALIVE=-1`, para que el modelo no se descargue de la memoria.
- Que Ollama arranque con Windows, que el PC no se suspenda conectado a la corriente, y una IP
  fija para el PC, reservándola en el router.

### En el asistente: versión nueva (v5.13)
- **Opciones nuevas en `config.py`:**
  - `OLLAMA_URL_REMOTO = "http://IP-DEL-PC:11434"`;
  - `MODELO_REMOTO = "el ganador"`;
  - `ESPERA_REMOTO_S = 2`.
- En `asistente.preguntar()`, primero se intenta el modelo remoto. **Si no responde en
  `ESPERA_REMOTO_S`, o falla, se usa el modelo local de la Pi** y se anota en el log. El cubo
  nunca debe quedarse callado porque el PC esté apagado.
- **Los embeddings siguen con `OLLAMA_URL`**, el Ollama local de la Pi.
- Agregar al log de `[ollama]` qué modelo respondió, remoto o local.
- Probar en la Mac o el PC con un Ollama simulado, y en la Pi con OpenClaw. El mensaje para
  OpenClaw sigue el formato de siempre: `git pull`, `systemctl --user restart asistente`, la
  prueba con `printf ... | .venv/bin/python asistente.py --escribir` y mostrar la salida.
- Documentar en `versiones/v5.13.md` y actualizar `README.md` y `model.md` (raíz y
  `asistente_voz/`).

### Límite para la tienda
El modelo grande solo responde mientras el PC esté encendido y en el mismo WiFi que la Pi. Si
se quiere permanente sin depender del portátil, la alternativa es un computador pequeño dedicado
(por ejemplo, un Mac mini con chip M), que sería mucho más rápido que el i7-1355U.
