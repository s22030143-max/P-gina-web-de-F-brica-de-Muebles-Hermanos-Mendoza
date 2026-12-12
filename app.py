"""Fábrica de Muebles Hermanos Mendoza.

Sitio web con Flask y SQLite: inicio, catálogo y pedidos guardados en base de datos.

Ejecutar en desarrollo:
    .venv\\Scripts\\python.exe app.py
"""

import mimetypes
import os
import re
import secrets
import smtplib
import uuid
from datetime import datetime, timedelta
from email.message import EmailMessage
from functools import wraps
from urllib.parse import quote

from flask import (
    Flask,
    Response,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
RUTA_DB = os.path.join(BASE_DIR, "muebles.db").replace("\\", "/")

URI_BD = os.environ.get("DATABASE_URL", f"sqlite:///{RUTA_DB}")
if URI_BD.startswith("postgres://"):
    URI_BD = "postgresql://" + URI_BD[len("postgres://") :]

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "cambia-esta-clave-antes-de-publicar"),
    SQLALCHEMY_DATABASE_URI=URI_BD,
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    MAX_CONTENT_LENGTH=5 * 1024 * 1024,
)

db = SQLAlchemy(app)

# Cuenta de administrador inicial. Cambia estas credenciales antes de publicar.
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "HermanosMendoza@gmail.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "mendoza2026")
CARPETA_IMAGENES = os.path.join(BASE_DIR, "static", "img")
EXTENSIONES_IMAGEN = {"png", "jpg", "jpeg", "webp", "svg"}
MONEDA = "$"
# Correo para recuperar contraseñas. La clave se configura en correo_config.bat.
CORREO_SMTP = os.environ.get("CORREO_SMTP", "smtp.gmail.com")
CORREO_SMTP_PUERTO = int(os.environ.get("CORREO_SMTP_PUERTO", "587"))
CORREO_USUARIO = os.environ.get("CORREO_USUARIO", "hermanosmendoza@gmail.com")
CORREO_CLAVE = os.environ.get("CORREO_CLAVE", "")
CORREO_REMITENTE = os.environ.get("CORREO_REMITENTE", CORREO_USUARIO)
MINUTOS_RECUPERACION = 30
ESTADOS_CLIENTE = {
    "nuevo": "Por confirmar",
    "por_atender": "En proceso",
    "atendido": "Tu pedido está listo",
}


# ---------------------------------------------------------------------------
# Modelos
# ---------------------------------------------------------------------------

class Usuario(db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(200), nullable=False)
    rol = db.Column(db.String(20), nullable=False, default="cliente")
    activo = db.Column(db.Boolean, default=True, nullable=False)
    creado_en = db.Column(db.DateTime, nullable=False, default=datetime.now)
    recuperaciones = db.relationship(
        "Recuperacion",
        back_populates="usuario",
        cascade="all, delete-orphan",
    )


class Recuperacion(db.Model):
    __tablename__ = "recuperaciones"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(
        db.Integer, db.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False
    )
    token = db.Column(db.String(120), nullable=False, unique=True, index=True)
    creado_en = db.Column(db.DateTime, nullable=False, default=datetime.now)
    expira_en = db.Column(db.DateTime, nullable=False)
    usado = db.Column(db.Boolean, default=False, nullable=False)

    usuario = db.relationship("Usuario", back_populates="recuperaciones")


class Imagen(db.Model):
    """Fotos subidas desde el panel. Se guardan en la base para sobrevivir reinicios."""

    __tablename__ = "imagenes"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(200), nullable=False, unique=True, index=True)
    contenido = db.Column(db.LargeBinary, nullable=False)
    tipo = db.Column(db.String(60), nullable=False, default="image/png")
    creado_en = db.Column(db.DateTime, nullable=False, default=datetime.now)


class Ajuste(db.Model):
    """Configuración general del sitio (por ahora, el modo mantenimiento)."""

    __tablename__ = "ajustes"

    id = db.Column(db.Integer, primary_key=True)
    mantenimiento = db.Column(db.Boolean, default=False, nullable=False)


class Producto(db.Model):
    __tablename__ = "productos"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    descripcion = db.Column(db.Text, nullable=False)
    precio = db.Column(db.Integer, nullable=False)
    categoria = db.Column(db.String(60), nullable=False)
    imagen = db.Column(db.String(200), nullable=False)
    destacado = db.Column(db.Boolean, default=False, nullable=False)
    color = db.Column(db.String(60), default="", nullable=False)
    color_hex = db.Column(db.String(20), default="#b08a4f", nullable=False)

    pedidos = db.relationship("Pedido", back_populates="producto")
    colores = db.relationship(
        "ColorProducto",
        back_populates="producto",
        cascade="all, delete-orphan",
        order_by="ColorProducto.id",
    )


