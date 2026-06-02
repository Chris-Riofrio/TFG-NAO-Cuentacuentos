# -*- coding: utf-8 -*-
import sys
sys.path.append("C:\\Users\\Chris\\Documents\\naoqi-sdk\\lib")

from naoqi import ALProxy   # type: ignore

robotIP = "192.168.50.126"
# robotIP = "127.0.0.1"
motion = ALProxy("ALMotion", robotIP, 9559)
diagnosis = motion.getSummary()
print(diagnosis)

mem = ALProxy("ALMemory", robotIP, 9559)
keys = mem.getDataListName()

print("\n=== Claves disponibles bajo InertialSensor ===")
for k in keys:
    if "Inertial" in k or "Accelerometer" in k or "Gyro" in k:
        print(k)