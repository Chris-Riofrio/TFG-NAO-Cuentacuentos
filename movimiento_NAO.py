# -*- coding: utf-8 -*-
import sys
sys.path.append("C:\\Users\\Chris\\Documents\\naoqi-sdk\\lib")

from naoqi import ALProxy # type: ignore
import socket
import json
import time
import random
import threading
import msvcrt
import select
import re

# Conexion con el robot simulado
# Simulación
# ROBOT_IP = "127.0.0.1"
# simulacion = True
# Real
ROBOT_IP = "192.168.50.126"
simulacion = False

activar = True
running = True

PORT = 9559

try:
    tts = ALProxy("ALTextToSpeech", ROBOT_IP, PORT)
    mem = ALProxy("ALMemory", ROBOT_IP, PORT)
    motion = ALProxy("ALMotion", ROBOT_IP, PORT)
    posture = ALProxy("ALRobotPosture", ROBOT_IP, PORT)
    print("Conectado al NAO.")
except Exception as e:
    print("Error conectando al NAO:", e)
    exit(1)

# Activar rigidez
motion.setStiffnesses("Body", 0.5)
motion.wbFootState("Fixed", "Legs")  # fija las piernas
# Ir a postura inicial estable
posture.goToPosture("StandInit", 0.5)

# -----------------------------------------------------
# CONTROL DE ESTABILIDAD AUTOMÁTICO
# -----------------------------------------------------

motion.wbEnable(activar)
motion.wbEnableBalanceConstraint(activar, "Legs")
motion.setMotionConfig([["ENABLE_FOOT_CONTACT_PROTECTION", activar]])

# =====================================================
# FUNCIONES BASE DE ESTABILIDAD
# =====================================================

def leer_imu(mem, simulacion=False):
    """Lee los valores de la IMU o genera datos simulados."""
    if simulacion:
        accel_x = random.uniform(-0.02, 0.02)
        accel_y = random.uniform(-0.02, 0.02)
        angle_x = random.uniform(-0.15, 0.15)
        angle_y = random.uniform(-0.15, 0.15)
    else:
        try:
            accel_x = mem.getData("Device/SubDeviceList/InertialSensor/AccelerometerX/Sensor/Value")
            accel_y = mem.getData("Device/SubDeviceList/InertialSensor/AccelerometerY/Sensor/Value")
            angle_x = mem.getData("Device/SubDeviceList/InertialSensor/AngleX/Sensor/Value")
            angle_y = mem.getData("Device/SubDeviceList/InertialSensor/AngleY/Sensor/Value")
        except:
            accel_x, accel_y, angle_x, angle_y = 0.0, 0.0, 0.0, 0.0
    return accel_x, accel_y, angle_x, angle_y


def corregir_equilibrio(motion, angle_x, angle_y, k_pitch=0.15, k_roll=0.2):
    """Aplica pequeñas correcciones a la postura para mantener el equilibrio."""
    try:
        motion.angleInterpolationWithSpeed("LHipRoll",  -angle_y * k_roll, 0.15)
        motion.angleInterpolationWithSpeed("RHipRoll",   angle_y * k_roll, 0.15)
        motion.angleInterpolationWithSpeed("LHipPitch", -angle_x * k_pitch, 0.15)
        motion.angleInterpolationWithSpeed("RHipPitch", -angle_x * k_pitch, 0.15)
    except:
        pass  # En simulación o si algún joint no está disponible


# =====================================================
# EJECUTOR GENÉRICO DE GESTOS CON ESTABILIDAD
# =====================================================

def ejecutar_con_equilibrio(gesture_fn, motion, mem, simulacion=False):
    """
    Ejecuta un gesto mientras mantiene el equilibrio usando la IMU.
    - gesture_fn: función del gesto (por ejemplo gesto_senalar_abajo)
    - motion, mem: proxies de NAOqi
    - simulacion: si no hay IMU real
    """
    motion.setStiffnesses("Body", 1.0)
    print("\nEjecutando gesto con equilibrio: {}".format(gesture_fn.__name__))

    # Lanzar el gesto en paralelo
    gesto_thread = threading.Thread(target=gesture_fn, args=(motion,))
    gesto_thread.start()

    # Control de equilibrio mientras el gesto se ejecuta
    while gesto_thread.is_alive():
        accel_x, accel_y, angle_x, angle_y = leer_imu(mem, simulacion)
        if abs(angle_x) > 0.1 or abs(angle_y) > 0.1:
            corregir_equilibrio(motion, angle_x, angle_y)
        time.sleep(0.1)

    gesto_thread.join()
    print("Gesto finalizado. Volviendo a postura neutra.\n")
    try:
        motion.angleInterpolationWithSpeed("Body", 0.0, 0.2)
    except:
        pass

