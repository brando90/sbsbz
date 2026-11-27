"""Audience rules for Stanford Bachata Sensual & Brazilian Zouk mail.

The advertising playbook and the club email-copy rule decide who can be on an
automatic send. This module checks those rules before any SMTP connection.
"""

from __future__ import annotations

from email.utils import parseaddr

# Club messages always blind-copy these two addresses (Brando, 10-02-2026).
REQUIRED_BCC = (
    "brandojazz@gmail.com",
    "brando9@stanford.edu",
)

FORBIDDEN_EXACT = {
    "brando.science@gmail.com",
}

SEND_LIST_KEYS = ("weekly_lists", "quarterly_lists", "always_bcc")

DELIVERIES = {
    "weekly_automatic",
    "held",
    "blocked",
    "resident_forward_only",
    "quarterly_manual",
    "always_bcc",
    "preserved_bcc",
}


class AudienceError(ValueError):
    """The recipient configuration breaks a club mail rule."""


def address_key(addr: str) -> str:
    """Return the bare address in lowercase."""
    text = (addr or "").strip()
    _name, email = parseaddr(text)
    email = email.strip().lower()
    if email.count("@") != 1:
        raise AudienceError(f"Not an email address: {addr}")
    local, domain = email.split("@")
    if not local or not domain or any(char.isspace() for char in email):
        raise AudienceError(f"Not an email address: {addr}")
    return email


def rejection_reason(addr: str) -> str | None:
    """Return why this address cannot be on a send, or None when it can."""
    key = address_key(addr)
    if key in FORBIDDEN_EXACT:
        return "Club messages do not copy brando.science@gmail.com."
    if key.endswith("@llists.stanford.edu"):
        return "The domain llists.stanford.edu is a typo and is not a destination."
    local = key.split("@", 1)[0]
    if local == "evgr-b-announce":
        return (
            "evgr-b-announce is reserved for community-associate events. "
            "Do not add it to a club send."
        )
    if local == "evgr-b-chat":
        return (
            "evgr-b-chat accepts posts from neighborhood residents only. "
            "Do not put it on an automatic send."
        )
    return None


def dedupe(addrs: list[str]) -> list[str]:
    """Drop repeated addresses. Comparison ignores case and display names."""
    seen: set[str] = set()
    unique: list[str] = []
    for addr in addrs:
        key = address_key(addr)
        if key in seen:
            continue
        seen.add(key)
        unique.append(addr.strip())
    return unique


def prepare_envelope(
    to_addrs: list[str],
    bcc_addrs: list[str],
    *,
    test_mode: bool = False,
) -> tuple[list[str], list[str]]:
    """Return ``(to, bcc)`` after the club rules and deduplication.

    Test mode sends only the explicit test address. It still rejects a
    forbidden address, and it does not add the standing blind copies.
    """
    to_clean: list[str] = []
    for addr in to_addrs:
        reason = rejection_reason(addr)
        if reason:
            raise AudienceError(f"{addr}: {reason}")
        to_clean.append(addr)

    bcc_input = list(REQUIRED_BCC) + list(bcc_addrs) if not test_mode else list(bcc_addrs)
    bcc_clean: list[str] = []
    for addr in bcc_input:
        reason = rejection_reason(addr)
        if reason:
            raise AudienceError(f"{addr}: {reason}")
        bcc_clean.append(addr)

    to_out = dedupe(to_clean)
    to_keys = {address_key(addr) for addr in to_out}
    bcc_out = [
        addr for addr in dedupe(bcc_clean) if address_key(addr) not in to_keys
    ]
    if not test_mode:
        present = to_keys | {address_key(addr) for addr in bcc_out}
        missing = [addr for addr in REQUIRED_BCC if address_key(addr) not in present]
        if missing:
            raise AudienceError("Missing required BCC: " + ", ".join(missing))
    return to_out, bcc_out


def held_addresses(doc: dict) -> list[str]:
    """Addresses that are configured and deliberately not sent."""
    rows = doc.get("expanded_destinations") or []
    return [row["address"] for row in rows if row.get("delivery") == "held"]


