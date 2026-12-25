
from app.database.db import fetch_all_orders

orders = fetch_all_orders()

print("\nAGENTFLOW AI - CUSTOMER ORDERS")
print("=" * 55)

for order in orders:
    print(f"\nOrder: {order['order_number']}")
    print(f"Customer: {order['customer_name']}")
    print(f"Email: {order['customer_email']}")
    print(f"Product: {order['product']}")
    print(f"Expected delivery: {order['expected_delivery']}")
    print(f"Status: {order['status']}")

print("\n" + "=" * 55)
print(f"Total orders: {len(orders)}")
