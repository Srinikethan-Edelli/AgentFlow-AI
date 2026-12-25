
import json
from datetime import datetime, timezone

from app.database.db import get_connection


def initialize_workflow_history():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workflow_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                goal TEXT NOT NULL,
                status TEXT NOT NULL,
                plan TEXT NOT NULL,
                results TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                duration_ms REAL,
                review TEXT
            )
        """)

        cursor.execute("PRAGMA table_info(workflow_runs)")

        existing_columns = {
            row["name"] for row in cursor.fetchall()
        }

        migrations = {
            "finished_at": "TEXT",
            "duration_ms": "REAL",
            "review": "TEXT"
        }

        for column, data_type in migrations.items():

            if column not in existing_columns:

                cursor.execute(
                    f"ALTER TABLE workflow_runs ADD COLUMN {column} {data_type}"
                )

        connection.commit()

    finally:
        connection.close()


def save_workflow_history(
    goal,
    status,
    plan,
    results,
    started_at=None,
    finished_at=None,
    duration_ms=None,
    review=None
):

    initialize_workflow_history()

    connection = get_connection()

    try:

        cursor = connection.cursor()

        if started_at is None:
            started_at = datetime.now(timezone.utc).isoformat()

        if finished_at is not None and duration_ms is None:

            try:

                start_time = datetime.fromisoformat(started_at)
                finish_time = datetime.fromisoformat(finished_at)

                duration_ms = (
                    finish_time - start_time
                ).total_seconds() * 1000

            except (TypeError, ValueError):
                duration_ms = None

        cursor.execute("""
            INSERT INTO workflow_runs (
                goal,
                status,
                plan,
                results,
                started_at,
                finished_at,
                duration_ms,
                review
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            goal,
            status,
            json.dumps(plan),
            json.dumps(results),
            started_at,
            finished_at,
            duration_ms,
            json.dumps(review) if review is not None else None
        ))

        workflow_id = cursor.lastrowid

        connection.commit()

        return workflow_id

    finally:
        connection.close()


def get_workflow_history(limit=None):

    initialize_workflow_history()

    connection = get_connection()

    try:

        cursor = connection.cursor()

        if limit is not None:

            cursor.execute("""
                SELECT *
                FROM workflow_runs
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))

        else:

            cursor.execute("""
                SELECT *
                FROM workflow_runs
                ORDER BY id DESC
            """)

        records = []

        for row in cursor.fetchall():

            record = dict(row)

            for field in ("plan", "results", "review"):

                try:

                    record[field] = (
                        json.loads(record[field])
                        if record[field]
                        else {}
                    )

                except (TypeError, json.JSONDecodeError):

                    record[field] = {}

            records.append(record)

        return records

    finally:
        connection.close()


def get_workflow_summary():

    initialize_workflow_history()

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_workflows,

                SUM(
                    CASE
                        WHEN LOWER(status) IN ('completed', 'success')
                        THEN 1 ELSE 0
                    END
                ) AS completed_workflows,

                SUM(
                    CASE
                        WHEN LOWER(status) IN (
                            'failed',
                            'completed_with_errors',
                            'error'
                        )
                        THEN 1 ELSE 0
                    END
                ) AS failed_workflows,

                SUM(
                    CASE
                        WHEN LOWER(status) IN (
                            'waiting_for_approval',
                            'pending',
                            'running'
                        )
                        THEN 1 ELSE 0
                    END
                ) AS waiting_workflows,

                AVG(duration_ms) AS average_duration_ms

            FROM workflow_runs
        """)

        row = cursor.fetchone()

        metrics = dict(row)

        for key in (
            "total_workflows",
            "completed_workflows",
            "failed_workflows",
            "waiting_workflows"
        ):

            metrics[key] = metrics[key] or 0

        metrics["average_duration_ms"] = (
            round(metrics["average_duration_ms"], 2)
            if metrics["average_duration_ms"] is not None
            else None
        )

        total = metrics["total_workflows"]

        metrics["success_rate"] = (
            round(
                metrics["completed_workflows"] / total * 100,
                2
            )
            if total else 0
        )

        return metrics

    finally:
        connection.close()
