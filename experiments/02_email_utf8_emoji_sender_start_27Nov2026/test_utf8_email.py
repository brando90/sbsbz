#!/usr/bin/env python3
"""UTF-8 and emoji tests for the weekly sender.

The SMTP server is a fake. These tests do not open a network connection and
do not read a Stanford app password.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from email import message_from_bytes
from email.policy import SMTP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "py_src"))

from club_audience import AudienceError, prepare_envelope, validate_recipients_document
from send_weekly_email import (
    MessageEncodingError,
    as_unicode,
    build_message,
    send_email,
    verified_smtp_payload,
)

RECIPIENTS = ROOT / "py_src" / "recipients.json"
BACHATA_ONLY = ROOT / "py_src" / "recipients_bachata_list.json"
SENDER = ROOT / "py_src" / "send_weekly_email.py"

EMOJI_SUBJECT = "SBSBZ Test 💃🕺 — naïve São Paulo 👨‍👩‍👧‍👦 🇧🇷"
EMOJI_BODY = (
    "Hello from SBSBZ! 🔥\n"
    "Em dash — accented: naïve, São Paulo.\n"
    "📍🕖💰🎶🌟\n"
    "Link: https://linktr.ee/stanfordbachatazouk\n"
)


def _surrogate(text: str) -> str:
    """Reproduce the argv/stdin string a C locale gives Python."""
    return text.encode("utf-8").decode("ascii", "surrogateescape")


class FakeSMTP:
    """Stand-in for smtplib.SMTP. It records the message and opens no socket."""

    instances = []

    def __init__(self, host, port, timeout=None):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.sent = []
        self.logins = []
        FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def ehlo(self):
        return (250, b"ok")

    def starttls(self):
        return (220, b"ready")

    def login(self, username, password):
        self.logins.append((username, password))
        return (235, b"ok")

    def sendmail(self, envelope_from, recipients, message):
        if not isinstance(message, str):
            raise AssertionError("sendmail should receive the ASCII string payload")
        message.encode("ascii")
        self.sent.append((envelope_from, list(recipients), message))
        return {}


class Utf8EmailTests(unittest.TestCase):
    def setUp(self):
        FakeSMTP.instances = []

    def test_surrogate_cli_text_becomes_real_unicode(self):
        broken_subject = _surrogate(EMOJI_SUBJECT)
        broken_body = _surrogate(EMOJI_BODY)
        self.assertNotEqual(broken_subject, EMOJI_SUBJECT)
        self.assertEqual(as_unicode(broken_subject), EMOJI_SUBJECT)
        self.assertEqual(as_unicode(broken_body), EMOJI_BODY)

    def test_unknown_8bit_subject_is_refused(self):
        broken = _surrogate(EMOJI_SUBJECT)
        message = build_message(
            "brando9@stanford.edu",
            "sbachatasensualzouk@gmail.com",
            ["stanford_bachata_zouk@lists.stanford.edu"],
            [],
            broken,
            "plain ascii body",
            html=False,
        )
        # build_message normalizes first, so the public builder no longer emits
        # unknown-8bit. A hand-built message still has to be rejected.
        from email.mime.multipart import MIMEMultipart
        from email.mime.text import MIMEText

        raw = MIMEMultipart()
        raw["From"] = "brando9@stanford.edu"
        raw["To"] = "stanford_bachata_zouk@lists.stanford.edu"
        raw["Subject"] = broken
        raw.attach(MIMEText("plain ascii body", "plain", "utf-8"))
        with self.assertRaises(MessageEncodingError) as caught:
            verified_smtp_payload(raw, subject=EMOJI_SUBJECT, body="plain ascii body")
        self.assertIn("unknown-8bit", str(caught.exception))
        payload = verified_smtp_payload(
            message,
            subject=EMOJI_SUBJECT,
            body="plain ascii body",
        )
        self.assertNotIn(b"unknown-8bit", payload.encode("ascii").lower())
        self.assertIn("=?utf-8?", payload.lower())

    def test_emoji_subject_and_body_round_trip(self):
        message = build_message(
            "brando9@stanford.edu",
            "sbachatasensualzouk@gmail.com",
            ["stanford_bachata_zouk@lists.stanford.edu"],
            ["brandojazz@gmail.com"],
            EMOJI_SUBJECT,
            EMOJI_BODY,
            html=False,
        )
        payload = verified_smtp_payload(message, subject=EMOJI_SUBJECT, body=EMOJI_BODY)
        payload.encode("ascii")
        parsed = message_from_bytes(payload.encode("ascii"), policy=SMTP)
        self.assertEqual(parsed["Subject"], EMOJI_SUBJECT)
        plain = next(
            part.get_content()
            for part in parsed.walk()
            if part.get_content_type() == "text/plain"
        )
        self.assertIn("🔥", plain)
        self.assertIn("naïve", plain)
        self.assertIn("São Paulo", plain)
        self.assertIn("📍🕖💰🎶🌟", plain)

    def test_html_alternative_round_trips_emoji_and_link(self):
        message = build_message(
            "brando9@stanford.edu",
            "sbachatasensualzouk@gmail.com",
            ["stanford_bachata_zouk@lists.stanford.edu"],
            [],
            "HTML Test 💃",
            EMOJI_BODY,
            html=True,
        )
        payload = verified_smtp_payload(message, subject="HTML Test 💃", body=EMOJI_BODY)
        parsed = message_from_bytes(payload.encode("ascii"), policy=SMTP)
        html = next(
            part.get_content()
            for part in parsed.walk()
            if part.get_content_type() == "text/html"
        )
        self.assertIn("🔥", html)
        self.assertIn("https://linktr.ee/stanfordbachatazouk", html)
        self.assertIn('charset="utf-8"', html)
        self.assertNotIn("unknown-8bit", payload.lower())

    def test_subject_newline_is_rejected(self):
        with self.assertRaises(MessageEncodingError):
            build_message(
                "brando9@stanford.edu",
                "brando9@stanford.edu",
                ["stanford_bachata_zouk@lists.stanford.edu"],
                [],
                "Bachata\nBcc: attacker@example.com",
                "body",
                html=False,
            )

    def test_mock_smtp_receives_a_decodable_emoji_message(self):
        to_addrs, bcc_addrs = prepare_envelope(
            ["stanford_bachata_zouk@lists.stanford.edu"],
            ["brandojazz@gmail.com", "brando9@stanford.edu", "brando9@stanford.edu"],
            test_mode=False,
        )
        self.assertEqual(
            bcc_addrs,
            ["brandojazz@gmail.com", "brando9@stanford.edu"],
        )
        message = build_message(
            "brando9@stanford.edu",
            "sbachatasensualzouk@gmail.com",
            to_addrs,
            bcc_addrs,
            EMOJI_SUBJECT,
            EMOJI_BODY,
            html=False,
        )
        results = send_email(
            {
                "smtp_server": "smtp.office365.com",
                "smtp_port": 587,
                "username": "brando9@stanford.edu",
                "password": "not-a-real-password",
            },
            message,
            to_addrs,
            bcc_addrs,
            subject=EMOJI_SUBJECT,
            body=EMOJI_BODY,
            dry_run=False,
            smtp_factory=FakeSMTP,
        )
        self.assertTrue(all(status == "sent" for status in results.values()))
        self.assertEqual(len(FakeSMTP.instances), 1)
        server = FakeSMTP.instances[0]
        self.assertEqual(server.logins, [("brando9@stanford.edu", "not-a-real-password")])
        envelope_from, recipients, payload = server.sent[0]
        self.assertEqual(envelope_from, "brando9@stanford.edu")
        self.assertIn("stanford_bachata_zouk@lists.stanford.edu", recipients)
        self.assertIn("brandojazz@gmail.com", recipients)
        self.assertNotIn("brando.science@gmail.com", recipients)
        parsed = message_from_bytes(payload.encode("ascii"), policy=SMTP)
        self.assertEqual(parsed["Subject"], EMOJI_SUBJECT)
        self.assertNotIn("unknown-8bit", payload.lower())
        self.assertNotIn("brando.science@gmail.com", payload)

    def test_dry_run_does_not_construct_smtp(self):
        message = build_message(
            "brando9@stanford.edu",
            "sbachatasensualzouk@gmail.com",
            ["stanford_bachata_zouk@lists.stanford.edu"],
            ["brandojazz@gmail.com"],
            EMOJI_SUBJECT,
            EMOJI_BODY,
        )

        def explode(*args, **kwargs):
            raise AssertionError("dry-run opened SMTP")

        results = send_email(
            {"smtp_server": "smtp.office365.com", "smtp_port": 587, "username": "x", "password": ""},
            message,
            ["stanford_bachata_zouk@lists.stanford.edu"],
            ["brandojazz@gmail.com"],
            subject=EMOJI_SUBJECT,
            body=EMOJI_BODY,
            dry_run=True,
            smtp_factory=explode,
        )
        self.assertEqual(
            set(results.values()),
            {"dry_run"},
        )

    def test_required_bcc_dedupe_and_forbidden_addresses(self):
        to_addrs, bcc_addrs = prepare_envelope(
            ["stanford_bachata_zouk@lists.stanford.edu", "Brando9@stanford.edu"],
            ["brandojazz@gmail.com", "Tophnotch@gmail.com"],
            test_mode=False,
        )
        self.assertEqual(to_addrs[0], "stanford_bachata_zouk@lists.stanford.edu")
        self.assertNotIn("brando9@stanford.edu", [addr.lower() for addr in bcc_addrs])
        self.assertIn("brandojazz@gmail.com", bcc_addrs)
        self.assertIn("Tophnotch@gmail.com", bcc_addrs)
        with self.assertRaises(AudienceError):
            prepare_envelope(
                ["evgr-b-announce@lists.stanford.edu"],
                ["brandojazz@gmail.com", "brando9@stanford.edu"],
            )
        with self.assertRaises(AudienceError):
            prepare_envelope(
                ["evgr-b-chat@lists.stanford.edu"],
                ["brandojazz@gmail.com", "brando9@stanford.edu"],
            )
        with self.assertRaises(AudienceError):
            prepare_envelope(
                ["stanford_bachata_zouk@lists.stanford.edu"],
                ["brando.science@gmail.com", "brandojazz@gmail.com", "brando9@stanford.edu"],
            )
        with self.assertRaises(AudienceError):
            prepare_envelope(["brando.science@gmail.com"], [], test_mode=True)
        test_to, test_bcc = prepare_envelope(["brandojazz@gmail.com"], [], test_mode=True)
        self.assertEqual(test_to, ["brandojazz@gmail.com"])
        self.assertEqual(test_bcc, [])

    def test_committed_recipient_files_follow_the_rules(self):
        weekly = json.loads(RECIPIENTS.read_text(encoding="utf-8"))
        narrow = json.loads(BACHATA_ONLY.read_text(encoding="utf-8"))
        validate_recipients_document(weekly)
        validate_recipients_document(narrow)
        self.assertIn("brandojazz@gmail.com", narrow["always_bcc"])
        self.assertNotIn("brando.science@gmail.com", json.dumps(weekly["weekly_lists"]))
        self.assertEqual(
            weekly["weekly_lists"],
            ["stanford_bachata_zouk@lists.stanford.edu"],
        )

    def test_cli_dry_run_under_c_locale_uses_utf8_subject(self):
        env = dict(**{key: value for key, value in __import__("os").environ.items()})
        env["LC_ALL"] = "C"
        env["LANG"] = "C"
        env["PYTHONUTF8"] = "0"
        completed = subprocess.run(
            [
                sys.executable,
                str(SENDER),
                "--dry-run",
                "--subject",
                EMOJI_SUBJECT,
                "--body",
                EMOJI_BODY,
                "--recipients",
                str(RECIPIENTS),
            ],
            check=False,
            capture_output=True,
            env=env,
        )
        stdout = completed.stdout.decode("utf-8")
        self.assertEqual(completed.returncode, 0, completed.stderr.decode("utf-8", "replace"))
        self.assertIn("Subject-Charset: utf-8", stdout)
        self.assertIn("UTF-8 check: subject and body round-trip", stdout)
        self.assertIn("💃", stdout)
        self.assertIn("🔥", stdout)
        self.assertIn("naïve", stdout)
        self.assertNotIn("unknown-8bit", stdout.lower())
        self.assertIn("Weekly send: 1 list + 4 BCC", stdout)
        self.assertIn("Held, not sent:", stdout)
        self.assertIn("brando.science@gmail.com (do not copy)", stdout)
        self.assertNotIn("BCC:      brando.science@gmail.com", stdout)
        self.assertIn("Dry run complete.", stdout)
        self.assertNotIn("Successfully sent", stdout)

    def test_cli_rejects_a_blocked_list_before_smtp(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "recipients.json"
            path.write_text(
                json.dumps({
                    "from_address": "brando9@stanford.edu",
                    "reply_to": "sbachatasensualzouk@gmail.com",
                    "weekly_lists": ["evgr-b-announce@lists.stanford.edu"],
                    "always_bcc": [
                        "brandojazz@gmail.com",
                        "brando9@stanford.edu",
                    ],
                    "quarterly_lists": [],
                }),
                encoding="utf-8",
            )
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SENDER),
                    "--subject",
                    "Should not send",
                    "--body",
                    "Should not send",
                    "--recipients",
                    str(path),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(completed.returncode, 2)
        self.assertIn("evgr-b-announce", completed.stdout)
        self.assertNotIn("Successfully sent", completed.stdout)

    def test_cli_stdin_emoji_under_c_locale(self):
        env = dict(**{key: value for key, value in __import__("os").environ.items()})
        env["LC_ALL"] = "C"
        env["LANG"] = "C"
        env["PYTHONUTF8"] = "0"
        completed = subprocess.run(
            [
                sys.executable,
                str(SENDER),
                "--dry-run",
                "--stdin",
                "--subject",
                "Stdin 💃",
                "--recipients",
                str(RECIPIENTS),
            ],
            check=False,
            capture_output=True,
            env=env,
            input="Body from stdin 🔥 — naïve\n".encode("utf-8"),
        )
        stdout = completed.stdout.decode("utf-8")
        self.assertEqual(completed.returncode, 0, completed.stderr.decode("utf-8", "replace"))
        self.assertIn("Subject-Charset: utf-8", stdout)
        self.assertIn("Body from stdin 🔥 — naïve", stdout)


if __name__ == "__main__":
    unittest.main()