class ColorProducto(db.Model):
    __tablename__ = "producto_colores"

    id = db.Column(db.Integer, primary_key=True)
    producto_id = db.Column(
        db.Integer, db.ForeignKey("productos.id", ondelete="CASCADE"), nullable=False
    )
    nombre = db.Column(db.String(60), nullable=False)
    hex = db.Column(db.String(20), nullable=False)

    producto = db.relationship("Producto", back_populates="colores")


class Pedido(db.Model):
    __tablename__ = "pedidos"

    id = db.Column(db.Integer, primary_key=True)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"))
    producto_nombre = db.Column(db.String(120), nullable=False)
    precio_unitario = db.Column(db.Integer, nullable=False)
    cantidad = db.Column(db.Integer, nullable=False, default=1)
    nombre_cliente = db.Column(db.String(120), nullable=False)
    telefono = db.Column(db.String(40), nullable=False)
    email = db.Column(db.String(120))
    ciudad = db.Column(db.String(120), nullable=False)
    mensaje = db.Column(db.Text)
    estado = db.Column(db.String(20), nullable=False, default="nuevo")
    creado_en = db.Column(db.DateTime, nullable=False, default=datetime.now)

    producto = db.relationship("Producto", back_populates="pedidos")

    @property
    def total(self):
        return self.precio_unitario * self.cantidad


@app.template_filter("precio")
def formato_precio(valor):
    return f"{MONEDA} {int(valor):,}".replace(",", ".")


# ---------------------------------------------------------------------------
# Datos iniciales del catálogo
# ---------------------------------------------------------------------------

PRODUCTOS_INICIALES = [
    {
        "nombre": "Mesa de comedor Algarrobo",
        "categoria": "Comedor",
        "precio": 1250,
        "imagen": "mesa-algarrobo.svg",
        "color": "Algarrobo natural",
        "color_hex": "#b4864f",
        "destacado": True,
        "descripcion": "Mesa de madera maciza para seis personas, con acabado natural y detalles hechos a mano.",
    },
    {
        "nombre": "Silla artesanal Olivo",
        "categoria": "Sillas",
        "precio": 320,
        "imagen": "silla-olivo.svg",
        "color": "Olivo claro",
        "color_hex": "#9aa06a",
        "destacado": True,
        "descripcion": "Estructura de madera con asiento tejido en fibra natural. Ligera, firme y cómoda.",
    },
    {
        "nombre": "Armario Pinar",
        "categoria": "Recámaras",
        "precio": 980,
        "imagen": "armario-pinar.svg",
        "color": "Pino claro",
        "color_hex": "#d2b184",
        "destacado": False,
        "descripcion": "Ropero de tres puertas con estantes y cajones interiores, en madera de pino.",
    },
    {
        "nombre": "Cama Bosque",
        "categoria": "Recámaras",
        "precio": 1480,
        "imagen": "cama-bosque.svg",
        "color": "Nogal oscuro",
        "color_hex": "#6b4a32",
        "destacado": True,
        "descripcion": "Cama matrimonial con cabecero tallado y estructura reforzada de madera maciza.",
    },
    {
        "nombre": "Aparador Nogal",
        "categoria": "Living",
        "precio": 760,
        "imagen": "aparador-nogal.svg",
        "color": "Nogal",
        "color_hex": "#7b5236",
        "destacado": False,
        "descripcion": "Mueble auxiliar con puertas corredizas y terminación cálida en nogal.",
    },
    {
        "nombre": "Escritorio Cedro",
        "categoria": "Oficina",
        "precio": 690,
        "imagen": "escritorio-cedro.svg",
        "color": "Cedro",
        "color_hex": "#a8714a",
        "destacado": False,
        "descripcion": "Escritorio con cajonera y amplia superficie de trabajo, ideal para espacios pequeños.",
    },
    {
        "nombre": "Cocina integral Roble",
        "categoria": "Cocina",
        "precio": 2200,
        "imagen": "cocina-integral.svg",
        "color": "Roble dorado",
        "color_hex": "#c69b5f",
        "destacado": False,
        "descripcion": "Muebles de cocina a medida con frentes de madera, herrajes de calidad y acabados resistentes.",
    },
    {
        "nombre": "Cama infantil Nube",
        "categoria": "Muebles infantiles",
        "precio": 780,
        "imagen": "cama-infantil.svg",
        "color": "Blanco y rosa",
        "color_hex": "#e7c9ce",
        "destacado": False,
        "descripcion": "Cama infantil con cabecero en forma de casita, pensada para cuartos pequeños y llenos de imaginación.",
    },
]

