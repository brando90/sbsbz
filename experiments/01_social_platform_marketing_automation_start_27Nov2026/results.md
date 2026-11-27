# Social platform marketing preview

As of 11-27-2026. Addresses [issue #3](https://github.com/brando90/sbsbz/issues/3). Nothing was posted to WhatsApp, Instagram, Facebook, or Discord, and no email was sent.

The historical prompts in `automation/prompts/` and `experiments/00_automating_marketing/` are examples. This packet follows `docs/advertising-playbook.md`: prepare a review copy, keep Brazilian Zouk named when the Zouk time is unknown, and do not invent a Zouk time.

## What was added

| Piece | Role |
|---|---|
| `social_campaign.py` | Preview command. `--send` exits 2. There is no live poster. |
| `facts.py` | Refuses a Facebook Page target, unconfirmed Zouk schedule fields, and `tonight` when it is not the event day. |
| `render.py` | Fills the templates, checks the copy, and builds the email with the UTF-8 sender. |
| `templates/` | WhatsApp, Instagram post, Instagram story, Facebook Group, Discord, and email subject/body. |
| `fixtures/example_campaign.json` | Placeholders only. `facts_are_current` is false. Not this week's class. |

WhatsApp is the SBSBZ group, as a copy-paste block. Instagram uses `@stanford_bachata_sensual_zouk` and the playbook link `https://linktr.ee/stanfordbachatazouk`. The story is three overlay lines for the same combined flyer. The Facebook Group target is `https://www.facebook.com/groups/857433758788901`. The Facebook Page `https://www.facebook.com/profile.php?id=100088177813469` is status `skipped`: Instagram auto-posts that Page, so the packet has no Page caption. Discord is a manual paste for Social Dance @ Stanford `#cross-campus-announcements` (`https://discord.com/channels/1409968641989935296/1409980377195483208`), after a human checks the channel header and existing officer posts. It is not a weekly automatic post.

An unknown instructor becomes `🕺Led by our teaching team`. The free-entry sentence is included only when `free_for_stanford` is true.

## Email lists

Automatic weekly To is only `stanford_bachata_zouk@lists.stanford.edu`. Blind copy is `brandojazz@gmail.com`, `brando9@stanford.edu`, plus the already committed `Tophnotch@gmail.com` and `riepingc@stanford.edu`. `brando.science@gmail.com` is blocked. `evgr-b-announce` is blocked. `evgr-b-chat` stays resident-forward only.

These are configured and held, not sent: `rains-chat@lists.stanford.edu`, `evgr-a-announce@lists.stanford.edu`, `evgr-c-announce@lists.stanford.edu`, `lyman-unofficial@lists.stanford.edu`. The old `@llists.stanford.edu` spellings are blocked typos. The previous `weekly_lists` array included Rains, the two typo announce addresses, and Lyman; a weekly run would have targeted them. Quarterly lists are unchanged and are not part of this weekly preview.

## Tests

Python 3.12.3.

```sh
python3 experiments/01_social_platform_marketing_automation_start_27Nov2026/test_social_campaign.py
```

```text
Ran 11 tests in 0.069s

OK
```

The tests check the example packet, Bachata times staying off unconfirmed Zouk lines, a confirmed Zouk time when the facts say it is confirmed, refusal of invented Zouk fields, refusal of a Page post, the teaching-team line, omission of the free-entry sentence, a reviewable packet that still does not send, copy-paste files, and the recipient catalog.

## Dry-run recorded on 11-27-2026

```sh
python3 experiments/01_social_platform_marketing_automation_start_27Nov2026/social_campaign.py --dry-run
```

Exit code 0. Full stdout:

```text
SBSBZ social preview
Live posting: disabled
Ready for human review: no
Campaign: example-not-a-live-event
Warning: Instagram still needs the approved combined flyer.
Warning: Bracket placeholders are still in the copy.
Warning: facts_are_current is false. This packet is an example, not this week's class.

## WhatsApp
Destination: SBSBZ group (main club chat)
Status: preview
Copy-paste fallback for the SBSBZ group. This preview does not open WhatsApp or send the message.
----- COPY-PASTE FALLBACK -----
💃 Dance with us this [term/quarter]!

📆 *Bachata Sensual* class happens *[day], [date]*!

📍Escondido Village Graduate Residences (EVGR) C Dance Studio

[time] beginner
[time] intermediate
[time] social/practice

🕺Led by our teaching team

Brazilian Zouk: schedule to be announced.

💰Free for Stanford students & affiliates. Beginners welcome—no partner or experience needed!

Join/get weekly updates & party RSVP: https://linktr.ee/stanfordbachatazouk
----- END COPY-PASTE -----

## Instagram post
Destination: @stanford_bachata_sensual_zouk
Status: preview
No flyer file was supplied. Attach the approved combined Bachata and Brazilian Zouk flyer by hand. Do not draw a Zouk time that has not been confirmed. Posting this image is what auto-posts the Facebook Page.
----- COPY-PASTE FALLBACK -----
Bachata Sensual and Brazilian Zouk with Stanford's club.

Bachata Sensual — [day], [date]
Escondido Village Graduate Residences (EVGR) C Dance Studio
[time] beginner
[time] intermediate
[time] social/practice
🕺Led by our teaching team

Brazilian Zouk: schedule to be announced.

💰Free for Stanford students & affiliates. Beginners welcome—no partner or experience needed!

https://linktr.ee/stanfordbachatazouk

#StanfordDance #BachataSensual #BrazilianZouk #StanfordLife
----- END COPY-PASTE -----

## Instagram story
Destination: @stanford_bachata_sensual_zouk
Status: preview
Overlay these lines on the same combined flyer. No flyer file was supplied. Attach the approved combined Bachata and Brazilian Zouk flyer by hand. Do not draw a Zouk time that has not been confirmed.
----- COPY-PASTE FALLBACK -----
Bachata Sensual · [day], [date]
Escondido Village Graduate Residences (EVGR) C Dance Studio
Brazilian Zouk · schedule to be announced
----- END COPY-PASTE -----

## Facebook Group
Destination: https://www.facebook.com/groups/857433758788901
Status: preview
Post this to the Facebook Group only. Do not also post it to the Facebook Page.
----- COPY-PASTE FALLBACK -----
Come dance with SBSBZ this [term/quarter].

Bachata Sensual — [day], [date]
Escondido Village Graduate Residences (EVGR) C Dance Studio
[time] beginner
[time] intermediate
[time] social/practice
🕺Led by our teaching team

Brazilian Zouk: schedule to be announced.

💰Free for Stanford students & affiliates. Beginners welcome—no partner or experience needed!

https://linktr.ee/stanfordbachatazouk
----- END COPY-PASTE -----

## Facebook Page
Destination: https://www.facebook.com/profile.php?id=100088177813469
Status: skipped
The Facebook Page auto-posts from the Instagram post. This packet does not post to the Page, so the advert is not published twice.
No Page caption is included. Do not paste a second post to the Page.

## Discord
Destination: Social Dance @ Stanford / #cross-campus-announcements
Status: preview
Copy-paste fallback for a human. Confirm the channel header, and check for an existing officer post before pasting. This is not a weekly automatic post. https://discord.com/channels/1409968641989935296/1409980377195483208
----- COPY-PASTE FALLBACK -----
Stanford Bachata Sensual & Brazilian Zouk

Bachata Sensual — [day], [date]
Escondido Village Graduate Residences (EVGR) C Dance Studio
[time] beginner
[time] intermediate
[time] social/practice
🕺Led by our teaching team

Brazilian Zouk: schedule to be announced.

💰Free for Stanford students & affiliates. Beginners welcome—no partner or experience needed!

https://linktr.ee/stanfordbachatazouk
----- END COPY-PASTE -----

## Email
Destination: stanford_bachata_zouk@lists.stanford.edu
Status: preview
Preview only. Blind copy: brandojazz@gmail.com, brando9@stanford.edu, Tophnotch@gmail.com, riepingc@stanford.edu. Held and not included: rains-chat@lists.stanford.edu, evgr-a-announce@lists.stanford.edu, evgr-c-announce@lists.stanford.edu, lyman-unofficial@lists.stanford.edu.
Subject-Charset: utf-8
UTF-8 check: subject and body round-trip; payload is 7-bit ASCII.
----- COPY-PASTE FALLBACK -----
Subject: SBSBZ preview 💃🕺 — Bachata Sensual & Brazilian Zouk (do not send)

Dance with us this [term/quarter]!

Bachata Sensual — [day], [date]
Escondido Village Graduate Residences (EVGR) C Dance Studio
[time] beginner
[time] intermediate
[time] social/practice
🕺Led by our teaching team

Brazilian Zouk: schedule to be announced.

💰Free for Stanford students & affiliates. Beginners welcome—no partner or experience needed!

Weekly updates and party RSVP: https://linktr.ee/stanfordbachatazouk
Instagram: https://www.instagram.com/stanford_bachata_sensual_zouk/

With rhythm and joy,
SBSBZ Club Leadership
----- END COPY-PASTE -----
```

`--send` prints `Live posting is disabled` and exits 2.

## Still waiting

- A confirmed class date, times, venue, and instructor before any copy loses its brackets. Zouk stays "schedule to be announced" until a time is actually confirmed.
- The approved combined flyer file, set as `flyer_path` on the campaign. This preview does not draw one.
- An explicit request to post or send. The tool will still refuse `--send`; a person pastes the fallback, or a later change would have to add a real poster.
- Permission before anyone mails the held residence lists. `evgr-b-announce` stays off.
