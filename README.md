# TFG-NAO-Cuentacuentos
Repositorio con los códigos utilizados durante el desarrollo del TFG con el objetivo de programar un Robot NAO para poder narrar cuentos con el uso de un sistema de PLN en Python.

# Robot Cuentacuentos para Educación Primaria con NAO

Sistema robótico desarrollado como Trabajo Fin de Grado para la narración interactiva de cuentos mediante el robot humanoide **NAO V6**, utilizando técnicas de **Procesamiento de Lenguaje Natural (PLN)** para detectar el contexto semántico de las frases y ejecutar gestos acordes durante la narración.

## Características principales

* Narración automatizada de cuentos.
* Biblioteca de gestos personalizada para NAO.
* Análisis semántico mediante **spaCy**.
* Interfaz gráfica desarrollada con **Tkinter**.
* Comunicación entre módulos mediante **sockets TCP**.
* Ejecución concurrente de procesos utilizando **threads**.
* Gestión visual de cuentos y seguimiento de la narración.

---

## Arquitectura del sistema

El sistema está dividido en cuatro módulos principales:

* **Interfaz gráfica**

  * Gestión de cuentos.
  * Control de la narración.
  * Seguimiento visual del texto.
  * Control del estado del robot.

* **Analizador semántico**

  * Procesamiento frase a frase.
  * Detección de palabras clave.
  * Búsqueda de similitud semántica.

* **Biblioteca de gestos**

  * Asociación entre gestos y palabras clave.
  * Ejecución de movimientos contextuales.

* **Control del robot**

  * Comunicación con NAO mediante NAOqi.
  * Narración por voz.
  * Control de posturas y gestos.
  * Ejecución de movimientos.

---

## Dependencias

### Python

Proyecto desarrollado en Python.

### Librerías utilizadas

#### Movimiento del robot

```bash
naoqi
socket
json
time
random
threading
select
re
msvcrt
```

#### Procesamiento de lenguaje natural

```bash
spacy
socket
threading
json
time
os
```

#### Interfaz gráfica

```bash
tkinter
Pillow
socket
json
threading
subprocess
datetime
os
```

---

## Instalación

Instalar spaCy:

```bash
pip install spacy
```

Descargar el modelo en español:

```bash
python -m spacy download es_core_news_md
```

Instalar Pillow:

```bash
pip install pillow
```

Instalar el SDK de NAOqi correspondiente al robot utilizado y añadir su directorio a la variable `PYTHONPATH`.

---

## Estructura del proyecto

```text
ProyectoTFG/
│
├── Interfaz/
│   ├── interfaz.py
│
├── AnalizadorSemantico/
│   └── analizador.py
│
├── Gestos/
│   └── movimientos_nao.py
│
├── Cuentos/
│
├── Imagenes/
│
└── README.md
```

## Funcionamiento

Para poder probar el sistema, es posible realizarlo de 2 formas. Por una parte, se puede probar en simulación junto con el software Coreographe (en este proyecto se ha hecho uso específicamente de la vesión 2.8.7.4). Por otra parte, también es posible hacer pruebas con un robot real. Para ello hay que configurar la IP del robot en el código movimiento_NAO.py entre las líneas 15 y 21 donde se encuentra la configuración tanto para un robot simulado como para uno real. Basta con cambiar la IP en caso de que se tratase de un robot real y comentar la parte respectiva a la simulación. Una vez se tiene esto se ejecuta el código Interfaz_TFG_profesor.py y el sistema comienza a funcionar.

---

## Autor

Christofher Javier Riofrio Cuadrado

Trabajo Fin de Grado

Grado en Ingeniería Robótica

Universidad de Alicante

Curso 2025–2026

---

## Licencia

Este repositorio se comparte con fines académicos como parte del Trabajo Fin de Grado del autor.
