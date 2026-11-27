"""Fill the platform templates and keep the Facebook Page off the packet."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "py_src"))

from club_audience import held_addresses, prepare_envelope
from send_weekly_email import (
    build_message,
    subject_charset,
    verified_smtp_payload,
)

from facts import FactsError, assert_copy_rules

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"

WHATSAPP_DESTINATION = "SBSBZ group (main club chat)"
INSTAGRAM_HANDLE = "@stanford_bachata_sensual_zouk"
FACEBOOK_GROUP_URL = "https://www.facebook.com/groups/857433758788901"
FACEBOOK_PAGE_URL = "https://www.facebook.com/profile.php?id=100088177813469"
DISCORD_DESTINATION = "Social Dance @ Stanford / #cross-campus-announcements"
DISCORD_URL = "https://discord.com/channels/1409968641989935296/1409980377195483208"

PAGE_SKIP_NOTE = (
    "The Facebook Page auto-posts from the Instagram post. "
    "This packet does not post to the Page, so the advert is not published twice."
)


def collapse_blank_lines(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    cleaned: list[str] = []
    blank_run = 0
    for line in lines:
        if line.strip() == "":
            blank_run += 1
            if blank_run <= 1:
                cleaned.append("")
        else:
            blank_run = 0
            cleaned.append(line.rstrip())
    return "\n".join(cleaned).strip() + "\n"


def fill_template(name: str, fields: dict) -> str:
    raw = (TEMPLATE_DIR / name).read_text(encoding="utf-8")
    try:
        rendered = raw.format(**fields)
    except KeyError as exc:
        raise FactsError(f"Template {name} is missing {exc}.") from exc
    return collapse_blank_lines(rendered)


def read_template(name: str) -> str:
    return collapse_blank_lines((TEMPLATE_DIR / name).read_text(encoding="utf-8"))


def word_count(text: str) -> int:
    return len(re.findall(r"\S+", text))


def when_label(block: dict) -> str:
    day = str(block.get("day") or "").strip()
    date = str(block.get("date") or "").strip()
    if day and date:
        return f"{day}, {date}"
    return day or date or "[day, date]"


def format_slots(slots: list) -> str:
    lines = []
    for slot in slots:
        when = str(slot.get("time") or "").strip() or "[time]"
        label = str(slot.get("label") or "").strip() or "[slot]"
        lines.append(f"{when} {label}")
    return "\n".join(lines)


def join_names(names: list[str]) -> str:
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + f", and {names[-1]}"


def instructor_line(facts: dict) -> str:
    raw = facts.get("instructor")
    if raw is None or raw == "" or raw == []:
        return "🕺Led by our teaching team"
    if isinstance(raw, list):
        names = [str(name).strip() for name in raw if str(name).strip()]
    else:
        names = [str(raw).strip()] if str(raw).strip() else []
    if not names:
        return "🕺Led by our teaching team"
    if len(names) == 1:
        return f"🕺Led by the amazing instructor {names[0]}"
    return "🕺Led by the amazing instructors " + join_names(names)


def free_line(facts: dict) -> str:
    beginners = "Beginners welcome—no partner or experience needed!"
    if facts.get("free_for_stanford"):
        return f"💰Free for Stanford students & affiliates. {beginners}"
    return beginners


def zouk_section(facts: dict) -> str:
    zouk = facts["zouk"]
    if not zouk.get("confirmed"):
        return "Brazilian Zouk: schedule to be announced."
    return "\n".join([
        f"Brazilian Zouk is {when_label(zouk)}.",
        str(zouk["venue"]).strip(),
        format_slots(zouk["slots"]),
    ])


def story_zouk(facts: dict) -> str:
    zouk = facts["zouk"]
    if not zouk.get("confirmed"):
        return "Brazilian Zouk · schedule to be announced"
    first = str(zouk["slots"][0].get("time") or "").strip()
    venue = str(zouk["venue"]).strip()
    return f"Brazilian Zouk · {when_label(zouk)} · {first} · {venue}"


def email_subject(facts: dict) -> str:
    if not facts.get("facts_are_current"):
        return read_template("email_subject_preview.txt").strip()
    if facts["zouk"].get("confirmed"):
        return read_template("email_subject_both.txt").strip()
    return read_template("email_subject_bachata.txt").strip()


def build_fields(facts: dict) -> dict:
    bachata = facts["bachata"]
    venue = str(bachata.get("venue") or "").strip() or "[Venue + room]"
    return {
        "term": str(facts.get("term") or "[term/quarter]"),
        "bachata_when": when_label(bachata),
        "bachata_venue": venue,
        "bachata_slots": format_slots(bachata.get("slots") or []),
        "instructor_line": instructor_line(facts),
        "zouk_section": zouk_section(facts),
        "story_zouk": story_zouk(facts),
        "story_venue": venue,
        "free_line": free_line(facts),
        "linktree": facts["linktree"],
        "instagram_url": facts["instagram_url"],
    }


def _platform(
    platform_id: str,
    title: str,
    destination: str,
    body: str,
    note: str,
    *,
    status: str = "preview",
    paste: bool = True,
    extra: dict | None = None,
) -> dict:
    item = {
        "id": platform_id,
        "title": title,
        "destination": destination,
        "status": status,
        "note": note,
        "body": body,
        "paste": paste,
        "words": word_count(body),
    }
    if extra:
        item.update(extra)
    return item


def render_packet(facts: dict, recipients: dict) -> dict:
    """Build the preview packet. Nothing in this function contacts a network."""
    from facts import validate_facts

    validate_facts(facts)
    fields = build_fields(facts)
    is_event_day = bool(facts.get("is_event_day"))
    zouk_confirmed = bool(facts["zouk"].get("confirmed"))
    warnings: list[str] = []

    def checked(name: str) -> str:
        body = fill_template(name, fields)
        assert_copy_rules(
            body,
            is_event_day=is_event_day,
            zouk_confirmed=zouk_confirmed,
        )
        return body

    whatsapp = checked("whatsapp.txt")
    instagram = checked("instagram_post.txt")
    story = checked("instagram_story.txt")
    facebook = checked("facebook_group.txt")
    discord = checked("discord.txt")
    email_body = checked("email_body.txt")
    subject = email_subject(facts)
    assert_copy_rules(
        subject,
        is_event_day=is_event_day,
        zouk_confirmed=zouk_confirmed,
    )

    flyer = facts.get("flyer_path")
    if flyer:
        flyer_note = (
            f"Attach this approved flyer and do not upload it from this preview: {flyer}. "
            "The flyer keeps the name Brazilian Zouk even when the Zouk time is unconfirmed."
        )
    else:
        flyer_note = (
            "No flyer file was supplied. Attach the approved combined Bachata and "
            "Brazilian Zouk flyer by hand. Do not draw a Zouk time that has not been confirmed."
        )
        warnings.append("Instagram still needs the approved combined flyer.")

    to_addrs, bcc_addrs = prepare_envelope(
        list(recipients["weekly_lists"]),
        list(recipients["always_bcc"]),
        test_mode=False,
    )
    message = build_message(
        from_addr=recipients["from_address"],
        reply_to=recipients["reply_to"],
        to_addrs=to_addrs,
        bcc_addrs=bcc_addrs,
        subject=subject,
        body=email_body,
        html=False,
    )
    payload = verified_smtp_payload(message, subject=subject, body=email_body)
    charset = subject_charset(payload)
    if charset == "unknown-8bit":
        raise FactsError("Email subject was serialized as unknown-8bit.")

    held = held_addresses(recipients)
    paste_text = "\n".join([whatsapp, instagram, story, facebook, discord, email_body, subject])
    placeholders = "[" in paste_text
    if placeholders:
        warnings.append("Bracket placeholders are still in the copy.")
    if not facts.get("facts_are_current"):
        warnings.append("facts_are_current is false. This packet is an example, not this week's class.")

    ready = bool(facts.get("facts_are_current")) and not placeholders and bool(flyer)
    platforms = [
        _platform(
            "whatsapp",
            "WhatsApp",
            WHATSAPP_DESTINATION,
            whatsapp,
            "Copy-paste fallback for the SBSBZ group. This preview does not open WhatsApp or send the message.",
        ),
        _platform(
            "instagram_post",
            "Instagram post",
            INSTAGRAM_HANDLE,
            instagram,
            flyer_note + " Posting this image is what auto-posts the Facebook Page.",
        ),
        _platform(
            "instagram_story",
            "Instagram story",
            INSTAGRAM_HANDLE,
            story,
            "Overlay these lines on the same combined flyer. "
            + flyer_note,
        ),
        _platform(
            "facebook_group",
            "Facebook Group",
            FACEBOOK_GROUP_URL,
            facebook,
            "Post this to the Facebook Group only. Do not also post it to the Facebook Page.",
        ),
        _platform(
            "facebook_page",
            "Facebook Page",
            FACEBOOK_PAGE_URL,
            "",
            PAGE_SKIP_NOTE,
            status="skipped",
            paste=False,
        ),
        _platform(
            "discord",
            "Discord",
            DISCORD_DESTINATION,
            discord,
            "Copy-paste fallback for a human. Confirm the channel header, and check for an "
            "existing officer post before pasting. This is not a weekly automatic post. "
            + DISCORD_URL,
        ),
        _platform(
            "email",
            "Email",
            ", ".join(to_addrs),
            email_body,
            "Preview only. Blind copy: " + ", ".join(bcc_addrs) + ". "
            "Held and not included: " + (", ".join(held) if held else "(none)") + ".",
            extra={
                "subject": subject,
                "bcc": bcc_addrs,
                "held": held,
                "subject_charset": charset,
                "utf8_ok": True,
            },
        ),
    ]
    return {
        "campaign_id": facts.get("campaign_id") or "",
        "live_posting": "disabled",
        "ready_for_human_review": ready,
        "warnings": warnings,
        "platforms": platforms,
        "facebook_page_status": "skipped",
    }


def format_report(packet: dict) -> str:
    lines = [
        "SBSBZ social preview",
        "Live posting: disabled",
        "Ready for human review: " + ("yes" if packet["ready_for_human_review"] else "no"),
    ]
    if packet.get("campaign_id"):
        lines.append(f"Campaign: {packet['campaign_id']}")
    for warning in packet.get("warnings") or []:
        lines.append(f"Warning: {warning}")
    lines.append("")
    for item in packet["platforms"]:
        lines.append(f"## {item['title']}")
        lines.append(f"Destination: {item['destination']}")
        lines.append(f"Status: {item['status']}")
        if item.get("note"):
            lines.append(item["note"])
        if item["id"] == "email":
            lines.append("Subject-Charset: " + item.get("subject_charset", ""))
            lines.append("UTF-8 check: subject and body round-trip; payload is 7-bit ASCII.")
        if item.get("paste"):
            lines.append("----- COPY-PASTE FALLBACK -----")
            if item["id"] == "email":
                lines.append("Subject: " + item["subject"])
                lines.append("")
            lines.append(item["body"].rstrip())
            lines.append("----- END COPY-PASTE -----")
        else:
            lines.append("No Page caption is included. Do not paste a second post to the Page.")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_fallbacks(out_dir: Path, packet: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "PACKET.txt").write_text(format_report(packet), encoding="utf-8")
    for item in packet["platforms"]:
        if item["id"] == "facebook_page":
            text = (
                "Do not post to the Facebook Page.\n"
                "Instagram auto-posts this Page. A second post would publish the advert twice.\n"
                f"Page: {FACEBOOK_PAGE_URL}\n"
            )
        elif item["id"] == "email":
            text = f"Subject: {item['subject']}\n\n{item['body']}"
        else:
            text = item["body"]
        (out_dir / f"{item['id']}.txt").write_text(text, encoding="utf-8")
