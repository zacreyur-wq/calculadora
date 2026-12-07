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

    linea = ft.Text(value="", size=18, color="#a0a0a0",
                    text_align=ft.TextAlign.RIGHT)
    display = ft.TextField(
        value="0", text_align=ft.TextAlign.RIGHT,
        text_style=ft.TextStyle(size=42, color="white"),
        bgcolor="#16213e", border_color="#e94560", read_only=True,
    )

    def calcular(exp_original):
        exp = (exp_original.replace("x", "*").replace("÷", "/")
               .replace("^", "**").replace("π", "pi").replace("%", "/100"))
        exp = re.sub(r'(\d+)!', r'math.factorial(\1)', exp)
        if not any(f in exp for f in
                   ["sin", "cos", "tan", "sqrt", "log", "ln", "factorial"]):
            exp_dec = re.sub(r'(\d+\.?\d*)', r'Decimal("\1")', exp)
            return str(eval(exp_dec,
                            {"__builtins__": None},
                            {"Decimal": Decimal}).normalize())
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
        return str(Decimal(str(res))
                   .quantize(Decimal("0.00000001")).normalize())

    def click(e):
        btn = e.control.data
        if btn == "C":
            display.value = "0"
            linea.value = ""
        elif btn == "⌫":
            display.value = display.value[:-1] if len(display.value) > 1 else "0"
        elif btn == "=":
            try:
                exp_o = display.value
                res = calcular(exp_o)
                linea.value = exp_o + " ="
                display.value = res
            except Exception:
                display.value = "Error"
        elif btn == "1/x":
            try:
                v = Decimal(display.value) if display.value not in ["Error", "0"] else Decimal("0")
                display.value = str((Decimal("1") / v).normalize())
            except Exception:
                display.value = "Error"
        else:
            if display.value in ("0", "Error"):
                display.value = btn
            else:
                display.value += btn
        page.update()

    # ✅ AQUÍ ESTÁ EL CAMBIO CLAVE: content en vez de text
    def boton(texto, color="#0f3460"):
        return ft.ElevatedButton(
            content=ft.Text(texto, color="white", size=14),
            data=texto,
            on_click=click,
            width=80,
            height=55,
            style=ft.ButtonStyle(
                bgcolor=color,
                shape=ft.RoundedRectangleBorder(radius=15),
            ),
        )

    page.add(
        ft.Column(
            [
                linea,
                display,
                ft.Row([boton("C", "#e94560"), boton("⌫", "#e94560"),
                        boton("%", "#533483"), boton("÷", "#533483")],
                       alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([boton("7"), boton("8"), boton("9"),
                        boton("x", "#533483")],
                       alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([boton("4"), boton("5"), boton("6"),
                        boton("-", "#533483")],
                       alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([boton("1"), boton("2"), boton("3"),
                        boton("+", "#533483")],
                       alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([boton("0"), boton("."), boton("π", "#533483"),
                        boton("=", "#e94560")],
                       alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([boton("sin("), boton("cos("), boton("tan("),
                        boton("^")],
                       alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([boton("sqrt("), boton("log("), boton("ln("),
                        boton("!")],
                       alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([boton("("), boton(")"), boton("e"), boton("1/x")],
                       alignment=ft.MainAxisAlignment.CENTER),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=5,
            scroll=ft.ScrollMode.AUTO,
            expand=True,          # ✅ asegura scroll en móvil
        )
    )


ft.app(target=main)   # ✅ compatible con Flet 0.28
