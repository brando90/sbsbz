#!/usr/bin/env python3
"""
SBSBZ Weekly Email Sender

Sends the weekly SBSBZ marketing email to Stanford mailing lists
from brando9@stanford.edu via SMTP.

UTF-8: subjects and bodies are normalized to Unicode, serialized as 7-bit
RFC 2047 headers and base64 bodies, and checked for a round-trip before SMTP.
A non-UTF-8 locale otherwise labels emoji subjects as unknown-8bit. See
experiments/02_email_utf8_emoji_sender_start_27Nov2026/.

Usage:
  python send_weekly_email.py --subject "This Week's Bachata Classes 💃🕺" --body-file weekly_email.txt
  python send_weekly_email.py --subject "..." --body "inline body text"
  echo "body" | python send_weekly_email.py --subject "..." --stdin
  python send_weekly_email.py --dry-run --subject "Test" --body "Test email"
  python send_weekly_email.py --quarterly --subject "Quarterly Update" --body-file quarterly.txt
"""

from __future__ import annotations

import argparse
import json
import smtplib
import sys
import time
from email import message_from_bytes
from email.errors import HeaderParseError, HeaderWriteError
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.policy import SMTP
from email.utils import parseaddr
from pathlib import Path

from club_audience import (
    AudienceError,
    held_addresses,
    prepare_envelope,
    validate_recipients_document,
)

# Default config location
DEFAULT_CONFIG_PATH = Path.home() / ".config" / "sbsbz" / "smtp_config.json"
DEFAULT_RECIPIENTS_PATH = Path(__file__).parent / "recipients.json"


class MessageEncodingError(ValueError):
    """The message cannot be sent as a 7-bit UTF-8 email."""


