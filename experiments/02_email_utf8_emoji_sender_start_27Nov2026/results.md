# UTF-8 and emoji email sender

As of 11-27-2026. Addresses [issue #1](https://github.com/brando90/sbsbz/issues/1). No live SMTP message was sent. No app password was created or read.

## What was wrong

On Python 3.12, a UTF-8 locale already encoded an emoji subject as `=?utf-8?b?...?=` and the body as base64 `text/plain; charset="utf-8"`. That path round-trips.

A non-UTF-8 locale does not. With `LC_ALL=C` and `PYTHONUTF8=0`, Python hands `--subject`, `--body`, and stdin to the script as surrogate-escaped strings (PEP 383). `MIMEMultipart` then writes the subject as `=?unknown-8bit?b?...?=`. Many mail clients do not render that as emoji. The same locale also made the dry-run crash on its own em dash before it could print the message, because stdout was ASCII.

The sender passed `msg.as_string()` to `SMTP.sendmail`. That call encodes a string as ASCII, so any non-ASCII leak becomes `UnicodeEncodeError` at send time. Bodies stay 7-bit (base64) on purpose. Office 365 SMTP often does not accept raw 8-bit message bodies.

## What changed

`py_src/send_weekly_email.py` now:

- Turns surrogate-escaped CLI and stdin text back into Unicode, and reads JSON and body files as UTF-8.
- Reconfigures stdout and stderr to UTF-8 so the preview can print emoji.
- Serializes the message, requires the bytes to be 7-bit ASCII, refuses `unknown-8bit`, and checks that the decoded subject and plain body match the originals.
- Passes that ASCII string to `sendmail`, so newline conversion to CRLF stays as it was.
- Rejects a subject that contains a line break.
- Applies `py_src/club_audience.py` before any SMTP connection. `evgr-b-announce`, `evgr-b-chat`, the typo domain `llists.stanford.edu`, and `brando.science@gmail.com` cannot be recipients. Blind copy always includes `brandojazz@gmail.com` and `brando9@stanford.edu`, deduplicated against To. A `--test-addr` run does not add those blind copies, and it still rejects a forbidden address.
- Skips the SMTP config file on `--dry-run`, so a preview does not read the app password.

`py_src/recipients.json` keeps one automatic weekly list, `stanford_bachata_zouk@lists.stanford.edu`. Rains, Escondido Village Graduate Residences A announce, C announce, and Lyman are configured as held, not sent. The old `@llists.stanford.edu` spellings are recorded as blocked typos. Quarterly lists are unchanged and are not a weekly blast. `py_src/recipients_bachata_list.json` now includes the required `brandojazz@gmail.com` blind copy.

## Tests

Python 3.12.3. No network and no password file.

```sh
python3 experiments/02_email_utf8_emoji_sender_start_27Nov2026/test_utf8_email.py
```

```text
Ran 12 tests in 0.155s

OK
```

The 12 tests cover surrogate repair, refusal of an `unknown-8bit` subject, emoji / ZWJ family / flag / em dash / accent round-trip, the HTML alternative, a rejected newline in the subject, a fake SMTP server that records the ASCII payload, a dry-run that does not construct SMTP, required blind-copy dedupe, the forbidden addresses, both committed recipient files, a C-locale CLI dry-run, a blocked list that exits 2 before SMTP, and emoji on stdin under a C locale.

## Dry-run recorded on 11-27-2026

```sh
python3 py_src/send_weekly_email.py --dry-run \
  --subject "SBSBZ Test 💃🕺 — naïve" \
  --body "Hello from SBSBZ! 🔥 — São Paulo." \
  --recipients py_src/recipients.json
```

```text
Weekly send: 1 list + 4 BCC
Held, not sent: rains-chat@lists.stanford.edu, evgr-a-announce@lists.stanford.edu, evgr-c-announce@lists.stanford.edu, lyman-unofficial@lists.stanford.edu
Not used: evgr-b-announce (blocked), evgr-b-chat (resident forward only), brando.science@gmail.com (do not copy).

============================================================
DRY RUN — Email would be sent with these details:
============================================================
From:     brando9@stanford.edu
Reply-To: sbachatasensualzouk@gmail.com
To:       stanford_bachata_zouk@lists.stanford.edu
BCC:      brandojazz@gmail.com, brando9@stanford.edu, Tophnotch@gmail.com, riepingc@stanford.edu
Subject:  SBSBZ Test 💃🕺 — naïve
Subject-Charset: utf-8
------------------------------------------------------------
Hello from SBSBZ! 🔥 — São Paulo.
------------------------------------------------------------
UTF-8 check: subject and body round-trip; payload is 7-bit ASCII.
============================================================

Summary: 5 previewed, 0 sent.
Dry run complete.
```

Exit code 0. `Subject-Charset: utf-8` is the check that the subject did not fall back to `unknown-8bit`.

## Live SMTP, still waiting on a Stanford app password

Do this only when Brando asks for a real send. This experiment did not do it.

1. Sign in at <https://mysignins.microsoft.com/security-info> as `brando9@stanford.edu` and complete Duo.
2. Add a sign-in method, choose App password, and name it `SBSBZ Email Script`.
3. If App password is missing from the menu, Stanford has it disabled. Ask `help@stanford.edu` to enable app passwords or SMTP client submission for the mailbox. Do not invent a password.
4. Store the password outside the repo:

```sh
mkdir -p ~/.config/sbsbz
chmod 700 ~/.config/sbsbz
# write ~/.config/sbsbz/smtp_config.json with smtp.office365.com, port 587,
# username brando9@stanford.edu, and the app password
chmod 600 ~/.config/sbsbz/smtp_config.json
```

5. Send one message to the jazz inbox, then read it in Gmail and in Stanford Outlook. Confirm the subject emoji, the em dash, and `naïve` / `São`.

```sh
python3 py_src/send_weekly_email.py \
  --test-addr brandojazz@gmail.com \
  --subject "SBSBZ Test 💃🕺 — naïve" \
  --body "Hello from SBSBZ! 🔥 — São Paulo."
```

6. Repeat with `--html` only after that plain-text message renders. A send to the weekly list is a separate request. `--quarterly` is not a weekly blast; confirm the quarter was not already submitted before using it.
