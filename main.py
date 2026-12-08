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

    # --- HISTORIAL Y PANTALLA ---
    linea_text = ft.Text(value="", size=18, color="#a0a0a0", text_align=ft.TextAlign.RIGHT)
    linea_container = ft.Container(
        content=linea_text,
        alignment=ft.alignment.center_right,
        padding=ft.padding.only(right=15, top=5, bottom=5),
        width=float("inf"),
    )

    # La pantalla principal (multiline=False evita que el texto se rompa)
    display = ft.TextField(
        value="0", text_align=ft.TextAlign.RIGHT,
        text_style=ft.TextStyle(size=36, color="white"),
        bgcolor="#16213e", border_color="#e94560", read_only=True,
        multiline=False, 
        border_radius=10,
    )

    def ajustar_tamano_display():
        largo = len(display.value)
        # Ajustamos el tamaño de la letra si el número es muy largo
        if largo > 20: display.text_style.size = 20
        elif largo > 15: display.text_style.size = 26
        elif largo > 10: display.text_style.size = 32
        else: display.text_style.size = 36

    def formatear_decimal(res):
        s = format(res, 'f')
        if '.' in s:
            s = s.rstrip('0').rstrip('.')
        return s if s else "0"

    def calcular(exp_original):
        exp = (exp_original.replace("x", "*").replace("÷", "/")
               .replace("^", "**").replace("π", "pi").replace("%", "/100"))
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

    # --- BOTÓN CON TAMAÑO FIJO (No se estira nunca) ---
    def boton(texto, color="#0f3460"):
        return ft.ElevatedButton(
            content=ft.Text(texto, color="white", size=16),
            data=texto,
            on_click=click,
            width=75,      # Ancho exacto
            height=60,     # Alto exacto
            style=ft.ButtonStyle(
                bgcolor=color,
                shape=ft.RoundedRectangleBorder(radius=15),
            ),
        )

    # === DISEÑO VERTICAL (4 Columnas) ===
    def diseno_vertical():
        page.controls.clear()
        display.height = 140 # Rectángulo Grande
        ajustar_tamano_display()

        page.add(
            ft.Column(
                [
                    linea_container,
                    display,
                    ft.Row([boton("C", "#e94560"), boton("⌫", "#e94560"), boton("%", "#533483"), boton("÷", "#533483")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                    ft.Row([boton("7"), boton("8"), boton("9"), boton("x", "#533483")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                    ft.Row([boton("4"), boton("5"), boton("6"), boton("-", "#533483")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                    ft.Row([boton("1"), boton("2"), boton("3"), boton("+", "#533483")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                    ft.Row([boton("0"), boton("."), boton("π", "#533483"), boton("=", "#e94560")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                    ft.Row([boton("sin("), boton("cos("), boton("tan("), boton("^")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                    ft.Row([boton("sqrt("), boton("log("), boton("ln("), boton("!")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                    ft.Row([boton("("), boton(")"), boton("e"), boton("1/x")], alignment=ft.MainAxisAlignment.CENTER, spacing=8),
                ],
                alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
            )
        )
        page.update()

    # === DISEÑO HORIZONTAL (8 Columnas, mismos botones) ===
    def diseno_horizontal():
        page.controls.clear()
        display.height = 80 # Más bajito para que quepan las filas
        ajustar_tamano_display()

        # Agrupamos los mismos 32 botones en filas de 8
        page.add(
            ft.Column(
                [
                    linea_container,
                    display,
                    ft.Row([boton("C", "#e94560"), boton("⌫", "#e94560"), boton("%", "#533483"), boton("÷", "#533483"), 
                            boton("sin("), boton("cos("), boton("tan("), boton("^")], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                    
                    ft.Row([boton("7"), boton("8"), boton("9"), boton("x", "#533483"), 
                            boton("sqrt("), boton("log("), boton("ln("), boton("!")], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                    
                    ft.Row([boton("4"), boton("5"), boton("6"), boton("-", "#533483"), 
                            boton("("), boton(")"), boton("e"), boton("1/x")], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                    
                    ft.Row([boton("1"), boton("2"), boton("3"), boton("+", "#533483"), 
                            boton("0"), boton("."), boton("π", "#533483"), boton("=", "#e94560")], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                ],
                alignment=ft.MainAxisAlignment.SPACE_EVENLY,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
            )
        )
        page.update()

    en_horizontal = None

    def al_redimensionar(e):
        nonlocal en_horizontal
        es_ahora_horizontal = page.width > page.height
        if es_ahora_horizontal != en_horizontal:
            en_horizontal = es_ahora_horizontal
            if en_horizontal: diseno_horizontal()
            else: diseno_vertical()

    page.on_resize = al_redimensionar

    if page.width > page.height:
        en_horizontal = True
        diseno_horizontal()
    else:
        en_horizontal = False
        diseno_vertical()

ft.app(target=main)