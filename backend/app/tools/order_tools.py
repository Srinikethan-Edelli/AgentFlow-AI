from app.database.db import fetch_all_orders


def search_orders(status=None):
    """
    Search customer orders.
    Optionally filter by order status.
    """

    orders = fetch_all_orders()

    if status:
        orders = [
            order for order in orders
            if order["status"] == status
        ]

    return orders


def analyse_delays():
    """
    Analyse delayed customer orders.
    """

    orders = fetch_all_orders()

    delayed_orders = [
        order for order in orders
        if order["status"] == "delayed"
    ]

    return {
        "total_orders": len(orders),
        "delayed_orders": len(delayed_orders),
        "affected_customers": [
            {
                "name": order["customer_name"],
                "email": order["customer_email"],
                "order_number": order["order_number"],
                "product": order["product"]
            }
            for order in delayed_orders
        ]
    }