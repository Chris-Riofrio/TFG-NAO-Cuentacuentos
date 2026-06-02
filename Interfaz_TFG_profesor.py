from PIL import Image, ImageTk, ImageFilter
import tkinter as tk
from tkinter import messagebox, simpledialog, filedialog, Listbox, END, ttk
import os
import time
from datetime import datetime
import socket
import json
import threading
import subprocess

estado_robot = "PARADO"  # Define el estado del robot: PARADO | NARRANDO | PAUSADO

RUTA_IMAGENES = "gestos"
RUTA_CUENTOS = "Cuentos"
RUTA_LOGS = "logs"

socket_analizador = None

proceso_movimiento = None
proceso_narracion = None

estado_cuento = "STOP"
ventana_apagado = None

imagenes_gestos = {}

# -----------------------------------------
# Se crea un sistema de guardado de logs
# -----------------------------------------

if not os.path.exists(RUTA_LOGS):
    os.makedirs(RUTA_LOGS)

# Generar nombre de archivo único
fecha_hora = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

nombre_log = f"log_usuario_{fecha_hora}.txt"
ruta_log = os.path.join(RUTA_LOGS, nombre_log)

# Crear archivo vacío
with open(ruta_log, "w", encoding="utf-8") as f:
    f.write("=== Inicio del log ===\n\n")


# -----------------------------------------
# Cargar lista de cuentos
# -----------------------------------------
def obtener_lista_cuentos():
    if not os.path.exists(RUTA_CUENTOS):
        os.makedirs(RUTA_CUENTOS)
    return [f for f in os.listdir(RUTA_CUENTOS) if f.endswith(".txt")]


# -----------------------------------------
# Cargar imagenes de los gestos
# -----------------------------------------
def cargar_imagenes_gestos():
    for archivo in os.listdir(RUTA_IMAGENES):
        if archivo.endswith(".png"):
            nombre = archivo.replace(".png", "")
            ruta = os.path.join(RUTA_IMAGENES, archivo)

            img = Image.open(ruta)
            img = img.resize((480,240))   # tamaño uniforme
            img = ImageTk.PhotoImage(img)

            imagenes_gestos[nombre] = img


# -----------------------------------------
# Pantallas (Frames)
# -----------------------------------------
def mostrar_pantalla(frame):
    frame_principal.pack_forget()
    frame_cuentos.pack_forget()
    frame.pack(fill="both", expand=True)


# -----------------------------------------
# Función para mostrar la pantalla de cuentos
# -----------------------------------------
def mostrar_cuentos():
    mostrar_pantalla(frame_cuentos)


# -----------------------------------------
# Función para leer el log
# -----------------------------------------
def leer_log():
    global proceso_narracion, estado_cuento

    try:
        for linea in iter(proceso_narracion.stdout.readline, ''):
            if not linea:
                break

            linea = linea.strip()

            if linea.startswith("Frase:"):
                actualizar_log(linea)

            elif linea.startswith("Gesto detectado:"):
                gesto = linea.split(":", 1)[1].strip()
                actualizar_log(linea, gesto)

            else:
                if linea == "Narración del cuento terminada.":
                    actualizar_estado_robot("PARADO")
                    estado_cuento = "STOP"
                actualizar_log(linea)

    except Exception as e:
        actualizar_log(f"Error leyendo log: {e}")


# -----------------------------------------
# Función para actualizar el log
# -----------------------------------------
def actualizar_log(mensaje, gesto=None):
    def escribir():
        log_text.config(state="normal")
        log_text.insert("end", mensaje + "\n")

        if gesto in imagenes_gestos:
            log_text.image_create("end", image=imagenes_gestos[gesto])
            log_text.insert("end", "\n")

        log_text.see("end")
        log_text.config(state="disabled")

        # Guardar también en archivo
        with open(ruta_log, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().strftime('%H:%M:%S')}] {mensaje}\n")

    root.after(0, escribir)


# -----------------------------------------
# Acciones de cuentos
# -----------------------------------------
def actualizar_lista():
    lista.delete(0, END)
    for cuento in obtener_lista_cuentos():
        lista.insert(END, cuento)

