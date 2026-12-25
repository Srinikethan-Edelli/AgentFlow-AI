
import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parent / "agentflow.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT NOT NULL UNIQUE,
            customer_id INTEGER NOT NULL,
            product TEXT NOT NULL,
            order_date TEXT NOT NULL,
            expected_delivery TEXT NOT NULL,
            actual_delivery TEXT,
            status TEXT NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)

    connection.commit()
    connection.close()


def fetch_all_orders():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            orders.id,
            orders.order_number,
            customers.name AS customer_name,
            customers.email AS customer_email,
            orders.product,
            orders.order_date,
            orders.expected_delivery,
            orders.actual_delivery,
            orders.status
        FROM orders
        JOIN customers
        ON orders.customer_id = customers.id
        ORDER BY orders.id
    """)

    orders = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return orders
