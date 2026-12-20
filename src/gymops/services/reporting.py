import sqlite3
from contextlib import closing
from pathlib import Path

from gymops.models.synchronization import (
    SynchronizationRecord,
    SyncStatus,
)


def read_rows(
    database_path: Path,
    query: str,
    parameters: tuple = (),
) -> list[sqlite3.Row]:
    if not database_path.exists():
        return []

    uri = database_path.resolve().as_uri() + "?mode=ro"

    with closing(sqlite3.connect(uri, uri=True)) as connection:
        connection.row_factory = sqlite3.Row

        table = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'synchronizations'
            """
        ).fetchone()

        if table is None:
            return []

        return connection.execute(
            query,
            parameters,
        ).fetchall()


def list_synchronizations(
    database_path: Path,
    limit: int = 100,
) -> list[SynchronizationRecord]:
    rows = read_rows(
        database_path,
        """
        SELECT *
        FROM synchronizations
        ORDER BY processed_at DESC, sync_id DESC
        LIMIT ?
        """,
        (limit,),
    )

    return [
        SynchronizationRecord.model_validate(dict(row))
        for row in rows
    ]


def synchronization_summary(
    database_path: Path,
) -> dict[SyncStatus, int]:
    rows = read_rows(
        database_path,
        """
        SELECT status, COUNT(*) AS count
        FROM synchronizations
        GROUP BY status
        """,
    )

    return {
        SyncStatus(row["status"]): row["count"]
        for row in rows
    }


def synced_member_ids(database_path: Path) -> set[str]:
    rows = read_rows(
        database_path,
        """
        SELECT DISTINCT member_id
        FROM synchronizations
        WHERE status = 'synced'
        AND member_id IS NOT NULL
        """,
    )

    return {row["member_id"] for row in rows}
