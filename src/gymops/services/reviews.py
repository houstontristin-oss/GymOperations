import sqlite3
from contextlib import closing
from pathlib import Path

from gymops.models.member import Member
from gymops.models.review import ReviewAudit, ReviewItem
from gymops.models.waiver import Waiver
from gymops.services.matching import match_member
from gymops.services.synchronization import SCHEMA


def list_open_reviews(
    waivers: list[Waiver],
    members: list[Member],
    database_path: Path,
) -> list[ReviewItem]:
    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with closing(sqlite3.connect(database_path)) as connection:
        connection.executescript(SCHEMA)

        resolved_ids = {
            row[0]
            for row in connection.execute(
                """
                SELECT waiver_id
                FROM synchronizations
                WHERE status = 'synced'
                """
            )
        }

    reviews = []

    for waiver in waivers:
        if waiver.waiver_id in resolved_ids:
            continue

        result = match_member(waiver, members)

        if result.status != "review":
            continue

        candidates = [
            member
            for member in members
            if member.member_id in result.candidate_ids
        ]

        reviews.append(
            ReviewItem(
                waiver=waiver,
                candidates=candidates,
                reason=result.reason,
            )
        )

    return reviews


def list_review_decisions(
    database_path: Path,
) -> list[ReviewAudit]:
    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with closing(sqlite3.connect(database_path)) as connection:
        connection.row_factory = sqlite3.Row
        connection.executescript(SCHEMA)

        rows = connection.execute(
            """
            SELECT
                s.sync_id,
                s.waiver_id,
                s.member_id,
                r.reason,
                s.processed_at
            FROM manual_reviews AS r
            JOIN synchronizations AS s
                ON s.sync_id = r.sync_id
            ORDER BY s.processed_at DESC
            """
        ).fetchall()

    return [
        ReviewAudit.model_validate(dict(row))
        for row in rows
    ]