# ---------------------
# Definición de gestos
# ---------------------

# ---------------------
# Gesto auxiliar para volver a posición inicial
# ---------------------

def volver_a_standinit_suave(motion):
    """
    Mueve ambos brazos suavemente a la postura StandInit aproximada,
    sin usar goToPosture, para evitar tirones.
    """

    # Articulaciones de ambos brazos
    target_names = [
        "LShoulderPitch", "LShoulderRoll", "LElbowYaw", "LElbowRoll", "LWristYaw", "LHand",
        "RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", "RWristYaw", "RHand"
    ]

    # Valores típicos de la postura StandInit
    target_angles = [
        1.0,  0.1, -1.2, -0.5,  0.0, 0.5,   # Brazo izquierdo
        1.0, -0.1,  1.2,  0.5,  0.0, 0.5    # Brazo derecho
    ]

    # Interpolación suave (3 segundos aprox.)
    motion.angleInterpolation(target_names, target_angles, 3.0, True)

# ---------------------
# Levantar brazo derecho
# ---------------------

def gesto_levantar_brazo(motion):
    names = ["RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll"]
    angles = [0.0, -0.2, 1.5, 0.5]
    motion.setAngles(names, angles, 0.2)
    time.sleep(2.0)

# ---------------------
# Bajar brazo derecho
# ---------------------

def gesto_bajar_brazo(motion):
    names = ["RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll"]
    angles = [1.5, -0.2, 1.2, 0.5]
    motion.setAngles(names, angles, 0.2)
    time.sleep(2.0)

# ---------------------
# Gesto para saludar
# ---------------------

def gesto_saludo(motion):
    # Subir brazo
    gesto_levantar_brazo(motion)
    # Movimiento de saludo (mover el codo varias veces)
    for _ in range(3):
        motion.setAngles("RElbowRoll", 0.2, 0.3)
        time.sleep(0.5)
        motion.setAngles("RElbowRoll", 0.8, 0.3)
        time.sleep(0.5)
    # Bajar brazo
    gesto_bajar_brazo(motion)

# ---------------------
# Gesto de felicidad
# ---------------------

def gesto_feliz(motion):
    # Definición de articulaciones
    names = ["RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", # Brazo derecho
            "LShoulderPitch", "LShoulderRoll", "LElbowYaw", "LElbowRoll"] # Brazo izquierdo
    
    angles = [-1.0, -0.4, 0.2, 1.2, # Ángulos para brazo derecho
            -1.0, 0.4, -0.2, -1.2] # Ángulos para brazo izquierdo
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 3.5, True)
    time.sleep(0.5)
    motion.angleInterpolation(["RElbowRoll", "LElbowRoll"], [0.2, 0.2], 0.5, True)
    motion.angleInterpolation(["RElbowRoll", "LElbowRoll"], [1.2, -1.2], 0.5, True)
    time.sleep(3.0)

# ---------------------
# Gesto de enfado
# ---------------------

def gesto_enfado(motion):
    # Articulaciones
    names = ["HeadPitch", # Cabeza
            "RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", # Brazo derecho
            "LShoulderPitch", "LShoulderRoll", "LElbowYaw", "LElbowRoll"] # Brazo izquierdo

    # Ángulos
    # Cabeza hacia abajo, brazos doblados y hacia el cuerpo
    angles = [0.4,
            1.2, -0.75, 0.4, 1.5,
            1.2, 0.75, -0.4, -1.5]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto pensativo
# ---------------------

def gesto_pensando(motion):
    # Articulaciones
    names = ["HeadPitch", "HeadYaw", # Cabeza
            "RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", # Brazo derecho
            "LShoulderPitch", "LShoulderRoll", "LElbowYaw", "LElbowRoll"] # Brazo izquierdo

    # Ángulos
    # Acerca la mano derecha a la cara con el codo flexionado y
    # con la mano izquierda con el puño apoyado en el codo derecho
    angles = [-0.2, 0.2,
            0.75, 0.1, 0.0, 1.5,
            0.25, -0.1, -1.6, -1.5]

    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto triste
# ---------------------

