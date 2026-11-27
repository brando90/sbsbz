#!/usr/bin/env python3
"""Preview SBSBZ copy for WhatsApp, Instagram, Facebook, Discord, and email.

The default and only mode is a dry run. It writes copy-paste fallbacks and
does not open WhatsApp, Instagram, Facebook, Discord, or SMTP.

Facebook Page posts are refused. The Page auto-posts from Instagram, so a
second post would publish the same advert twice. Brazilian Zouk stays named
even when its time is unconfirmed, and an unconfirmed Zouk time is not filled in.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "py_src"))

from club_audience import AudienceError
from send_weekly_email import MessageEncodingError, load_recipients

from facts import FactsError, load_campaign
from render import format_report, render_packet, write_fallbacks

EXPERIMENT = Path(__file__).resolve().parent
DEFAULT_CAMPAIGN = EXPERIMENT / "fixtures" / "example_campaign.json"
DEFAULT_RECIPIENTS = ROOT / "py_src" / "recipients.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a preview and copy-paste fallbacks for SBSBZ social posts.",
    )
    parser.add_argument(
        "--campaign",
        type=Path,
        default=DEFAULT_CAMPAIGN,
        help="Campaign JSON. The shipped example is not a live class.",
    )
    parser.add_argument(
        "--recipients",
        type=Path,
        default=DEFAULT_RECIPIENTS,
        help="Recipients JSON. Weekly mail uses only the automatic lists.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview only. This is the default and the only working mode.",
    )
    parser.add_argument(
        "--send",
        action="store_true",
        help="Disabled. This tool does not post or send.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        help="Optional directory for the copy-paste text files.",
    )
    args = parser.parse_args(argv)
    if args.send:
        print(
            "ERROR: Live posting is disabled. This tool only writes a preview "
            "and copy-paste fallbacks. It does not email, and it does not post "
            "to WhatsApp, Instagram, Facebook, or Discord."
        )
        return 2
    try:
        facts = load_campaign(args.campaign)
        recipients = load_recipients(args.recipients)
        packet = render_packet(facts, recipients)
    except (FactsError, AudienceError, MessageEncodingError) as exc:
        print(f"ERROR: {exc}")
        return 2
    report = format_report(packet)
    sys.stdout.reconfigure(encoding="utf-8") if hasattr(sys.stdout, "reconfigure") else None
    print(report, end="")
    if args.out:
        write_fallbacks(args.out, packet)
        print(f"Wrote copy-paste files to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
