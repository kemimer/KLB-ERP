import os
from datetime import date, datetime
from decimal import Decimal

from flask import Flask, jsonify, request, send_from_directory
import mysql.connector
from mysql.connector import Error


app = Flask(__name__, static_folder="static", static_url_path="/static")


def db_config():
    return {
        "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER", "root"),
        "password": os.getenv("MYSQL_PASSWORD", "050811aaA@"),
        "database": os.getenv("MYSQL_DATABASE", "order_demo"),
    }


def get_conn():
    return mysql.connector.connect(**db_config())


def row_to_json(row):
    result = {}
    for key, value in row.items():
        if isinstance(value, Decimal):
            result[key] = float(value)
        elif isinstance(value, (date, datetime)):
            result[key] = value.strftime("%Y-%m-%d %H:%M:%S")
        else:
            result[key] = value
    return result


def required_json(*fields):
    payload = request.get_json(silent=True) or {}
    missing = [field for field in fields if payload.get(field) in (None, "")]
    if missing:
        return payload, jsonify({"error": f"缺少字段: {', '.join(missing)}"}), 400
    return payload, None, None


@app.errorhandler(Error)
def handle_mysql_error(error):
    return jsonify({"error": "数据库错误", "detail": str(error)}), 500


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/health")
def health():
    return jsonify({"ok": True})


@app.post("/customers")
def create_customer():
    payload, error, status = required_json("name", "phone", "address")
    if error:
        return error, status

    with get_conn() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "INSERT INTO customers (name, phone, address) VALUES (%s, %s, %s)",
                (payload["name"].strip(), payload["phone"].strip(), payload["address"].strip()),
            )
            conn.commit()
            return jsonify({"id": cursor.lastrowid}), 201


@app.get("/customers")
def list_customers():
    with get_conn() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, name, phone, address, created_at FROM customers ORDER BY id DESC"
            )
            return jsonify([row_to_json(row) for row in cursor.fetchall()])


@app.post("/products")
def create_product():
    payload, error, status = required_json("name")
    if error:
        return error, status

    price = payload.get("price")
    if price in ("", None):
        price = None

    with get_conn() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "INSERT INTO products (name, price) VALUES (%s, %s)",
                (payload["name"].strip(), price),
            )
            conn.commit()
            return jsonify({"id": cursor.lastrowid}), 201


@app.get("/products")
def list_products():
    with get_conn() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id, name, price, created_at FROM products ORDER BY id DESC"
            )
            products = [row_to_json(row) for row in cursor.fetchall()]

            cursor.execute(
                """
                SELECT id, product_id, color, size
                FROM skus
                ORDER BY product_id DESC, color, FIELD(size, 'XS', 'S', 'M', 'L', 'XL', 'XXL'), size
                """
            )
            skus_by_product = {}
            for sku in cursor.fetchall():
                skus_by_product.setdefault(sku["product_id"], []).append(row_to_json(sku))

            for product in products:
                product["skus"] = skus_by_product.get(product["id"], [])

            return jsonify(products)


@app.post("/skus")
def create_sku():
    payload, error, status = required_json("product_id", "color", "size")
    if error:
        return error, status

    with get_conn() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                "INSERT INTO skus (product_id, color, size) VALUES (%s, %s, %s)",
                (payload["product_id"], payload["color"].strip(), payload["size"].strip()),
            )
            conn.commit()
            return jsonify({"id": cursor.lastrowid}), 201


@app.get("/skus")
def list_skus():
    product_id = request.args.get("product_id")
    query = "SELECT id, product_id, color, size FROM skus"
    params = ()
    if product_id:
        query += " WHERE product_id = %s"
        params = (product_id,)
    query += " ORDER BY color, FIELD(size, 'XS', 'S', 'M', 'L', 'XL', 'XXL'), size"

    with get_conn() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(query, params)
            return jsonify([row_to_json(row) for row in cursor.fetchall()])


@app.post("/orders")
def create_order():
    payload, error, status = required_json("customer_id", "items")
    if error:
        return error, status

    items = []
    for item in payload.get("items", []):
        quantity = int(item.get("quantity") or 0)
        if quantity > 0:
            items.append({"sku_id": item.get("sku_id"), "quantity": quantity})

    if not items:
        return jsonify({"error": "订单至少需要一个数量大于 0 的尺码"}), 400

    with get_conn() as conn:
        try:
            conn.start_transaction()
            with conn.cursor(dictionary=True) as cursor:
                cursor.execute(
                    "INSERT INTO orders (customer_id) VALUES (%s)",
                    (payload["customer_id"],),
                )
                order_id = cursor.lastrowid
                cursor.executemany(
                    "INSERT INTO order_items (order_id, sku_id, quantity) VALUES (%s, %s, %s)",
                    [(order_id, item["sku_id"], item["quantity"]) for item in items],
                )
            conn.commit()
            return jsonify({"id": order_id}), 201
        except Exception:
            conn.rollback()
            raise


@app.get("/orders")
def list_orders():
    with get_conn() as conn:
        with conn.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT
                  o.id AS order_id,
                  o.created_at,
                  c.name AS customer_name,
                  p.name AS product_name,
                  s.color,
                  s.size,
                  oi.quantity
                FROM orders o
                JOIN customers c ON c.id = o.customer_id
                JOIN order_items oi ON oi.order_id = o.id
                JOIN skus s ON s.id = oi.sku_id
                JOIN products p ON p.id = s.product_id
                ORDER BY o.id DESC, p.name, s.color, FIELD(s.size, 'XS', 'S', 'M', 'L', 'XL', 'XXL'), s.size
                """
            )

            orders = {}
            for row in cursor.fetchall():
                order = orders.setdefault(
                    row["order_id"],
                    {
                        "id": row["order_id"],
                        "customer_name": row["customer_name"],
                        "created_at": row["created_at"],
                        "groups": {},
                        "total_quantity": 0,
                    },
                )
                group_key = f"{row['product_name']}|{row['color']}"
                group = order["groups"].setdefault(
                    group_key,
                    {
                        "product_name": row["product_name"],
                        "color": row["color"],
                        "sizes": {},
                    },
                )
                group["sizes"][row["size"]] = row["quantity"]
                order["total_quantity"] += row["quantity"]

            result = []
            for order in orders.values():
                order["groups"] = list(order["groups"].values())
                result.append(row_to_json(order))

            return jsonify(result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("FLASK_PORT", "5000")), debug=True)