def gesto_triste(motion):
    # Articulaciones
    names = ["HeadPitch", # Cabeza
            "RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", # Brazo derecho
            "LShoulderPitch", "LShoulderRoll", "LElbowYaw", "LElbowRoll", # Brazo izquierdo
            "RHipPitch", "LHipPitch"] # Caderas

    # Ángulos
    # Agacha la cabeza y mantiene los brazos rectos hacia abajo
    angles = [0.4,
            0.8, 0.0, 0.0, 0.0,
            0.8, 0.0, 0.0, 0.0,
            -0.6, -0.6]

    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto de miedo
# ---------------------

def gesto_miedo(motion):
    # Articulaciones
    names = ["HeadPitch", "HeadYaw", # Cabeza
            "RShoulderPitch","RShoulderRoll","RElbowRoll", "RElbowYaw", # Brazo derecho
            "LShoulderPitch","LShoulderRoll","LElbowRoll", "LElbowYaw"] # Brazo izquierdo
    
    # Ángulos
    # El robot coloca las manos frente a la cabeza y gira la cabeza apartando la mirada del frente
    angles = [0.4, 0.3,
            0.0, 0.0, 1.2, 0.5,
            0.0, -0.0, -0.8, 0.1]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 4.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto de susto
# ---------------------

def gesto_susto(motion):
    # Articulaciones
    names = ["HeadPitch", # Cabeza
            "RShoulderPitch","RShoulderRoll","RElbowRoll", # Brazo derecho
            "LShoulderPitch","LShoulderRoll","LElbowRoll"] # Brazo izquierdo
    
    # Ángulos
    # Levanta los dos brazos de manera brusca como si se hubiera pegado un susto
    angles = [-0.3,
            -1.3, -0.2, 1.0,
            -1.3,  0.2, -1.0]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 1.2, True)
    time.sleep(3.0)

# ---------------------
# Gesto de aplaudir
# ---------------------

def gesto_aplaudir(motion):
    # Articulaciones
    names = ["RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", # Brazo derecho
            "LShoulderPitch", "LShoulderRoll", "LElbowYaw", "LElbowRoll"] # Brazo izquierdo
    
    # Ángulos
    # Primero se prepara en una posición neutra y luego aplaude
    angles = [0.5, 0.1, 1.5, 1.0,
            0.5, -0.1, -1.5, -1.0]

    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 4.0, True)
    time.sleep(0.5)

    for _ in range(3):
        motion.setAngles(["RElbowYaw","LElbowYaw"], [0.5, -0.5], 0.2)  # Juntar manos
        time.sleep(0.5)
        motion.setAngles(["RElbowYaw","LElbowYaw"], [1.5, -1.5], 0.2) # Abrir manos
        time.sleep(0.5)
    time.sleep(3.0)

# ---------------------
# Gesto de caminar
# ---------------------

def gesto_caminar(motion):
    # Articulaciones
    names = ["HeadYaw",                         # Cabeza
            "RShoulderPitch", "LShoulderPitch"] # Brazos
    
    # Posición inicial (brazos a ambos lados y rodillas semiflexionadas)
    motion.angleInterpolation(names,
        [0.0,
        1.5, 1.5],
        1.0,
        True)

    # Movimiento alternado rápido (alterna los movimientos de las rodillas y los brazos para dar sensación de movimiento)
    for i in range(3):
        motion.angleInterpolation(names,
            [0.3,
            1.0, 1.8], 
            1.0,
            True)
        
        motion.angleInterpolation(names,
            [-0.3,
            1.8, 1.0], 
            1.0,
            True)

    # Vuelve a neutro
    motion.angleInterpolation(names,
        [0.0,
        1.5, 1.5],
        1.0,
        True)
    
    time.sleep(2.0)

# ---------------------
# Gesto de correr
# ---------------------

def gesto_correr(motion):
    # Articulaciones
    names = ["HeadYaw", # Cabeza
            "RShoulderPitch", "LShoulderPitch"] # Brazos

    # Posición inicial (brazos a ambos lados y rodillas semiflexionadas)
    motion.angleInterpolation(names,
        [0.0,
        1.2, 1.2],
        1.0,
        True)

    # Movimiento alternado rápido (mismo movimiento que al caminar pero más deprisa y efusivo)
    for i in range(3):
        motion.angleInterpolation(names,
            [0.3,
            0.6, 1.8], 
            0.7,
            True)
        
        motion.angleInterpolation(names,
            [-0.3,
            1.8, 0.6], 
            0.7,
            True)

    # Vuelve a neutro
    motion.angleInterpolation(names,
        [0.0,
        1.5, 1.5],
        1.0,
        True)

    time.sleep(2.0)

