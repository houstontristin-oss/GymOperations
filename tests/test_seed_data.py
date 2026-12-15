from pathlib import Path

from pydantic import TypeAdapter

from gymops.models.member import Member
from gymops.models.waiver import Waiver

DATA_DIR = Path(__file__).resolve().parents[1] / "mocks" / "seed_data"


def test_member_seed_data():
    members = TypeAdapter(list[Member]).validate_json(
        (DATA_DIR / "members.json").read_text()
    )

    assert len(members) == 6
    assert len({member.member_id for member in members}) == len(members)


def test_waiver_seed_data():
    waivers = TypeAdapter(list[Waiver]).validate_json(
        (DATA_DIR / "waivers.json").read_text()
    )

    assert len(waivers) == 7
    assert len({waiver.waiver_id for waiver in waivers}) == len(waivers)


def test_duplicate_identity_scenario():
    members = TypeAdapter(list[Member]).validate_json(
        (DATA_DIR / "members.json").read_text()
    )

    matches = [
        member for member in members
        if member.email == "alex@example.com"
    ]

    assert len(matches) == 2
    assert matches[0].member_id != matches[1].member_id