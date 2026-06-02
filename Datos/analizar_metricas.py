import pandas as pd
import numpy as np

df = pd.read_csv("metricas.csv")

# Latencia total
df["latencia"] = df["t_inicio_gesto"] - df["t_entrada"]

lat_media = df["latencia"].mean()
lat_max = df["latencia"].max()
lat_std = df["latencia"].std()


# Tiempo PLN
df["tiempo_pln"] = df["t_fin_pln"] - df["t_entrada"]

pln_media = df["tiempo_pln"].mean()


# Cobertura gestual
cobertura = ((df["gesto_detectado"] != "None").sum()/ len(df)) * 100

# Fallos comunicaciones
error_rate = (df["error"].sum() / len(df)) * 100


# Muestra de resultados
print(f"Latencia media: {lat_media:.6f} s")
print(f"Latencia máxima: {lat_max:.6f} s")
print(f"Desviación típica: {lat_std:.6f} s")
print(f"Tiempo medio PLN: {pln_media:.6f} s")
print(f"Cobertura gestual: {cobertura:.2f}%")
print(f"Tasa de error: {error_rate:.2f}%")