COLORES_INICIALES = {
    "Mesa de comedor Algarrobo": [
        ("Algarrobo natural", "#b4864f"),
        ("Nogal oscuro", "#6b4a32"),
        ("Blanco envejecido", "#e8ded1"),
    ],
    "Silla artesanal Olivo": [
        ("Olivo claro", "#9aa06a"),
        ("Roble dorado", "#c69b5f"),
        ("Negro mate", "#2b2b2b"),
    ],
    "Armario Pinar": [
        ("Pino claro", "#d2b184"),
        ("Pino oscuro", "#a97c4c"),
        ("Blanco", "#f2eee8"),
    ],
    "Cama Bosque": [
        ("Nogal oscuro", "#6b4a32"),
        ("Cedro", "#a8714a"),
        ("Natural", "#c9a06b"),
    ],
    "Aparador Nogal": [
        ("Nogal", "#7b5236"),
        ("Algarrobo", "#b4864f"),
        ("Negro", "#2b2b2b"),
    ],
    "Escritorio Cedro": [
        ("Cedro", "#a8714a"),
        ("Roble", "#c69b5f"),
        ("Nogal", "#6b4a32"),
    ],
    "Cocina integral Roble": [
        ("Roble dorado", "#c69b5f"),
        ("Blanco", "#f2eee8"),
        ("Gris perla", "#a9a3a0"),
    ],
    "Cama infantil Nube": [
        ("Blanco y rosa", "#e7c9ce"),
        ("Blanco", "#f2eee8"),
        ("Pino claro", "#d2b184"),
    ],
}


def asegurar_columnas_producto():
    """Agrega columnas nuevas a bases de datos creadas antes de esta versión."""
    columnas = {columna["name"] for columna in inspect(db.engine).get_columns("productos")}
    nuevas = {
        "color": "VARCHAR(60) DEFAULT '' NOT NULL",
        "color_hex": "VARCHAR(20) DEFAULT '#b08a4f' NOT NULL",
    }
    for nombre, definicion in nuevas.items():
        if nombre not in columnas:
            db.session.execute(
                text(f"ALTER TABLE productos ADD COLUMN {nombre} {definicion}")
            )
    db.session.commit()


def inicializar_base():
    """Crea las tablas, actualiza columnas y carga los datos iniciales."""
    with app.app_context():
        db.create_all()
        asegurar_columnas_producto()

        if db.session.get(Ajuste, 1) is None:
            db.session.add(Ajuste(id=1, mantenimiento=False))

        if Producto.query.count() == 0:
            db.session.add_all(Producto(**datos) for datos in PRODUCTOS_INICIALES)
        db.session.flush()

        for producto in Producto.query.all():
            if not producto.color:
                producto.color = producto.nombre
                producto.color_hex = "#b08a4f"
            colores = COLORES_INICIALES.get(
                producto.nombre,
                [(producto.color, producto.color_hex)],
            )
            existentes = {color.nombre.lower() for color in producto.colores}
            for nombre, hex_color in colores:
                if len(producto.colores) >= 3:
                    break
                if nombre.lower() not in existentes:
                    producto.colores.append(
                        ColorProducto(nombre=nombre, hex=hex_color)
                    )
                    existentes.add(nombre.lower())

        correo_admin = ADMIN_EMAIL.strip().lower()
        if not Usuario.query.filter_by(email=correo_admin).first():
            db.session.add(
                Usuario(
                    nombre="Administrador",
                    email=correo_admin,
                    password_hash=generate_password_hash(ADMIN_PASSWORD),
                    rol="admin",
                )
            )
        db.session.commit()


inicializar_base()


def enviar_correo(destinatario, asunto, contenido):
    """Envía un correo por gmail. Devuelve (enviado, motivo)."""
    if not CORREO_CLAVE:
        return False, "sin_configurar"

    mensaje = EmailMessage()
    mensaje["Subject"] = asunto
    mensaje["From"] = CORREO_REMITENTE
    mensaje["To"] = destinatario
    mensaje.set_content(contenido)

    try:
        with smtplib.SMTP(CORREO_SMTP, CORREO_SMTP_PUERTO, timeout=20) as servidor:
            servidor.starttls()
            servidor.login(CORREO_USUARIO, CORREO_CLAVE)
            servidor.send_message(mensaje)
        return True, None
    except Exception:
        app.logger.exception("No se pudo enviar el correo de recuperación")
        return False, "error"


def texto_estado_cliente(pedido):
    """Texto que ve el cliente según el estado interno del pedido."""
    return ESTADOS_CLIENTE.get(pedido.estado, "Por confirmar")


def url_whatsapp(pedido):
    """Enlace de WhatsApp con el aviso ya escrito para el cliente."""
    if pedido is None:
        return None
    numero = re.sub(r"\D", "", pedido.telefono or "")
    if numero.startswith("00"):
        numero = numero[2:]
    if len(numero) == 10:
        numero = "52" + numero
    if not 8 <= len(numero) <= 15:
        return None

    mensaje = (
        f"Hola {pedido.nombre_cliente}, tu pedido #{pedido.id} de "
        f"{pedido.producto_nombre} ya está listo en Hermanos Mendoza. "
        f"Coordinamos la entrega en {pedido.ciudad}. ¡Gracias!"
    )
    return f"https://wa.me/{numero}?text={quote(mensaje)}"


@app.context_processor
def utilidades():
    return {
        "anio_actual": datetime.now().year,
        "moneda": MONEDA,
        "usuario": usuario_actual(),
        "url_whatsapp": url_whatsapp,
        "mantenimiento_activo": en_mantenimiento(),
    }