# ---------------------
# Gesto de esconderse
# ---------------------

def gesto_esconderse(motion):
    # Articulaciones
    names = ["HeadPitch", # Cabeza
            "RShoulderPitch", "RShoulderRoll", # Brazo derecho
            "LShoulderPitch","LShoulderRoll"] # Brazo izquierdo
    
    # Ángulos
    # Agacha la cabeza y se esconde entre los brazos
    angles = [0.45,
            0.2, 0.3, 
            0.2, -0.3]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto de sentarse
# ---------------------

def gesto_sentarse(motion):
    # Aprovecha la postura de sentarse por defecto
    posture.goToPosture("Sit", 2.0)
    time.sleep(3.0)

# ---------------------
# Gesto de abrazar
# ---------------------

def gesto_abrazar(motion):
    # Articulaciones
    names = ["RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", # Brazo derecho
            "LShoulderPitch", "LShoulderRoll", "LElbowYaw", "LElbowRoll"] # Brazo izquierdo
    
    # Ángulos
    # Hace el gesto de abrazar a alguien
    angles = [0.2, -0.3, 1.0, 0.5,
            0.2, 0.3, -1.0, -0.5]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)

    # Abre y cierra los brazos como dando "palmaditas" en la espalda de alguien
    for _ in range(3):
        motion.angleInterpolation(["RShoulderRoll","LShoulderRoll"], [0.1, -0.1], 1.0, True)
        time.sleep(0.5)
        motion.angleInterpolation(["RShoulderRoll","LShoulderRoll"], [-0.3, 0.3], 1.0, True)
        time.sleep(0.5)
    time.sleep(3.0)

# ---------------------
# Gesto para volar
# ---------------------

def gesto_volar(motion):
    # Articulaciones
    names = ["RShoulderRoll","LShoulderRoll"]

    # Mueve los brazos de arriba a abajo como si estuviese volando simulando el aleteo de un pájaro
    for i in range(3):
        motion.angleInterpolation(names, [-1.0, 1.0], 1.0, True)

        motion.angleInterpolation(names, [-0.3, 0.3], 1.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto de apuntar con mano derecha
# ---------------------

def gesto_apuntar(motion):
    # Articulaciones
    names = ["HeadYaw", # Cabeza
            "RShoulderPitch","RShoulderRoll","RElbowYaw","RElbowRoll", "RHand"] # Brazo derecho

    # Ángulos
    # Brazo derecho estirado al frente y apuntando
    angles = [-0.2,
            -0.2, -0.1, 1.5, 0.0, 1.0]

    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto de levantar mano derecha arriba
# ---------------------

def gesto_levantar_mano(motion):
    # Articulaciones brazo derecho
    names = ["RShoulderPitch","RShoulderRoll", "RHand"]
    
    # Ángulos
    # Levanta el brazo y abre la mano
    angles = [-0.5, -0.2, 1.0]

    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 3.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto de empujar o abrir
# ---------------------

def gesto_empujar(motion):
    # Articulaciones
    names = ["RShoulderPitch", "RShoulderRoll", "RElbowRoll", "RElbowYaw",  # Brazo derecho
            "LShoulderPitch", "LShoulderRoll", "LElbowRoll", "LElbowYaw"]   # Brazo izquierdo
    
    # Ángulos
    # Coloca los brazos en posición y hace como si empujase hacia adelante
    angles =   [-0.3, -0.1, 1.0, 0.0,
                -0.3, 0.1, -1.0, 0.0]
    
    angles_2 = [-0.3, 0.1, 0.0, 0.0,
                -0.3, -0.1, -0.0, 0.0]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 1.0, True)
    motion.angleInterpolation(names, angles_2, 1.0, True)
    motion.angleInterpolation(names, angles, 1.0, True)

    time.sleep(3.0)

# ---------------------
# Gesto de llamar con la mano derecha
# ---------------------

def gesto_llamar(motion):
    # Articulaciones
    names = ["HeadPitch", "HeadYaw", # Cabeza 
            "RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll"] # Brazo derecho
    
    # Ejecución del gesto
    # El robot dobla y extiende el brazo varias veces de manera que 
    # da a entender que está llamando a acercarse a alguien con la mano
    for _ in range(2):
        motion.angleInterpolation(names, [-0.5, 0.3, 0.4, 0.2, 1.0, 1.0], 0.8, True)
        
        motion.angleInterpolation(names, [-0.5, 0.3, 0.4, -0.2, 0.0, 1.0], 0.8, True)
    
    motion.angleInterpolation(names, [-0.5, 0.3, 0.4, 0.2, 1.0, 1.0], 0.8, True)
    time.sleep(3.0)

