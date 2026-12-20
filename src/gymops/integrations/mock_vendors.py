from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from gymops.models.member import Member
from gymops.models.waiver import Waiver

DEFAULT_SEED_DIR = (
    Path(__file__).resolve().parents[3]
    / "mocks"
    / "seed_data"
)


class MockVendorDataError(Exception):
    """Simulated vendor data could not be loaded safely."""


class MockClubAutomation:
    def __init__(
        self,
        seed_dir: Path = DEFAULT_SEED_DIR,
    ):
        self.path = seed_dir / "members.json"

    def list_members(self) -> list[Member]:
        try:
            return TypeAdapter(list[Member]).validate_json(
                self.path.read_text(encoding="utf-8")
            )
        except (OSError, ValidationError) as exc:
            raise MockVendorDataError(
                "Unable to load member records."
            ) from exc


class MockSmartwaiver:
    def __init__(
        self,
        seed_dir: Path = DEFAULT_SEED_DIR,
    ):
        self.path = seed_dir / "waivers.json"

    def list_waivers(self) -> list[Waiver]:
        try:
            return TypeAdapter(list[Waiver]).validate_json(
                self.path.read_text(encoding="utf-8")
            )
        except (OSError, ValidationError) as exc:
            raise MockVendorDataError(
                "Unable to load waiver records."
            ) from exc

    def get_waiver(self, waiver_id: str) -> Waiver | None:
        matches = [
            waiver
            for waiver in self.list_waivers()
            if waiver.waiver_id == waiver_id
        ]

        if len(matches) > 1:
            raise MockVendorDataError(
                "Duplicate waiver identifiers detected."
            )

        return matches[0] if matches else None
