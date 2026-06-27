import pyautogui
import time
import keyboard
import threading
import json
import os
import ctypes
import subprocess
import datetime

pyautogui.FAILSAFE = True  # mover el mouse a (0,0) aborta todo
COORDS_FILE = "coords.json"
TAREA_FILE = "tarea.json"

LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, f"log_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")


def log(msg):
    """Imprime en consola y además guarda en un archivo de log con hora, para revisar después."""
    linea = f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}"
    print(linea)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    except Exception:
        pass


def cargar_coords():
    if os.path.exists(COORDS_FILE):
        with open(COORDS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "ingredientes": {},
        "combos": {},
        "stock_items": {},
        "stock_menu": {"depositar": None, "retirar": None},
        "lista_punto": None,
        "input_cantidad": None,
        "confirmar": None,
        "cancelar": None,
        "cerrar_menu": None,
    }


def guardar_coords(coords):
    with open(COORDS_FILE, "w", encoding="utf-8") as f:
        json.dump(coords, f, indent=2, ensure_ascii=False)


def capturar(nombre):
    print(f"Posicioná el mouse en: {nombre} (en el juego) y presioná ESPACIO")
    keyboard.wait("space")
    x, y = pyautogui.position()
    print(f"  -> {nombre}: ({x}, {y})")
    time.sleep(0.3)
    return [x, y]


def calibrar():
    coords = cargar_coords()
    if os.path.exists(COORDS_FILE):
        try:
            with open(COORDS_FILE, "r", encoding="utf-8") as f:
                contenido = f.read()
            with open("coords_backup.json", "w", encoding="utf-8") as f:
                f.write(contenido)
            print("[INFO] Backup guardado en coords_backup.json antes de calibrar.")
        except Exception as e:
            print(f"[AVISO] No se pudo hacer backup: {e}")
    try:
        while True:
            print("\n=== CALIBRACIÓN ===")
            print("1) Botones base (cantidad/confirmar/cancelar/cerrar menú)")
            print("2) Punto de la lista (para el scroll)")
            print("3) Botones de stock (depositar/retirar)")
            print("4) Agregar ingrediente / combo / stock-item")
            print("5) Recalibrar rápido TODOS los items existentes (sin tipear nombres)")
            print("6) Salir de calibración")
            opcion = input("Elegí una opción (1-6): ").strip()

            if opcion == "1":
                print("Abrí el popup de Cantidad de cualquier item.")
                coords["input_cantidad"] = capturar("campo Cantidad (click en el input)")
                coords["confirmar"] = capturar("botón CONFIRMAR")
                coords["cancelar"] = capturar("botón CANCELAR")
                coords["cerrar_menu"] = capturar("la X para cerrar el menú")
                guardar_coords(coords)

            elif opcion == "2":
                print("Dejá visible cualquier lista (Compra/Cocina/Stock).")
                coords["lista_punto"] = capturar("un punto cualquiera dentro de la lista")
                guardar_coords(coords)

            elif opcion == "3":
                print("Abrí 'Stock Mostaza'.")
                coords["stock_menu"]["depositar"] = capturar("botón Depositar items al stock")
                coords["stock_menu"]["retirar"] = capturar("botón Retirar items del stock")
                guardar_coords(coords)

            elif opcion == "4":
                print("Si el item está visible sin scrollear, dejá el scroll en 0.")
                print("Si tenés que bajar la rueda, contá cuántos 'clicks' DESDE ARRIBA DE TODO.")
                while True:
                    tipo = input("Calibrar [i]ngrediente, [c]ombo, [s]tock-item, o [f]in: ").strip().lower()
                    if tipo == "f":
                        break
                    if tipo not in ("i", "c", "s"):
                        continue
                    nombre = input("Nombre exacto del item (ej: Mega Boom): ").strip()
                    try:
                        scroll = int(input("Scroll necesario desde arriba de todo (0 si no hace falta): ").strip() or "0")
                    except ValueError:
                        scroll = 0
                    pos = capturar(nombre)
                    item = {"pos": pos, "scroll": scroll}
                    if tipo == "i":
                        coords["ingredientes"][nombre] = item
                    elif tipo == "c":
                        coords["combos"][nombre] = item
                    else:
                        coords["stock_items"][nombre] = item
                    guardar_coords(coords)

            elif opcion == "5":
                print("Recalibrando todo lo que ya tenías (mismo scroll, nueva posición).")
                for categoria, etiqueta in [("ingredientes", "ingrediente"), ("combos", "combo"), ("stock_items", "stock-item")]:
                    for nombre, item in coords.get(categoria, {}).items():
                        scroll_actual = item.get("scroll", 0) if isinstance(item, dict) else 0
                        pos = capturar(f"{nombre} ({etiqueta}, scroll={scroll_actual})")
                        coords[categoria][nombre] = {"pos": pos, "scroll": scroll_actual}
                        guardar_coords(coords)
                print("Recalibración rápida terminada.")

            elif opcion == "6":
                break

        print("\nCoordenadas guardadas en", COORDS_FILE)
    except (EOFError, OSError):
        print("\n[AVISO] La consola se interrumpió (probablemente por Ctrl+C). Cerrá esta ventana y volvé a abrir 'python auto_mostaza.py'. Lo que ya guardaste antes de la interrupción quedó en coords.json, no se perdió.")


