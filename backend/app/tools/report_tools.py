
from datetime import datetime
from pathlib import Path

from app.tools.order_tools import analyse_delays


def generate_report():

    analysis = analyse_delays()

    total_orders = analysis["total_orders"]
    delayed_orders = analysis["delayed_orders"]
    affected_customers = analysis["affected_customers"]

    report = []

    report.append("AGENTFLOW AI - BUSINESS REPORT")
    report.append("=" * 45)

    report.append(
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )

    report.append("")
    report.append("ORDER SUMMARY")
    report.append("-" * 30)

    report.append(f"Total orders: {total_orders}")
    report.append(f"Delayed orders: {delayed_orders}")

    report.append("")

    report.append("AFFECTED CUSTOMERS")
    report.append("-" * 30)

    for customer in affected_customers:

        report.append(f"Customer: {customer['name']}")
        report.append(f"Email: {customer['email']}")
        report.append(f"Order: {customer['order_number']}")
        report.append(f"Product: {customer['product']}")
        report.append("")

    report.append("=" * 45)
    report.append("End of report")

    report_content = "\n".join(report)

    reports_folder = Path(__file__).resolve().parents[2] / "reports"
    reports_folder.mkdir(exist_ok=True)

    report_path = reports_folder / "delayed_orders_report.txt"

    report_path.write_text(report_content, encoding="utf-8")

    return {
        "success": True,
        "report_path": str(report_path),
        "report": report_content
    }