# ---------------------------------------------------------------------------
# Acceso a la página (cliente o administrador)
# ---------------------------------------------------------------------------

def destino_seguro(valor, por_defecto="inicio"):
    """Devuelve una ruta interna; ignora enlaces a otros sitios."""
    if valor and valor.startswith("/") and not valor.startswith("//") and "\\" not in valor:
        return valor
    return url_for(por_defecto)


def usuario_actual():
    if not session.get("usuario_id"):
        return None
    return db.session.get(Usuario, session["usuario_id"])


def en_mantenimiento():
    """Indica si el sitio está cerrado por mantenimiento."""
    ajuste = db.session.get(Ajuste, 1)
    return bool(ajuste and ajuste.mantenimiento)


@app.before_request
def aplicar_mantenimiento():
    """Muestra el aviso a los visitantes, pero deja entrar al administrador."""
    if request.path.startswith(("/static/", "/imagen/")):
        return None
    if not en_mantenimiento():
        return None
    if session.get("rol") == "admin":
        return None
    if request.path.startswith(("/acceso", "/salir")):
        return None
    return (
        render_template("mantenimiento.html"),
        503,
        {"Retry-After": "3600", "Cache-Control": "no-store"},
    )


def requiere_acceso(funcion):
    @wraps(funcion)
    def envoltura(*args, **kwargs):
        if not session.get("usuario_id"):
            return redirect(url_for("acceso", next=request.full_path.rstrip("?")))
        return funcion(*args, **kwargs)

    return envoltura


def requiere_admin(funcion):
    @wraps(funcion)
    def envoltura(*args, **kwargs):
        if not session.get("usuario_id"):
            return redirect(url_for("acceso", next=request.full_path.rstrip("?")))
        if session.get("rol") != "admin":
            flash("Esa sección es solamente para el administrador.", "error")
            return redirect(url_for("inicio"))
        return funcion(*args, **kwargs)

    return envoltura


@app.route("/acceso", methods=["GET", "POST"])
def acceso():
    correo = ""

    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        clave = request.form.get("clave", "")
        usuario = Usuario.query.filter_by(email=correo).first()

        if not usuario or not usuario.activo or not check_password_hash(usuario.password_hash, clave):
            mensaje = "Correo o contraseña incorrectos. Inténtalo de nuevo."
            if correo == ADMIN_EMAIL.strip().lower():
                mensaje += " Si el navegador rellenó los campos, bórralos y escríbelos otra vez."
            flash(mensaje, "error")
        else:
            session["usuario_id"] = usuario.id
            session["rol"] = usuario.rol
            session["nombre_usuario"] = usuario.nombre
            flash(f"Bienvenido, {usuario.nombre}.", "ok")
            return redirect(destino_seguro(request.form.get("next")))

    return render_template(
        "acceso.html",
        correo=correo,
        next=request.form.get("next", request.args.get("next", "")),
    )


@app.route("/recuperar", methods=["GET", "POST"])
def recuperar():
    """Envía un enlace temporal para actualizar la contraseña."""
    correo = ""
    enlace_prueba = None

    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        usuario = Usuario.query.filter_by(email=correo, activo=True).first()

        if usuario:
            token = secrets.token_urlsafe(32)
            db.session.add(
                Recuperacion(
                    usuario_id=usuario.id,
                    token=token,
                    expira_en=datetime.now() + timedelta(minutes=MINUTOS_RECUPERACION),
                )
            )
            db.session.commit()

            enlace = url_for("restablecer", token=token, _external=True)
            contenido = (
                f"Hola {usuario.nombre}:\n\n"
                "Recibimos una solicitud para actualizar tu contraseña en "
                "Fábrica de Muebles Hermanos Mendoza.\n\n"
                f"Abre este enlace para elegir una contraseña nueva:\n{enlace}\n\n"
                f"El enlace funciona durante {MINUTOS_RECUPERACION} minutos y "
                "solo se puede usar una vez.\n\n"
                "Si no fuiste tú, ignora este mensaje; tu contraseña sigue igual.\n\n"
                "Hermanos Mendoza\n"
            )
            enviado, motivo = enviar_correo(
                correo, "Recupera tu contraseña · Hermanos Mendoza", contenido
            )
            if not enviado and motivo == "sin_configurar":
                enlace_prueba = enlace
            elif not enviado:
                flash(
                    "No se pudo enviar el correo. Inténtalo de nuevo más tarde.",
                    "error",
                )

        flash(
            "Si el correo está registrado, enviamos un enlace para actualizar "
            "tu contraseña. Revisa tu bandeja de entrada y la carpeta de spam.",
            "ok",
        )

    return render_template(
        "recuperar.html", correo=correo, enlace_prueba=enlace_prueba
    )


