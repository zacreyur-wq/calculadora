import flet as ft
import flet_permission_handler as fph
import math
import re
import base64
from decimal import Decimal, getcontext

getcontext().prec = 28

def main(page: ft.Page):
    page.title = "Calculadora Cientifica Pro"
    page.padding = 5 
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    # --- ESTADOS GLOBALES ---
    modo_oscuro = True
    memoria = Decimal("0")
    historial_operaciones = []
    imagen_fondo_b64 = None
    usar_fondo = False
    en_horizontal = None

    # --- MENSAJES ---
    def mostrar_mensaje(texto, duracion=2000):
        snack = ft.SnackBar(ft.Text(texto), duration=duracion)
        page.overlay.append(snack)
        snack.open = True
        page.update()

    # --- CONFIGURACIÓN DE PERMISOS ---
    ph = fph.PermissionHandler()
    page.services.append(ph)

    def pedir_permiso_y_abrir(e):
        status = ph.request(fph.Permission.PHOTOS)
        if status == fph.PermissionStatus.GRANTED:
            file_picker.pick_files(allow_multiple=False, file_type=ft.FilePickerFileType.IMAGE)
        else:
            mostrar_mensaje("Permiso denegado. Ve a Ajustes > Aplicaciones > Calculadora y activa el permiso de Fotos.", 5000)

    # --- SELECTOR DE IMAGEN ---
    def al_seleccionar_imagen(e: ft.FilePickerResultEvent):
        nonlocal imagen_fondo_b64, usar_fondo
        if e.files and len(e.files) > 0:
            try:
                archivo = e.files[0]
                nombre = archivo.name or "imagen.jpg"
                ext = nombre.split(".")[-1].lower() if "." in nombre else "jpeg"
                mime = "jpeg" if ext in ["jpg", "jpeg"] else ext
                
                bytes_imagen = archivo.read()
                
                if bytes_imagen:
                    b64_str = base64.b64encode(bytes_imagen).decode("utf-8")
                    imagen_fondo_b64 = f"data:image/{mime};base64,{b64_str}"
                    usar_fondo = True
                    actualizar_interfaz()
                    mostrar_mensaje("¡Imagen cargada con éxito!", 1500)
                else:
                    mostrar_mensaje("El archivo está vacío.", 3000)
            except Exception as ex:
                mostrar_mensaje(f"Error: {ex}", 4000)

    file_picker = ft.FilePicker(on_result=al_seleccionar_imagen)
    page.services.append(file_picker)

    # --- DIÁLOGO PERSONALIZADO ---
    def abrir_dialogo_imagen(e):
        def confirmar(e):
            dlg.open = False
            page.update()
            pedir_permiso_y_abrir(e)
        
        def cancelar(e):
            dlg.open = False
            page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("Imagen de Fondo"),
            content=ft.Text("Selecciona una foto de tu galería para personalizar tu calculadora. ¿Deseas continuar?"),
            actions=[
                ft.TextButton("Cancelar", on_click=cancelar),
                ft.TextButton("Elegir Foto", on_click=confirmar),
            ],
        )
        page.overlay.append(dlg)
        dlg.open = True
        page.update()

    def quitar_fondo(e):
        nonlocal usar_fondo, imagen_fondo_b64
        usar_fondo = False
        imagen_fondo_b64 = None
        actualizar_interfaz()
        mostrar_mensaje("Fondo restablecido.", 1500)

    def alternar_modo(e):
        nonlocal modo_oscuro
        modo_oscuro = not modo_oscuro
        page.theme_mode = ft.ThemeMode.DARK if modo_oscuro else ft.ThemeMode.LIGHT
        actualizar_interfaz()

    def mostrar_historial(e):
        if not historial_operaciones:
            contenido = ft.Text("No hay operaciones recientes.", color="#888888")
        else:
            contenido = ft.Column(
                [ft.Text(op, size=18, color="#E0E0E0" if modo_oscuro else "#333333") for op in reversed(historial_operaciones)],
                scroll=ft.ScrollMode.AUTO, height=300
            )
        
        dlg_hist = ft.AlertDialog(
            title=ft.Text("Historial de Operaciones"),
            content=contenido,
            actions=[ft.TextButton("Cerrar", on_click=lambda e: fechar_dlg(dlg_hist))],
        )
        page.overlay.append(dlg_hist)
        dlg_hist.open = True
        page.update()

    def fechar_dlg(dlg):
        dlg.open = False
        page.update()

    # --- LÓGICA DE LA CALCULADORA ---
    # EL HISTORIAL AHORA TAMBIÉN TIENE SCROLL
    linea_text = ft.Text(value="", size=18, color="#A0A0A0", text_align=ft.TextAlign.RIGHT, no_wrap=True)
    linea_row = ft.Row(
        [linea_text],
        alignment=ft.MainAxisAlignment.END,
        scroll=ft.ScrollMode.AUTO,
        auto_scroll=True,
        height=25, # Altura fija para que no estire la caja
    )
    
    display = ft.TextField(
        value="0", text_align=ft.TextAlign.RIGHT,
        text_style=ft.TextStyle(size=45), 
        bgcolor="transparent", border=ft.InputBorder.NONE,
        content_padding=0, read_only=True, multiline=False, 
        height=70, 
        text_vertical_align=ft.VerticalAlignment.CENTER,
    )

    def copiar_resultado(e):
        page.set_clipboard(display.value)
        mostrar_mensaje("¡Resultado copiado!", 1500)

    display_clickeable = ft.GestureDetector(content=display, on_tap=copiar_resultado)

    def formatear_decimal(res):
        if res == 0: return "0"
        s = format(res, 'f')
        if '.' in s: 
            s = s.rstrip('0').rstrip('.')
        return s if s else "0"

    def calcular(exp_original):
        exp = (exp_original.replace("x", "*").replace("÷", "/").replace("^", "**")
               .replace("π", "pi").replace("%", "/100").replace("√", "sqrt")) 
        exp = re.sub(r'(\d+)!', r'math.factorial(\1)', exp)
        
        if not any(f in exp for f in ["sin", "cos", "tan", "sqrt", "log", "ln", "factorial"]):
            exp_dec = re.sub(r'(\d+\.?\d*)', r'Decimal("\1")', exp)
            res = eval(exp_dec, {"__builtins__": None}, {"Decimal": Decimal})
            return formatear_decimal(res)
        else:
            res = eval(exp, {"__builtins__": None}, {
                "sin": lambda x: math.sin(math.radians(x)), "cos": lambda x: math.cos(math.radians(x)),
                "tan": lambda x: math.tan(math.radians(x)), "asin": lambda x: math.degrees(math.asin(x)),
                "acos": lambda x: math.degrees(math.acos(x)), "atan": lambda x: math.degrees(math.atan(x)),
                "sqrt": math.sqrt, "log": math.log10, "ln": math.log,
                "pi": math.pi, "e": math.e, "math": math, "abs": abs,
            })
            if isinstance(res, float):
                if res.is_integer(): return str(int(res))
                return formatear_decimal(Decimal(str(res)))
            return str(res)

    def click(e):
        btn = e.control.data
        nonlocal memoria
        
        if btn == "C":
            display.value = "0"; linea_text.value = ""
        elif btn == "⌫":
            display.value = display.value[:-1] if len(display.value) > 1 else "0"
        elif btn == "=":
            try:
                exp_o = display.value
                res = calcular(exp_o)
                linea_text.value = exp_o + " ="
                display.value = res
                historial_operaciones.append(f"{exp_o} = {res}")
                if len(historial_operaciones) > 20: historial_operaciones.pop(0)
            except Exception:
                display.value = "Error"
        elif btn == "1/x":
            try:
                v = Decimal(display.value) if display.value not in ["Error", "0"] else Decimal("0")
                res = Decimal("1") / v
                display.value = formatear_decimal(res)
            except Exception:
                display.value = "Error"
        elif btn == "MC":
            memoria = Decimal("0")
        elif btn == "MR":
            display.value = str(memoria)
        elif btn == "M+":
            try: memoria += Decimal(display.value)
            except: pass
        elif btn == "M-":
            try: memoria -= Decimal(display.value)
            except: pass
        else:
            if display.value in ("0", "Error"): display.value = btn
            else: display.value += btn
        
        display.selection = ft.TextSelection(base_offset=len(display.value), extent_offset=len(display.value))
        page.update()

    # --- DISEÑO DINÁMICO ---
    def get_colores(tipo):
        if modo_oscuro:
            colores = {"num": "#2C2C2C", "op": "#424242", "cien": "#1E1E1E", "acc": "#FFFFFF", "mem": "#333333"}
            txt_color = "#000000" if tipo == "acc" else "#FFFFFF"
        else:
            colores = {"num": "#FFFFFF", "op": "#E0E0E0", "cien": "#F0F0F0", "acc": "#000000", "mem": "#D0D0D0"}
            txt_color = "#FFFFFF" if tipo == "acc" else "#000000"
            
        if usar_fondo:
            bg = ft.Colors.with_opacity(0.4, ft.Colors.BLACK) if tipo != "acc" else ft.Colors.with_opacity(0.8, ft.Colors.WHITE)
            txt_color = "#FFFFFF" if tipo != "acc" else "#000000"
            borde = ft.BorderSide(1, ft.Colors.with_opacity(0.5, ft.Colors.WHITE))
        else:
            bg = colores[tipo]
            borde = None
        return bg, txt_color, borde

    def boton(texto, tipo="num", alto=60, size=18):
        bg, txt, borde = get_colores(tipo)
        return ft.Button(
            content=ft.Text(texto, color=txt, size=size, no_wrap=True, text_align=ft.TextAlign.CENTER),
            data=texto, on_click=click, width=75, height=alto,
            style=ft.ButtonStyle(
                bgcolor=bg, 
                shape=ft.RoundedRectangleBorder(radius=15), 
                padding=0, 
                side=borde,
                overlay_color=ft.Colors.with_opacity(0.2, ft.Colors.WHITE) 
            ),
        )

    icon_color = "white" if modo_oscuro else "black"
    
    barra_superior = ft.Row([
        ft.IconButton(icon=ft.Icons.IMAGE, icon_color=icon_color, tooltip="Poner imagen", on_click=abrir_dialogo_imagen),
        ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red" if usar_fondo else "#888888", tooltip="Quitar imagen", on_click=quitar_fondo),
        ft.IconButton(icon=ft.Icons.HISTORY, icon_color=icon_color, tooltip="Historial", on_click=mostrar_historial),
        ft.IconButton(icon=ft.Icons.LIGHT_MODE if modo_oscuro else ft.Icons.DARK_MODE, icon_color=icon_color, tooltip="Modo", on_click=alternar_modo),
    ], alignment=ft.MainAxisAlignment.SPACE_AROUND)

    def obtener_display():
        bg_display = ft.Colors.with_opacity(0.4, ft.Colors.BLACK) if usar_fondo else ("#1C1C1C" if modo_oscuro else "#FFFFFF")
        borde_display = ft.Colors.with_opacity(0.5, ft.Colors.WHITE) if usar_fondo else ("#FFFFFF" if modo_oscuro else "#000000")
        linea_text.color = "#A0A0A0" if modo_oscuro else "#666666"
        display.text_style.color = "#FFFFFF" if modo_oscuro or usar_fondo else "#000000"
        
        return ft.Container(
            content=ft.Column(
                [linea_row, display_clickeable], # <--- Usamos linea_row
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN, 
                horizontal_alignment=ft.CrossAxisAlignment.END, spacing=0,
            ),
            bgcolor=bg_display, border=ft.Border.all(2, borde_display),
            border_radius=15, padding=ft.Padding.symmetric(horizontal=15, vertical=10),
            width=float("inf"),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        )

    def diseno_vertical():
        page.controls.clear()
        cont_display = obtener_display()
        cont_display.height = 120 
        page.bgcolor = "#121212" if modo_oscuro else "#F5F5F5"

        grid = ft.Column(
            [
                ft.Row([boton("MC", "mem", 35, 12), boton("MR", "mem", 35, 12), boton("M+", "mem", 35, 12), boton("M-", "mem", 35, 12)], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("C", "acc"), boton("⌫", "acc"), boton("=", "acc"), boton("÷", "op")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("7"), boton("8"), boton("9"), boton("x", "op")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("4"), boton("5"), boton("6"), boton("-", "op")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("1"), boton("2"), boton("3"), boton("+", "op")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("0"), boton("."), boton("π", "cien"), boton("%", "op")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("sin(", "cien"), boton("cos(", "cien"), boton("tan(", "cien"), boton("^", "cien")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("√(", "cien"), boton("log(", "cien"), boton("ln(", "cien"), boton("!", "cien")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("(", "cien"), boton(")", "cien"), boton("e", "cien"), boton("1/x", "cien")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
            ],
            alignment=ft.MainAxisAlignment.SPACE_EVENLY,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
        )

        columna = ft.Column([barra_superior, cont_display, grid], spacing=5, expand=True)
        aplicar_fondo(columna)

    def diseno_horizontal():
        page.controls.clear()
        cont_display = obtener_display()
        cont_display.height = 90 
        page.bgcolor = "#121212" if modo_oscuro else "#F5F5F5"

        grid = ft.Column(
            [
                ft.Row([boton("C", "acc", 42), boton("⌫", "acc", 42), boton("=", "acc", 42), boton("÷", "op", 42), 
                        boton("MC", "mem", 42, 14), boton("MR", "mem", 42, 14), boton("M+", "mem", 42, 14), boton("M-", "mem", 42, 14), boton("^", "cien", 42)], alignment=ft.MainAxisAlignment.CENTER, spacing=4),
                
                ft.Row([boton("7", alto=42), boton("8", alto=42), boton("9", alto=42), boton("x", "op", 42), 
                        boton("sin(", "cien", 42), boton("cos(", "cien", 42), boton("tan(", "cien", 42), boton("√(", "cien", 42), boton("!", "cien", 42)], alignment=ft.MainAxisAlignment.CENTER, spacing=4),
                
                ft.Row([boton("4", alto=42), boton("5", alto=42), boton("6", alto=42), boton("-", "op", 42), 
                        boton("log(", "cien", 42), boton("ln(", "cien", 42), boton("(", "cien", 42), boton(")", "cien", 42), boton("e", "cien", 42)], alignment=ft.MainAxisAlignment.CENTER, spacing=4),
                
                ft.Row([boton("1", alto=42), boton("2", alto=42), boton("3", alto=42), boton("+", "op", 42), 
                        boton("0", alto=42), boton(".", alto=42), boton("π", "cien", 42), boton("1/x", "cien", 42), boton("%", "op", 42)], alignment=ft.MainAxisAlignment.CENTER, spacing=4),
            ],
            alignment=ft.MainAxisAlignment.SPACE_EVENLY,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
        )

        columna = ft.Column([barra_superior, cont_display, grid], spacing=4, expand=True)
        aplicar_fondo(columna)

    def aplicar_fondo(columna):
        if usar_fondo and imagen_fondo_b64:
            fondo = ft.Container(
                expand=True,
                image=ft.DecorationImage(src=imagen_fondo_b64, fit=ft.ImageFit.COVER),
                bgcolor=ft.Colors.with_opacity(0.5, "#000000") 
            )
            page.add(ft.Stack([fondo, ft.SafeArea(content=columna, expand=True)], expand=True))
        else:
            page.add(ft.SafeArea(content=columna, expand=True))
        page.update()

    def actualizar_interfaz():
        if en_horizontal: diseno_horizontal()
        else: diseno_vertical()

    def al_redimensionar(e):
        nonlocal en_horizontal
        w = page.window.width or page.width
        h = page.window.height or page.height
        if w and h:
            es_ahora_horizontal = w > h
            if es_ahora_horizontal != en_horizontal:
                en_horizontal = es_ahora_horizontal
                actualizar_interfaz()

    page.on_resize = al_redimensionar

    en_horizontal = (page.window.width or page.width) > (page.window.height or page.height)
    actualizar_interfaz()

ft.run(main)