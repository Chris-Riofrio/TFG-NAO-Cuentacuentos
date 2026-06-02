# Ejecutar con Python 3.11
# -*- coding: utf-8 -*-
import socket
import threading
import json
import spacy # type: ignore
import time
import os

# Programas de medición de métricas
from metric_logger import MetricLogger

logger = MetricLogger()

# Cargar modelo de spaCy
nlp = spacy.load("es_core_news_md")
control_global = "RUN"
apagado_confirmado = False
conn_interfaz = None
hilo_narracion = None
narrando = False

HOST = "127.0.0.1"
PORT = 5005

evento_listo = threading.Event()
evento_apagado = threading.Event()


# ------------------------------
# Diccionario de gestos y palabras clave
# ------------------------------
gestos = {
    "levantar_brazo": [],
    "bajar_brazo": [],
    "saludo": ["saludar", "hola", "adiós", "buenos días", "buenas tardes", "saludaba"],
    "felicidad": ["felicidad", "feliz", "alegre", "contento", "risa", "sonrisa", "divertido"],
    "enfado": ["enfado", "enfadado", "ira", "furioso", "molesto", "rabia", "enfadaba"],
    "pensando": ["pensar", "reflexionar", "meditar", "considerar", "pensaba"],
    "triste": ["triste", "llorar", "pena", "lágrima", "deprimido", "lloraba"],
    "miedo": ["miedo", "asustado", "temor", "susto", "alarmado", "temía"],
    "susto": ["susto", "asustado", "alarmado", "sobresalto", "asustaba"],
    "aplaudir": ["aplaudir", "palmas", "felicitación", "ovación", "aplaudió"],
    "caminar": ["caminar", "andar", "pasear", "moverse", "desplazarse", "caminaba"],
    "correr": ["correr", "trotar", "avanzar rápido", "huir", "corría"],
    "escondido": ["esconderse", "ocultar", "agazaparse", "escondido", "escondía"],
    "sentado": ["sentarse", "reposar", "descansar", "sentado", "sentaba"],
    "abrazo": ["abrazar", "abrazo", "cariño", "afecto", "abrazaba"],
    "volar": ["volar", "alas", "voló", "planear", "flotar", "volaba"],
    "apuntar": ["apuntar", "señalar", "indicar", "dirigir", "aputaba"],
    "alzar_mano": ["levantar mano", "alzar mano", "gesto de atención", "alzaba", "levantar", "alzar"],
    "empujar": ["empujar", "forzar", "empuje", "presionar", "empujaba", "abría"],
    "llamar": ["llamar", "hacer señas", "llamaba"],
    "silencio": ["silencio", "callar", "tranquilo", "susurrar", "callado"],
    "escuchar": ["escuchar", "atender", "oír", "prestar atención", "escuchaba"],
    "soplar": ["soplar", "aliento", "viento", "bufar", "soplaba"],
    "despertar": ["despertar", "levantar", "activar", "abrir ojos", "despertaba"],
    "dormir": ["dormir", "descansar", "soñar", "reposar", "dormía"],
    "senalar_abajo": ["señalar abajo", "indicar abajo", "bajar dedo", "apuntar abajo"],
    "senalar_arriba": ["señalar arriba", "indicar arriba", "subir dedo", "apuntar arriba"],
    "tamano_grande": ["grande", "alto", "extenso", "amplio", "gigante"],
    "tamano_pequeno": ["pequeño", "bajo", "reducido", "mini", "enano"],
    "knock_knock": ["tocar puerta", "golpear", "knock knock"],
    "rey": ["rey", "monarca", "soberano", "reina", "reinaba"],
    "espada": ["espada", "arma", "cuchilla", "filo", "caballero"]}