@app.route("/restablecer/<token>", methods=["GET", "POST"])
def restablecer(token):
    """Pone la contraseña nueva cuando el enlace es válido."""
    recuperacion = Recuperacion.query.filter_by(token=token, usado=False).first()
    if not recuperacion or recuperacion.expira_en < datetime.now():
        flash("El enlace no es válido o ya venció. Pide uno nuevo.", "error")
        return redirect(url_for("recuperar"))

    usuario = db.session.get(Usuario, recuperacion.usuario_id)
    if not usuario or not usuario.activo:
        flash("El enlace no es válido. Pide uno nuevo.", "error")
        return redirect(url_for("recuperar"))

    if request.method == "POST":
        clave = request.form.get("clave", "")
        confirmar = request.form.get("confirmar", "")
        errores = []
        if len(clave) < 6:
            errores.append("La contraseña debe tener al menos 6 caracteres.")
        if clave != confirmar:
            errores.append("Las contraseñas no coinciden.")

        if errores:
            for error in errores:
                flash(error, "error")
        else:
            usuario.password_hash = generate_password_hash(clave)
            Recuperacion.query.filter_by(usuario_id=usuario.id).update({"usado": True})
            db.session.commit()
            session.clear()
            flash("Contraseña actualizada. Ya puedes entrar con la nueva.", "ok")
            return redirect(url_for("acceso"))

    return render_template(
        "restablecer.html", token=token, correo=usuario.email, nombre=usuario.nombre
    )


@app.route("/registro", methods=["GET", "POST"])
def registro():
    if session.get("usuario_id"):
        return redirect(url_for("inicio"))

    form = {}
    if request.method == "POST":
        form = request.form
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip().lower()
        clave = request.form.get("clave", "")
        confirmar = request.form.get("confirmar", "")

        errores = []
        if len(nombre) < 2:
            errores.append("Escribe tu nombre.")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
            errores.append("Escribe un correo electrónico válido.")
        if len(clave) < 6:
            errores.append("La contraseña debe tener al menos 6 caracteres.")
        if clave != confirmar:
            errores.append("Las contraseñas no coinciden.")
        if not errores and Usuario.query.filter_by(email=correo).first():
            errores.append("Ya existe una cuenta con ese correo.")

        if errores:
            for error in errores:
                flash(error, "error")
        else:
            usuario = Usuario(
                nombre=nombre,
                email=correo,
                password_hash=generate_password_hash(clave),
                rol="cliente",
            )
            db.session.add(usuario)
            db.session.commit()
            session["usuario_id"] = usuario.id
            session["rol"] = "cliente"
            session["nombre_usuario"] = usuario.nombre
            flash("Cuenta creada. Ya puedes explorar el catálogo.", "ok")
            return redirect(url_for("inicio"))

    return render_template("registro.html", form=form)


@app.get("/login")
def login():
    """Enlace antiguo: lleva a la nueva pantalla de acceso."""
    return redirect(url_for("acceso"))


@app.get("/admin")
@requiere_admin
def admin_inicio():
    """Atajo al panel del administrador."""
    return redirect(url_for("admin_modelos"))


@app.get("/salir")
def salir():
    session.clear()
    flash("Cerraste sesión correctamente.", "ok")
    return redirect(url_for("acceso"))


@app.errorhandler(413)
def imagen_demasiado_grande(error):
    flash("La imagen es demasiado grande. Usa un archivo de menos de 5 MB.", "error")
    return redirect(url_for("admin_modelos"))


# ---------------------------------------------------------------------------
# Páginas de la tienda (solo para usuarios con sesión iniciada)
# ---------------------------------------------------------------------------

@app.route("/")
@requiere_acceso
def inicio():
    destacados = (
        Producto.query.filter_by(destacado=True).order_by(Producto.id).limit(3).all()
    )
    return render_template("index.html", destacados=destacados)


@app.route("/catalogo")
@requiere_acceso
def catalogo():
    categoria = request.args.get("categoria", "").strip()
    nuevos = request.args.get("nuevos") == "1"
    categorias = categorias_catalogo()

    consulta = Producto.query
    if nuevos:
        consulta = consulta.filter_by(destacado=True)
    if categoria in categorias:
        consulta = consulta.filter_by(categoria=categoria)
    else:
        categoria = ""

    productos = consulta.order_by(Producto.destacado.desc(), Producto.nombre).all()
    return render_template(
        "catalogo.html",
        productos=productos,
        categorias=categorias,
        categoria_actual=categoria,
        nuevos=nuevos,
    )


