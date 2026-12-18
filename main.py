import flet as ft
import flet_permission_handler as fph
import math
import re
import base64
import io
import os
from PIL import Image, ImageOps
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

    # --- PERMISOS ---
    ph = fph.PermissionHandler()
    page.services.append(ph)

    async def abrir_ajustes_app():
        try:
            await ph.open_app_settings()
        except Exception as ex:
            mostrar_mensaje(f"No se pudo abrir Ajustes: {ex}", 3000)

    # --- GALERÍA DIRECTA ---
    def buscar_fotos_en_galeria():
        bases = []
        for b in [os.environ.get("EXTERNAL_STORAGE"), "/storage/emulated/0", "/sdcard"]:
            if b and os.path.exists(b) and b not in bases:
                bases.append(b)

        subcarpetas = [
            "DCIM", "DCIM/Camera", "Pictures", "Pictures/Screenshots",
            "Screenshots", "Download", "Downloads",
            "WhatsApp/Media/WhatsApp Images",
            "Android/media/com.whatsapp/WhatsApp/Media/WhatsApp Images",
            "Android/media/org.telegram.messenger/Telegram/Telegram Images",
        ]
        exts = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
        encontradas = []
        vistas = set()

        def agregar_archivo(full):
            try:
                real = os.path.realpath(full)
                if real in vistas:
                    return
                vistas.add(real)
                encontradas.append((os.path.getmtime(full), full))
            except Exception:
                pass

        for base in bases:
            for sub in subcarpetas:
                ruta = os.path.join(base, sub)
                if not os.path.exists(ruta):
                    continue
                try:
                    for root, dirs, files in os.walk(ruta):
                        dirs[:] = [d for d in dirs if not d.startswith(".")]
                        for f in files:
                            if f.lower().endswith(exts):
                                agregar_archivo(os.path.join(root, f))
                except Exception:
                    pass

        if not encontradas:
            for base in bases:
                try:
                    for root, dirs, files in os.walk(base):
                        dirs[:] = [d for d in dirs if d not in (".thumbnails", ".cache") and not d.startswith(".")]
                        for f in files:
                            if f.lower().endswith(exts):
                                agregar_archivo(os.path.join(root, f))
                                if len(encontradas) >= 60:
                                    break
                        if len(encontradas) >= 60:
                            break
                except Exception:
                    pass

        encontradas.sort(key=lambda x: x[0], reverse=True)
        return [ruta for _, ruta in encontradas[:40]]

    def crear_miniatura_b64(ruta):
        with open(ruta, "rb") as f:
            img = Image.open(io.BytesIO(f.read()))
            img = ImageOps.exif_transpose(img)
            img.thumbnail((120, 120), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.convert("RGB").save(buf, format="JPEG", quality=70)
            return base64.b64encode(buf.getvalue()).decode("utf-8")

    def cargar_fondo_desde_ruta(ruta):
        nonlocal imagen_fondo_b64, usar_fondo
        try:
            with open(ruta, "rb") as f:
                bytes_img = f.read()
            img = Image.open(io.BytesIO(bytes_img))
            img = ImageOps.exif_transpose(img)
            img.thumbnail((1080, 1920), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.convert("RGB").save(buf, format="JPEG", quality=85)
            imagen_fondo_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
            usar_fondo = True
            actualizar_interfaz()
            mostrar_mensaje("¡Imagen cargada!", 1500)
        except Exception as ex:
            mostrar_mensaje(f"Error al cargar foto: {ex}", 4000)

    def abrir_dialogo_galeria(fotos):
        if not fotos:
            dlg_vacio = ft.AlertDialog(
                title=ft.Text("No se encontraron fotos"),
                content=ft.Text(
                    "No se pudieron listar fotos en la galería.\n\n"
                    "Ve a Ajustes > Aplicaciones > Calculadora > Permisos y activa "
                    "'Archivos y medios' o 'Acceso a todos los archivos'."
                ),
                actions=[
                    ft.TextButton("Abrir Ajustes", on_click=lambda e: page.run_task(abrir_ajustes_app)),
                    ft.TextButton("Cerrar", on_click=lambda e: cerrar_dlg(dlg_vacio)),
                ],
            )
            page.overlay.append(dlg_vacio)
            dlg_vacio.open = True
            page.update()
            return

        controles = []
        errores = []
        for ruta in fotos:
            try:
                thumb = crear_miniatura_b64(ruta)
                controles.append(
                    ft.GestureDetector(
                        on_tap=lambda e, r=ruta: seleccionar_foto_galeria(r, dlg),
                        content=ft.Container(
                            width=85,
                            height=85,
                            border_radius=8,
                            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                            content=ft.Image(src_base64=thumb, fit=ft.ImageFit.COVER, width=85, height=85),
                        ),
                    )
                )
            except Exception as ex:
                errores.append(f"{os.path.basename(ruta)}: {ex}")

        if not controles:
            detalle = errores[0] if errores else "Error desconocido"
            contenido = ft.Column(
                controls=[
                    ft.Text(
                        f"Se encontraron {len(fotos)} fotos, pero Android bloqueó su lectura.\n\n"
                        f"Detalle: {detalle}\n\n"
                        "Activa 'Acceso a todos los archivos' en Ajustes de la app."
                    ),
                    ft.TextButton("Abrir Ajustes", on_click=lambda e: page.run_task(abrir_ajustes_app)),
                ],
                spacing=10,
            )
        else:
            contenido = ft.Container(
                width=300,
                height=380,
                content=ft.Column(
                    [ft.Row(controls=controles, wrap=True, spacing=8, run_spacing=8)],
                    scroll=ft.ScrollMode.AUTO,
                ),
            )

        dlg = ft.AlertDialog(
            title=ft.Text("Elige una foto de tu galería"),
            content=contenido,
            actions=[ft.TextButton("Cerrar", on_click=lambda e: cerrar_dlg(dlg))],
        )
        page.overlay.append(dlg)
        dlg.open = True
        page.update()

    def seleccionar_foto_galeria(ruta, dlg):
        dlg.open = False
        page.update()
        cargar_fondo_desde_ruta(ruta)

    def cerrar_dlg(dlg):
        dlg.open = False
        page.update()

    async def abrir_galeria_con_permiso(e):
        estado = None
        try:
            estado = await ph.status(fph.Permission.PHOTOS)
        except Exception:
            estado = None

        if estado != fph.PermissionStatus.GRANTED:
            try:
                estado = await ph.request(fph.Permission.PHOTOS)
            except Exception as ex:
                mostrar_mensaje(f"Error pidiendo permiso: {ex}", 4000)
                return

        # Intentar pedir MANAGE_EXTERNAL_STORAGE si existe en la librería
        try:
            if hasattr(fph.Permission, "MANAGE_EXTERNAL_STORAGE"):
                est_all = await ph.status(fph.Permission.MANAGE_EXTERNAL_STORAGE)
                if est_all != fph.PermissionStatus.GRANTED:
                    await ph.request(fph.Permission.MANAGE_EXTERNAL_STORAGE)
        except Exception:
            pass

        if estado == fph.PermissionStatus.GRANTED:
            mostrar_mensaje("Buscando fotos...", 1200)
            fotos = buscar_fotos_en_galeria()
            abrir_dialogo_galeria(fotos)
        else:
            mostrar_mensaje("Permiso denegado. Actívalo en Ajustes > Permisos > Fotos y videos.", 4000)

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
            actions=[ft.TextButton("Cerrar", on_click=lambda e: cerrar_dlg(dlg_hist))],
        )
        page.overlay.append(dlg_hist)
        dlg_hist.open = True
        page.update()

    # --- PANTALLA PRINCIPAL (MANTENIDO IGUAL) ---
    display_text = ft.Text(value="0", size=45, color="#FFFFFF", text_align=ft.TextAlign.RIGHT, no_wrap=True)
    display_row = ft.Row(
        controls=[display_text],
        alignment=ft.MainAxisAlignment.END,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        scroll=ft.ScrollMode.AUTO,
        auto_scroll=True,
        height=75,
    )

    def copiar_resultado(e):
        page.set_clipboard(display_text.value)
        mostrar_mensaje("¡Resultado copiado!", 1500)

    display_clickeable = ft.GestureDetector(content=display_row, on_tap=copiar_resultado)

    def formatear_decimal(res):
        if res == 0:
            return "0"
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
                return formatear_decimal(Decimal(str(res)))
            return str(res)

    def click(e):
        btn = e.control.data
        nonlocal memoria

        if btn == "C":
            display_text.value = "0"
        elif btn == "⌫":
            display_text.value = display_text.value[:-1] if len(display_text.value) > 1 else "0"
        elif btn == "=":
            try:
                exp_o = display_text.value
                res = calcular(exp_o)
                display_text.value = res
                historial_operaciones.append(f"{exp_o} = {res}")
                if len(historial_operaciones) > 20:
                    historial_operaciones.pop(0)
            except Exception:
                display_text.value = "Error"
        elif btn == "1/x":
            try:
                v = Decimal(display_text.value) if display_text.value not in ["Error", "0"] else Decimal("0")
                res = Decimal("1") / v
                display_text.value = formatear_decimal(res)
            except Exception:
                display_text.value = "Error"
        elif btn == "MC":
            memoria = Decimal("0")
        elif btn == "MR":
            display_text.value = str(memoria)
        elif btn == "M+":
            try: memoria += Decimal(display_text.value)
            except Exception: pass
        elif btn == "M-":
            try: memoria -= Decimal(display_text.value)
            except Exception: pass
        else:
            if display_text.value in ("0", "Error"):
                display_text.value = btn
            else:
                display_text.value += btn

        page.update()

    # --- COLORES ---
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
        ft.IconButton(icon=ft.Icons.IMAGE, icon_color=icon_color, tooltip="Poner imagen", on_click=abrir_galeria_con_permiso),
        ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red" if usar_fondo else "#888888", tooltip="Quitar imagen", on_click=quitar_fondo),
        ft.IconButton(icon=ft.Icons.HISTORY, icon_color=icon_color, tooltip="Historial", on_click=mostrar_historial),
        ft.IconButton(icon=ft.Icons.LIGHT_MODE if modo_oscuro else ft.Icons.DARK_MODE, icon_color=icon_color, tooltip="Modo", on_click=alternar_modo),
    ], alignment=ft.MainAxisAlignment.SPACE_AROUND)

    def obtener_display():
        bg_display = ft.Colors.with_opacity(0.4, ft.Colors.BLACK) if usar_fondo else ("#1C1C1C" if modo_oscuro else "#FFFFFF")
        borde_display = ft.Colors.with_opacity(0.5, ft.Colors.WHITE) if usar_fondo else ("#FFFFFF" if modo_oscuro else "#000000")
        display_text.color = "#FFFFFF" if modo_oscuro or usar_fondo else "#000000"

        return ft.Container(
            content=display_clickeable,
            alignment=ft.Alignment.CENTER_RIGHT,
            bgcolor=bg_display,
            border=ft.Border.all(2, borde_display),
            border_radius=15,
            padding=ft.Padding.symmetric(horizontal=15, vertical=12),
            width=float("inf"),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        )

    def diseno_vertical():
        page.controls.clear()
        cont_display = obtener_display()
        cont_display.height = 105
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
        cont_display.height = 85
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
            fondo = ft.Stack(
                controls=[
                    ft.Image(src_base64=imagen_fondo_b64, fit=ft.ImageFit.COVER, expand=True),
                    ft.Container(bgcolor=ft.Colors.with_opacity(0.5, "#000000"), expand=True),
                ],
                expand=True,
            )
            page.add(ft.Stack([fondo, ft.SafeArea(content=columna, expand=True)], expand=True))
        else:
            page.add(ft.SafeArea(content=columna, expand=True))
        page.update()

    def actualizar_interfaz():
        if en_horizontal:
            diseno_horizontal()
        else:
            diseno_vertical()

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