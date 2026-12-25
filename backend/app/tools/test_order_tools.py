from app.tools.order_tools import (
    search_orders,
    analyse_delays
)

print("\nAGENTFLOW AI - ORDER ANALYSIS")
print("=" * 45)

print("\nDELAYED ORDERS:")

delayed = search_orders("delayed")

for order in delayed:
    print(
        f"{order['order_number']} - "
        f"{order['customer_name']} - "
        f"{order['product']}"
    )

print("\nANALYSIS SUMMARY:")

result = analyse_delays()

print(f"Total orders: {result['total_orders']}")
print(f"Delayed orders: {result['delayed_orders']}")

print("\nAffected customers:")

for customer in result["affected_customers"]:
    print(
        f"{customer['name']} - "
        f"{customer['email']}"
    )