@app.route("/pedido", methods=["GET", "POST"])
@requiere_acceso
def pedido():
    if request.args.get("nuevo"):
        session.pop("pedido_confirmado", None)
        return redirect(url_for("pedido"))

    productos = Producto.query.order_by(Producto.nombre).all()
    confirmado = None

    pedido_id = session.get("pedido_confirmado")
    if pedido_id:
        confirmado = db.session.get(Pedido, pedido_id)

    estado_texto = texto_estado_cliente(confirmado) if confirmado else "Sin pedido"
    enlace_whatsapp = url_whatsapp(confirmado) if confirmado else None

    producto_seleccionado = request.args.get("producto", type=int)
    form = {}

    if request.method == "POST":
        form = request.form
        producto_id = request.form.get("producto_id", type=int)
        cantidad = request.form.get("cantidad", type=int) or 0
        nombre = request.form.get("nombre", "").strip()
        telefono = request.form.get("telefono", "").strip()
        email = request.form.get("email", "").strip()
        ciudad = request.form.get("ciudad", "").strip()
        mensaje = request.form.get("mensaje", "").strip()

        producto = db.session.get(Producto, producto_id) if producto_id else None
        errores = []

        if producto is None:
            errores.append("Elige un mueble del catálogo.")
        if not 1 <= cantidad <= 20:
            errores.append("La cantidad debe estar entre 1 y 20.")
        if len(nombre) < 2:
            errores.append("Escribe tu nombre completo.")
        if len(telefono) < 6:
            errores.append("Escribe un teléfono de contacto válido.")
        if not ciudad:
            errores.append("Indica tu ciudad o zona de entrega.")
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            errores.append("El correo electrónico no parece válido.")

        if errores:
            for error in errores:
                flash(error, "error")
            return render_template(
                "pedido.html",
                productos=productos,
                confirmado=None,
                form=form,
                producto_seleccionado=producto_id,
                estado_texto="Sin pedido",
                enlace_whatsapp=None,
            )

        nuevo = Pedido(
            producto_id=producto.id,
            producto_nombre=producto.nombre,
            precio_unitario=producto.precio,
            cantidad=cantidad,
            nombre_cliente=nombre,
            telefono=telefono,
            email=email or None,
            ciudad=ciudad,
            mensaje=mensaje or None,
        )
        db.session.add(nuevo)
        db.session.commit()
        session["pedido_confirmado"] = nuevo.id
        return redirect(url_for("pedido"))

    return render_template(
        "pedido.html",
        productos=productos,
        confirmado=confirmado,
        form=form,
        producto_seleccionado=producto_seleccionado,
        estado_texto=estado_texto,
        enlace_whatsapp=enlace_whatsapp,
    )


# ---------------------------------------------------------------------------
# Panel del taller (solamente administrador)
# ---------------------------------------------------------------------------

def categorias_catalogo():
    return [
        fila[0]
        for fila in db.session.query(Producto.categoria)
        .distinct()
        .order_by(Producto.categoria)
        .all()
    ]


def guardar_imagen(archivo, obligatoria=True):
    """Guarda una imagen subida. Devuelve (nombre_archivo, error)."""
    if not archivo or not archivo.filename:
        if obligatoria:
            return None, "Elige una imagen para subir."
        return None, None

    nombre_seguro = secure_filename(archivo.filename)
    extension = os.path.splitext(nombre_seguro)[1].lower().lstrip(".")
    if extension not in EXTENSIONES_IMAGEN:
        return None, "Formato no permitido. Usa una imagen PNG, JPG, WEBP o SVG."

    nombre = f"modelo-{uuid.uuid4().hex[:12]}.{extension}"
    contenido = archivo.read()
    tipo = mimetypes.guess_type(nombre)[0] or "application/octet-stream"
    db.session.add(Imagen(nombre=nombre, contenido=contenido, tipo=tipo))
    db.session.commit()
    return nombre, None


def borrar_imagen(nombre):
    """Quita una foto guardada en la base o en la carpeta estática."""
    if not nombre:
        return
    fila = Imagen.query.filter_by(nombre=nombre).first()
    if fila:
        db.session.delete(fila)
        db.session.commit()
    ruta = os.path.join(CARPETA_IMAGENES, nombre)
    if os.path.isfile(ruta):
        os.remove(ruta)


@app.get("/imagen/<path:nombre>")
def imagen(nombre):
    """Sirve las fotos subidas; las ilustraciones siguen viniendo de static/."""
    fila = Imagen.query.filter_by(nombre=nombre).first()
    if fila:
        return Response(fila.contenido, mimetype=fila.tipo)
    return send_from_directory(CARPETA_IMAGENES, nombre)


def colores_del_formulario():
    """Devuelve las filas de colores enviadas, para conservarlas si hay error."""
    return [
        {"nombre": nombre.strip(), "hex": hex_color.strip() or "#b08a4f"}
        for nombre, hex_color in zip(
            request.form.getlist("color_nombre[]"),
            request.form.getlist("color_hex[]"),
        )
    ]