# ------------------------------
# Diccionario de prioridades de gestos
# ------------------------------
gestos_prioridad = {
    # 3 = gestos de acción (movimiento físico)
    "caminar": 3, "correr": 3, "volar": 3, "empujar": 3, "apuntar": 3, "llamar": 3,
    "alzar_mano": 3, "bajar_brazo": 3, "levantar_brazo": 3, "saludo": 3,
    # 2 = gestos expresivos o simbólicos
    "aplaudir": 2, "rey": 2, "espada": 2, "abrazo": 2, 
    "knock_knock": 2, "senalar_abajo": 2, "senalar_arriba": 2,
    # 1 = gestos emocionales o estáticos
    "felicidad": 1, "enfado": 1, "triste": 1, "miedo": 1, "susto": 1,
    "pensando": 1, "sentado": 1, "escondido": 1, "silencio": 1, "escuchar": 1,
    "soplar": 1, "dormir": 1, "despertar": 1, "tamano_grande": 1, "tamano_pequeno": 1}

factor_prioridad = {
    3: 1.35,
    2: 1.15,
    1: 1.0}

# # ------------------------------
# # Función de similitud
# # ------------------------------
def detectar_gesto(frase):
    doc = nlp(frase)
    gestos_sim = {}  # acumulamos similitudes por gesto
    mejor_gesto = "ninguno"
    mejor_prioridad = 0

    for gesto, palabras in gestos.items():
        similitudes = []
        for palabra in palabras:
            token_ref = nlp(palabra)[0]
            for token in doc:
                if not (token.has_vector and token_ref.has_vector):
                    continue

                # Peso según tipo de palabra
                if token.pos_ == "VERB":
                    peso = 1.1
                elif token.pos_ == "ADJ":
                    peso = 1.05
                else:
                    peso = 1.0

                sim = token.similarity(token_ref) * peso
                sim = max(0.0, min(sim, 1.0))  # limitar entre 0 y 1

                if sim > 0.6:  # umbral general
                    similitudes.append(sim)

        # Promedio de similitud del gesto
        if similitudes:
            gestos_sim[gesto] = max(similitudes)

    if not gestos_sim:
        return None

    # Ajuste contextual según los verbos presentes
    lemmas = {t.lemma_ for t in doc}
    verbos_accion = {"caminar", "andar", "correr", "moverse", "volar", "saltar", "empujar"}
    verbos_emocion = {"sentir", "asustar", "temer", "reír", "llorar", "sonreír", "alegrar"}

    if any(v in lemmas for v in verbos_accion):
        gestos_sim = {g: s for g, s in gestos_sim.items() if gestos_prioridad.get(g, 1) == 3}
    elif any(v in lemmas for v in verbos_emocion):
        gestos_sim = {g: s for g, s in gestos_sim.items() if gestos_prioridad.get(g, 1) == 1}

    if not gestos_sim:
        return None

    # Escoger gesto con prioridad y similitud promedio
    gesto_detectado, puntuacion = max(gestos_sim.items(), key=lambda g: (gestos_prioridad.get(g[0], 1), g[1]))

    umbral_similitud = 0.7
    if puntuacion < umbral_similitud:
        gesto_detectado = None
    
    # ------------------------------------
    # Comprobación literal directa
    # ------------------------------------
    if gesto_detectado == None:
        for gesto, palabras in gestos.items():
            for palabra in palabras:
                for token in doc:
                    if palabra in token.text.lower() or palabra in token.lemma_.lower():
                        # Coincidencia literal
                        prioridad = gestos_prioridad.get(gesto, 1)
                        if prioridad > mejor_prioridad:
                            mejor_gesto = gesto
                            mejor_prioridad = prioridad
                            mejor_sim = 1.0
                        elif prioridad == mejor_prioridad:
                            mejor_gesto = gesto  # reemplaza si tiene misma prioridad
                        # No seguimos buscando si ya es literal
                        break
                if mejor_gesto != "ninguno":
                    break
            if mejor_gesto != "ninguno":
                break

        # Si se encontró literal, no seguimos con análisis semántico
        if mejor_gesto != "ninguno":
            return mejor_gesto

    return gesto_detectado




# def detectar_gesto(frase):

