import flet as ft
import math
import re
from decimal import Decimal, getcontext

getcontext().prec = 28

def main(page: ft.Page):
    page.title = "Calculadora Cientifica"
    page.bgcolor = "#1a1a2e"
    page.theme_mode = ft.ThemeMode.DARK
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.padding = 10

    # --- HISTORIAL Y PANTALLA (DENTRO DE LA CAJA) ---
    # Historial más grande y claro
    linea_text = ft.Text(value="", size=20, color="#e0e0e0", text_align=ft.TextAlign.RIGHT)

    # El TextField transparente
    display = ft.TextField(
        value="0", text_align=ft.TextAlign.RIGHT,
        text_style=ft.TextStyle(size=38, color="white"),
        bgcolor="transparent", 
        border=ft.InputBorder.NONE,
        content_padding=0,
        read_only=True,
        multiline=False, 
    )

    # Contenedor rojo con padding para que no se pegue a los bordes
    display_container = ft.Container(
        content=ft.Column(
            [linea_text, display],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            horizontal_alignment=ft.CrossAxisAlignment.END,
            spacing=0,
        ),
        bgcolor="#16213e",
        border=ft.border.all(1, "#e94560"),
        border_radius=10,
        padding=ft.padding.symmetric(horizontal=15, vertical=10), # Márgenes internos
        width=float("inf"),
    )

    def ajustar_tamano_display():
        largo = len(display.value)
        es_horizontal = page.width > page.height
        base_size = 28 if es_horizontal else 38
        
        if largo > 20: display.text_style.size = base_size - 14
        elif largo > 15: display.text_style.size = base_size - 10
        elif largo > 10: display.text_style.size = base_size - 6
        else: display.text_style.size = base_size

    def formatear_decimal(res):
        s = format(res, 'f')
        if '.' in s:
            s = s.rstrip('0').rstrip('.')
        return s if s else "0"

    def calcular(exp_original):
        exp = (exp_original.replace("x", "*").replace("÷", "/")
               .replace("^", "**").replace("π", "pi").replace("%", "/100")
               .replace("√", "sqrt")) 
        exp = re.sub(r'(\d+)!', r'math.factorial(\1)', exp)
        
        if not any(f in exp for f in ["sin", "cos", "tan", "sqrt", "log", "ln", "factorial"]):
            exp_dec = re.sub(r'(\d+\.?\d*)', r'Decimal("\1")', exp)
            res = eval(exp_dec, {"__builtins__": None}, {"Decimal": Decimal})
            return formatear_decimal(res)
        else:
            res = eval(exp, {"__builtins__": None}, {
                "sin": lambda x: math.sin(math.radians(x)),
                "cos": lambda x: math.cos(math.radians(x)),
                "tan": lambda x: math.tan(math.radians(x)),
                "asin": lambda x: math.degrees(math.asin(x)),
                "acos": lambda x: math.degrees(math.acos(x)),
                "atan": lambda x: math.degrees(math.atan(x)),
                "sqrt": math.sqrt, "log": math.log10, "ln": math.log,
                "pi": math.pi, "e": math.e, "math": math, "abs": abs,
            })
            if isinstance(res, float):
                if res.is_integer():
                    return str(int(res))
                s = f"{res:.15f}".rstrip('0').rstrip('.')
                return s if s else "0"
            return str(res)

    def click(e):
        btn = e.control.data
        if btn == "C":
            display.value = "0"
            linea_text.value = ""
        elif btn == "⌫":
            display.value = display.value[:-1] if len(display.value) > 1 else "0"
        elif btn == "=":
            try:
                exp_o = display.value
                res = calcular(exp_o)
                linea_text.value = exp_o + " ="
                display.value = res
            except Exception:
                display.value = "Error"
        elif btn == "1/x":
            try:
                v = Decimal(display.value) if display.value not in ["Error", "0"] else Decimal("0")
                res = Decimal("1") / v
                display.value = formatear_decimal(res)
            except Exception:
                display.value = "Error"
        else:
            if display.value in ("0", "Error"):
                display.value = btn
            else:
                display.value += btn
        
        ajustar_tamano_display()
        page.update()

    def boton(texto, color="#0f3460"):
        return ft.ElevatedButton(
            content=ft.Text(texto, color="white", size=16),
            data=texto,
            on_click=click,
            width=75,
            height=65, # Mismo tamaño en ambos modos
            style=ft.ButtonStyle(
                bgcolor=color,
                shape=ft.RoundedRectangleBorder(radius=15),
            ),
        )

    # === DISEÑO VERTICAL (4 Columnas) ===
    def diseno_vertical():
        page.controls.clear()
        display_container.height = 130 # Un poco más compacto
        ajustar_tamano_display()

        page.add(
            ft.Column(
                [
                    display_container,
                    # Usamos SPACE_EVENLY para que los botones llenen la pantalla vertical
                    ft.Column(
                        [
                            ft.Row([boton("C", "#e94560"), boton("⌫", "#e94560"), boton("%", "#533483"), boton("÷", "#533483")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                            ft.Row([boton("7"), boton("8"), boton("9"), boton("x", "#533483")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                            ft.Row([boton("4"), boton("5"), boton("6"), boton("-", "#533483")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                            ft.Row([boton("1"), boton("2"), boton("3"), boton("+", "#533483")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                            ft.Row([boton("0"), boton("."), boton("π", "#533483"), boton("=", "#e94560")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                            ft.Row([boton("sin("), boton("cos("), boton("tan("), boton("^")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                            ft.Row([boton("√("), boton("log("), boton("ln("), boton("!")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                            ft.Row([boton("("), boton(")"), boton("e"), boton("1/x")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_EVENLY, # Distribuye el espacio
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        expand=True,
                    )
                ],
                alignment=ft.MainAxisAlignment.START,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                expand=True,
            )
        )
        page.update()

    # === DISEÑO HORIZONTAL (8 Columnas) ===
    def diseno_horizontal():
        page.controls.clear()
        display_container.height = 80 # Caja más baja para dejar espacio a las filas
        ajustar_tamano_display()

        page.add(
            ft.Column(
                [
                    display_container,
                    ft.Column(
                        [
                            ft.Row([boton("C", "#e94560"), boton("⌫", "#e94560"), boton("%", "#533483"), boton("÷", "#533483"), 
                                    boton("sin("), boton("cos("), boton("tan("), boton("^")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                            
                            ft.Row([boton("7"), boton("8"), boton("9"), boton("x", "#533483"), 
                                    boton("√("), boton("log("), boton("ln("), boton("!")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                            
                            ft.Row([boton("4"), boton("5"), boton("6"), boton("-", "#533483"), 
                                    boton("("), boton(")"), boton("e"), boton("1/x")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                            
                            ft.Row([boton("1"), boton("2"), boton("3"), boton("+", "#533483"), 
                                    boton("0"), boton("."), boton("π", "#533483"), boton("=", "#e94560")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        expand=True,
                    )
                ],
                alignment=ft.MainAxisAlignment.START,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                expand=True,
            )
        )
        page.update()

    en_horizontal = None

    # Usamos e.width y e.height del evento para asegurar que detecte el giro
    def al_redimensionar(e):
        nonlocal en_horizontal
        es_ahora_horizontal = e.width > e.height
        if es_ahora_horizontal != en_horizontal:
            en_horizontal = es_ahora_horizontal
            if en_horizontal: diseno_horizontal()
            else: diseno_vertical()

    page.on_resize = al_redimensionar

    # Carga inicial
    if page.width > page.height:
        en_horizontal = True
        diseno_horizontal()
    else:
        en_horizontal = False
        diseno_vertical()

ft.app(target=main)