# -----------------------------------------
# Función para eliminar cuento
# -----------------------------------------
def eliminar_cuento():
    seleccionado = lista.curselection()
    if not seleccionado:
        messagebox.showwarning("Atención", "Selecciona un cuento para eliminar.")
        return
    
    nombre = lista.get(seleccionado)
    os.remove(os.path.join(RUTA_CUENTOS, nombre))
    actualizar_lista()


# -----------------------------------------
# Función para crear cuento
# -----------------------------------------
def crear_cuento():
    nombre = simpledialog.askstring("Nuevo cuento", "Nombre del cuento (sin .txt):")

    if not nombre:
        return

    ventana_editor = tk.Toplevel(root)
    ventana_editor.title(f"Escribiendo: {nombre}")
    ventana_editor.geometry("600x500")

    tk.Label(ventana_editor, text="Escribe el cuento completo (se separará por frases):", font=("Arial", 10, "bold")).pack(pady=5)

    frame_texto = tk.Frame(ventana_editor)
    frame_texto.pack(expand=True, fill="both", padx=10)

    scrollbar = tk.Scrollbar(frame_texto)
    scrollbar.pack(side="right", fill="y")

    texto_cuento = tk.Text(frame_texto, wrap="word", font=("Arial", 10), yscrollcommand=scrollbar.set)
    texto_cuento.pack(expand=True, fill="both")

    scrollbar.config(command=texto_cuento.yview)


    frame_botones = tk.Frame(ventana_editor)
    frame_botones.pack(fill="x", pady=10)

    # -----------------------------------------
    # Función anidada para guardar cuento
    # -----------------------------------------
    def guardar_cuento():
        contenido = texto_cuento.get("1.0", "end").strip()

        if not contenido:
            messagebox.showwarning("Vacío", "El cuento no puede estar vacío.")
            return

        # Separar por puntos y limpiar
        frases = [frase.strip()
            for frase in contenido.split(".")
            if frase.strip()]

        ruta = os.path.join(RUTA_CUENTOS, nombre + ".txt")

        with open(ruta, "w", encoding="utf-8") as f:
            for frase in frases:
                f.write(frase + ".\n")

        actualizar_lista()
        ventana_editor.destroy()

        messagebox.showinfo("Cuento creado", f"El cuento '{nombre}.txt' se ha creado correctamente.")

    tk.Button(frame_botones, text="Guardar cuento", bg="#00b321", fg="white", font=("Arial", 10, "bold"), command=guardar_cuento).pack()


# -----------------------------------------
# Función para editar el cuento
# -----------------------------------------
def editar_cuento():
    seleccionado = lista.curselection()
    if not seleccionado:
        messagebox.showwarning("Atención", "Selecciona un cuento para editar.")
        return

    nombre = lista.get(seleccionado)
    ruta = os.path.join(RUTA_CUENTOS, nombre)

    with open(ruta, "r", encoding="utf-8") as f:
        contenido = f.read()

    ventana_editor = tk.Toplevel(root)
    ventana_editor.title(f"Editando: {nombre}")
    ventana_editor.geometry("600x500")

    tk.Label(ventana_editor, text="Edita el cuento:", font=("Arial", 10, "bold")).pack(pady=5)

    # ---- Frame texto + scrollbar ----
    frame_texto = tk.Frame(ventana_editor)
    frame_texto.pack(expand=True, fill="both", padx=10)

    scrollbar = tk.Scrollbar(frame_texto)
    scrollbar.pack(side="right", fill="y")

    texto_cuento = tk.Text(frame_texto, wrap="word", font=("Arial", 11), yscrollcommand=scrollbar.set)
    texto_cuento.pack(side="left", expand=True, fill="both")

    scrollbar.config(command=texto_cuento.yview)

    # Cargar contenido
    texto_cuento.insert("1.0", contenido)

    # ---- Botones ----
    frame_botones = tk.Frame(ventana_editor)
    frame_botones.pack(fill="x", pady=10)

    # -----------------------------------------
    # Función anidada para guardar los cambios
    # -----------------------------------------
    def guardar_edicion():
        nuevo_contenido = texto_cuento.get("1.0", "end").strip()

        if not nuevo_contenido:
            messagebox.showwarning("Vacío", "El cuento no puede estar vacío.")
            return

        frases = [frase.strip()
            for frase in nuevo_contenido.split(".")
            if frase.strip()]

        with open(ruta, "w", encoding="utf-8") as f:
            for frase in frases:
                f.write(frase + ".\n")

        ventana_editor.destroy()
        messagebox.showinfo("Guardado", f"'{nombre}' se ha actualizado correctamente.")

    tk.Button(frame_botones, text="Guardar cambios", bg="#00b321", fg="white", width=20, command=guardar_edicion).pack()