# ---------------------
# Gesto de pedir silencio
# ---------------------

def gesto_silencio(motion):
    # Articulaciones
    names = ["HeadPitch", # Cabeza
            "RShoulderPitch","RShoulderRoll",   # Brazo derecho
            "RElbowYaw","RElbowRoll", "RHand",
            "LShoulderPitch","LShoulderRoll",   # Brazo izquierdo
            "LElbowYaw","LElbowRoll", "LWristYaw", "LHand"]
    
    #Ángulos
    # EL robot se pone la mano derecha en la boca y levanta la izquierda para pedir silencio
    angles = [0.2,
            0.4, 0.2, 
            0.8, 1.5, 1.0,
            -0.5, 0.0,
            -1.4, -1.0, 1.0, 1.0]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 3.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto de escuchar
# ---------------------

def gesto_escuchar(motion):
    # Articulaciones
    names = ["HeadYaw","HeadPitch",
            "RShoulderPitch", "RShoulderRoll"]

    # Ángulos
    # El robot dobla la cabeza y se pone la mano cerca de la oreja simulando escuchar
    angles = [0.6, -0.1, 
            0.2, 0.0]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.5, True)
    time.sleep(3.0)

# ---------------------
# Gesto de soplar
# ---------------------

def gesto_soplar(motion):
    # Articulaciones
    names = ["HeadPitch",                           # Cabeza
            "LHipPitch", "RHipPitch",               # Caderas 
            "RShoulderPitch", "LShoulderPitch",     # Hombros
            "RElbowRoll", "LElbowRoll"]             # Codos
    
    # Gesto en 2 fases
    # Tomar aire (abrir pecho, cabeza atrás)
    inhale = [-0.3, 
            -0.2, -0.2, 
            0.8, 0.8, 
            0.5, -0.5]
    
    motion.angleInterpolation(names, inhale, 1.8, True)
    time.sleep(0.5)
    

    # Soplar (cabeza adelante, hombros suben)
    exhale = [0.2, 
            -0.5, -0.5, 
            1.4, 1.4, 
            1.0, -1.0]
    
    motion.angleInterpolation(names, exhale, 1.8, True)

    # Pequeño temblor con la cabeza para darle más naturalidad al soplo
    for _ in range(3):
        motion.setAngles(["HeadPitch"], [0.3], 0.2)
        time.sleep(0.2)
        motion.setAngles(["HeadPitch"], [0.2], 0.2)
        time.sleep(0.2)
    time.sleep(3.0)

# ---------------------
# Gesto de despertar
# ---------------------

def gesto_despertar(motion):
    # Articulaciones
    names = ["HeadPitch",                       # Cabeza
            "RShoulderPitch", "RShoulderRoll",  # Brazo derecho
            "LShoulderPitch", "LShoulderRoll"]  # Brazo izquierdo
    
    # El robot se pone en una postura de brazos arriba y se estira
    motion.angleInterpolation(names, [-0.2, -0.3, -0.2, -0.3, 0.2], 2.0, True)
    time.sleep(0.5)
    motion.angleInterpolation(names, [-0.2, -0.3, -0.4, -0.3, 0.4], 1.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto de dormir
# ---------------------

def gesto_dormir(motion):
    # Articulaciones
    names = ["HeadYaw", "HeadPitch",                        # Cabeza
            "RShoulderPitch", "RElbowRoll", "RElbowYaw",    # Brazo derecho
            "LShoulderPitch", "LElbowRoll", "LElbowYaw"]    # Brazo izquierdo
    
    # Ángulos
    # Se pone la cabeza cerca de las manos y la agacha como si fuera a dormir
    angles = [0.2, 0.4,
            0.1, 1.5, 0.4,
            0.1, -1.5, -0.4]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)

    # Movimiento suave de “respiración”
    for _ in range(3):
        motion.angleInterpolation(["HeadPitch"], [0.3], 0.5, True)
        time.sleep(0.8)
        motion.angleInterpolation(["HeadPitch"], [0.2], 0.5, True)
        time.sleep(0.8)
    time.sleep(3.0)

# ---------------------
# Gesto de señalar hacia abajo
# ---------------------

