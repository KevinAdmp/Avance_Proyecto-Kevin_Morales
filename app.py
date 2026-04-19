# app.py - Sistema de Gestión de Inventario
# Equipo: Kevin_Morales
# Dominio: Sistema de Gestión de Inventario

import os
import time
import mysql.connector
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

# ─── Configuración de BD desde variables de entorno ───────────────────────────
def get_db():
    """Crea y retorna una conexión a la base de datos MySQL."""
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST"),
        user=os.environ.get("DB_USER"),
        password=os.environ.get("DB_PASSWORD"),
        database=os.environ.get("DB_NAME")
    )

# ─── Interfaz HTML principal ──────────────────────────────────────────────────
HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Inventario TechNova</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 900px; margin: 40px auto; padding: 0 20px; background: #f5f5f5; }
        h1 { color: #333; }
        h2 { color: #555; border-bottom: 2px solid #ddd; padding-bottom: 5px; }
        form { background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        input, select { padding: 8px; margin: 5px; border: 1px solid #ccc; border-radius: 4px; width: 200px; }
        button { padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; margin: 5px; }
        button:hover { background: #0056b3; }
        .btn-green { background: #28a745; }
        .btn-green:hover { background: #1e7e34; }
        .btn-red { background: #dc3545; }
        .btn-red:hover { background: #bd2130; }
        #resultado { background: white; padding: 15px; border-radius: 8px; margin-top: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); white-space: pre-wrap; }
        .nav { display: flex; gap: 10px; margin-bottom: 20px; flex-wrap: wrap; }
    </style>
</head>
<body>
    <h1>📦 Sistema de Gestión de Inventario — TechNova</h1>
    <p>Equipo: Kevin_Morales</p>

    <div class="nav">
        <button onclick="consultar('/productos')">Ver Stock Actual</button>
        <button onclick="consultar('/alertas')" class="btn-red">Ver Alertas de Reposición</button>
        <button onclick="consultar('/movimientos')" class="btn-green">Ver Movimientos</button>
    </div>

    <h2>Registrar Producto</h2>
    <form onsubmit="enviarForm(event, '/productos', 'POST')">
        <input name="nombre" placeholder="Nombre del producto" required>
        <input name="categoria" placeholder="Categoría" required>
        <input name="cantidad" type="number" placeholder="Cantidad inicial" required>
        <input name="precio" type="number" step="0.01" placeholder="Precio" required>
        <input name="stock_minimo" type="number" placeholder="Stock mínimo" required>
        <br><button type="submit" class="btn-green">Registrar Producto</button>
    </form>

    <h2>Registrar Movimiento (Entrada / Salida)</h2>
    <form onsubmit="enviarForm(event, '/movimientos', 'POST')">
        <input name="producto_id" type="number" placeholder="ID del producto" required>
        <select name="tipo">
            <option value="entrada">Entrada</option>
            <option value="salida">Salida</option>
        </select>
        <input name="cantidad" type="number" placeholder="Cantidad" required>
        <input name="descripcion" placeholder="Descripción (opcional)">
        <br><button type="submit">Registrar Movimiento</button>
    </form>

    <h2>Resultado</h2>
    <div id="resultado">Aquí aparecerán los resultados...</div>

    <script>
        async function consultar(ruta) {
            document.getElementById('resultado').textContent = 'Cargando...';
            const res = await fetch(ruta);
            const data = await res.json();
            document.getElementById('resultado').textContent = JSON.stringify(data, null, 2);
        }

        async function enviarForm(e, ruta, metodo) {
            e.preventDefault();
            document.getElementById('resultado').textContent = 'Procesando... (puede tardar si hay alerta de reposición)';
            const formData = new FormData(e.target);
            const body = Object.fromEntries(formData.entries());
            const res = await fetch(ruta, {
                method: metodo,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body)
            });
            const data = await res.json();
            document.getElementById('resultado').textContent = JSON.stringify(data, null, 2);
        }
    </script>
</body>
</html>
"""

# ─── RUTA 1: Interfaz HTML principal ─────────────────────────────────────────
@app.route("/")
def index():
    """Retorna la interfaz HTML del sistema."""
    return render_template_string(HTML)


# ─── RUTA 2: Registrar un producto nuevo ─────────────────────────────────────
@app.route("/productos", methods=["POST"])
def registrar_producto():
    """Recibe los datos de un producto y lo guarda en la base de datos."""
    conn = None
    cursor = None
    try:
        data = request.get_json()
        nombre       = data["nombre"]
        categoria    = data["categoria"]
        cantidad     = int(data["cantidad"])
        precio       = float(data["precio"])
        stock_minimo = int(data["stock_minimo"])

        conn   = get_db()
        cursor = conn.cursor()

        # Inserción usando parámetros (nunca concatenación de strings)
        sql = """INSERT INTO productos (nombre, categoria, cantidad, precio, stock_minimo)
                 VALUES (%s, %s, %s, %s, %s)"""
        cursor.execute(sql, (nombre, categoria, cantidad, precio, stock_minimo))
        conn.commit()

        return jsonify({"mensaje": "Producto registrado correctamente", "id": cursor.lastrowid}), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        # Cierre apropiado de conexiones
        if cursor: cursor.close()
        if conn:   conn.close()


# ─── RUTA 3: Consultar stock actual de todos los productos ────────────────────
@app.route("/productos", methods=["GET"])
def consultar_stock():
    """Retorna el stock actual de todos los productos registrados."""
    conn = None
    cursor = None
    try:
        conn   = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM productos ORDER BY nombre ASC")
        productos = cursor.fetchall()

        return jsonify({"total": len(productos), "productos": productos}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if cursor: cursor.close()
        if conn:   conn.close()


# ─── RUTA 4: Registrar entrada o salida de inventario ────────────────────────
@app.route("/movimientos", methods=["POST"])
def registrar_movimiento():
    """
    Registra una entrada o salida de inventario.
    Si es una salida y el stock queda bajo el mínimo,
    genera una alerta de reposición (tarea pesada simulada con sleep).
    """
    conn = None
    cursor = None
    try:
        data        = request.get_json()
        producto_id = int(data["producto_id"])
        tipo        = data["tipo"]           # 'entrada' o 'salida'
        cantidad    = int(data["cantidad"])
        descripcion = data.get("descripcion", "")

        conn   = get_db()
        cursor = conn.cursor(dictionary=True)

        # Verificar que el producto existe y obtener su stock actual
        cursor.execute("SELECT * FROM productos WHERE id = %s", (producto_id,))
        producto = cursor.fetchone()
        if not producto:
            return jsonify({"error": "Producto no encontrado"}), 404

        # Calcular nuevo stock según el tipo de movimiento
        if tipo == "entrada":
            nuevo_stock = producto["cantidad"] + cantidad
        elif tipo == "salida":
            if cantidad > producto["cantidad"]:
                return jsonify({"error": "Stock insuficiente para realizar la salida"}), 400
            nuevo_stock = producto["cantidad"] - cantidad
        else:
            return jsonify({"error": "Tipo debe ser 'entrada' o 'salida'"}), 400

        # Actualizar el stock del producto
        cursor.execute("UPDATE productos SET cantidad = %s WHERE id = %s", (nuevo_stock, producto_id))

        # Registrar el movimiento en la tabla de movimientos
        cursor.execute(
            "INSERT INTO movimientos (producto_id, tipo, cantidad, descripcion) VALUES (%s, %s, %s, %s)",
            (producto_id, tipo, cantidad, descripcion)
        )
        conn.commit()

        alerta_generada = False

        # ── TAREA PESADA: Generar alerta si el stock queda bajo el mínimo ──────
        if tipo == "salida" and nuevo_stock < producto["stock_minimo"]:
            print(f"[ALERTA] Iniciando proceso de reposición para producto {producto_id}...")

            # Simulación de proceso costoso (envío de emails, notificaciones, etc.)
            time.sleep(7)

            mensaje = (f"REPOSICIÓN REQUERIDA: '{producto['nombre']}' tiene {nuevo_stock} unidades "
                       f"(mínimo: {producto['stock_minimo']})")

            cursor.execute(
                """INSERT INTO alertas_reposicion (producto_id, mensaje, stock_actual, stock_minimo)
                   VALUES (%s, %s, %s, %s)""",
                (producto_id, mensaje, nuevo_stock, producto["stock_minimo"])
            )
            conn.commit()
            alerta_generada = True
            print(f"[ALERTA] Alerta de reposición generada para producto {producto_id}")

        return jsonify({
            "mensaje": "Movimiento registrado correctamente",
            "tipo": tipo,
            "stock_anterior": producto["cantidad"],
            "stock_actual": nuevo_stock,
            "alerta_reposicion_generada": alerta_generada
        }), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if cursor: cursor.close()
        if conn:   conn.close()


# ─── RUTA 5: Ver productos bajo stock mínimo (alertas) ───────────────────────
@app.route("/alertas", methods=["GET"])
def ver_alertas():
    """Retorna todas las alertas de reposición no resueltas."""
    conn = None
    cursor = None
    try:
        conn   = get_db()
        cursor = conn.cursor(dictionary=True)

        # JOIN para traer también el nombre del producto
        sql = """
            SELECT a.id, p.nombre AS producto, a.mensaje,
                   a.stock_actual, a.stock_minimo, a.resuelta, a.creado_en
            FROM alertas_reposicion a
            JOIN productos p ON a.producto_id = p.id
            WHERE a.resuelta = FALSE
            ORDER BY a.creado_en DESC
        """
        cursor.execute(sql)
        alertas = cursor.fetchall()

        return jsonify({"total_alertas": len(alertas), "alertas": alertas}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if cursor: cursor.close()
        if conn:   conn.close()


# ─── RUTA 6: Ver historial de movimientos ────────────────────────────────────
@app.route("/movimientos", methods=["GET"])
def ver_movimientos():
    """Retorna el historial completo de movimientos de inventario."""
    conn = None
    cursor = None
    try:
        conn   = get_db()
        cursor = conn.cursor(dictionary=True)

        sql = """
            SELECT m.id, p.nombre AS producto, m.tipo,
                   m.cantidad, m.descripcion, m.creado_en
            FROM movimientos m
            JOIN productos p ON m.producto_id = p.id
            ORDER BY m.creado_en DESC
        """
        cursor.execute(sql)
        movimientos = cursor.fetchall()

        return jsonify({"total": len(movimientos), "movimientos": movimientos}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if cursor: cursor.close()
        if conn:   conn.close()


# ─── Entry point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
