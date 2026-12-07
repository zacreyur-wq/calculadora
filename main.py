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

    # --- ELEMENTOS VISUALES ---
    # Texto superior (historial)
    linea_text = ft.Text(value="", size=20, color="#a0a0a0", text_align=ft.TextAlign.RIGHT)
    linea_container = ft.Container(
        content=linea_text,
        alignment=ft.alignment.center_right,
        padding=ft.padding.only(right=15, top=10, bottom=5),
        width=float("inf"),
    )

    # Texto del resultado principal (Con auto-ajuste de tamaño)
    display_text = ft.Text(value="0", size=42, color="white", text_align=ft.TextAlign.RIGHT)
    display_container = ft.Container(
        content=display_text,
        bgcolor="#16213e",
        border=ft.border.all(1, "#e94560"),
        border_radius=10,
        padding=ft.padding.symmetric(horizontal=15, vertical=10),
        alignment=ft.alignment.center_right,
        height=110, # Más alto para que se vea imponente
        width=float("inf"),
    )

    def ajustar_tamano_display():
        largo = len(display_text.value)
        if largo > 24: display_text.size = 20
        elif largo > 18: display_text.size = 26
        elif largo > 14: display_text.size = 32
        elif largo > 10: display_text.size = 36
        else: display_text.size = 42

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
                # Usamos 15 decimales para no perder números minúsculos
                s = f"{res:.15f}".rstrip('0').rstrip('.')
                return s if s else "0"
            return str(res)

    def click(e):
        btn = e.control.data
        if btn == "C":
            display_text.value = "0"
            linea_text.value = ""
        elif btn == "⌫":
            display_text.value = display_text.value[:-1] if len(display_text.value) > 1 else "0"
        elif btn == "=":
            try:
                exp_o = display_text.value
                res = calcular(exp_o)
                linea_text.value = exp_o + " ="
                display_text.value = res
            except Exception:
                display_text.value = "Error"
        elif btn == "1/x":
            try:
                v = Decimal(display_text.value) if display_text.value not in ["Error", "0"] else Decimal("0")
                res = Decimal("1") / v
                display_text.value = formatear_decimal(res)
            except Exception:
                display_text.value = "Error"
        else:
            if display_text.value in ("0", "Error"):
                display_text.value = btn
            else:
                display_text.value += btn
        
        ajustar_tamano_display()
        page.update()

    # Botón base (con altura adaptable y expand=True)
    def boton(texto, color="#0f3460", alto=None):
        return ft.ElevatedButton(
            content=ft.Text(texto, color="white", size=16),
            data=texto,
            on_click=click,
            expand=True,
            height=alto,
            style=ft.ButtonStyle(
                bgcolor=color,
                shape=ft.RoundedRectangleBorder(radius=15),
            ),
        )

    # === DISEÑO VERTICAL (Aprovecha todo el alto) ===
    def diseno_vertical():
        page.controls.clear()
        display_container.height = 110
        linea_text.size = 20
        ajustar_tamano_display()

        page.add(
            ft.Column(
                [
                    linea_container,
                    display_container,
                    ft.Row([boton("C", "#e94560"), boton("⌫", "#e94560"), boton("%", "#533483"), boton("÷", "#533483")], expand=True, spacing=8),
                    ft.Row([boton("7"), boton("8"), boton("9"), boton("x", "#533483")], expand=True, spacing=8),
                    ft.Row([boton("4"), boton("5"), boton("6"), boton("-", "#533483")], expand=True, spacing=8),
                    ft.Row([boton("1"), boton("2"), boton("3"), boton("+", "#533483")], expand=True, spacing=8),
                    ft.Row([boton("0"), boton("."), boton("π", "#533483"), boton("=", "#e94560")], expand=True, spacing=8),
                    ft.Row([boton("sin("), boton("cos("), boton("tan("), boton("^")], expand=True, spacing=8),
                    ft.Row([boton("sqrt("), boton("log("), boton("ln("), boton("!")], expand=True, spacing=8),
                    ft.Row([boton("("), boton(")"), boton("e"), boton("1/x")], expand=True, spacing=8),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN, # Distribuye el espacio vertical
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=10,
                expand=True,
            )
        )
        page.update()

    # === DISEÑO HORIZONTAL (8 Columnas y 4 Filas) ===
    def diseno_horizontal():
        page.controls.clear()
        display_container.height = 80
        linea_text.size = 16
        ajustar_tamano_display()

        page.add(
            ft.Column(
                [
                    linea_container,
                    display_container,
                    ft.Row([boton("C", "#e94560", 50), boton("⌫", "#e94560", 50), boton("%", "#533483", 50), boton("÷", "#533483", 50), 
                            boton("sin(", alto=50), boton("cos(", alto=50), boton("tan(", alto=50), boton("^", alto=50)], expand=True, spacing=6),
                    
                    ft.Row([boton("7", alto=50), boton("8", alto=50), boton("9", alto=50), boton("x", "#533483", 50), 
                            boton("sqrt(", alto=50), boton("log(", alto=50), boton("ln(", alto=50), boton("!", alto=50)], expand=True, spacing=6),
                    
                    ft.Row([boton("4", alto=50), boton("5", alto=50), boton("6", alto=50), boton("-", "#533483", 50), 
                            boton("(", alto=50), boton(")", alto=50), boton("e", alto=50), boton("1/x", alto=50)], expand=True, spacing=6),
                    
                    ft.Row([boton("1", alto=50), boton("2", alto=50), boton("3", alto=50), boton("+", "#533483", 50), 
                            boton("0", alto=50), boton(".", alto=50), boton("π", "#533483", 50), boton("=", "#e94560", 50)], expand=True, spacing=6),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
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