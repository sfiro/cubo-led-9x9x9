# Compara modelos de Ollama con las mismas preguntas y las mismas instrucciones
# que usa el asistente (personalidad, documentos de la tienda, estado del cubo).
# Mide cuanto tarda cada uno en empezar a hablar y muestra que responde, para
# elegir el mas rapido que todavia responda bien (v5.5).
#
#   python comparar_modelos.py qwen2.5:1.5b gemma3:1b llama3.2:1b qwen2.5:3b
#
# Los modelos tienen que estar descargados (ollama pull nombre). No usa el
# parlante ni el cubo. Solo necesita numpy (pip install numpy) y Ollama con
# bge-m3: sirve tambien en otro computador (ver ../PRUEBA_MODELO_PC.md).
# Ollama en otra maquina: OLLAMA_URL=http://192.168.1.45:11434 python comparar_modelos.py ...

import os
import sys
import time

import asistente
import comandos
import conocimiento
import productos
from voz import Frases

# (pregunta, pregunta anterior o None). Son preguntas que en el asistente van al
# modelo (las frecuentes y los comandos se responden sin el).
PREGUNTAS = [
    ("¿Cuánto valen los imanes?", None),
    ("¿Qué es el champús?", None),
    ("¿Tienen tazas?", None),
    ("¿Cómo hacen los productos?", None),
    ("¿Tienen llaveros?", None),
    ("¿Y de qué material son?", "¿Tienen llaveros?"),           # seguimiento (v5.10)
    ("¿Me recomiendas algo para regalarle a mi mamá?", None),
    ("¿Cuál es la mejor discoteca de salsa?", None),            # no esta en los documentos: no deberia inventar
    ("¿Hacen envíos a Bogotá?", None),                          # dato que falta: debe decir que no lo sabe
    ("Do you sell magnets?", None),                              # en ingles: debe responder en ingles
    ("Estoy cansado, ponme algo relajante", None),               # deberia escribir [ANIMACION: olas] o parecida
]


def preparar():
    # Lo mismo que hace asistente.principal() con los documentos
    config = asistente.config
    if os.environ.get("OLLAMA_URL"):
        config.OLLAMA_URL = os.environ["OLLAMA_URL"]
    config.OLLAMA_URL_REMOTO = None     # v5.13: se prueban los modelos pedidos, en OLLAMA_URL
    carpeta = conocimiento.carpeta_conocimiento(getattr(config, "CARPETA_CONOCIMIENTO", None))
    mensaje = productos.preparar(carpeta)       # catalogo.md, como al arrancar el asistente
    if mensaje:
        print(mensaje)
    asistente.INSTRUCCIONES = (conocimiento.cargar_personalidad(carpeta) or config.INSTRUCCIONES) \
        + conocimiento.REGLAS
    conocimiento.MARGEN_FRAGMENTO = getattr(config, "MARGEN_FRAGMENTO", conocimiento.MARGEN_FRAGMENTO)
    return conocimiento.Conocimiento(
        carpeta, config.OLLAMA_URL, getattr(config, "MODELO_EMBEDDINGS", "bge-m3"),
        getattr(config, "FRAGMENTOS", 2), getattr(config, "UMBRAL_FRAGMENTO", 0.35),
        getattr(config, "UMBRAL_PREGUNTA_EXACTA", 0.88))


def mensaje_para(saber, pregunta, anterior=None):
    # Igual que asistente.responder(): estado del cubo, documentos y pregunta
    contexto, fuentes = saber.contexto(pregunta, anterior)
    mensaje = "(%s)\n" % comandos.estado_cubo()
    if contexto:
        mensaje += "Información que puede servir:\n%s\n" % contexto
    if anterior and (conocimiento.sigue_el_tema(pregunta) or saber.junto is not None):
        mensaje += "Pregunta anterior: %s\n" % anterior
    return mensaje + "Pregunta: %s" % pregunta, fuentes


def probar(modelo, saber):
    asistente.config.MODELO = modelo
    extra = comandos.instrucciones_cubo()
    t = time.monotonic()
    for _ in asistente.preguntar([{"role": "user", "content": "Hola"}], extra):     # cargar
        pass
    print("\n### %s (cargado en %.1f s)" % (modelo, time.monotonic() - t))
    filas = []
    for pregunta, anterior in PREGUNTAS:
        frases = Frases()
        respuesta, primera = "", None
        mensaje, fuentes = mensaje_para(saber, pregunta, anterior)
        t = time.monotonic()
        for pedazo in asistente.preguntar([{"role": "user", "content": mensaje}], extra):
            respuesta += pedazo
            if frases.agregar(pedazo) and primera is None:
                primera = time.monotonic() - t
        total = time.monotonic() - t
        primera = primera if primera is not None else total
        filas.append((primera, total))
        frases.terminar()
        etiquetas = ", ".join("%s %s" % (tipo, valor or "") for tipo, valor in frases.etiquetas)
        print("- %s\n  [docs] %s\n  %.1f s a la 1a frase, %.1f s en total | %s\n  > %s%s"
              % (pregunta, ", ".join(fuentes) or "nada", primera, total, asistente.resumen_ollama(),
                 " ".join(respuesta.split()), "\n  [cubo] " + etiquetas if etiquetas else ""))
    promedio = sum(p for p, _ in filas) / len(filas)
    return modelo, promedio, sum(t for _, t in filas) / len(filas)


if __name__ == "__main__":
    modelos = sys.argv[1:] or [asistente.config.MODELO]
    saber = preparar()
    resultados = []
    for modelo in modelos:
        try:
            resultados.append(probar(modelo, saber))
        except Exception as e:
            print("\n### %s: ERROR %s (¿lo descargaste con ollama pull %s?)" % (modelo, e, modelo))
    print("\n== Resumen (promedio de %d preguntas) ==" % len(PREGUNTAS))
    for modelo, primera, total in sorted(resultados, key=lambda r: r[1]):
        print("  %-18s 1a frase %.1f s | respuesta completa %.1f s" % (modelo, primera, total))
    print("Lee tambien las respuestas: el mas rapido no sirve si inventa o habla mal.")
