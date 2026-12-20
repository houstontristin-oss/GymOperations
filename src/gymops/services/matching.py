from dataclasses import dataclass
from typing import Literal

from gymops.models.member import Member
from gymops.models.waiver import Waiver

MatchStatus = Literal["matched", "review", "unmatched"]


@dataclass(frozen=True)
class MatchResult:
    status: MatchStatus
    member_id: str | None
    candidate_ids: tuple[str, ...]
    reason: str


def normalize(value: str | None) -> str:
    return " ".join((value or "").split()).casefold()


def names_match(waiver: Waiver, member: Member) -> bool:
    first_name = normalize(waiver.first_name)
    last_name = normalize(waiver.last_name)

    return (
        bool(first_name and last_name)
        and first_name == normalize(member.first_name)
        and last_name == normalize(member.last_name)
    )


def emails_match(waiver: Waiver, member: Member) -> bool:
    email = normalize(waiver.email)

    return bool(email) and email == normalize(member.email)


def match_member(
    waiver: Waiver,
    members: list[Member],
) -> MatchResult:
    candidates = [
        member
        for member in members
        if (
            names_match(waiver, member)
            or emails_match(waiver, member)
            or waiver.member_id == member.member_id
        )
    ]

    candidate_ids = tuple(
        sorted(member.member_id for member in candidates)
    )

    if waiver.member_id and not any(
        member.member_id == waiver.member_id
        for member in candidates
    ):
        return MatchResult(
            "review", None, candidate_ids,
            "Provided member ID was not found.",
        )

    if not candidates:
        if (
            not normalize(waiver.first_name)
            or not normalize(waiver.last_name)
            or not (waiver.email or waiver.date_of_birth)
        ):
            return MatchResult(
                "review", None, (),
                "Insufficient identifying information.",
            )

        return MatchResult(
            "unmatched", None, (),
            "No matching member found.",
        )

    if len(candidates) > 1:
        return MatchResult(
            "review", None, candidate_ids,
            "Multiple potential members found.",
        )

    member = candidates[0]

    email_conflict = (
        waiver.email
        and member.email
        and not emails_match(waiver, member)
    )

    dob_conflict = (
        waiver.date_of_birth
        and member.date_of_birth
        and waiver.date_of_birth != member.date_of_birth
    )

    dob_match = (
        waiver.date_of_birth is not None
        and waiver.date_of_birth == member.date_of_birth
    )

    if (
        names_match(waiver, member)
        and (emails_match(waiver, member) or dob_match)
        and not email_conflict
        and not dob_conflict
    ):
        return MatchResult(
            "matched", member.member_id, candidate_ids,
            "Identity corroborated by multiple fields.",
        )

    return MatchResult(
        "review", None, candidate_ids,
        "Identity could not be safely confirmed.",
    )