def leer_datos_producto():
    datos = {
        "nombre": request.form.get("nombre", "").strip(),
        "descripcion": request.form.get("descripcion", "").strip(),
        "precio": request.form.get("precio", type=int),
        "categoria": request.form.get("categoria", "").strip(),
        "destacado": bool(request.form.get("destacado")),
    }
    errores = []
    if len(datos["nombre"]) < 3:
        errores.append("Escribe el nombre del modelo.")
    if len(datos["descripcion"]) < 10:
        errores.append("Escribe una descripción un poco más larga.")
    if not datos["precio"] or datos["precio"] <= 0:
        errores.append("Indica un precio válido.")
    if not datos["categoria"]:
        errores.append("Indica la categoría del mueble.")

    nombres = request.form.getlist("color_nombre[]")
    hexadecimales = request.form.getlist("color_hex[]")
    colores = []
    nombres_vistos = set()
    hex_vistos = set()

    for nombre, hex_color in zip(nombres, hexadecimales):
        nombre = nombre.strip()
        hex_color = hex_color.strip()
        if not nombre:
            continue
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", hex_color):
            hex_color = "#b08a4f"
        if nombre.lower() in nombres_vistos or hex_color.lower() in hex_vistos:
            continue
        nombres_vistos.add(nombre.lower())
        hex_vistos.add(hex_color.lower())
        colores.append({"nombre": nombre, "hex": hex_color})

    if len(colores) < 3:
        errores.append("Agrega al menos 3 colores diferentes para el mueble.")

    datos["color"] = colores[0]["nombre"] if colores else ""
    datos["color_hex"] = colores[0]["hex"] if colores else "#b08a4f"
    return datos, colores, errores


@app.route("/admin/modelos")
@requiere_admin
def admin_modelos():
    productos = Producto.query.order_by(Producto.id).all()
    return render_template("admin_modelos.html", productos=productos)


@app.post("/admin/mantenimiento")
@requiere_admin
def admin_mantenimiento():
    ajuste = db.session.get(Ajuste, 1)
    if ajuste is None:
        ajuste = Ajuste(id=1, mantenimiento=False)
        db.session.add(ajuste)
    ajuste.mantenimiento = not ajuste.mantenimiento
    db.session.commit()

    if ajuste.mantenimiento:
        flash(
            "Modo mantenimiento activado. Los visitantes verán el aviso; tú "
            "puedes seguir usando el panel para desactivarlo.",
            "ok",
        )
    else:
        flash("Modo mantenimiento desactivado. La página vuelve a estar abierta.", "ok")
    return redirect(url_for("admin_modelos"))


@app.route("/admin/modelos/nuevo", methods=["GET", "POST"])
@requiere_admin
def admin_modelo_nuevo():
    form = {}
    colores_form = colores_del_formulario() if request.method == "POST" else None
    if request.method == "POST":
        form = request.form
        datos, colores, errores = leer_datos_producto()
        nombre_imagen = None
        if not errores:
            nombre_imagen, error_imagen = guardar_imagen(request.files.get("imagen"))
            if error_imagen:
                errores.append(error_imagen)

        if errores:
            for error in errores:
                flash(error, "error")
        else:
            producto = Producto(**datos, imagen=nombre_imagen)
            producto.colores = [ColorProducto(**color) for color in colores]
            db.session.add(producto)
            db.session.commit()
            flash(f'Modelo "{datos["nombre"]}" agregado al catálogo.', "ok")
            return redirect(url_for("admin_modelos"))

    return render_template(
        "admin_modelo_nuevo.html",
        categorias=categorias_catalogo(),
        form=form,
        colores_form=colores_form,
    )


@app.route("/admin/modelos/<int:producto_id>/editar", methods=["GET", "POST"])
@requiere_admin
def admin_modelo_editar(producto_id):
    producto = db.get_or_404(Producto, producto_id)
    form = {}
    colores_form = (
        colores_del_formulario() if request.method == "POST" else producto.colores
    )

    if request.method == "POST":
        form = request.form
        datos, colores, errores = leer_datos_producto()
        nombre_imagen = None
        if not errores:
            nombre_imagen, error_imagen = guardar_imagen(
                request.files.get("imagen"), obligatoria=False
            )
            if error_imagen:
                errores.append(error_imagen)

        if errores:
            for error in errores:
                flash(error, "error")
        else:
            for campo, valor in datos.items():
                setattr(producto, campo, valor)
            producto.colores = [ColorProducto(**color) for color in colores]
            anterior = producto.imagen
            if nombre_imagen:
                producto.imagen = nombre_imagen
            db.session.commit()
            if nombre_imagen:
                borrar_imagen(anterior)
            flash("Modelo actualizado correctamente.", "ok")
            return redirect(url_for("admin_modelos"))

    return render_template(
        "admin_modelo_editar.html",
        producto=producto,
        categorias=categorias_catalogo(),
        form=form,
        colores_form=colores_form,
    )


@app.route("/admin/modelos/<int:producto_id>/imagen", methods=["GET", "POST"])
@requiere_admin
def admin_modelo_imagen(producto_id):
    producto = db.get_or_404(Producto, producto_id)

    if request.method == "POST":
        nombre_imagen, error = guardar_imagen(request.files.get("imagen"))
        if error:
            flash(error, "error")
        else:
            anterior = producto.imagen
            producto.imagen = nombre_imagen
            db.session.commit()
            borrar_imagen(anterior)
            flash("Imagen actualizada correctamente.", "ok")
            return redirect(url_for("admin_modelos"))

    return render_template("admin_modelo_imagen.html", producto=producto)


