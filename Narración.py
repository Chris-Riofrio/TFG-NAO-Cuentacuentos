# -*- coding: utf-8 -*-
from __future__ import print_function
import pyttsx3
import nltk
from nltk.corpus import wordnet as wn
import time
import sys
import codecs

# Forzar salida UTF-8 en Python 2.7
sys.stdout = codecs.getwriter('utf-8')(sys.stdout)

# ---------------------
# Inicialización de voz
# ---------------------
engine = pyttsx3.init()
engine.setProperty('rate', 150)

# Comprobar voces y asignar la primera disponible
voices = engine.getProperty('voices')
if voices:
    engine.setProperty('voice', voices[0].id)

# ---------------------
# Gestos definidos
# ---------------------
gestos = {
    "felicidad": ["feliz", "alegre", "contento", "risa", "sonrisa"],
    "enfado": ["enfadado", "ira", "furioso", "molesto"],
    "miedo": ["miedo", "asustado", "temor", "susto"],
    "triste": ["triste", "llorar", "pena", "lágrima"],
    "abrazo": ["abrazo", "abrazar", "cariño"],
    "caminar": ["caminar", "andar", "pasear", "moverse"],
    "aplaudir": ["aplaudir", "palmas"],
    "volar": ["volar", "alas", "cielo"]
}

# ---------------------
# Funciones auxiliares
# ---------------------
def obtener_lemmas(palabra):
    sinonimos = set()
    for syn in wn.synsets(palabra, lang='spa'):
        for lemma in syn.lemmas('spa'):
            sinonimos.add(lemma.name())
    return sinonimos

def similitud_semantica(palabra, lista):
    palabra = palabra.lower()
    if palabra in lista:
        return True
    sinonimos = obtener_lemmas(palabra)
    return any(s in lista for s in sinonimos)

# ---------------------
# Función principal
# ---------------------
def narrar_cuento(cuento):
    lineas = cuento.strip().split('.')
    for i, linea in enumerate(lineas):
        linea = linea.strip()
        if not linea:
            continue

        print(u"\nFrase {}: {}".format(i+1, linea))
        palabras = linea.split()

        gesto_relacionado = None
        for palabra in palabras:
            for gesto, keywords in gestos.items():
                if similitud_semantica(palabra, keywords):
                    gesto_relacionado = gesto
                    break
            if gesto_relacionado:
                break

        if gesto_relacionado:
            print(u"Gesto asociado: {}".format(gesto_relacionado))
        else:
            print(u"Sin gesto asociado")

        engine.say(linea)
        engine.runAndWait()
        time.sleep(1.5)

# ---------------------
# Cuento de prueba
# ---------------------
cuento = u"""
Había una vez un niño muy feliz que caminaba por el bosque.
De repente oyó un ruido y sintió miedo.
Luego un pájaro empezó a volar sobre su cabeza.
El niño aplaudió emocionado.
"""

# ---------------------
# Ejecución
# ---------------------
print(u"Iniciando narración del cuento...\n")
narrar_cuento(cuento)
print(u"\nNarración finalizada.")
