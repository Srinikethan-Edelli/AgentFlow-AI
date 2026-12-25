
from app.database.db import (
    initialize_database,
    get_connection
)


def seed_database():

    initialize_database()

    connection = get_connection()
    cursor = connection.cursor()

    customers = [
        ("John Smith", "john@example.com"),
        ("Sarah Johnson", "sarah@example.com"),
        ("Michael Brown", "michael@example.com"),
        ("Emily Wilson", "emily@example.com"),
        ("David Taylor", "david@example.com")
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO customers (name, email)
        VALUES (?, ?)
    """, customers)

    orders = [
        (
            "ORD1001", 1, "Laptop",
            "2026-12-01", "2026-12-05",
            None, "delayed"
        ),
        (
            "ORD1002", 2, "Headphones",
            "2026-12-02", "2026-12-06",
            "2026-12-05", "delivered"
        ),
        (
            "ORD1003", 3, "Smartphone",
            "2026-12-03", "2026-12-07",
            None, "delayed"
        ),
        (
            "ORD1004", 4, "Keyboard",
            "2026-12-10", "2026-12-22",
            None, "in_transit"
        ),
        (
            "ORD1005", 5, "Monitor",
            "2026-12-04", "2026-12-08",
            None, "delayed"
        )
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO orders (
            order_number,
            customer_id,
            product,
            order_date,
            expected_delivery,
            actual_delivery,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, orders)

    connection.commit()
    connection.close()

    print("AgentFlow AI database initialized!")
    print("Sample customers and orders added.")


if __name__ == "__main__":
    seed_database()
