# SBSBZ repository and advertising guidance

**Doc link:** <https://github.com/brando90/sbsbz/blob/main/AGENTS.md>

**TLDR:** Use `brando90/sbsbz` for all Stanford Bachata Sensual & Brazilian Zouk (SBSBZ) website, email-tool, and marketing work. `brando90/sbsbz-web` was deleted from GitHub on 09-24-2026 after its useful source and history were preserved here.

## One active repository

- Canonical repository: <https://github.com/brando90/sbsbz>; normal local checkout: `~/sbsbz`.
- On the Stanford Network Analysis Project (SNAP) cluster, the shared checkout is `/dfs/scratch0/brando9/sbsbz`, with `~/sbsbz` pointing there on configured nodes.
- `sbsbz-web` no longer exists on GitHub and is not a second application or a dependency. Do not recreate its checkout, develop there, or use its old cross-repository publishing instructions unless explicitly asked to recover history.
- The current `main` branch contains the website under `client/`, email tools under `py_src/`, and existing marketing material. It publishes <https://brando90.github.io/sbsbz/> through `.github/workflows/deploy.yml`; only `dist/public/` is deployed.
- Before editing, inspect the current branch and working-tree changes. Older event branches can contain outdated README instructions referring to `sbsbz-web`; preserve their work and consult current `origin/main` guidance. Do not reset or merge an event branch merely to change repositories.
- See `~/sbsbz/docs/repository-consolidation.md` for the file audit and retained design/history references. Use the current README for development and build commands.

## Experiments land on main (Brando, 11-27-2026)

Verified work lands on `main` by default. Put it in a numbered folder `experiments/NN_<name>_start_<DDMonYYYY>/` with `results.md` in that folder. Do not park verified work on a branch. This matches `brando90/agents-config` Rules 81, 39, 88, and 93. If the checkout cannot push to `main`, open a pull request that targets `main` and say so in `results.md`.

## Club advertising context

Before club advertising work, read docs/advertising-playbook.md and the current campaign records under events/. The playbook links the shared Google document and explains preparation versus sending, confirmed facts, instructor fallback, asset reuse, appropriate outreach and duplicate prevention.

Follow the latest explicit user request. Older marketing prompts are historical examples, not current schedules or automatic permission to send. This repository is public: do not commit chat screenshots, private exports, credentials, or private dispatch receipts. Keep shared behavior changes mirrored in AGENTS.md and CLAUDE.md.

For quarterly audience outreach, also read `docs/group-advertising.md`. Check existing Sent messages, moderator replies and private campaign receipts before sending; a new task must not repeat an already-submitted quarter announcement. Keep reusable routing rules aligned with the shared advertising document.

## Club email copies (Brando, 10-02-2026)

For Stanford Bachata Sensual & Brazilian Zouk messages, do not copy the work inbox `brando.science@gmail.com`. Blind-copy (BCC) `brandojazz@gmail.com` and `brando9@stanford.edu`, deduplicating envelope recipients. This club-specific preference overrides the general email audit-copy default. Preserve other explicitly authorized recipients.

## Printing flyers (Brando, 10-09-2026)

To print club flyers on Stanford Cardinal Print, follow `skills/sbsbz-cardinal-print-flyers/SKILL.md` and use its `scripts/print_flyers.sh`. When Brando asks to print, print: he has approved the cost. The skill also holds a copy-paste prompt for Claude, Codex or ChatGPT agents.

For Financial Officer (FO) work (instructor, DJ or food invoices and quotes, GSC/ASSU funding requests, GrantEd payments, reimbursements, the club ledger), follow `skills/sbsbz-financial-officer/SKILL.md`. Agents prepare GrantEd-ready packets in a gitignored `events/MM-DD-YYYY-fo-<task>/private/` folder. With Brando's stored Stanford login, agents may also sign in to GrantEd and submit the requests he asked for (10-14-2026); they never take trainings as him or pay anyone.

To check or book a Stanford grad-housing room for an SBSBZ event (Havana/GCC, Hacienda, Kennedy Great Room, EVGR C 153 Dance Studio), find each room calendar and its booking form and contact in `skills/sbsbz-room-calendars/SKILL.md`.
