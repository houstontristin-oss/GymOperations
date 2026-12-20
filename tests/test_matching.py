from datetime import date, datetime

from gymops.models.member import Member
from gymops.models.waiver import Waiver
from gymops.services.matching import match_member


def make_member(**changes):
    data = {
        "member_id": "M001",
        "first_name": "Alex",
        "last_name": "Smith",
        "email": "alex@example.com",
        "date_of_birth": date(2000, 1, 1),
    }
    return Member(**(data | changes))


def make_waiver(**changes):
    data = {
        "waiver_id": "W001",
        "first_name": "Alex",
        "last_name": "Smith",
        "email": "alex@example.com",
        "date_of_birth": date(2000, 1, 1),
        "signed_at": datetime.fromisoformat(
            "2026-12-20T10:00:00+00:00"
        ),
    }
    return Waiver(**(data | changes))


def test_exact_match():
    result = match_member(make_waiver(), [make_member()])

    assert result.status == "matched"
    assert result.member_id == "M001"


def test_case_insensitive_match():
    waiver = make_waiver(
        first_name="alex",
        last_name="SMITH",
    )

    result = match_member(waiver, [make_member()])

    assert result.status == "matched"


def test_no_match():
    waiver = make_waiver(
        first_name="Jordan",
        last_name="Jones",
        email="jordan@example.com",
    )

    result = match_member(waiver, [make_member()])

    assert result.status == "unmatched"
    assert result.member_id is None


def test_duplicate_candidates():
    members = [
        make_member(),
        make_member(member_id="M002"),
    ]

    result = match_member(make_waiver(), members)

    assert result.status == "review"
    assert result.candidate_ids == ("M001", "M002")


def test_conflicting_email():
    waiver = make_waiver(email="different@example.com")

    result = match_member(waiver, [make_member()])

    assert result.status == "review"
    assert result.member_id is None


def test_conflicting_date_of_birth():
    waiver = make_waiver(date_of_birth=date(2001, 1, 1))

    result = match_member(waiver, [make_member()])

    assert result.status == "review"


def test_missing_email_and_date_of_birth():
    waiver = make_waiver(
        email=None,
        date_of_birth=None,
    )

    result = match_member(waiver, [make_member()])

    assert result.status == "review"


def test_unknown_member_id():
    waiver = make_waiver(member_id="M999")

    result = match_member(waiver, [make_member()])

    assert result.status == "review"


def test_date_of_birth_match_without_email():
    waiver = make_waiver(email=None)

    result = match_member(waiver, [make_member()])

    assert result.status == "matched"