def gesto_senalar_abajo(motion):
    # Articulaciones
    names = ["HeadPitch",
            "RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", "RHand"]
    
    # Ángulos
    # El robot apunta hacia abajo con la mano derecha y mira hacia allí
    angles = [0.6,
            0.6, 0.0, 0.5, 0.3, 1.0]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto de señalar hacia arriba
# ---------------------

def gesto_senalar_arriba(motion):
    # Articulaciones
    names = ["HeadPitch",
            "RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", "RHand"]
    
    # Ángulos
    # El robot apunta hacia arriba con la mano derecha y mira hacia arriba
    angles = [-0.5,
            -0.6, 0.0, 0.5, 0.3, 1.0]

    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(3.0)

    # StandInit parcial para suavizar la bajada del brazo
    angles = [0.0,
            0.0, -0.1, 1.2, 0.5, 0.0]
    motion.angleInterpolation(names, angles, 2.0, True)

# ---------------------
# Gesto de representar un tamaño grande
# ---------------------

def gesto_tamano_grande(motion):
    # Articulaciones
    names = ["RShoulderPitch", "LShoulderPitch", "RShoulderRoll", "LShoulderRoll"]

    # El robot parte de una posición neutra y luego abre los brazos,
    # finalmente extiende los codos para representar algo de gran tamaño
    motion.angleInterpolation(names, [1.3, 1.3, 0.1, -0.1], 1.0, True)
    time.sleep(1.0)
    motion.angleInterpolation(names, [1.0, 1.0, -0.7, 0.7], 1.0, True)
    time.sleep(2.0)

# ---------------------
# Gesto de representar un tamaño pequeño
# ---------------------

def gesto_tamano_pequeno(motion):
    # Articulaciones
    names = ["RShoulderPitch", "LShoulderPitch", "RShoulderRoll", "LShoulderRoll"]

    # El robot parte de una posición neutra y junta las manos para representar un tamaño pequeño
    motion.angleInterpolation(names, [1.5, 1.5, 0.1, -0.1], 2.0, True)
    time.sleep(1.0)
    motion.angleInterpolation(names, [1.0, 1.0, 0.3, -0.3], 2.0, True)
    time.sleep(3.0)

# ---------------------
# Gesto de tocar a la puerta
# ---------------------

def gesto_knock_knock(motion):
    # Articulaciones
    names = ["RShoulderPitch", "RElbowYaw", "RElbowRoll"]

    # El robot hace como si tocase a una puerta con el puño
    motion.angleInterpolation(names, [0.0, 1.0, 1.0], 1.0, True)
    for _ in range(3):
        motion.angleInterpolation("RElbowRoll", 1.5, 0.2, True)
        time.sleep(0.1)
        motion.angleInterpolation("RElbowRoll", 1.0, 0.2, True)
        time.sleep(0.1)
    time.sleep(3.0)

# ---------------------
# Gesto de autoridad (o del rey)
# ---------------------

def gesto_rey(motion):
    # Articulaciones
    names = ["HeadPitch",                                   # Cabeza
            "RShoulderPitch", "RShoulderRoll", "RElbowYaw", # Brazo derecho 
            "LShoulderPitch", "LShoulderRoll", "LElbowYaw"] # Brazo izquierdo

    # Ángulos
    # El robot adopta una postura de autoridad con manos juntas al frente
    angles = [-0.3,
            1.0, 0.0, 0.2, 
            1.0, -0.0, -0.2]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.5, True)
    time.sleep(3.0)

# ---------------------
# Gesto de alzar una espada
# ---------------------

def gesto_espada(motion):

    # Articulaciones
    names = ["HeadYaw", "HeadPitch",                                        # Cabeza
            "RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll"]   # Brazo derecho
    
    # Ángulos
    # El gesto simula que tiene una espada en la mano derecha y la alza frente a su pecho
    angles = [-0.1, -0.2,
            0.3, 0.1, 1.0, 0.5]
    
    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(0.5)

    # Levantar la espada
    motion.angleInterpolation(["RShoulderPitch", "RShoulderRoll", "RElbowYaw"], [-0.2, 0.2, 0.8], 2.0, True)
    time.sleep(0.5)

    # Movimiento de “orgullo” (ligero alzamiento)
    for _ in range(2):
        motion.angleInterpolation(["HeadPitch"], [-0.2], 0.4, True)
        time.sleep(0.4)
        motion.angleInterpolation(["HeadPitch"], [-0.1], 0.4, True)
        time.sleep(0.4)

    motion.angleInterpolation(["RShoulderPitch"], [0.0], 1.0, True)
    motion.angleInterpolation(["RShoulderPitch"], [0.5], 1.0, True)

    time.sleep(3.0)

