
from datetime import datetime, timezone

from app.database.db import get_connection


def initialize_logs():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS execution_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workflow_goal TEXT NOT NULL,
                step INTEGER,
                tool_name TEXT,
                status TEXT NOT NULL,
                message TEXT,
                created_at TEXT NOT NULL,
                duration_ms REAL,
                workflow_id INTEGER
            )
        """)

        # Safely add monitoring columns to an existing database.
        cursor.execute("PRAGMA table_info(execution_logs)")
        existing_columns = {
            row["name"] for row in cursor.fetchall()
        }

        if "duration_ms" not in existing_columns:
            cursor.execute("""
                ALTER TABLE execution_logs
                ADD COLUMN duration_ms REAL
            """)

        if "workflow_id" not in existing_columns:
            cursor.execute("""
                ALTER TABLE execution_logs
                ADD COLUMN workflow_id INTEGER
            """)

        connection.commit()

    finally:
        connection.close()


def save_execution_log(
    workflow_goal,
    step,
    tool_name,
    status,
    message,
    duration_ms=None,
    workflow_id=None
):
    initialize_logs()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO execution_logs (
                workflow_goal,
                step,
                tool_name,
                status,
                message,
                created_at,
                duration_ms,
                workflow_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            workflow_goal,
            step,
            tool_name,
            status,
            str(message),
            datetime.now(timezone.utc).isoformat(),
            duration_ms,
            workflow_id
        ))

        log_id = cursor.lastrowid
        connection.commit()

        return log_id

    finally:
        connection.close()


def get_execution_logs(limit=None):
    initialize_logs()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        if limit is not None:
            cursor.execute("""
                SELECT *
                FROM execution_logs
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))
        else:
            cursor.execute("""
                SELECT *
                FROM execution_logs
                ORDER BY id DESC
            """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def get_execution_summary():
    """
    Return monitoring metrics calculated from execution logs.
    """

    initialize_logs()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_tasks,

                SUM(
                    CASE
                        WHEN LOWER(status) IN (
                            'completed',
                            'success',
                            'executed'
                        )
                        THEN 1 ELSE 0
                    END
                ) AS completed_tasks,

                SUM(
                    CASE
                        WHEN LOWER(status) IN (
                            'failed',
                            'error',
                            'execution_failed'
                        )
                        THEN 1 ELSE 0
                    END
                ) AS failed_tasks,

                SUM(
                    CASE
                        WHEN LOWER(status) IN (
                            'pending',
                            'waiting_for_approval',
                            'blocked',
                            'duplicate_blocked'
                        )
                        THEN 1 ELSE 0
                    END
                ) AS pending_or_blocked_tasks,

                AVG(duration_ms) AS average_duration_ms

            FROM execution_logs
        """)

        row = cursor.fetchone()
        metrics = dict(row)

        for key in (
            "total_tasks",
            "completed_tasks",
            "failed_tasks",
            "pending_or_blocked_tasks"
        ):
            metrics[key] = metrics[key] or 0

        metrics["average_duration_ms"] = (
            round(metrics["average_duration_ms"], 2)
            if metrics["average_duration_ms"] is not None
            else None
        )

        total = metrics["total_tasks"]

        metrics["success_rate"] = (
            round(
                metrics["completed_tasks"] / total * 100,
                2
            )
            if total else 0
        )

        return metrics

    finally:
        connection.close()
