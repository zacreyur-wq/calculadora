import flet as ft
import math
import re
from decimal import Decimal, getcontext

# LIBRERIA DE DECIMALES - precision alta, sin errores de 0.30000004
getcontext().prec = 28

def main(page: ft.Page):
    page.title = "Calculadora Cientifica"
    page.bgcolor = "#1a1a2e"
    page.window_width = 400
    page.window_height = 720
    page.theme_mode = ft.ThemeMode.DARK
    page.horizontal_alignment = "center"

    # LINEA DE ARRIBA - historial
    linea = ft.Text(value="", size=18, color="#a0a0a0", text_align=ft.TextAlign.RIGHT)
    # PANTALLA PRINCIPAL
    display = ft.TextField(
        value="0", text_align=ft.TextAlign.RIGHT, text_size=42,
        color="white", bgcolor="#16213e", border_color="#e94560", read_only=True,
    )

    def calcular_con_decimales(exp_original):
        # Reemplazos basicos
        exp = exp_original.replace("x", "*").replace("÷", "/").replace("^", "**").replace("π", "pi").replace("%", "/100")
        # 5! -> factorial
        exp = re.sub(r'(\d+)!', r'math.factorial(\1)', exp)
        # 1/x -> 1/(x) lo maneja el boton
        # Convertir numeros a Decimal para operaciones basicas exactas
        # Si es solo suma/resta/multi/div, usar Decimal directo
        if not any(f in exp for f in ["sin", "cos", "tan", "sqrt", "log", "ln", "factorial", "asin", "acos", "atan"]):
            # Solo basicas: usar Decimal
            # Cambiar numeros por Decimal("numero")
            exp_dec = re.sub(r'(\d+\.?\d*)', r'Decimal("\1")', exp)
            resultado = eval(exp_dec, {"__builtins__": None}, {"Decimal": Decimal})
            return str(resultado.normalize())
        else:
            # Cientifica: usar float pero con Decimal para redondear bien
            resultado = eval(exp, {"__builtins__": None}, {
                "sin": lambda x: math.sin(math.radians(x)),
                "cos": lambda x: math.cos(math.radians(x)),
                "tan": lambda x: math.tan(math.radians(x)),
                "asin": lambda x: math.degrees(math.asin(x)),
                "acos": lambda x: math.degrees(math.acos(x)),
                "atan": lambda x: math.degrees(math.atan(x)),
                "sqrt": math.sqrt,
                "log": math.log10,
                "ln": math.log,
                "pi": math.pi,
                "e": math.e,
                "math": math,
                "abs": abs,
            })
            # Redondear con Decimal para quitar el 0.30000004
            d = Decimal(str(resultado)).quantize(Decimal("0.00000001")).normalize()
            return str(d)

    def click(e):
        btn = e.control.data
        if btn == "C":
            display.value = "0"
            linea.value = ""
        elif btn == "⌫":
            display.value = display.value[:-1] if len(display.value) > 1 else "0"
        elif btn == "=":
            try:
                exp_original = display.value
                res = calcular_con_decimales(exp_original)
                linea.value = exp_original + " ="
                display.value = res
            except Exception as ex:
                display.value = "Error"
        elif btn == "1/x":
            try:
                v = Decimal(display.value) if display.value not in ["Error", "0"] else Decimal("0")
                display.value = str((Decimal("1") / v).normalize())
            except:
                display.value = "Error"
        else:
            if display.value == "0" or display.value == "Error":
                display.value = btn
            else:
                display.value += btn
        page.update()

    def boton(texto, color="#0f3460"):
        return ft.ElevatedButton(
            text=texto, data=texto, on_click=click,
            width=80, height=55, bgcolor=color, color="white",
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=15)),
        )

    page.add(
        ft.Column([
            linea,
            display,
            ft.Row([boton("C", "#e94560"), boton("⌫", "#e94560"), boton("%", "#533483"), boton("÷", "#533483")], alignment="center"),
            ft.Row([boton("7"), boton("8"), boton("9"), boton("x", "#533483")], alignment="center"),
            ft.Row([boton("4"), boton("5"), boton("6"), boton("-", "#533483")], alignment="center"),
            ft.Row([boton("1"), boton("2"), boton("3"), boton("+", "#533483")], alignment="center"),
            ft.Row([boton("0"), boton("."), boton("π", "#533483"), boton("=", "#e94560")], alignment="center"),
            ft.Row([boton("sin("), boton("cos("), boton("tan("), boton("^")], alignment="center"),
            ft.Row([boton("sqrt("), boton("log("), boton("ln("), boton("!")], alignment="center"),
            ft.Row([boton("("), boton(")"), boton("e"), boton("1/x")], alignment="center"),
        ], alignment="center", spacing=5)
    )

ft.app(target=main)
