
from app.tools.email_tools import draft_emails

result = draft_emails()

print("\nAGENTFLOW AI - EMAIL DRAFTS")
print("=" * 50)

print("Total drafts:", result["total_drafts"])

for email in result["emails"]:

    print("\n" + "-" * 50)

    print("Customer:", email["customer_name"])
    print("Email:", email["customer_email"])
    print("Order:", email["order_number"])
    print("Subject:", email["subject"])

    print("\nEmail body:")
    print(email["body"])

    print("\nStatus:", email["status"])
    print("Sent:", email["sent"])

print("\n" + "=" * 50)
print("Email drafting completed.")