#     doc = nlp(frase)

#     candidatos = {}

#     # ---------------------------------------------------
#     # VERBO PRINCIPAL DE LA FRASE
#     # ---------------------------------------------------
#     verbo_principal = None

#     for token in doc:
#         if token.dep_ == "ROOT" and token.pos_ == "VERB":
#             verbo_principal = token.lemma_.lower()
#             break

#     # ---------------------------------------------------
#     # BUSCAR COINCIDENCIAS
#     # ---------------------------------------------------
#     for gesto, palabras in gestos.items():

#         puntuacion = 0
#         coincidencias = 0

#         for palabra in palabras:

#             ref = nlp(palabra)[0]

#             for token in doc:

#                 if not token.has_vector or not ref.has_vector:
#                     continue

#                 token_lemma = token.lemma_.lower()

#                 # ---------------------------------------
#                 # COINCIDENCIA LITERAL
#                 # ---------------------------------------
#                 if palabra.lower() == token_lemma:

#                     peso = 2.0

#                     # BONUS si es verbo principal
#                     if token_lemma == verbo_principal:
#                         peso += 1.5

#                     puntuacion += peso
#                     coincidencias += 1
#                     continue

#                 # ---------------------------------------
#                 # SIMILITUD SEMÁNTICA
#                 # ---------------------------------------
#                 sim = token.similarity(ref)

#                 if sim > 0.8:

#                     peso = sim

#                     # Verbos pesan más
#                     if token.pos_ == "VERB":
#                         peso *= 1.3

#                     # Verbo principal pesa MUCHO más
#                     if token_lemma == verbo_principal:
#                         peso *= 2.5

#                     puntuacion += peso
#                     coincidencias += 1

#         # ------------------------------------------------
#         # NORMALIZAR
#         # ------------------------------------------------
#         if coincidencias > 0:
            
#             puntuacion_promedio = puntuacion / coincidencias

#             prioridad = gestos_prioridad.get(gesto, 1)

#             score_final = (puntuacion_promedio * factor_prioridad[prioridad])

#             candidatos[gesto] = score_final
            
#     # ---------------------------------------------------
#     # SIN CANDIDATOS
#     # ---------------------------------------------------
#     if not candidatos:
#         return None

#     # ---------------------------------------------------
#     # FILTRAR POR PRIORIDAD CONTEXTUAL
#     # ---------------------------------------------------
#     if verbo_principal:

#         verbos_accion = {
#             "caminar", "andar", "correr",
#             "volar", "empujar", "golpear"
#         }

#         verbos_emocion = {
#             "llorar", "temer", "asustar",
#             "pensar", "alegrar"
#         }

#         if verbo_principal in verbos_accion:
#             candidatos = {
#                 g: s for g, s in candidatos.items()
#                 if gestos_prioridad.get(g, 1) >= 2
#             }

#         elif verbo_principal in verbos_emocion:
#             candidatos = {
#                 g: s for g, s in candidatos.items()
#                 if gestos_prioridad.get(g, 1) == 1
#             }

#     if not candidatos:
#         return None

#     # ---------------------------------------------------
#     # ELEGIR MEJOR
#     # ---------------------------------------------------
#     gesto, score = max(candidatos.items(), key=lambda x: x[1])

#     # ---------------------------------------------------
#     # UMBRAL FINAL
#     # ---------------------------------------------------
#     if score < 0.95:
#         return None

#     return gesto