def configure_stdio() -> None:
    """Print emoji even when the process locale is ASCII."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="strict")
        except (OSError, ValueError):
            continue


def as_unicode(text: str) -> str:
    """Return real Unicode.

    A non-UTF-8 locale hands argv and stdin to Python with surrogate code
    points (PEP 383). The email package then writes those subjects as
    ``unknown-8bit``, which many clients do not render as emoji.
    """
    if not isinstance(text, str):
        raise MessageEncodingError("Email text must be a string.")
    try:
        text.encode("utf-8")
        return text
    except UnicodeEncodeError:
        try:
            return text.encode("utf-8", "surrogateescape").decode("utf-8")
        except UnicodeDecodeError as exc:
            raise MessageEncodingError(
                "Text is not valid UTF-8. Pass emoji and accents as UTF-8."
            ) from exc


def _canon(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n").strip("\n")


def _plain_body(parsed) -> str:
    for part in parsed.walk():
        if part.get_content_type() == "text/plain":
            return part.get_content()
    raise MessageEncodingError("Serialized message has no text/plain part.")


def verified_smtp_payload(msg: MIMEMultipart, *, subject: str, body: str) -> str:
    """Serialize a 7-bit message and prove the subject and body survive it.

    The returned string is ASCII. ``SMTP.sendmail`` converts its newlines to
    CRLF when it receives a string, so callers pass this string through.
    """
    subject = as_unicode(subject)
    body = as_unicode(body)
    if "\n" in subject or "\r" in subject:
        raise MessageEncodingError("Subject cannot contain a line break.")
    try:
        payload = msg.as_string()
        payload.encode("ascii")
    except (HeaderParseError, HeaderWriteError, UnicodeError) as exc:
        raise MessageEncodingError(
            f"Could not serialize the email as 7-bit ASCII: {exc}"
        ) from exc
    if "unknown-8bit" in payload.lower():
        raise MessageEncodingError(
            "Refusing a message that uses the unknown-8bit charset. "
            "Emoji and accents must be real UTF-8 before the message is built."
        )
    parsed = message_from_bytes(payload.encode("ascii"), policy=SMTP)
    parsed_subject = str(parsed["Subject"])
    if parsed_subject != subject:
        raise MessageEncodingError(
            "Subject did not round-trip. "
            f"Expected {subject!r} but the wire message decoded as {parsed_subject!r}."
        )
    if _canon(_plain_body(parsed)) != _canon(body):
        raise MessageEncodingError("Plain-text body did not round-trip.")
    for part in parsed.walk():
        if part.get_content_maintype() == "multipart":
            continue
        charset = (part.get_content_charset() or "").lower()
        if charset not in {"utf-8", "us-ascii"}:
            raise MessageEncodingError(
                f"Unexpected charset {charset!r} on {part.get_content_type()}."
            )
        part.get_content().encode("utf-8")
    return payload


def subject_charset(payload: str) -> str:
    """Return the charset used on the Subject header of a serialized message."""
    for line in payload.splitlines():
        if line.lower().startswith("subject:"):
            if "=?utf-8?" in line.lower():
                return "utf-8"
            if "=?unknown-8bit?" in line.lower():
                return "unknown-8bit"
            return "us-ascii"
    return "missing"


def load_config(config_path: Path) -> dict:
    """Load SMTP config from JSON file."""
    if not config_path.exists():
        print(f"ERROR: SMTP config not found at {config_path}")
        print("Create it with your credentials. See SETUP.md for instructions.")
        print("Expected format:")
        print(json.dumps({
            "smtp_server": "smtp.office365.com",
            "smtp_port": 587,
            "username": "brando9@stanford.edu",
            "password": "YOUR_APP_PASSWORD_HERE"
        }, indent=2))
        sys.exit(1)
    with open(config_path, encoding="utf-8") as handle:
        return json.load(handle)


def load_recipients(recipients_path: Path) -> dict:
    """Load recipient lists from JSON file and apply the club audience rules."""
    if not recipients_path.exists():
        print(f"ERROR: Recipients file not found at {recipients_path}")
        sys.exit(1)
    with open(recipients_path, encoding="utf-8") as handle:
        data = json.load(handle)
    try:
        validate_recipients_document(data)
    except AudienceError as exc:
        print(f"ERROR: {exc}")
        sys.exit(2)
    return data


def build_message(
    from_addr: str,
    reply_to: str,
    to_addrs: list[str],
    bcc_addrs: list[str],
    subject: str,
    body: str,
    html: bool = False,
) -> MIMEMultipart:
    """Build the email message with proper headers and UTF-8 encoding."""
    subject = as_unicode(subject)
    body = as_unicode(body)
    if "\n" in subject or "\r" in subject:
        raise MessageEncodingError("Subject cannot contain a line break.")

    msg = MIMEMultipart("alternative") if html else MIMEMultipart()
    msg["From"] = from_addr
    msg["Reply-To"] = reply_to
    msg["To"] = ", ".join(to_addrs)
    # BCC is NOT added to headers (that's how BCC works) — only used in sendmail()
    msg["Subject"] = subject

    # Always attach plain text
    msg.attach(MIMEText(body, "plain", "utf-8"))

    if html:
        # Convert plain text to basic HTML (preserve line breaks, links)
        html_body = plain_to_html(body)
        msg.attach(MIMEText(html_body, "html", "utf-8"))

    return msg


def plain_to_html(text: str) -> str:
    """Convert plain text to simple HTML preserving structure."""
    import html as html_mod
    import re
    escaped = html_mod.escape(as_unicode(text))
    # Convert URLs to clickable links
    escaped = re.sub(
        r'(https?://[^\s<>]+)',
        r'<a href="\1">\1</a>',
        escaped,
    )
    # Preserve line breaks
    escaped = escaped.replace("\n", "<br>\n")
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"></head>
<body style="font-family: sans-serif; font-size: 14px; line-height: 1.5;">
{escaped}
</body>
</html>"""


