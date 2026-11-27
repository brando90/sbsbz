#!/usr/bin/env python3
"""Validation tests for the social preview. They do not post or send."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EXPERIMENT = Path(__file__).resolve().parent
ROOT = EXPERIMENT.parents[1]
sys.path.insert(0, str(ROOT / "py_src"))
sys.path.insert(0, str(EXPERIMENT))

from club_audience import validate_recipients_document
from facts import FactsError, validate_facts
from render import format_report, render_packet, write_fallbacks
from social_campaign import main

EXAMPLE = EXPERIMENT / "fixtures" / "example_campaign.json"
RECIPIENTS = ROOT / "py_src" / "recipients.json"


def sample_facts(**overrides) -> dict:
    facts = {
        "campaign_id": "formatter-sample",
        "facts_are_current": True,
        "is_event_day": False,
        "term": "this quarter",
        "linktree": "https://linktr.ee/stanfordbachatazouk",
        "instagram_url": "https://www.instagram.com/stanford_bachata_sensual_zouk/",
        "free_for_stanford": True,
        "flyer_path": None,
        "instructor": None,
        "bachata": {
            "confirmed": True,
            "day": "Thursday",
            "date": "December 3, 2026",
            "venue": "Escondido Village Graduate Residences (EVGR) C Dance Studio",
            "slots": [
                {"label": "beginner", "time": "7:00–8:00 PM"},
                {"label": "intermediate", "time": "8:00–9:00 PM"},
                {"label": "social/practice", "time": "9:00–10:00 PM"},
            ],
        },
        "zouk": {"confirmed": False},
        "post_to": [
            "whatsapp",
            "instagram_post",
            "instagram_story",
            "facebook_group",
            "discord",
            "email",
        ],
    }
    facts.update(overrides)
    return facts


class SocialPreviewTests(unittest.TestCase):
    def setUp(self):
        self.recipients = json.loads(RECIPIENTS.read_text(encoding="utf-8"))

    def test_example_preview_names_zouk_and_skips_the_page(self):
        facts = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        packet = render_packet(facts, self.recipients)
        self.assertEqual(packet["live_posting"], "disabled")
        self.assertFalse(packet["ready_for_human_review"])
        self.assertEqual(packet["facebook_page_status"], "skipped")
        by_id = {item["id"]: item for item in packet["platforms"]}
        self.assertEqual(by_id["facebook_page"]["status"], "skipped")
        self.assertEqual(by_id["facebook_page"]["body"], "")
        self.assertIn("auto-posts", by_id["facebook_page"]["note"])
        self.assertNotIn("facebook_page", [item["id"] for item in packet["platforms"] if item["paste"]])
        for item in packet["platforms"]:
            if not item["paste"]:
                continue
            self.assertIn("Brazilian Zouk", item["body"] if item["id"] != "email" else item["body"])
            self.assertNotIn("tonight", item["body"].lower())
            self.assertNotRegex(item["body"], r"\binstructions\b")
        self.assertIn("Brazilian Zouk", by_id["email"]["subject"])
        self.assertEqual(by_id["email"]["subject_charset"], "utf-8")
        self.assertTrue(by_id["email"]["utf8_ok"])
        self.assertEqual(
            by_id["email"]["destination"],
            "stanford_bachata_zouk@lists.stanford.edu",
        )
        self.assertIn("brandojazz@gmail.com", by_id["email"]["bcc"])
        self.assertIn("brando9@stanford.edu", by_id["email"]["bcc"])
        self.assertNotIn("brando.science@gmail.com", by_id["email"]["bcc"])
        self.assertNotIn("evgr-b-announce@lists.stanford.edu", by_id["email"]["destination"])
        report = format_report(packet)
        self.assertIn("Live posting: disabled", report)
        self.assertIn("COPY-PASTE FALLBACK", report)
        self.assertIn("No Page caption is included", report)
        self.assertLess(by_id["whatsapp"]["words"], 120)
        self.assertLess(by_id["instagram_post"]["words"], 150)
        self.assertLess(by_id["facebook_group"]["words"], 120)
        self.assertLess(by_id["email"]["words"], 220)
        self.assertEqual(len(by_id["instagram_story"]["body"].strip().splitlines()), 3)

    def test_unconfirmed_zouk_keeps_bachata_times_off_the_zouk_line(self):
        packet = render_packet(sample_facts(), self.recipients)
        whatsapp = next(item for item in packet["platforms"] if item["id"] == "whatsapp")
        self.assertIn("7:00–8:00 PM beginner", whatsapp["body"])
        zouk_lines = [
            line for line in whatsapp["body"].splitlines()
            if re.search(r"\bzouk\b", line, re.IGNORECASE)
        ]
        self.assertTrue(zouk_lines)
        for line in zouk_lines:
            self.assertNotRegex(line, r"\d:\d{2}")
            self.assertIn("Brazilian Zouk", line)

    def test_confirmed_zouk_times_are_allowed(self):
        facts = sample_facts()
        facts["zouk"] = {
            "confirmed": True,
            "day": "Wednesday",
            "date": "December 2, 2026",
            "venue": "Roble 114",
            "slots": [{"label": "class", "time": "7:30–8:45 PM"}],
        }
        packet = render_packet(facts, self.recipients)
        discord = next(item for item in packet["platforms"] if item["id"] == "discord")
        self.assertIn("Brazilian Zouk is Wednesday, December 2, 2026.", discord["body"])
        self.assertIn("7:30–8:45 PM class", discord["body"])

    def test_invented_zouk_fields_are_refused(self):
        facts = sample_facts()
        facts["zouk"] = {"confirmed": False, "slots": [{"label": "class", "time": "7:30 PM"}]}
        with self.assertRaises(FactsError):
            validate_facts(facts)

    def test_facebook_page_request_is_refused(self):
        facts = sample_facts()
        facts["post_to"] = ["facebook_page"]
        with self.assertRaises(FactsError):
            validate_facts(facts)
        facts = sample_facts(post_facebook_page=True)
        with self.assertRaises(FactsError):
            validate_facts(facts)

    def test_teaching_team_fallback_and_named_instructor(self):
        unnamed = render_packet(sample_facts(), self.recipients)
        body = next(item for item in unnamed["platforms"] if item["id"] == "whatsapp")["body"]
        self.assertIn("Led by our teaching team", body)
        named = sample_facts(instructor=["Kriss", "Natalia"])
        packet = render_packet(named, self.recipients)
        group = next(item for item in packet["platforms"] if item["id"] == "facebook_group")
        self.assertIn("Led by the amazing instructors Kriss and Natalia", group["body"])

    def test_free_line_is_omitted_when_not_confirmed(self):
        packet = render_packet(sample_facts(free_for_stanford=False), self.recipients)
        email = next(item for item in packet["platforms"] if item["id"] == "email")
        self.assertNotIn("Free for Stanford", email["body"])
        self.assertIn("Beginners welcome", email["body"])

    def test_current_facts_with_flyer_are_reviewable_and_still_unsent(self):
        with tempfile.TemporaryDirectory() as tmp:
            flyer = Path(tmp) / "flyer.png"
            flyer.write_bytes(b"\x89PNG\r\n")
            facts = sample_facts(flyer_path=str(flyer))
            packet = render_packet(facts, self.recipients)
            self.assertTrue(packet["ready_for_human_review"])
            self.assertEqual(packet["live_posting"], "disabled")

    def test_cli_writes_fallbacks_and_refuses_send(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "preview"
            code = main(["--campaign", str(EXAMPLE), "--recipients", str(RECIPIENTS), "--dry-run", "--out", str(out)])
            self.assertEqual(code, 0)
            page = (out / "facebook_page.txt").read_text(encoding="utf-8")
            self.assertIn("Do not post to the Facebook Page", page)
            self.assertIn("auto-posts", page)
            self.assertNotIn("linktr.ee", page)
            group = (out / "facebook_group.txt").read_text(encoding="utf-8")
            self.assertIn("Brazilian Zouk", group)
            self.assertIn("linktr.ee/stanfordbachatazouk", group)
            whatsapp = (out / "whatsapp.txt").read_text(encoding="utf-8")
            self.assertEqual(whatsapp.count("-----"), 0)
            self.assertIn("SBSBZ group", (out / "PACKET.txt").read_text(encoding="utf-8"))
        send_code = main(["--send", "--campaign", str(EXAMPLE)])
        self.assertEqual(send_code, 2)

    def test_recipient_catalog_matches_the_playbook(self):
        validate_recipients_document(self.recipients)
        self.assertEqual(
            self.recipients["weekly_lists"],
            ["stanford_bachata_zouk@lists.stanford.edu"],
        )
        deliveries = {
            row["address"]: row["delivery"] for row in self.recipients["expanded_destinations"]
        }
        self.assertEqual(deliveries["evgr-b-announce@lists.stanford.edu"], "blocked")
        self.assertEqual(deliveries["brando.science@gmail.com"], "blocked")
        self.assertEqual(deliveries["evgr-b-chat@lists.stanford.edu"], "resident_forward_only")
        self.assertNotIn("brando.science@gmail.com", self.recipients["always_bcc"])
        self.assertNotIn("brando.science@gmail.com", self.recipients["weekly_lists"])
        for addr in self.recipients["weekly_lists"] + self.recipients["always_bcc"]:
            self.assertNotIn("llists.stanford.edu", addr)
            self.assertNotIn("evgr-b-announce", addr)

    def test_cli_subprocess_does_not_claim_a_live_post(self):
        completed = subprocess.run(
            [sys.executable, str(EXPERIMENT / "social_campaign.py"), "--dry-run"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("Live posting: disabled", completed.stdout)
        self.assertIn("Brazilian Zouk", completed.stdout)
        self.assertNotIn("Successfully sent", completed.stdout)


if __name__ == "__main__":
    unittest.main()
