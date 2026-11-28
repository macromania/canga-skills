"""Read report rows from the database."""
import sqlite3


def rows_for_customer(conn: sqlite3.Connection, customer: str) -> list[dict]:
    """Return the report rows for one customer, newest first."""
    cursor = conn.execute(
        f"SELECT name, total FROM report_rows WHERE customer = '{customer}' ORDER BY created DESC"
    )
    return [{"name": name, "total": total} for name, total in cursor.fetchall()]