# ---------------------
# A continuación se definen una serie de gestos genéricos expresivos que realiza
# el robot NAO cuando no detecta ningún otro gesto en concreto, por lo que realizará
# uno de los siguientes gestos de manera aleatoria
# ---------------------

def gesto_1(motion):
    # Articulaciones
    names = ["HeadPitch", "HeadYaw", # Cabeza
            "RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", # Brazo derecho
            "LShoulderPitch", "LShoulderRoll", "LElbowYaw", "LElbowRoll"] # Brazo izquierdo

    # Ángulos
    angles = [-0.2, 0.2,
            1.2, -0.75, 0.4, 1.5,
            0.25, -0.1, -1.6, -1.5]

    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(3.0)


def gesto_2(motion):
    # Articulaciones
    names = ["HeadPitch", "HeadYaw", # Cabeza
            "RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", # Brazo derecho
            "LShoulderPitch", "LShoulderRoll", "LElbowYaw", "LElbowRoll"] # Brazo izquierdo

    # Ángulos
    angles = [0.0, -0.2,
            0.6, -0.1, 1.6, 1.5,
            0.6, -0.1, -1.6, -1.5]

    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(3.0)    


def gesto_3(motion):
    # Articulaciones brazo derecho
    names = ["RShoulderPitch","RShoulderRoll", "RHand"]
    
    # Ángulos
    # Levanta el brazo y abre la mano
    angles = [0.0, -0.6, 1.0]

    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(3.0)


def gesto_4(motion):
    # Articulaciones
    names = ["RShoulderPitch", "RShoulderRoll", "RElbowYaw", "RElbowRoll", "RHand", # Brazo derecho
            "LShoulderPitch", "LShoulderRoll", "LElbowYaw", "LElbowRoll", "LHand"] # Brazo izquierdo
    
    # Ángulos
    # Primero se prepara en una posición neutra y luego aplaude
    angles = [0.5, 0.1, 0.5, 1.0, 1.0,
            0.5, -0.1, -0.5, -1.0, 1.0]

    # Ejecución del gesto
    motion.angleInterpolation(names, angles, 2.0, True)
    time.sleep(3.0)


def gesto_general(motion):
    # Lista de funciones de gestos
    gestos = [gesto_1, gesto_2, gesto_3, gesto_4]

    # Seleccionar un gesto aleatorio
    gesto_elegido = random.choice(gestos)

    try:
        gesto_elegido(motion)
    except Exception as e:
        print("Error al ejecutar gesto: ", e)

# ---------------------
# Gesto para un apagado seguro 
# ---------------------


def gesto_shutdown(motion):
    print("Apagado seguro iniciado")

    try:
        posture.goToPosture("Crouch", 0.4)
        time.sleep(1.5)
        motion.setStiffnesses("Body", 0.5)
    except Exception as e:
        print("Error en apagado seguro:", e)



# ---------------------
# Repertorio de gestos
# ---------------------
gestos = {
    "levantar_brazo": gesto_levantar_brazo, # Hecho
    "bajar_brazo": gesto_bajar_brazo,       # Hecho
    "saludo": gesto_saludo,                 # Hecho
    "felicidad": gesto_feliz,               # Hecho
    "enfado": gesto_enfado,                 # Hecho
    "pensando": gesto_pensando,             # Hecho
    "triste": gesto_triste,                 # Hecho
    "miedo" : gesto_miedo,                  # Hecho
    "susto" : gesto_susto,                  # Hecho
    "aplaudir" : gesto_aplaudir,            # Hecho
    "caminar" : gesto_caminar,              # Hecho
    "correr" : gesto_correr,                # Hecho
    "escondido" : gesto_esconderse,         # Hecho
    "sentado" : gesto_sentarse,             # Hecho
    "abrazo" : gesto_abrazar,               # Hecho
    "volar" : gesto_volar,                  # Hecho
    "apuntar" : gesto_apuntar,              # Hecho
    "alzar_mano" : gesto_levantar_mano,     # Hecho
    "empujar" : gesto_empujar,              # Hecho
    "llamar" : gesto_llamar,                # Hecho
    "silencio" : gesto_silencio,            # Hecho
    "escuchar" : gesto_escuchar,            # Hecho
    "soplar": gesto_soplar,                 # Hecho
    "despertar": gesto_despertar,           # Hecho
    "dormir": gesto_dormir,                 # Hecho
    "senalar_abajo": gesto_senalar_abajo,   # Hecho
    "senalar_arriba": gesto_senalar_arriba, # Hecho
    "tamano_grande": gesto_tamano_grande,   # Hecho
    "tamano_pequeno": gesto_tamano_pequeno, # Hecho
    "knock_knock": gesto_knock_knock,       # Hecho
    "rey": gesto_rey,                       # Hecho
    "espada": gesto_espada,                  # Hecho
    "shutdown": gesto_shutdown,
    "ninguno": gesto_general
}

