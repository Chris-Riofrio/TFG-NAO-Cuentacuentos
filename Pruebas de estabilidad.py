# -*- coding: utf-8 -*-
import sys
sys.path.append("C:\\Users\\Chris\\Documents\\naoqi-sdk\\lib")
from naoqi import ALProxy # type: ignore
import time
import random

ROBOT_IP = "127.0.0.1"
# ROBOT_IP = "192.168.50.126"

PORT = 9559

mem = ALProxy("ALMemory", ROBOT_IP, PORT)
motion = ALProxy("ALMotion", ROBOT_IP, PORT)
posture = ALProxy("ALRobotPosture", ROBOT_IP, PORT)

# Detecta si hay IMU real
def detectar_imu():
    posibles_claves = [
        "Device/SubDeviceList/InertialSensor/AccelerometerX/Sensor/Value",
        "Device/SubDeviceList/InertialSensor/AngleX/Sensor/Value"
    ]
    for k in posibles_claves:
        try:
            mem.getData(k)
            print("IMU detectada: usando", k)
            return True
        except:
            continue
    print("IMU no detectada, activando modo simulacion.")
    return False

# Leer IMU (real o simulada)
def leer_imu(simulacion=False):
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

# Barra de equilibrio (nivel de burbuja)
def barra_burbuja(angle, size=20, max_angle=0.2):
    pos = int((angle + max_angle) / (2 * max_angle) * size)
    pos = max(0, min(size, pos))
    return "[" + "="*pos + "O" + "="*(size-pos) + "]"

def levantar_brazo_estable(simulacion=False):
    print("Levantando brazo derecho con control de estabilidad...\n")

    motion.setStiffnesses("Body", 1.0)
    posture.goToPosture("StandInit", 0.5)
    time.sleep(1.0)

    motion.angleInterpolationWithSpeed("RShoulderPitch", -0.5, 0.2)
    motion.angleInterpolationWithSpeed("RElbowRoll", 0.4, 0.2)

    # Variables para control de estabilidad
    tolerancia = 0.05  # +/- 0.05 radianes
    lecturas_estables = 0
    lecturas_necesarias = 5  # Debe estar estable 5 ciclos consecutivos
    max_iter = 50
    iteracion = 0

    k_roll = 0.2  # factor de corrección lateral
    k_pitch = 0.15  # factor de corrección frontal

    while lecturas_estables < lecturas_necesarias and iteracion < max_iter:
        iteracion += 1
        accel_x, accel_y, angle_x, angle_y = leer_imu(simulacion)

        # Mostrar barras
        barra_x = barra_burbuja(angle_x)
        barra_y = barra_burbuja(angle_y)
        sys.stdout.write("Frontal {} | Lateral {}\r".format(barra_x, barra_y))
        sys.stdout.flush()

        # Corrección de postura
        if abs(angle_x) > 0.1 or abs(angle_y) > 0.1:
            motion.angleInterpolationWithSpeed("LHROBOT_IPRoll",  -angle_y * k_roll, 0.15)
            motion.angleInterpolationWithSpeed("RHROBOT_IPRoll",   angle_y * k_roll, 0.15)

            # Pitch frontal
            motion.angleInterpolationWithSpeed("LHROBOT_IPPitch", -angle_x * k_pitch, 0.15)
            motion.angleInterpolationWithSpeed("RHROBOT_IPPitch", -angle_x * k_pitch, 0.15)

        # Contar lecturas estables
        if abs(angle_x) < tolerancia and abs(angle_y) < tolerancia:
            lecturas_estables += 1
        else:
            lecturas_estables = 0

        time.sleep(0.1)

    posture.goToPosture("StandInit", 0.5)
    motion.setStiffnesses("Body", 0.5)
    print("\nMovimiento completado.")

if __name__ == "__main__":
    simulacion = not detectar_imu()
    levantar_brazo_estable(simulacion)
