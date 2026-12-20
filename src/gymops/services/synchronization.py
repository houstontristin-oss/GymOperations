import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from gymops.models.member import Member
from gymops.models.review import ReviewDecision
from gymops.models.synchronization import (
    SynchronizationRecord,
    SyncStatus,
)
from gymops.models.waiver import Waiver
from gymops.services.matching import match_member

DEFAULT_DB_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "synchronizations.sqlite3"
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS synchronizations (
    sync_id TEXT PRIMARY KEY,
    waiver_id TEXT NOT NULL,
    member_id TEXT,
    status TEXT NOT NULL,
    processed_at TEXT NOT NULL,
    error_message TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS unique_synced_waiver
ON synchronizations (waiver_id)
WHERE status = 'synced';

CREATE UNIQUE INDEX IF NOT EXISTS unique_synced_member
ON synchronizations (member_id)
WHERE status = 'synced';

CREATE TABLE IF NOT EXISTS manual_reviews (
    sync_id TEXT PRIMARY KEY,
    reason TEXT NOT NULL,
    FOREIGN KEY (sync_id) REFERENCES synchronizations(sync_id)
);
"""


class ReviewConflict(ValueError):
    pass


def synchronize_waiver(
    waiver: Waiver,
    members: list[Member],
    database_path: Path = DEFAULT_DB_PATH,
    *,
    manual_review: ReviewDecision | None = None,
) -> SynchronizationRecord:
    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    result = match_member(waiver, members)

    if manual_review is not None:
        if result.status != "review":
            raise ReviewConflict("Waiver does not require manual review.")

        if manual_review.member_id not in result.candidate_ids:
            raise ReviewConflict("Selected member is not a valid candidate.")

        if sum(
            member.member_id == manual_review.member_id
            for member in members
        ) != 1:
            raise ReviewConflict("Member identity is not unique.")

    with closing(sqlite3.connect(database_path)) as connection:
        connection.executescript(SCHEMA)

        with connection:
            connection.execute("BEGIN IMMEDIATE")

            previous = connection.execute(
                """
                SELECT member_id
                FROM synchronizations
                WHERE waiver_id = ?
                AND status = 'synced'
                """,
                (waiver.waiver_id,),
            ).fetchone()

            member_id = (
                manual_review.member_id
                if manual_review is not None
                else result.member_id
            )
            error_message = None

            if previous:
                status = SyncStatus.DUPLICATE
                member_id = previous[0]
                error_message = "Waiver already synchronized."

            elif result.status == "review" and manual_review is None:
                status = SyncStatus.REVIEW_REQUIRED
                error_message = result.reason

            elif result.status == "unmatched":
                status = SyncStatus.FAILED
                error_message = result.reason

            else:
                member = next(
                    item for item in members
                    if item.member_id == member_id
                )

                signed = connection.execute(
                    """
                    SELECT 1
                    FROM synchronizations
                    WHERE member_id = ?
                    AND status = 'synced'
                    """,
                    (member_id,),
                ).fetchone()

                if member.waiver_signed or signed:
                    status = SyncStatus.DUPLICATE
                    error_message = "Member already has a signed waiver."
                else:
                    status = SyncStatus.SYNCED

            processed_at = datetime.now(UTC)

            record = SynchronizationRecord(
                sync_id=str(uuid4()),
                waiver_id=waiver.waiver_id,
                member_id=member_id,
                status=status,
                processed_at=processed_at,
                error_message=error_message,
            )

            connection.execute(
                """
                INSERT INTO synchronizations (
                    sync_id,
                    waiver_id,
                    member_id,
                    status,
                    processed_at,
                    error_message
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    record.sync_id,
                    record.waiver_id,
                    record.member_id,
                    record.status.value,
                    processed_at.isoformat(),
                    record.error_message,
                ),
            )

            if (
                manual_review is not None
                and record.status == SyncStatus.SYNCED
            ):
                connection.execute(
                    """
                    INSERT INTO manual_reviews (sync_id, reason)
                    VALUES (?, ?)
                    """,
                    (record.sync_id, manual_review.reason),
                )

        return record
