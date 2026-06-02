import csv
import time

class MetricLogger:
    def __init__(self, archivo="metricas.csv"):
        self.archivo = archivo

        with open(self.archivo, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "frase",
                "t_entrada",
                "t_fin_pln",
                "t_inicio_gesto",
                "gesto_detectado",
                "error"
            ])

    def guardar(self, datos):
        with open(self.archivo, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(datos)