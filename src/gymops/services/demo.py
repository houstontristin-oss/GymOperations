import os
from pathlib import Path
from tempfile import TemporaryDirectory

from gymops.integrations.mock_vendors import (
    MockClubAutomation,
    MockSmartwaiver,
)
from gymops.models.review import ReviewDecision
from gymops.services.synchronization import synchronize_waiver


def demo_mode_enabled() -> bool:
    return os.environ.get("GYMOPS_DEMO_MODE") == "1"


def initialize_demo_database() -> None:
    database_path = Path(
        os.environ.get("GYMOPS_SYNC_DB_PATH", "")
    )

    if database_path.name != "demo.sqlite3":
        raise RuntimeError(
            "Demo mode requires a separate demo.sqlite3 database."
        )

    if database_path.exists():
        return

    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    members = MockClubAutomation().list_members()

    waivers = {
        waiver.waiver_id: waiver
        for waiver in MockSmartwaiver().list_waivers()
    }

    with TemporaryDirectory(
        dir=database_path.parent,
    ) as directory:
        temporary_db = Path(directory) / "demo.sqlite3"

        synchronize_waiver(
            waivers["W001"],
            members,
            temporary_db,
        )

        synchronize_waiver(
            waivers["W001"],
            members,
            temporary_db,
        )

        synchronize_waiver(
            waivers["W002"],
            members,
            temporary_db,
            manual_review=ReviewDecision(
                member_id="M002",
                identity_verified=True,
                reason=(
                    "Simulated independent identity verification "
                    "for the public demonstration."
                ),
            ),
        )

        synchronize_waiver(
            waivers["W004"],
            members,
            temporary_db,
        )

        synchronize_waiver(
            waivers["W006"],
            members,
            temporary_db,
        )

        os.replace(temporary_db, database_path)