# -----------------------------------------
# Función para actualizar el estado del robot en la interfaz
# -----------------------------------------
def actualizar_estado_robot(nuevo_estado):
    global estado_robot
    estado_robot = nuevo_estado

    if nuevo_estado == "PARADO":
        label_estado.config(text="Estado: PARADO", fg="red")

    elif nuevo_estado == "NARRANDO":
        label_estado.config(text="Estado: NARRANDO", fg="green")

    elif nuevo_estado == "PAUSADO":
        label_estado.config(text="Estado: PAUSADO", fg="orange")


# -----------------------------------------
# Funcion para iniciar la narracion de un cuento
# -----------------------------------------
def ejecutar_cuentacuentos():
    global proceso_narracion, estado_cuento

    seleccionado = lista.curselection()
    if not seleccionado:
        messagebox.showwarning("Atención", "Selecciona un cuento para narrar.")
        return
    
    archivo = lista.get(seleccionado)
    ruta = os.path.join(RUTA_CUENTOS, archivo)

    if estado_cuento == "RUN":
        messagebox.showwarning("Narración en curso", "Ya hay un cuento narrándose.")
        return

    try:
        estado_cuento = "RUN"
        actualizar_estado_robot("NARRANDO")

        enviar_comando("start", ruta)

        actualizar_log(f"Iniciando narración del cuento: {archivo}")

    except Exception as e:
        messagebox.showerror("Error", f"Ocurrió un problema:\n{e}")


# -----------------------------------------
# Función para enviar comandos al analizador semantico y recibir respuestas
# -----------------------------------------
def conectar_analizador():
    global socket_analizador

    HOST = "127.0.0.1"
    PORT = 6000

    while True:
        try:
            socket_analizador = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            socket_analizador.connect((HOST, PORT))
            break

        except Exception as e:
            time.sleep(1)

def enviar_comando(accion, ruta=None):

    global socket_analizador

    try:

        mensaje = {"accion": accion}

        if ruta:
            mensaje["ruta"] = ruta

        socket_analizador.sendall(
            (json.dumps(mensaje) + "\n").encode("utf-8")
        )

    except Exception as e:
        print(f"No se pudo enviar {accion}:", e)


# -----------------------------------------
# Funciones para controlar el estado de la ejecución del cuento
# -----------------------------------------

# -----------------------------------------
# Pausar
# -----------------------------------------
def pausar():
    global estado_cuento, proceso_narracion
    if proceso_narracion is None or estado_cuento == "PAUSE" or estado_cuento == "STOP":
        return
    estado_cuento = "PAUSE"
    actualizar_estado_robot("PAUSADO")
    actualizar_log("La narración del cuento ha sido pausada.")
    
    enviar_comando("pause")

    messagebox.showinfo("Pausa", f"Se ha pausado el cuento.")

# -----------------------------------------
# Reanudar
# -----------------------------------------
def reanudar():
    global estado_cuento, proceso_narracion
    if proceso_narracion is None or estado_cuento == "RUN" or estado_cuento == "STOP":
        return
    estado_cuento = "RUN"
    actualizar_estado_robot("NARRANDO")
    actualizar_log("La narración del cuento ha sido reanudada.")
    
    enviar_comando("run")

    messagebox.showinfo("Continuación", f"Se ha reanudado el cuento.")

# -----------------------------------------
# Detener
# -----------------------------------------
def parar():
    global estado_cuento
    if estado_cuento == "STOP":
        return
    estado_cuento = "STOP"
    actualizar_estado_robot("PARADO")
    actualizar_log("La narración del cuento ha sido detenida.")

    enviar_comando("stop")

    messagebox.showinfo("Parada", "Se ha detenido el cuento.")


# -----------------------------------------
# Funcion para enviar comandos de apagado
# -----------------------------------------
def cerrar():
    enviar_comando("shutdown")
    root.after(1000, comprobar_apagado)

