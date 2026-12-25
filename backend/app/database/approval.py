
import json
import hashlib
from datetime import datetime, timezone

from app.database.db import get_connection


class DuplicateApprovalError(Exception):

    def __init__(self, approval_id, approval_status):
        self.approval_id = approval_id
        self.approval_status = approval_status

        super().__init__(
            f"Duplicate action blocked. "
            f"Existing approval ID: {approval_id}, "
            f"status: {approval_status}."
        )


def generate_action_fingerprint(
    tool_name,
    action_details,
    action_payload
):
    fingerprint_data = {
        "tool_name": tool_name,
        "action_details": str(action_details),
        "action_payload": action_payload
    }

    normalised_data = json.dumps(
        fingerprint_data,
        sort_keys=True,
        separators=(",", ":"),
        default=str
    )

    return hashlib.sha256(
        normalised_data.encode("utf-8")
    ).hexdigest()


def initialize_approvals():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS approval_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workflow_goal TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                action_details TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                reviewed_at TEXT
            )
        """)

        cursor.execute("PRAGMA table_info(approval_requests)")

        columns = [
            row["name"]
            for row in cursor.fetchall()
        ]

        if "action_payload" not in columns:

            cursor.execute("""
                ALTER TABLE approval_requests
                ADD COLUMN action_payload TEXT
            """)

        if "action_fingerprint" not in columns:

            cursor.execute("""
                ALTER TABLE approval_requests
                ADD COLUMN action_fingerprint TEXT
            """)

        # Backfill fingerprints for older approval records.
        cursor.execute("""
            SELECT
                id,
                tool_name,
                action_details,
                action_payload
            FROM approval_requests
            WHERE action_fingerprint IS NULL
        """)

        old_approvals = cursor.fetchall()

        for approval in old_approvals:

            try:

                old_payload = (
                    json.loads(approval["action_payload"])
                    if approval["action_payload"]
                    else None
                )

                fingerprint = generate_action_fingerprint(
                    approval["tool_name"],
                    approval["action_details"],
                    old_payload
                )

                cursor.execute("""
                    UPDATE approval_requests
                    SET action_fingerprint = ?
                    WHERE id = ?
                """, (
                    fingerprint,
                    approval["id"]
                ))

            except (ValueError, TypeError, json.JSONDecodeError):
                continue

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


def create_approval_request(
    workflow_goal,
    tool_name,
    action_details,
    action_payload=None
):

    initialize_approvals()

    payload = (
        json.dumps(action_payload, sort_keys=True)
        if action_payload is not None
        else None
    )

    fingerprint = generate_action_fingerprint(
        tool_name,
        action_details,
        action_payload
    )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        # Prevent simultaneous requests creating duplicates.
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute("""
            SELECT id, status
            FROM approval_requests
            WHERE action_fingerprint = ?
            AND status IN (
                'pending',
                'approved',
                'executing',
                'executed'
            )
            ORDER BY id DESC
            LIMIT 1
        """, (fingerprint,))

        existing = cursor.fetchone()

        if existing:

            raise DuplicateApprovalError(
                approval_id=existing["id"],
                approval_status=existing["status"]
            )

        cursor.execute("""
            INSERT INTO approval_requests (
                workflow_goal,
                tool_name,
                action_details,
                status,
                created_at,
                action_payload,
                action_fingerprint
            )
            VALUES (?, ?, ?, 'pending', ?, ?, ?)
        """, (
            workflow_goal,
            tool_name,
            str(action_details),
            datetime.now(timezone.utc).isoformat(),
            payload,
            fingerprint
        ))

        approval_id = cursor.lastrowid

        connection.commit()

        return approval_id

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


def get_pending_approvals():

    initialize_approvals()

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM approval_requests
            WHERE status = 'pending'
            ORDER BY id DESC
        """)

        return [
            dict(row)
            for row in cursor.fetchall()
        ]

    finally:

        connection.close()


def get_approval_by_id(approval_id):

    initialize_approvals()

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM approval_requests
            WHERE id = ?
        """, (approval_id,))

        row = cursor.fetchone()

        return dict(row) if row else None

    finally:

        connection.close()


def review_approval(approval_id, decision):

    if decision not in {"approved", "rejected"}:

        raise ValueError(
            "Decision must be approved or rejected."
        )

    initialize_approvals()

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            UPDATE approval_requests
            SET status = ?, reviewed_at = ?
            WHERE id = ?
            AND status = 'pending'
        """, (
            decision,
            datetime.now(timezone.utc).isoformat(),
            approval_id
        ))

        updated = cursor.rowcount > 0

        connection.commit()

        return updated

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()


def claim_approved_approval(approval_id):

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            UPDATE approval_requests
            SET status = 'executing'
            WHERE id = ?
            AND status = 'approved'
        """, (approval_id,))

        claimed = cursor.rowcount > 0

        connection.commit()

        return claimed

    finally:

        connection.close()


def finish_approval_execution(approval_id, success):

    status = (
        "executed"
        if success
        else "execution_failed"
    )

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            UPDATE approval_requests
            SET status = ?
            WHERE id = ?
            AND status = 'executing'
        """, (
            status,
            approval_id
        ))

        updated = cursor.rowcount > 0

        connection.commit()

        return updated

    finally:

        connection.close()