CAMINOS_DIR = "caminos"
TECLAS_PERMITIDAS = {"w", "a", "s", "d", "shift", "ctrl", "space", "e"}


def grabar_camino():
    os.makedirs(CAMINOS_DIR, exist_ok=True)
    nombre = input("\nNombre para este camino (ej: ingredientes_a_cocina): ").strip()
    print("Posicionate en el punto de INICIO. Arranca en 3 segundos...")
    time.sleep(3)
    print("GRABANDO. Caminá el recorrido. Presioná F6 para TERMINAR.")

    t0 = time.time()
    eventos_teclado = []
    detener = threading.Event()

    def on_key(e):
        if e.name == "f6":
            if e.event_type == "down":
                detener.set()
            return
        if e.name in TECLAS_PERMITIDAS:
            eventos_teclado.append({"t": e.time - t0, "tipo": e.event_type, "nombre": e.name})

    keyboard.hook(on_key)
    while not detener.is_set():
        time.sleep(0.05)
    keyboard.unhook(on_key)

    data = {"teclado": eventos_teclado}
    with open(os.path.join(CAMINOS_DIR, f"{nombre}.json"), "w", encoding="utf-8") as f:
        json.dump(data, f)
    print(f"Camino '{nombre}' guardado ({len(eventos_teclado)} teclas).")


def reproducir_camino(nombre):
    ruta = os.path.join(CAMINOS_DIR, f"{nombre}.json")
    if not os.path.exists(ruta):
        print(f"No existe el camino '{nombre}' en la carpeta {CAMINOS_DIR}/")
        return False
    with open(ruta, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"Caminando recorrido '{nombre}'...")
    t_prev = 0.0
    for e in data["teclado"]:
        time.sleep(max(0.0, e["t"] - t_prev))
        t_prev = e["t"]
        if e["tipo"] == "down":
            keyboard.press(e["nombre"])
        else:
            keyboard.release(e["nombre"])

    # por si quedó alguna tecla apretada
    for tecla in TECLAS_PERMITIDAS:
        keyboard.release(tecla)
    print("Recorrido terminado.")
    return True


def click(pos, delay=0.3):
    pyautogui.click(pos[0], pos[1])
    time.sleep(delay)


AHK_EXE = r"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe"  # ajustá esta ruta si tu instalación quedó en otro lado
AHK_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scroll.ahk")


def enviar_scroll(clicks):
    """Manda scroll vía AutoHotkey."""
    if clicks == 0:
        return
    print(f"[DEBUG] Llamando a AHK: scroll {clicks}")
    try:
        resultado = subprocess.run([AHK_EXE, AHK_SCRIPT, str(clicks)], timeout=10, capture_output=True, text=True)
        print(f"[DEBUG] AHK terminó con código {resultado.returncode}")
        if resultado.stderr:
            print(f"[DEBUG] AHK stderr: {resultado.stderr}")
    except FileNotFoundError:
        print(f"[ERROR] No se encontró AutoHotkey en {AHK_EXE}. Revisá la ruta real de instalación y editá AHK_EXE en el script.")
    except Exception as e:
        print(f"[ERROR] Falló el scroll por AutoHotkey: {e}")


