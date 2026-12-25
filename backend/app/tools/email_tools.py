
from app.tools.order_tools import analyse_delays


def draft_emails():
    """Create email drafts for customers with delayed orders."""

    analysis = analyse_delays()
    affected_customers = analysis["affected_customers"]

    email_drafts = []

    for customer in affected_customers:
        subject = (
            f"Update regarding your order "
            f"{customer['order_number']}"
        )

        body = f"""
Dear {customer['name']},

We sincerely apologise for the delay with your order.

Your order details:

Order number: {customer['order_number']}
Product: {customer['product']}

Our team is reviewing the delay and working to resolve it.

We apologise for any inconvenience caused.

Thank you for your patience.

Kind regards,
Customer Support Team
"""

        email_drafts.append({
            "customer_name": customer["name"],
            "customer_email": customer["email"],
            "order_number": customer["order_number"],
            "subject": subject,
            "body": body.strip(),
            "status": "draft",
            "sent": False
        })

    return {
        "success": True,
        "total_drafts": len(email_drafts),
        "emails": email_drafts
    }


def simulate_send_emails(email_drafts):
    """
    Simulate sending approved emails.
    This function does not contact real customers.
    """

    results = []

    for draft in email_drafts:
        results.append({
            "customer_name": draft["customer_name"],
            "customer_email": draft["customer_email"],
            "order_number": draft["order_number"],
            "subject": draft["subject"],
            "status": "simulated_sent",
            "sent": False,
            "message": "Simulation successful. No real email was sent."
        })

    return {
        "success": True,
        "mode": "simulation",
        "total": len(results),
        "results": results
    }
