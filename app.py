"""Prototipo de seguimiento de trámites académicos - Primera demostración (semana 6).
Funciones implementadas: F1 (registro con requisitos), F3 (cambio de estado),
F4 (consulta pública por código) y F7 (inicio de sesión por rol, básico).
Datos ficticios únicamente (D15)."""
import os
import secrets
import sqlite3
from datetime import datetime
from functools import wraps

from flask import Flask, g, redirect, render_template, request, session, url_for, flash
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("TRAMITES_DB", os.path.join(BASE_DIR, "tramites.db"))

ESTADOS = ["Recibida", "En preparación", "En firma", "Lista", "Entregada"]
ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sin 0/O ni 1/I/L para evitar confusiones

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", secrets.token_hex(16))


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config.get("DB_PATH", DB_PATH))
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as f:
        db.executescript(f.read())
    db.commit()


def generar_codigo():
    db = get_db()
    while True:
        codigo = "".join(secrets.choice(ALFABETO) for _ in range(6))
        if not db.execute("SELECT 1 FROM solicitud WHERE codigo=?", (codigo,)).fetchone():
            return codigo


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def login_requerido(rol=None):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            if "usuario" not in session:
                flash("Inicie sesión para continuar.", "warning")
                return redirect(url_for("login"))
            if rol and session.get("rol") != rol:
                flash("Su rol no tiene permiso para esta operación.", "danger")
                return redirect(url_for("panel"))
            return fn(*a, **kw)
        return wrapper
    return deco


@app.route("/")
def inicio():
    return redirect(url_for("consulta"))


# ---------- F4: consulta pública por código (RF-04) ----------
@app.route("/consulta", methods=["GET", "POST"])
def consulta():
    resultado, error, codigo = None, None, ""
    if request.method == "POST":
        codigo = request.form.get("codigo", "").strip().upper()
        if len(codigo) != 6 or any(c not in ALFABETO for c in codigo):
            error = "El código debe tener 6 caracteres. Revise e intente de nuevo."
        else:
            resultado = get_db().execute(
                "SELECT s.codigo, t.nombre AS tipo, s.estado, s.actualizado "
                "FROM solicitud s JOIN tipo_tramite t ON t.id=s.tipo_id WHERE s.codigo=?",
                (codigo,),
            ).fetchone()
            if resultado is None:
                error = "No se encontró un trámite con ese código."
    return render_template("consulta.html", resultado=resultado, error=error,
                           codigo=codigo, estados=ESTADOS)


# ---------- F7: inicio de sesión (RF-08, versión básica) ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form.get("usuario", "")
        p = request.form.get("clave", "")
        fila = get_db().execute("SELECT * FROM usuario WHERE usuario=?", (u,)).fetchone()
        if fila and check_password_hash(fila["clave_hash"], p):
            session.clear()
            session["usuario"], session["rol"] = fila["usuario"], fila["rol"]
            return redirect(url_for("panel"))
        flash("Usuario o contraseña incorrectos.", "danger")
    return render_template("login.html")


@app.route("/salir")
def salir():
    session.clear()
    return redirect(url_for("consulta"))


@app.route("/panel")
@login_requerido()
def panel():
    filas = get_db().execute(
        "SELECT s.*, t.nombre AS tipo FROM solicitud s JOIN tipo_tramite t ON t.id=s.tipo_id "
        "ORDER BY s.id DESC").fetchall()
    return render_template("panel.html", filas=filas, estados=ESTADOS)


# ---------- F1: registro único con requisitos por tipo (RF-01, RF-02) ----------
@app.route("/registrar", methods=["GET", "POST"])
@login_requerido(rol="secretaria")
def registrar():
    db = get_db()
    tipos = db.execute("SELECT * FROM tipo_tramite ORDER BY nombre").fetchall()
    tipo_sel = request.values.get("tipo_id", type=int)
    requisitos = []
    if tipo_sel:
        requisitos = db.execute("SELECT * FROM requisito WHERE tipo_id=? ORDER BY orden",
                                (tipo_sel,)).fetchall()
    if request.method == "POST" and request.form.get("accion") == "guardar":
        marcados = request.form.getlist("req")
        if len(marcados) < len(requisitos):
            flash("Faltan requisitos por verificar. La solicitud no se registró.", "warning")
        else:
            codigo = generar_codigo()
            fecha = request.form.get("fecha") or datetime.now().strftime("%Y-%m-%d")
            t = ahora()
            cur = db.execute(
                "INSERT INTO solicitud(codigo, tipo_id, fecha_recepcion, estado, actualizado) "
                "VALUES (?,?,?,?,?)", (codigo, tipo_sel, fecha, "Recibida", t))
            db.execute("INSERT INTO historial(solicitud_id, estado, fecha_hora, usuario) VALUES (?,?,?,?)",
                       (cur.lastrowid, "Recibida", t, session["usuario"]))
            db.commit()
            flash(f"Solicitud registrada. Código de consulta: {codigo}", "success")
            return redirect(url_for("panel"))
    return render_template("registrar.html", tipos=tipos, tipo_sel=tipo_sel, requisitos=requisitos,
                           hoy=datetime.now().strftime("%Y-%m-%d"))


# ---------- F3: cambio de estado con historial (RF-05, parcial) ----------
@app.route("/estado/<int:sid>", methods=["POST"])
@login_requerido()
def cambiar_estado(sid):
    db = get_db()
    s = db.execute("SELECT * FROM solicitud WHERE id=?", (sid,)).fetchone()
    if s is None:
        flash("Solicitud no encontrada.", "danger")
        return redirect(url_for("panel"))
    idx = ESTADOS.index(s["estado"])
    if idx == len(ESTADOS) - 1:
        flash("La solicitud ya fue entregada.", "info")
        return redirect(url_for("panel"))
    nuevo = ESTADOS[idx + 1]
    # la dirección solo puede sacar de firma; la secretaría hace el resto
    if (s["estado"] == "En firma") != (session["rol"] == "direccion"):
        flash("Su rol no puede realizar este cambio de estado.", "danger")
        return redirect(url_for("panel"))
    t = ahora()
    db.execute("UPDATE solicitud SET estado=?, actualizado=? WHERE id=?", (nuevo, t, sid))
    db.execute("INSERT INTO historial(solicitud_id, estado, fecha_hora, usuario) VALUES (?,?,?,?)",
               (sid, nuevo, t, session["usuario"]))
    db.commit()
    flash(f"Solicitud {s['codigo']} pasó a «{nuevo}».", "success")
    return redirect(url_for("panel"))


@app.route("/historial/<int:sid>")
@login_requerido()
def historial(sid):
    db = get_db()
    s = db.execute("SELECT s.*, t.nombre AS tipo FROM solicitud s JOIN tipo_tramite t ON t.id=s.tipo_id "
                   "WHERE s.id=?", (sid,)).fetchone()
    h = db.execute("SELECT * FROM historial WHERE solicitud_id=? ORDER BY id", (sid,)).fetchall()
    return render_template("historial.html", s=s, h=h)


@app.cli.command("init-db")
def init_db_cmd():
    """Crea la base y carga datos ficticios."""
    init_db()
    db = get_db()
    for u, rol in [("secretaria", "secretaria"), ("direccion", "direccion")]:
        db.execute("INSERT INTO usuario(usuario, clave_hash, rol) VALUES (?,?,?)",
                   (u, generate_password_hash(os.environ.get("CLAVE_DEMO", "demo2026")), rol))
    db.commit()
    print("Base creada con datos ficticios.")


if __name__ == "__main__":
    app.run(debug=False, port=5000)