def ir_a_item(coords, item, delay=0.3):
    """Scrollea la lista hasta arriba de todo y despues baja 'scroll' clicks, despues clickea."""
    if isinstance(item, list):  # compatibilidad con coords.json viejo (sin scroll)
        item = {"pos": item, "scroll": 0}
    punto = coords.get("lista_punto")
    scroll = item.get("scroll", 0)
    if punto and scroll >= 0:
        pyautogui.moveTo(punto[0], punto[1])
        time.sleep(0.2)
        pyautogui.moveRel(1, 0, duration=0.05)  # mini-movimiento para "despertar" el hover del NUI
        pyautogui.moveRel(-1, 0, duration=0.05)
        time.sleep(0.2)
        enviar_scroll(25)  # fuerza el scroll hasta arriba de todo
        time.sleep(0.3)
        if scroll > 0:
            enviar_scroll(-scroll)
            time.sleep(0.3)
    click(item["pos"], delay)


def pedir_cantidad(coords, cantidad, delay_post=0.7):
    click(coords["input_cantidad"], 0.2)
    pyautogui.hotkey("ctrl", "a")
    pyautogui.write(str(cantidad), interval=0.02)
    time.sleep(0.15)
    click(coords["confirmar"], delay_post)


def reabrir_menu(delay=1.3):
    """El juego cierra el menú después de cada compra, hay que volver a abrirlo con E."""
    keyboard.press("e")
    time.sleep(0.12)
    keyboard.release("e")
    time.sleep(delay)


def comprar(coords, lista):
    for i, (nombre, cantidad) in enumerate(lista):
        if cantidad > 50:
            log(f"[AVISO] {nombre}: {cantidad} supera el máximo (50), se ajusta a 50.")
            cantidad = 50
        if nombre not in coords["ingredientes"]:
            log(f"[AVISO] '{nombre}' no calibrado, salto.")
            continue
        ir_a_item(coords, coords["ingredientes"][nombre], 0.3)
        pedir_cantidad(coords, cantidad)
        log(f"Comprado: {cantidad}x {nombre}")
        if i < len(lista) - 1:
            reabrir_menu()


def cocinar(coords, lista):
    for nombre, cantidad in lista:
        if cantidad > 20:
            log(f"[AVISO] {nombre}: {cantidad} supera el máximo (20), se ajusta a 20.")
            cantidad = 20
        if nombre not in coords["combos"]:
            log(f"[AVISO] '{nombre}' no calibrado, salto.")
            continue
        ir_a_item(coords, coords["combos"][nombre], 0.3)
        pedir_cantidad(coords, cantidad, delay_post=0.5)  # no hace falta esperar a que termine de cocinar
        log(f"Cocinando: {cantidad}x {nombre}")


def reponer_stock(coords, accion, lista):
    boton = coords["stock_menu"].get(accion)
    if not boton:
        log(f"[ERROR] botón '{accion}' no calibrado.")
        return
    click(boton, 0.4)  # abre lista de Depositar o Retirar
    for nombre, cantidad in lista:
        if nombre not in coords["stock_items"]:
            log(f"[AVISO] '{nombre}' no calibrado, salto.")
            continue
        ir_a_item(coords, coords["stock_items"][nombre], 0.3)
        pedir_cantidad(coords, cantidad)
        log(f"{accion.capitalize()}: {cantidad}x {nombre}")


RECETAS_FILE = "recetas.json"


