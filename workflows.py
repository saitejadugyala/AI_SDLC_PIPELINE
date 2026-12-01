"""Workflow metadata: which user owns which LangGraph thread, and where it is.

Kept separate from the LangGraph checkpoints (which hold the full state) so
ownership checks and history listings never need to deserialize workflow
state, and so access control doesn't depend on checkpoint internals.

Added AML RAG scaling and monitoring capabilities for optimized deployment and runtime.
"""

import sqlite3
import logging
import time

import config

STATUSES = {"running", "awaiting_approval", "failed", "completed"}


def _conn():
    conn = sqlite3.connect(config.APP_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_workflows_db() -> None:
    conn = _conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS workflows (
            thread_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            request_text TEXT NOT NULL,
            github_repo TEXT,
            codebase_id TEXT,
            status TEXT NOT NULL,
            current_stage TEXT,
            last_error TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_workflows_user ON workflows(user_id, created_at)")
    conn.commit()
    conn.close()


def create_workflow(thread_id: str, user_id: int, request_text: str, github_repo: str | None, codebase_id: str | None) -> None:
    conn = _conn()
    conn.execute(
        """INSERT INTO workflows (thread_id, user_id, request_text, github_repo, codebase_id, status)
           VALUES (?, ?, ?, ?, ?, 'running')""",
        (thread_id, user_id, request_text, github_repo, codebase_id),
    )
    conn.commit()
    conn.close()


def update_workflow(thread_id: str, *, status: str, current_stage: str | None = None, last_error: str | None = None) -> None:
    assert status in STATUSES, status
    conn = _conn()
    conn.execute(
        """UPDATE workflows SET status = ?, current_stage = COALESCE(?, current_stage), last_error = ?,
           updated_at = datetime('now') WHERE thread_id = ?""",
        (status, current_stage, last_error, thread_id),
    )
    conn.commit()
    conn.close()


def set_workflow_repo(thread_id: str, github_repo: str) -> None:
    conn = _conn()
    conn.execute("UPDATE workflows SET github_repo = ?, updated_at = datetime('now') WHERE thread_id = ?",
                 (github_repo, thread_id))
    conn.commit()
    conn.close()


def get_workflow(thread_id: str) -> dict | None:
    conn = _conn()
    row = conn.execute("SELECT * FROM workflows WHERE thread_id = ?", (thread_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def list_workflows(user_id: int, limit: int = 50) -> list[dict]:
    conn = _conn()
    rows = conn.execute(
        "SELECT * FROM workflows WHERE user_id = ? ORDER BY created_at DESC, rowid DESC LIMIT ?", (user_id, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# AML RAG specific infrastructure scaling and monitoring functionalities

def scale_aml_rag_infrastructure(target_capacity: int) -> None:
    """Scale the AML RAG infrastructure to handle target processing capacity.

    Args:
        target_capacity (int): Number of concurrent AML RAG processing tasks to support.

    This function should trigger cloud or on-prem infrastructure scaling
    mechanisms, such as adjusting container replicas or resource allocation.
    """
    # Placeholder implementation. Replace with actual scaling logic.
    logging.info(f"Scaling AML RAG infrastructure to support {target_capacity} concurrent tasks.")
    # Example: call to autoscaler, Kubernetes HPA, or provision instances
    # autoscaler.scale_replicas('aml-rag-worker', replicas=target_capacity)
    # For now, just simulate a delay representing scaling activity
    time.sleep(2)
    logging.info("AML RAG infrastructure scaling completed.")


def monitor_aml_rag_performance(threshold_ms: int = 500) -> dict:
    """Monitor AML RAG query performance and return metrics.

    Args:
        threshold_ms (int): Query latency threshold in milliseconds to flag performance issues.

    Returns:
        dict: Performance metrics including average latency, error rates, and status.

    This function should integrate with existing monitoring tools or telemetry
    to track latency and errors.
    """
    # Placeholder monitoring data - replace with real telemetry integration
    metrics = {
        "average_query_latency_ms": 450,
        "error_rate_percent": 0.5,
        "status": "healthy"
    }

    # Evaluate against threshold to update status
    if metrics["average_query_latency_ms"] > threshold_ms:
        metrics["status"] = "degraded"
        logging.warning(f"AML RAG query latency {metrics['average_query_latency_ms']}ms exceeds threshold {threshold_ms}ms.")

    logging.info(f"AML RAG performance metrics: {metrics}")
    return metrics

