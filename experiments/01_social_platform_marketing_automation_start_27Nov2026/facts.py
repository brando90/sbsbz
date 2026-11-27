"""Campaign facts for a preview. Unconfirmed Zouk times are refused."""

from __future__ import annotations

import json
import re
from pathlib import Path

TIME_RE = re.compile(
    r"\b\d{1,2}:\d{2}\b|\b\d{1,2}\s*(?:a\.m\.|p\.m\.|am|pm)\b",
    re.IGNORECASE,
)
PLACEHOLDER_RE = re.compile(r"\[[^\[\]\n]+\]")
TONIGHT_RE = re.compile(r"\btonight\b", re.IGNORECASE)
INSTRUCTIONS_RE = re.compile(r"\binstructions\b", re.IGNORECASE)

PASTE_DESTINATIONS = (
    "whatsapp",
    "instagram_post",
    "instagram_story",
    "facebook_group",
    "discord",
    "email",
)
FLYER_SUFFIXES = {".png", ".jpg", ".jpeg", ".pdf", ".webp"}


class FactsError(ValueError):
    """The campaign facts are not safe to turn into copy."""


def load_campaign(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise FactsError("Campaign file must be a JSON object.")
    validate_facts(data)
    return data


def validate_facts(facts: dict) -> None:
    required = (
        "facts_are_current",
        "is_event_day",
        "term",
        "linktree",
        "instagram_url",
        "free_for_stanford",
        "bachata",
        "zouk",
    )
    for key in required:
        if key not in facts:
            raise FactsError(f"Campaign is missing {key}.")
    post_to = list(facts.get("post_to", PASTE_DESTINATIONS))
    if "facebook_page" in post_to or facts.get("post_facebook_page"):
        raise FactsError(
            "Refusing a Facebook Page post. The Page auto-posts from Instagram. "
            "Posting the Page as well would publish the advert twice."
        )
    unknown = sorted(set(post_to) - set(PASTE_DESTINATIONS))
    if unknown:
        raise FactsError("Unknown destinations: " + ", ".join(unknown) + ".")

    bachata = facts["bachata"]
    if not isinstance(bachata, dict):
        raise FactsError("bachata must be an object.")
    if bachata.get("confirmed"):
        if not str(bachata.get("venue") or "").strip():
            raise FactsError("Confirmed Bachata is missing a venue.")
        if not bachata.get("slots"):
            raise FactsError("Confirmed Bachata is missing time slots.")

    zouk = facts["zouk"]
    if not isinstance(zouk, dict):
        raise FactsError("zouk must be an object.")
    if zouk.get("confirmed"):
        if not (
            str(zouk.get("day") or "").strip()
            and str(zouk.get("date") or "").strip()
            and str(zouk.get("venue") or "").strip()
            and zouk.get("slots")
        ):
            raise FactsError(
                "Confirmed Brazilian Zouk is missing day, date, venue, or times."
            )
    else:
        for key in ("day", "date", "venue", "time", "slots"):
            if zouk.get(key):
                raise FactsError(
                    "Refusing unconfirmed Brazilian Zouk schedule fields. "
                    "Leave day, date, venue, and times empty until they are confirmed. "
                    "The name Brazilian Zouk still stays on the flyer and in the copy."
                )

    flyer = facts.get("flyer_path")
    if flyer:
        path = Path(flyer)
        if not path.is_file() or path.stat().st_size <= 0:
            raise FactsError(f"Flyer file is missing or empty: {flyer}")
        if path.suffix.lower() not in FLYER_SUFFIXES:
            raise FactsError(f"Flyer must be a png, jpg, pdf, or webp file: {flyer}")

    if facts["facts_are_current"] and _has_placeholder(facts):
        raise FactsError(
            "facts_are_current is true while bracket placeholders remain."
        )


def assert_copy_rules(text: str, *, is_event_day: bool, zouk_confirmed: bool) -> None:
    """Check one finished message against the playbook."""
    if "Brazilian Zouk" not in text:
        raise FactsError("Copy dropped the name Brazilian Zouk.")
    if INSTRUCTIONS_RE.search(text):
        raise FactsError(
            "Copy says instructions. Use instructors, or the teaching-team line."
        )
    if not is_event_day and TONIGHT_RE.search(text):
        raise FactsError("Copy says tonight, but is_event_day is false.")
    if not zouk_confirmed:
        for line in text.splitlines():
            # A word boundary skips the club URL, which contains "zouk" inside one token.
            if re.search(r"\bzouk\b", line, re.IGNORECASE) and TIME_RE.search(line):
                raise FactsError(
                    "Unconfirmed Brazilian Zouk line contains a time: " + line.strip()
                )


def _iter_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _iter_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _iter_strings(item)


def _has_placeholder(facts: dict) -> bool:
    """True when a string still contains a bracketed field such as ``[time]``."""
    return any(PLACEHOLDER_RE.search(text) for text in _iter_strings(facts))
