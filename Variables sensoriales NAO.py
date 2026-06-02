# -*- coding: utf-8 -*-
import sys
sys.path.append("C:\\Users\\Chris\\Documents\\naoqi-sdk\\lib")
from naoqi import ALProxy # type: ignore
ROBOT_IP = "127.0.0.1"
# ROBOT_IP = "192.168.50.126"
PORT = 9559

mem = ALProxy("ALMemory", ROBOT_IP, PORT)

print("\n=== Buscando claves del sensor inercial ===")
keys = mem.getDataListName()

for k in keys:
    #if "Inertial" in k or "Accelerometer" in k or "Gyro" in k:
        print(k)