# -----------------------------------------
# Funcion para terminar subprogramas
# -----------------------------------------
def comprobar_apagado():
    global proceso_movimiento, proceso_narracion, ventana_apagado

    if proceso_movimiento is not None:
        proceso_movimiento.terminate()
        proceso_movimiento = None

    if proceso_narracion is not None:
        proceso_narracion.terminate()
        proceso_narracion = None

    if ventana_apagado:
        ventana_apagado.destroy()

    root.destroy()


# -----------------------------------------
# Funciones para cerrar la aplicación
# -----------------------------------------
def salir_aplicacion():
    global proceso_narracion, proceso_movimiento
        
    # Si hay algo ejecutándose, cerramos de forma segura
    if (proceso_narracion is not None) or (proceso_movimiento is not None):
        mostrar_ventana_apagado()
        cerrar()
    else:
        root.destroy()


# -----------------------------------------
# Ventana de espera de apagado
# -----------------------------------------
def mostrar_ventana_apagado():
    global ventana_apagado

    ventana_apagado = tk.Toplevel(root)
    ventana_apagado.withdraw() 

    ventana_apagado.title("Apagando sistema")
    ventana_apagado.geometry("300x120")
    ventana_apagado.resizable(False, False)

    # Centrar
    ventana_apagado.transient(root)
    ventana_apagado.grab_set()

    label = tk.Label(ventana_apagado, text="El sistema se está apagando…", font=("Arial", 12))
    label.pack(pady=15)

    progress = ttk.Progressbar(ventana_apagado, mode="indeterminate", length=220)
    progress.pack(pady=10)
    progress.start(10)

    ventana_apagado.update_idletasks()

    ancho = ventana_apagado.winfo_width()
    alto = ventana_apagado.winfo_height()

    x = root.winfo_rootx() + (root.winfo_width() // 2) - (ancho // 2)
    y = root.winfo_rooty() + (root.winfo_height() // 2) - (alto // 2)

    ventana_apagado.geometry(f"{ancho}x{alto}+{x}+{y}")

    ventana_apagado.deiconify()
    ventana_apagado.update()

    # Bloquear cierre manual
    ventana_apagado.protocol("WM_DELETE_WINDOW", lambda: None)



# -----------------------------------------
# Ejecución de los subprogramas
# -----------------------------------------

if proceso_movimiento is None:
    proceso_movimiento = subprocess.Popen(
    ["C:/Python27/python.exe", "movimiento_NAO.py"])

if proceso_narracion is None:
    proceso_narracion = subprocess.Popen(
    ["python3", "analizador_semantico.py"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    universal_newlines=True,
    bufsize=1)

    threading.Thread(target=leer_log, daemon=True).start()

conectar_analizador()



# -----------------------------------------
# Interfaz principal
# -----------------------------------------
root = tk.Tk()
root.title("TFG — Interfaz de asistente educativo")

cargar_imagenes_gestos()

# Tamaño de la ventana
ancho = 900; alto = 700
# Tamaño de la pantalla
ancho_pantalla = root.winfo_screenwidth()
alto_pantalla = root.winfo_screenheight()
# Cálculo de la posición para colocar en el centro
x = (ancho_pantalla // 2) - (ancho // 2)
y = (alto_pantalla // 2) - (alto // 2)

# Aplicar tamaño y posición centrada
root.geometry(f"{ancho}x{alto}+{x}+{y}")


imagen_fondo_cuentos = Image.open("fondo_biblioteca.png")
imagen_fondo_cuentos = imagen_fondo_cuentos.resize((1920, 1080))
imagen_fondo_cuentos_tk = ImageTk.PhotoImage(imagen_fondo_cuentos)
imagen_fondo_blurred = imagen_fondo_cuentos.filter(ImageFilter.GaussianBlur(radius=5))
imagen_fondo_blurred = ImageTk.PhotoImage(imagen_fondo_blurred)


# ----------------------------
# Pantalla principal
# ----------------------------
frame_principal = tk.Frame(root)

label_fondo = tk.Label(frame_principal, image=imagen_fondo_blurred)
label_fondo.place(x=0, y=0, relwidth=1, relheight=1)

titulo = tk.Label(frame_principal, text="Interfaz del TFG", font=("Arial", 20, "bold"), bg = "gray")
titulo.pack(pady=40)

boton_cuentacuentos = tk.Button(
    frame_principal,
    text="Cuentacuentos",
    font=("Arial", 16, "bold"),
    bg="#008CBA",
    fg="white",
    activebackground="#005f7f",
    activeforeground="white",
    width=20,
    command=mostrar_cuentos)
boton_cuentacuentos.pack(pady=20)

boton_salir = tk.Button(
    frame_principal,
    text="Salir",
    font=("Arial", 12, "bold"),
    bg="#CC0000",
    fg="white",
    activebackground="#990000",
    activeforeground="white",
    width=20,
    command=salir_aplicacion)
boton_salir.pack(pady=10)

frame_principal.pack(fill="both", expand=True)


# ----------------------------
# Pantalla de cuentos
# ----------------------------
frame_cuentos = tk.Frame(root)

label_fondo = tk.Label(frame_cuentos, image=imagen_fondo_blurred)
label_fondo.place(x=0, y=0, relwidth=1, relheight=1)

frame_horizontal = tk.Frame(frame_cuentos)
frame_horizontal.pack(fill="both", expand=True, padx=10, pady=10, bg = None)

# ----- IZQUIERDA: lista y botones -----
frame_izq = tk.Frame(frame_horizontal)
frame_izq.pack(side="left", fill="y")
label_fondo = tk.Label(frame_izq, image=imagen_fondo_cuentos_tk)
label_fondo.place(x=0, y=0, relwidth=1, relheight=1)


tk.Label(frame_izq, text="Biblioteca de Cuentos", font=("Arial", 18, "bold"), fg = "white", bg ="#945b07").pack(pady=5)

lista = Listbox(frame_izq, width=40, height=20)
lista.pack(pady=10)
actualizar_lista()

edit_frame = tk.Frame(frame_izq)
edit_frame.pack(pady=5)
tk.Button(edit_frame, text="Editar cuento", width=15, command=editar_cuento).grid(row=0, column=1)

btn_frame = tk.Frame(frame_izq)
btn_frame.pack()
label_fondo = tk.Label(btn_frame, image=imagen_fondo_cuentos_tk)
label_fondo.place(x=0, y=0, relwidth=1, relheight=1)
tk.Button(btn_frame, text="Crear cuento", width=15, command=crear_cuento).grid(row=0, column=0, padx=5)
tk.Button(btn_frame, text="Eliminar cuento", width=15, command=eliminar_cuento).grid(row=0, column=1, padx=5)
tk.Button(btn_frame, text="Narrar cuento", width=15, command=ejecutar_cuentacuentos).grid(row=0, column=2, padx=5)

btn_frame2 = tk.Frame(frame_izq)
btn_frame2.pack()
label_fondo = tk.Label(btn_frame2, image=imagen_fondo_cuentos_tk)
label_fondo.place(x=0, y=0, relwidth=1, relheight=1)
tk.Button(btn_frame2, text="Parar", width=15, bg="#CC0000", fg="white", command=parar).grid(row=0, column=0, padx=5, pady=5)
tk.Button(btn_frame2, text="Reanudar", width=15, bg="#00b321", fg="white", command=reanudar).grid(row=0, column=1, padx=5, pady=5)
tk.Button(btn_frame2, text="Pausa", width=15, bg="#b36b00", fg="white", command=pausar).grid(row=0, column=2, padx=5, pady=5)

tk.Button(frame_izq, text="Volver", bg="#00b321", fg="white", command=lambda: mostrar_pantalla(frame_principal)).pack(pady=10)



label_estado = tk.Label(frame_izq, text="Estado: PARADO", fg="red", bg="white")
label_estado.place(relx=0.0, rely=1.0, anchor="sw", x=10, y=-10)



# ----- DERECHA: log -----
frame_dcha = tk.Frame(frame_horizontal, bg="#945b07")
frame_dcha.pack(side="right", fill="both", expand=True)

tk.Label(frame_dcha, text="Log de narración", font=("Arial", 18, "bold"), fg="white", bg="#945b07").pack(pady=5)

scrollbar = tk.Scrollbar(frame_dcha)
scrollbar.pack(side="right", fill="y")

log_text = tk.Text(frame_dcha, width=50, height=20, yscrollcommand=scrollbar.set, state="disabled", font=("Arial", 12))
log_text.pack(side="left", fill="both", expand=True)
scrollbar.config(command=log_text.yview)

# -----------------------------------------
root.protocol("WM_DELETE_WINDOW", salir_aplicacion)
root.mainloop()