def cargar_recetas():
    if os.path.exists(RECETAS_FILE):
        with open(RECETAS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def cerrar_menu(coords):
    boton = coords.get("cerrar_menu")
    if boton:
        time.sleep(0.4)  # darle tiempo a que el popup de Cantidad termine de cerrarse
        click(boton, 0.4)


def ejecutar_secuencia(coords, tarea):
    recetas = cargar_recetas()
    combo = tarea["combo"]
    cantidad = tarea["cantidad"]
    if combo not in recetas:
        log(f"[ERROR] '{combo}' no está en {RECETAS_FILE}. Agregalo primero.")
        return

    ingredientes_necesarios = [[ingr, cant * cantidad] for ingr, cant in recetas[combo].items()]

    if tarea.get("camino_a_comprar"):
        if not reproducir_camino(tarea["camino_a_comprar"]):
            log("[ABORTADO] no se encontró el camino de ida a comprar.")
            return
        time.sleep(1.0)
    comprar(coords, ingredientes_necesarios)
    cerrar_menu(coords)

    if tarea.get("camino_a_cocina"):
        time.sleep(0.5)
        if not reproducir_camino(tarea["camino_a_cocina"]):
            log("[ABORTADO] no se encontró el camino de ida a cocina.")
            return
        time.sleep(1.0)
    cocinar(coords, [[combo, cantidad]])
    cerrar_menu(coords)

    tiempo_por_unidad = tarea.get("tiempo_coccion", 3.5)
    espera_coccion = tiempo_por_unidad * cantidad + 3
    log(f"Esperando ~{espera_coccion:.0f}s a que termine de cocinar todo...")
    time.sleep(espera_coccion)

    if tarea.get("depositar_en_stock") and tarea.get("camino_a_stock"):
        time.sleep(0.5)
        if not reproducir_camino(tarea["camino_a_stock"]):
            log("[ABORTADO] no se encontró el camino de ida a stock.")
            return
        time.sleep(1.0)
        reponer_stock(coords, "depositar", [[combo, cantidad]])
        cerrar_menu(coords)

    if tarea.get("camino_vuelta"):
        time.sleep(0.5)
        reproducir_camino(tarea["camino_vuelta"])

    log("Secuencia completa.")


def ejecutar_tarea(coords):
    if not os.path.exists(TAREA_FILE):
        log(f"No existe {TAREA_FILE}")
        return
    with open(TAREA_FILE, "r", encoding="utf-8") as f:
        tarea = json.load(f)

    log("Abrí el menú correspondiente en el juego. Arranca en 3 segundos...")
    time.sleep(3)

    try:
        tipo = tarea.get("tipo")
        if tipo == "comprar":
            comprar(coords, tarea["items"])
        elif tipo == "cocinar":
            cocinar(coords, tarea["items"])
        elif tipo == "stock":
            reponer_stock(coords, tarea.get("accion", "depositar"), tarea["items"])
        elif tipo == "camino":
            reproducir_camino(tarea["nombre"])
        elif tipo == "secuencia":
            repetir = tarea.get("repetir")
            if repetir:
                veces = repetir.get("veces")
                duracion_min = repetir.get("duracion_min")
                inicio = time.time()
                ciclo = 0
                while True:
                    if veces and ciclo >= veces:
                        break
                    if duracion_min and (time.time() - inicio) >= duracion_min * 60:
                        break
                    ciclo += 1
                    log(f"=== Ciclo {ciclo} ===")
                    try:
                        ejecutar_secuencia(coords, tarea)
                    except pyautogui.FailSafeException:
                        log("[ABORTADO] mouse en la esquina, se frena el loop completo.")
                        break
                    log("Pausa entre ciclos...")
                    time.sleep(repetir.get("pausa_entre_ciclos", 5))
                log(f"Loop terminado. {ciclo} ciclos hechos.")
            else:
                ejecutar_secuencia(coords, tarea)
        else:
            log("tipo inválido en tarea.json (usar 'comprar', 'cocinar', 'stock', 'camino' o 'secuencia')")
    except pyautogui.FailSafeException:
        log("[ABORTADO] el mouse terminó en una esquina (probablemente el menú se cerró solo y el cursor quedó atrapado por el juego). Volvé a parate en el punto y probá de nuevo.")
        return

    log("Tarea terminada.")


def main():
    print("F9  = calibrar coordenadas (menús)")
    print("F7  = grabar un camino (caminar) - F6 para terminar de grabar")
    print("F5  = ejecutar tarea.json")
    print("ESC = salir")
    print("(mover el mouse a la esquina superior izquierda aborta cualquier acción en curso)")

    keyboard.add_hotkey("f9", lambda: threading.Thread(target=calibrar, daemon=True).start())
    keyboard.add_hotkey("f7", lambda: threading.Thread(target=grabar_camino, daemon=True).start())
    keyboard.add_hotkey(
        "f5", lambda: threading.Thread(target=ejecutar_tarea, args=(cargar_coords(),), daemon=True).start()
    )
    keyboard.wait("esc")


if __name__ == "__main__":
    main()