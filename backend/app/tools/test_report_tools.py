
from app.tools.report_tools import generate_report

result = generate_report()

print("\nREPORT GENERATION RESULT")
print("=" * 45)

print("Success:", result["success"])
print("Saved at:", result["report_path"])

print("\nGENERATED REPORT")
print("=" * 45)

print(result["report"])