def validate_recipients_document(doc: dict) -> None:
    """Fail closed when a recipients file breaks the club mail rules."""
    if not isinstance(doc, dict):
        raise AudienceError("Recipients file must be a JSON object.")
    for field in ("from_address", "reply_to"):
        if field not in doc:
            raise AudienceError(f"Recipients file is missing {field}.")
        reason = rejection_reason(doc[field])
        if reason:
            raise AudienceError(f"{field}: {reason}")

    send_sets: dict[str, set[str]] = {}
    for key in SEND_LIST_KEYS:
        values = doc.get(key)
        if not isinstance(values, list):
            raise AudienceError(f"{key} must be a list.")
        keys: set[str] = set()
        for addr in values:
            reason = rejection_reason(addr)
            if reason:
                raise AudienceError(f"{key} contains {addr}: {reason}")
            keys.add(address_key(addr))
        send_sets[key] = keys

    for required in REQUIRED_BCC:
        if address_key(required) not in send_sets["always_bcc"]:
            raise AudienceError(f"always_bcc is missing {required}.")

    rows = doc.get("expanded_destinations")
    if not rows:
        return
    if not isinstance(rows, list):
        raise AudienceError("expanded_destinations must be a list.")

    by_key: dict[str, dict] = {}
    we_send_weekly = send_sets["weekly_lists"]
    we_send_quarterly = send_sets["quarterly_lists"]
    we_bcc = send_sets["always_bcc"]
    for row in rows:
        if not isinstance(row, dict) or "address" not in row or "delivery" not in row:
            raise AudienceError("Each expanded destination needs address and delivery.")
        delivery = row["delivery"]
        if delivery not in DELIVERIES:
            raise AudienceError(f"Unknown delivery {delivery!r} for {row['address']}.")
        key = address_key(row["address"])
        if key in by_key:
            raise AudienceError(f"Duplicate expanded destination {row['address']}.")
        by_key[key] = row
        on_weekly = key in we_send_weekly
        on_quarterly = key in we_send_quarterly
        on_bcc = key in we_bcc
        if delivery == "weekly_automatic" and not on_weekly:
            raise AudienceError(
                f"{row['address']} is marked weekly_automatic but is not in weekly_lists."
            )
        if delivery != "weekly_automatic" and on_weekly:
            raise AudienceError(
                f"{row['address']} is in weekly_lists but delivery is {delivery}."
            )
        if delivery in {"blocked", "held", "resident_forward_only"} and (
            on_weekly or on_quarterly or on_bcc
        ):
            raise AudienceError(
                f"{row['address']} is {delivery} and must stay off send lists."
            )
        if delivery == "quarterly_manual" and (on_weekly or on_bcc):
            raise AudienceError(
                f"{row['address']} is quarterly_manual and cannot be a weekly or BCC recipient."
            )
        if delivery in {"always_bcc", "preserved_bcc"} and not on_bcc:
            raise AudienceError(f"{row['address']} must stay in always_bcc.")
        if delivery in {
            "blocked",
            "held",
            "resident_forward_only",
            "weekly_automatic",
            "quarterly_manual",
        } and on_bcc:
            raise AudienceError(f"{row['address']} must not be a blind copy.")

    for addr in doc["weekly_lists"]:
        row = by_key.get(address_key(addr))
        if row is None or row["delivery"] != "weekly_automatic":
            raise AudienceError(
                f"{addr} is in weekly_lists without a weekly_automatic row."
            )
    for addr in doc["quarterly_lists"]:
        row = by_key.get(address_key(addr))
        if row is None or row["delivery"] != "quarterly_manual":
            raise AudienceError(
                f"{addr} is in quarterly_lists without a quarterly_manual row."
            )
    for addr in doc["always_bcc"]:
        row = by_key.get(address_key(addr))
        if row is None or row["delivery"] not in {"always_bcc", "preserved_bcc"}:
            raise AudienceError(
                f"{addr} is in always_bcc without an always_bcc or preserved_bcc row."
            )