def send_email(
    config: dict,
    msg: MIMEMultipart,
    to_addrs: list[str],
    bcc_addrs: list[str],
    *,
    subject: str,
    body: str,
    dry_run: bool = False,
    smtp_factory=smtplib.SMTP,
) -> dict:
    """
    Send email via SMTP. Returns a dict with results per recipient.

    Sends one email with all recipients (TO + BCC) in a single SMTP call.
    If that fails, falls back to sending individually.
    """
    all_recipients = to_addrs + bcc_addrs
    results = {addr: None for addr in all_recipients}
    payload = verified_smtp_payload(msg, subject=subject, body=body)
    _name, envelope_from = parseaddr(msg["From"])
    if not envelope_from:
        raise MessageEncodingError("From address is missing.")

    if dry_run:
        parsed = message_from_bytes(payload.encode("ascii"), policy=SMTP)
        print("\n" + "=" * 60)
        print("DRY RUN — Email would be sent with these details:")
        print("=" * 60)
        print(f"From:     {msg['From']}")
        print(f"Reply-To: {msg['Reply-To']}")
        print(f"To:       {msg['To']}")
        print(f"BCC:      {', '.join(bcc_addrs)}")
        print(f"Subject:  {parsed['Subject']}")
        print(f"Subject-Charset: {subject_charset(payload)}")
        print("-" * 60)
        print(_plain_body(parsed))
        print("-" * 60)
        print(
            "UTF-8 check: subject and body round-trip; "
            "payload is 7-bit ASCII."
        )
        print("=" * 60)
        for addr in all_recipients:
            results[addr] = "dry_run"
        return results

    # Try sending to all recipients at once
    try:
        _smtp_send(
            config,
            payload,
            envelope_from,
            all_recipients,
            smtp_factory=smtp_factory,
        )
        for addr in all_recipients:
            results[addr] = "sent"
        print(f"Successfully sent to all {len(all_recipients)} recipients")
        return results
    except smtplib.SMTPRecipientsRefused as exc:
        # Some recipients refused — log which ones failed, mark others as sent
        print("Some recipients refused, falling back to individual sends...")
        refused = exc.recipients  # dict of {addr: (code, message)}
        for addr in all_recipients:
            if addr in refused:
                code, errmsg = refused[addr]
                errmsg = errmsg.decode("utf-8", errors="replace") if isinstance(errmsg, bytes) else errmsg
                results[addr] = f"FAILED: {code} {errmsg}"
                print(f"  FAILED: {addr} — {code} {errmsg}")
            else:
                results[addr] = "sent"
    except Exception as exc:
        print(f"Bulk send failed: {exc}")
        print("Falling back to individual sends...")
        # Fall back to individual sends
        for addr in all_recipients:
            result = _send_individual(
                config,
                payload,
                envelope_from,
                addr,
                smtp_factory=smtp_factory,
            )
            results[addr] = result

    return results


def _smtp_send(
    config: dict,
    payload: str,
    envelope_from: str,
    recipients: list[str],
    *,
    smtp_factory=smtplib.SMTP,
    retries: int = 1,
):
    """Send via SMTP with retry on transient failures."""
    payload.encode("ascii")
    last_error = None
    for attempt in range(1 + retries):
        try:
            with smtp_factory(config["smtp_server"], config["smtp_port"], timeout=30) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(config["username"], config["password"])
                # A string lets sendmail normalize newlines to CRLF.
                server.sendmail(envelope_from, recipients, payload)
            return  # success
        except (smtplib.SMTPServerDisconnected, TimeoutError, ConnectionResetError, OSError) as exc:
            last_error = exc
            if attempt < retries:
                print(f"  Transient error (attempt {attempt + 1}): {exc}. Retrying in 3s...")
                time.sleep(3)
            else:
                raise
        except smtplib.SMTPRecipientsRefused:
            raise  # not transient — bubble up
        except smtplib.SMTPException:
            raise  # auth errors etc — don't retry
    if last_error is not None:
        raise last_error


def _send_individual(
    config: dict,
    payload: str,
    envelope_from: str,
    addr: str,
    *,
    smtp_factory=smtplib.SMTP,
) -> str:
    """Send to a single recipient with retry. Returns status string."""
    try:
        _smtp_send(
            config,
            payload,
            envelope_from,
            [addr],
            smtp_factory=smtp_factory,
        )
        print(f"  OK: {addr}")
        return "sent"
    except Exception as exc:
        errmsg = str(exc)
        print(f"  FAILED: {addr} — {errmsg}")
        return f"FAILED: {errmsg}"


def get_body(args) -> str:
    """Get email body from args or stdin."""
    if args.body:
        return as_unicode(args.body)
    if args.body_file:
        path = Path(args.body_file)
        if not path.exists():
            print(f"ERROR: Body file not found: {path}")
            sys.exit(1)
        return as_unicode(path.read_text(encoding="utf-8"))
    if args.stdin:
        try:
            return as_unicode(sys.stdin.buffer.read().decode("utf-8"))
        except UnicodeDecodeError:
            print("ERROR: stdin is not UTF-8.")
            sys.exit(1)
    print("ERROR: Must provide --body, --body-file, or --stdin")
    sys.exit(1)