@app.post("/admin/modelos/<int:producto_id>/destacado")
@requiere_admin
def admin_modelo_destacado(producto_id):
    producto = db.get_or_404(Producto, producto_id)
    producto.destacado = not producto.destacado
    db.session.commit()
    aviso = (
        "ahora aparece en «Nuevos modelos»"
        if producto.destacado
        else "ya no aparece en «Nuevos modelos»"
    )
    flash(f"{producto.nombre} {aviso}.", "ok")
    return redirect(url_for("admin_modelos"))


@app.post("/admin/modelos/<int:producto_id>/eliminar")
@requiere_admin
def admin_modelo_eliminar(producto_id):
    producto = db.get_or_404(Producto, producto_id)
    nombre = producto.nombre
    imagen = producto.imagen
    for pedido in Pedido.query.filter_by(producto_id=producto.id).all():
        pedido.producto_id = None
    db.session.delete(producto)
    db.session.commit()
    borrar_imagen(imagen)
    flash(f'Modelo "{nombre}" eliminado del catálogo.', "ok")
    return redirect(url_for("admin_modelos"))


@app.route("/admin/pedidos")
@requiere_admin
def admin_pedidos():
    pedidos = Pedido.query.order_by(Pedido.creado_en.desc()).all()
    grupos = {"nuevo": [], "por_atender": [], "atendido": []}
    for pedido in pedidos:
        grupos.setdefault(pedido.estado, []).append(pedido)

    return render_template(
        "admin_pedidos.html",
        pedidos=pedidos,
        nuevos=grupos["nuevo"],
        por_atender=grupos["por_atender"],
        atendidos=grupos["atendido"],
        cantidad_total=len(pedidos),
        cantidad_nuevos=len(grupos["nuevo"]),
        cantidad_por_atender=len(grupos["por_atender"]),
        cantidad_atendidos=len(grupos["atendido"]),
    )


@app.post("/admin/pedidos/<int:pedido_id>/confirmar")
@requiere_admin
def confirmar_pedido(pedido_id):
    pedido = db.get_or_404(Pedido, pedido_id)
    pedido.estado = "por_atender"
    db.session.commit()
    flash(f"Pedido #{pedido.id} confirmado. Ahora está en «Por atender».", "ok")
    return redirect(url_for("admin_pedidos"))


@app.post("/admin/pedidos/<int:pedido_id>/atender")
@requiere_admin
def atender_pedido(pedido_id):
    pedido = db.get_or_404(Pedido, pedido_id)
    pedido.estado = "atendido"
    db.session.commit()
    flash(
        f"Pedido #{pedido.id} de {pedido.nombre_cliente} marcado como atendido. "
        "Se abrió WhatsApp con el aviso listo; si no se abrió, usa «Avisar por WhatsApp».",
        "ok",
    )
    return redirect(url_for("admin_pedidos"))


@app.route("/admin/cambiar-clave", methods=["GET", "POST"])
@requiere_admin
def admin_cambiar_clave():
    if request.method == "POST":
        actual = request.form.get("actual", "")
        nueva = request.form.get("nueva", "")
        confirmar = request.form.get("confirmar", "")
        administrador = usuario_actual()

        errores = []
        if not check_password_hash(administrador.password_hash, actual):
            errores.append("La contraseña actual no es correcta.")
        if len(nueva) < 6:
            errores.append("La nueva contraseña debe tener al menos 6 caracteres.")
        if nueva != confirmar:
            errores.append("Las contraseñas nuevas no coinciden.")
        if nueva and nueva == actual:
            errores.append("Escribe una contraseña nueva, diferente de la actual.")

        if errores:
            for error in errores:
                flash(error, "error")
        else:
            administrador.password_hash = generate_password_hash(nueva)
            db.session.commit()
            flash("Contraseña actualizada correctamente.", "ok")
            return redirect(url_for("admin_modelos"))

    return render_template("admin_cambiar_clave.html")


@app.cli.command("cargar-catalogo")
def cargar_catalogo():
    """Crea o actualiza los productos del catálogo sin borrar los pedidos."""
    for datos in PRODUCTOS_INICIALES:
        producto = Producto.query.filter_by(nombre=datos["nombre"]).first()
        if producto is None:
            db.session.add(Producto(**datos))
        else:
            for campo, valor in datos.items():
                setattr(producto, campo, valor)
    db.session.commit()
    print(f"Catálogo actualizado: {Producto.query.count()} productos.")


if __name__ == "__main__":
    # En local usamos el 5001 (el 5000 está reservado en Windows).
    # En Render, gunicorn usa el puerto que indica la variable PORT.
    puerto = int(os.environ.get("PORT", "5001"))
    depuracion = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=depuracion, port=puerto)