def escuchar_interfaz():
    global control_global, conn_interfaz, hilo_narracion, narrando

    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("0.0.0.0", 6000))
    listener.listen(1)

    while True:
        conn, addr = listener.accept()
        conn_interfaz = conn
        # print("Interfaz conectada")
        buffer = ""

        while True:
            data = conn.recv(1024).decode("utf-8")
            if not data:
                break

            buffer += data

            while "\n" in buffer:

                linea, buffer = buffer.split("\n", 1)

                try:
                    mensaje = json.loads(linea)
                except Exception as e:
                    print("Error JSON interfaz:", e)
                    continue

                accion = mensaje.get("accion")

                # print("Mensaje interfaz:", accion)

                if accion == "shutdown":
                    enviar("", "shutdown")

                elif accion == "pause":
                    control_global = "PAUSE"

                elif accion == "run":
                    control_global = "RUN"
                
                elif accion == "stop":
                    control_global = "STOP"
                
                elif accion == "start":

                    while narrando:
                        time.sleep(0.05)

                    time.sleep(0.5)
                                
                    control_global = "RUN"

                    evento_listo.clear()
                    evento_apagado.clear()

                    ruta = mensaje.get("ruta")

                    narrando = True

                    with open(ruta, "r", encoding="utf-8") as f:
                        texto = f.read()

                    hilo_narracion = threading.Thread(target=procesar_cuento, args=(texto,))
                    hilo_narracion.start()


# ------------------------------
# Envío al NAO receptor
# ------------------------------
def conectar_nao():
    global server

    while True:
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.connect((HOST, PORT))
            break
        except Exception as e:
            time.sleep(1)

def enviar(frase, gesto = None):
    try:
        mensaje = json.dumps({"frase": frase, "gesto": gesto}) + "\n"
        server.sendall(mensaje.encode("utf-8"))
    except Exception as e:
        print("Error de conexión:", e)


def escuchar_nao():
    global apagado_confirmado, conn_interfaz

    buffer = ""

    while True:
        try:
            data = server.recv(1024).decode("utf-8")
        except Exception as e:
            print("Error recv:", e)
            continue

        if not data:
            print("NAO desconectado")
            break

        buffer += data

        while "\n" in buffer:

            linea, buffer = buffer.split("\n", 1)

            try:
                respuesta = json.loads(linea)
            except Exception as e:
                print("Error JSON:", e)
                continue

            if respuesta.get("estado") == "listo":
                evento_listo.set()

            elif respuesta.get("estado") == "apagado":
                evento_apagado.set()
                apagado_confirmado = True

                if conn_interfaz:
                    try:
                        conn_interfaz.sendall((json.dumps({"estado": "apagado"})+ "\n").encode("utf-8"))
                    except Exception as e:
                        print("Error enviando apagado:", e)


# ------------------------------
# Procesamiento de cuentos recibido de la interfaz
# ------------------------------
def procesar_cuento(texto_cuento):
    global apagado_confirmado, conn_interfaz, control_global, narrando

    doc = nlp(texto_cuento)
    frases = [sent.text.strip() for sent in doc.sents if sent.text.strip()]
    try:
        for frase in frases:

            t_entrada = time.perf_counter()

            if control_global == "STOP":
                break

            # PAUSA
            while control_global == "PAUSE":
                if apagado_confirmado:
                    break
                time.sleep(0.1)


            gesto = detectar_gesto(frase)
            print(f"Frase: {frase}", flush = True)
            print(f"Gesto detectado: {gesto if gesto else 'ninguno'}", flush = True)

            t_fin_pln = time.perf_counter()

            evento_listo.clear()
            evento_apagado.clear()

            error = 0

            try:
                enviar(frase, gesto)
            except:
                error = 1

            t_inicio_gesto = time.perf_counter()

            logger.guardar([
                frase,
                t_entrada,
                t_fin_pln,
                t_inicio_gesto,
                gesto,
                error
            ])

            while True:

                if evento_apagado.is_set() or evento_listo.is_set():
                    break

                time.sleep(0.05)
    finally:
        print("Narración del cuento terminada.", flush=True)
        control_global = "STOP"
        narrando = False

if __name__ == "__main__":
    conectar_nao()

    hilo_escucha_nao = threading.Thread(target=escuchar_nao)
    hilo_interfaz = threading.Thread(target=escuchar_interfaz)
    hilo_escucha_nao.start()
    hilo_interfaz.start()

    while True:
        time.sleep(1)