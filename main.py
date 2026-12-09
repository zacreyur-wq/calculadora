import flet as ft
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

    # Audio para el clic
    sonido_clic = ft.Audio(src="https://actions.google.com/sounds/v1/ui/button_click.ogg", autoplay=False)
    page.overlay.append(sonido_clic)
    
    # Selector de archivos
    def al_seleccionar_imagen(e: ft.FilePickerResultEvent):
        nonlocal imagen_fondo_b64, usar_fondo
        if e.files and len(e.files) > 0:
            with open(e.files[0].path, "rb") as f:
                imagen_fondo_b64 = base64.b64encode(f.read()).decode("utf-8")
                usar_fondo = True
                actualizar_interfaz()

    file_picker = ft.FilePicker(on_result=al_seleccionar_imagen)
    page.overlay.append(file_picker)

    def quitar_fondo(e):
        nonlocal usar_fondo, imagen_fondo_b64
        usar_fondo = False
        imagen_fondo_b64 = None
        actualizar_interfaz()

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
        
        dlg = ft.AlertDialog(
            title=ft.Text("Historial de Operaciones"),
            content=contenido,
            actions=[ft.TextButton("Cerrar", on_click=lambda _: page.close(dlg))],
        )
        page.open(dlg)

    # --- LÓGICA DE LA CALCULADORA ---
    linea_text = ft.Text(value="", size=20, text_align=ft.TextAlign.RIGHT)
    
    display = ft.TextField(
        value="0", text_align=ft.TextAlign.RIGHT,
        text_style=ft.TextStyle(size=36),
        bgcolor="transparent", border=ft.InputBorder.NONE,
        content_padding=0, read_only=True, multiline=False, 
    )

    def copiar_resultado(e):
        page.set_clipboard(display.value)
        page.open(ft.SnackBar(ft.Text("¡Resultado copiado!"), duration=1500))

    display_clickeable = ft.GestureDetector(content=display, on_tap=copiar_resultado)

    def ajustar_tamano_display():
        largo = len(display.value)
        base_size = 26 if en_horizontal else 36
        if largo > 20: display.text_style.size = base_size - 12
        elif largo > 15: display.text_style.size = base_size - 8
        elif largo > 10: display.text_style.size = base_size - 4
        else: display.text_style.size = base_size

    def formatear_decimal(res):
        s = format(res, 'f')
        if '.' in s: s = s.rstrip('0').rstrip('.')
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
                s = f"{res:.15f}".rstrip('0').rstrip('.')
                return s if s else "0"
            return str(res)

    def click(e):
        sonido_clic.play() # Sonido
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
        # --- Lógica de Memoria ---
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
        
        ajustar_tamano_display()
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
            bg = ft.Colors.with_opacity(0.2, ft.Colors.BLACK) if tipo != "acc" else ft.Colors.with_opacity(0.5, ft.Colors.WHITE)
            txt_color = "#FFFFFF" if tipo != "acc" else "#000000"
            borde = ft.border.all(1, ft.Colors.with_opacity(0.3, ft.Colors.WHITE))
        else:
            bg = colores[tipo]
            borde = None
        return bg, txt_color, borde

    def boton(texto, tipo="num", alto=60, size=14):
        bg, txt, borde = get_colores(tipo)
        return ft.Button(
            content=ft.Text(texto, color=txt, size=size, no_wrap=True, text_align=ft.TextAlign.CENTER),
            data=texto, on_click=click, width=75, height=alto,
            style=ft.ButtonStyle(
                bgcolor=bg, shape=ft.RoundedRectangleBorder(radius=15), padding=0, border=borde,
                overlay_color=ft.Colors.with_opacity(0.2, ft.Colors.WHITE) # Animación al presionar
            ),
        )

    # Botones de utilidad superior
    icon_color = "white" if modo_oscuro else "black"
    barra_superior = ft.Row([
        ft.IconButton(icon=ft.Icons.IMAGE, icon_color=icon_color, tooltip="Fondo", on_click=lambda _: file_picker.pick_files(allow_multiple=False, file_type=ft.FilePickerFileType.IMAGE)),
        ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red" if usar_fondo else "transparent", tooltip="Quitar fondo", on_click=quitar_fondo),
        ft.IconButton(icon=ft.Icons.HISTORY, icon_color=icon_color, tooltip="Historial", on_click=mostrar_historial),
        ft.IconButton(icon=ft.Icons.LIGHT_MODE if modo_oscuro else ft.Icons.DARK_MODE, icon_color=icon_color, tooltip="Modo", on_click=alternar_modo),
    ], alignment=ft.MainAxisAlignment.SPACE_AROUND)

    def obtener_display():
        bg_display = ft.Colors.with_opacity(0.3, ft.Colors.BLACK) if usar_fondo else ("#1C1C1C" if modo_oscuro else "#FFFFFF")
        borde_display = ft.Colors.with_opacity(0.5, ft.Colors.WHITE) if usar_fondo else ("#FFFFFF" if modo_oscuro else "#000000")
        linea_text.color = "#A0A0A0" if modo_oscuro else "#666666"
        display.text_style.color = "#FFFFFF" if modo_oscuro or usar_fondo else "#000000"
        
        return ft.Container(
            content=ft.Column(
                [linea_text, display_clickeable], alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                horizontal_alignment=ft.CrossAxisAlignment.END, spacing=0,
            ),
            bgcolor=bg_display, border=ft.Border.all(2, borde_display),
            border_radius=15, padding=ft.Padding.symmetric(horizontal=15, vertical=8),
            width=float("inf"),
        )

    def diseno_vertical():
        page.controls.clear()
        cont_display = obtener_display()
        cont_display.height = 100 
        ajustar_tamano_display()
        page.bgcolor = "#121212" if modo_oscuro else "#F5F5F5"

        grid = ft.Column(
            [
                # Fila de Memoria
                ft.Row([boton("MC", "mem", 35, 12), boton("MR", "mem", 35, 12), boton("M+", "mem", 35, 12), boton("M-", "mem", 35, 12)], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("C", "acc"), boton("⌫", "acc"), boton("%", "op"), boton("÷", "op")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("7"), boton("8"), boton("9"), boton("x", "op")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("4"), boton("5"), boton("6"), boton("-", "op")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("1"), boton("2"), boton("3"), boton("+", "op")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ft.Row([boton("0"), boton("."), boton("π", "cien"), boton("=", "acc")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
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
        cont_display.height = 60 
        ajustar_tamano_display()
        page.bgcolor = "#121212" if modo_oscuro else "#F5F5F5"

        grid = ft.Column(
            [
                ft.Row([boton("MC", "mem", 40, 11), boton("MR", "mem", 40, 11), boton("M+", "mem", 40, 11), boton("M-", "mem", 40, 11), boton("sin(", "cien", 40), boton("cos(", "cien", 40), boton("tan(", "cien", 40), boton("^", "cien", 40)], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                ft.Row([boton("C", "acc", 45), boton("⌫", "acc", 45), boton("%", "op", 45), boton("÷", "op", 45), boton("√(", "cien", 45), boton("log(", "cien", 45), boton("ln(", "cien", 45), boton("!", "cien", 45)], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                ft.Row([boton("7", alto=45), boton("8", alto=45), boton("9", alto=45), boton("x", "op", 45), boton("(", "cien", 45), boton(")", "cien", 45), boton("e", "cien", 45), boton("1/x", "cien", 45)], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                ft.Row([boton("4", alto=45), boton("5", alto=45), boton("6", alto=45), boton("-", "op", 45), boton("1", alto=45), boton("2", alto=45), boton("3", alto=45), boton("+", "op", 45)], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                ft.Row([boton("0", alto=45), boton(".", alto=45), boton("π", "cien", 45), boton("=", "acc", 45), boton("0", alto=45), boton(".", alto=45), boton("π", "cien", 45), boton("=", "acc", 45)], alignment=ft.MainAxisAlignment.CENTER, spacing=6), # Ajuste visual
            ],
            alignment=ft.MainAxisAlignment.SPACE_EVENLY,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
        )
        # En horizontal es mejor mantener 4 filas principales para no saturar, ajustamos
        grid = ft.Column(
            [
                ft.Row([boton("MC", "mem", 40, 11), boton("MR", "mem", 40, 11), boton("M+", "mem", 40, 11), boton("M-", "mem", 40, 11), boton("sin(", "cien", 40), boton("cos(", "cien", 40), boton("tan(", "cien", 40), boton("^", "cien", 40)], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                ft.Row([boton("7", alto=45), boton("8", alto=45), boton("9", alto=45), boton("x", "op", 45), boton("√(", "cien", 45), boton("log(", "cien", 45), boton("ln(", "cien", 45), boton("!", "cien", 45)], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                ft.Row([boton("4", alto=45), boton("5", alto=45), boton("6", alto=45), boton("-", "op", 45), boton("(", "cien", 45), boton(")", "cien", 45), boton("e", "cien", 45), boton("1/x", "cien", 45)], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                ft.Row([boton("1", alto=45), boton("2", alto=45), boton("3", alto=45), boton("+", "op", 45), boton("C", "acc", 45), boton("⌫", "acc", 45), boton("%", "op", 45), boton("÷", "op", 45)], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                ft.Row([boton("0", alto=45), boton(".", alto=45), boton("π", "cien", 45), boton("=", "acc", 45)], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
            ],
            alignment=ft.MainAxisAlignment.SPACE_EVENLY,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
        )

        columna = ft.Column([barra_superior, cont_display, grid], spacing=5, expand=True)
        aplicar_fondo(columna)

    def aplicar_fondo(columna):
        if usar_fondo and imagen_fondo_b64:
            fondo = ft.Container(image_src=f"data:image/png;base64,{imagen_fondo_b64}", image_fit=ft.ImageFit.COVER, expand=True)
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