def main(argv: list[str] | None = None) -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(
        description="SBSBZ Weekly Email Sender — send marketing emails to Stanford lists",
    )
    parser.add_argument("--subject", required=True, help="Email subject line (supports emoji)")
    parser.add_argument("--body", help="Inline email body text")
    parser.add_argument("--body-file", help="Path to file containing email body")
    parser.add_argument("--stdin", action="store_true", help="Read body from stdin")
    parser.add_argument("--html", action="store_true", help="Also send HTML version (auto-converted from plain text)")
    parser.add_argument("--dry-run", action="store_true", help="Print email without sending")
    parser.add_argument("--quarterly", action="store_true", help="Send to quarterly lists instead of weekly")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH, help="Path to SMTP config JSON")
    parser.add_argument("--recipients", type=Path, default=DEFAULT_RECIPIENTS_PATH, help="Path to recipients JSON")
    parser.add_argument("--test-addr", help="Override all recipients with this single address (for testing)")

    args = parser.parse_args(argv)

    # Recipients are checked before any SMTP config or network use.
    recipients = load_recipients(args.recipients)
    from_addr = recipients.get("from_address", "brando9@stanford.edu")
    reply_to = recipients.get("reply_to", from_addr)

    try:
        if args.test_addr:
            to_addrs, bcc_addrs = prepare_envelope([args.test_addr], [], test_mode=True)
            print(f"TEST MODE: sending only to {to_addrs[0]}")
        elif args.quarterly:
            to_addrs, bcc_addrs = prepare_envelope(
                recipients["quarterly_lists"],
                recipients["always_bcc"],
                test_mode=False,
            )
            print(f"Quarterly send: {len(to_addrs)} lists + {len(bcc_addrs)} BCC")
            print(
                "Quarterly lists are not a weekly blast. "
                "Confirm this quarter was not already submitted before a real send."
            )
        else:
            to_addrs, bcc_addrs = prepare_envelope(
                recipients["weekly_lists"],
                recipients["always_bcc"],
                test_mode=False,
            )
            noun = "list" if len(to_addrs) == 1 else "lists"
            print(f"Weekly send: {len(to_addrs)} {noun} + {len(bcc_addrs)} BCC")
            held = held_addresses(recipients)
            if held:
                print("Held, not sent: " + ", ".join(held))
            print(
                "Not used: evgr-b-announce (blocked), "
                "evgr-b-chat (resident forward only), "
                "brando.science@gmail.com (do not copy)."
            )
    except AudienceError as exc:
        print(f"ERROR: {exc}")
        sys.exit(2)

    try:
        subject = as_unicode(args.subject)
        body = get_body(args)
    except MessageEncodingError as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)

    try:
        msg = build_message(
            from_addr=from_addr,
            reply_to=reply_to,
            to_addrs=to_addrs,
            bcc_addrs=bcc_addrs,
            subject=subject,
            body=body,
            html=args.html,
        )
    except MessageEncodingError as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)

    if args.dry_run:
        config = {
            "smtp_server": "smtp.office365.com",
            "smtp_port": 587,
            "username": from_addr,
            "password": "",
        }
    else:
        config = load_config(args.config)

    try:
        results = send_email(
            config,
            msg,
            to_addrs,
            bcc_addrs,
            subject=subject,
            body=body,
            dry_run=args.dry_run,
        )
    except MessageEncodingError as exc:
        print(f"ERROR: {exc}")
        sys.exit(1)

    # Summary
    sent = sum(1 for value in results.values() if value in ("sent", "dry_run"))
    failed = sum(1 for value in results.values() if value and str(value).startswith("FAILED"))

    if args.dry_run:
        print(f"\nSummary: {len(results)} previewed, 0 sent.")
    else:
        print(f"\nSummary: {sent} sent, {failed} failed out of {len(results)} recipients")

    if failed:
        print("\nFailed recipients:")
        for addr, status in results.items():
            if status and str(status).startswith("FAILED"):
                print(f"  {addr}: {status}")
        sys.exit(1)
    print("All emails sent successfully!" if not args.dry_run else "Dry run complete.")
    sys.exit(0)


if __name__ == "__main__":
    main()