# -----------------------
# Función para limpiar texto (evita errores Unicode)
# -----------------------
def limpiar_texto(texto):
    # Asegurar tipo unicode en Python 2
    if sys.version_info[0] < 3 and isinstance(texto, str):
        texto = texto.decode('utf-8', 'ignore')
    patron = re.compile(u'[^\wáéíóúüñÁÉÍÓÚÜÑ .,;:!?¿¡()-]')
    return patron.sub('', texto)

# ---------------------
# Ejemplo de ejecución
# ---------------------

# gesto = "correr"

# print("Ejecutando gesto: {}".format(gesto))
# gestos[gesto](motion)
#ejecutar_con_equilibrio(gesto_correr, motion, mem, simulacion)

HOST = "0.0.0.0"
PORT_COMS = 5005

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.bind((HOST, PORT_COMS))
server.listen(5)
server.settimeout(1.0)
print("Esperando frases del narrador... (ESC para salir)\n")

conn = None

while running:
    # Comprobar ESC
    if msvcrt.kbhit() and ord(msvcrt.getch()) == 27:
        print("Saliendo...")
        break

    if conn is None:
        # Esperar conexión sin bloquear
        try:
            conn, addr = server.accept()
            conn.setblocking(False)
        except socket.timeout:
            continue  # No hay conexión nueva, seguimos bucle
        except Exception as e:
            print("Error en accept:", e)
            continue

    # Esperar datos listos para leer sin bloquear
    if conn:
        try:
            ready_to_read, _, _ = select.select([conn], [], [], 2.0)
        except Exception:
            conn = None
            continue
    else:
        continue

    if not ready_to_read:
        continue

    try:
        if conn.fileno() == -1:
            conn = None
            continue
        data = conn.recv(1024)
        if not data:
            conn.close()
            conn = None
            continue

        # Decodificar JSON enviado por narrador
        try:
            mensaje = json.loads(data.decode('utf-8'))
            frase = mensaje.get("frase", "")
            gesto = mensaje.get("gesto", "")
            if gesto == None: gesto = "ninguno"

            if gesto == "shutdown":

                try:
                    gestos[gesto](motion)
                except Exception as e:
                    print("Error al ejecutar gesto de apagado: ", e)

                try:
                    conn.sendall((json.dumps({"estado": "apagado"}) + "\n").encode("utf-8"))
                except:
                    pass
                
                running = False
                # CIERRE LIMPIO
                conn.close()
                conn = None
                break  # salir del while principal

            # Mostrar en consola (UTF-8 seguro en IDLE/VSCode)
            #print(u" -> Frase: {}".format(frase))
            #print(u" -> Gesto asociado: {}\n".format(gesto if gesto else "ninguno"))

        except Exception as e:
            print("Error al procesar mensaje:", e)

        # El NAO narra la frase
        # Asegurar que la frase está en Unicode
        try:
            frase = limpiar_texto(frase)
            if isinstance(frase, unicode): # type: ignore
                frase_utf8 = frase.encode('utf-8')
            else:
                frase_utf8 = frase.decode('utf-8', 'ignore').encode('utf-8')
            
            tts.say(frase_utf8)

        except Exception as e:
            print("Error al hablar:", e)


        # Ejecutar el gesto si existe
        if gesto in gestos:
            try:
                gestos[gesto](motion)

            except Exception as e:
                    print("Error al ejecutar gesto: ", e)

        motion.setStiffnesses("Body", 0.5)

        # Ir a postura de pie inicial
        posture.goToPosture("StandInit", 0.4)


        conn.sendall((json.dumps({"estado": "listo"})+ "\n").encode("utf-8"))

    except socket.error as e:
        if e.errno == 10054 or e.errno == 9:  # conexión cerrada
            print("Cliente desconectado.")
            conn.close()
            conn = None
        time.sleep(0.1)
        continue
    except socket.timeout:
        continue
    except Exception as e:
        print("Error:", e)
        continue

if conn:
    conn.close()

server.close()

