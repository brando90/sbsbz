---
name: sbsbz-room-calendars
description: Find and check Stanford graduate-housing room calendars fast, and know how each room is booked. Use when checking availability or booking a room for an SBSBZ (Stanford Bachata Sensual & Brazilian Zouk) class, social or event, for example Havana (GCC), Hacienda, the Kennedy Great Room or the EVGR C 153 Dance Studio.
---

# Skill: SBSBZ room calendars (where each room calendar is, how to check it, how to book)

**Doc link:** <https://github.com/brando90/sbsbz/blob/main/skills/sbsbz-room-calendars/SKILL.md> (GitHub is canonical; the Drive copy "SBSBZ room calendars skill" sits in the SBSBZ Marketing folder's "Agent skills and prompts" folder).

All calendar ids and links below were checked on 12-09-2026.

## Quick table

| Room | Calendar id | How to check | How to book / contact |
| --- | --- | --- | --- |
| **Havana** Multipurpose Room 102A (GCC) | `114rtcv6folgpkrg16fu6e2m0c@group.calendar.google.com` | Google Calendar connector `list_events` with this calendarId (in Brando's calendar list as "Havana") | [GCC Room Reservation Form](https://stanforduniversity.qualtrics.com/jfe/form/SV_07n4yx13iQfFPue) (Stanford SSO). Rains Housing Service Center: `rainsservicecenter@stanford.edu`, (650) 725-4739 |
| Bogota 212 (GCC) | `td3mfqdr37jip80uh4avin6rr4@group.calendar.google.com` | `list_events` (not in Brando's calendar list, but readable by id) | Same GCC form and contact |
| Nairobi 213 (GCC) | `m4kka09v9gpuku238h4c4peve8@group.calendar.google.com` | `list_events` by id | Same GCC form and contact |
| Sydney Children's Playroom 215 (GCC) | `ses1u6edji82f0um7dnikqdq08@group.calendar.google.com` | `list_events` by id | Same GCC form and contact |
| **Hacienda** (Rains) | `ot1nooe8s4blc95kgful5o8888@group.calendar.google.com` | `list_events` ("Hacienda") | [Rains Room Reservation Form](https://stanforduniversity.qualtrics.com/jfe/form/SV_dbSsH9TVVz86f9Y). Rains Housing Service Center `rainsservicecenter@stanford.edu` |
| Fairclough (Rains) | `lfs37djghfep9495jmk5cj3nt0@group.calendar.google.com` | `list_events` ("Fairclough") | Same Rains form and contact |
| Timoshenko (Rains) | `hdj6aj8mmjut8opo3oukoc4efo@group.calendar.google.com` | `list_events` ("Timoshenko") | Drop-in only (first-come, first-served) |
| Willis Lounge (Rains) | `old02ol0t35jcdkef09662vlo4@group.calendar.google.com` | `list_events` ("Willis") | Closed for the Rains renovation until spring 2027 |
| **Great Room** (Kennedy) | `kennedycommonspace@gmail.com` | `list_events` ("Great Room") | [Kennedy Room Reservation Form](https://stanforduniversity.qualtrics.com/jfe/form/SV_9tbamz3vZmey3Xw). Kennedy Housing Service Center: Daisy Rivas, `kennedyservicecenter@stanford.edu`, (650) 724-0544 (Kennedy residents get priority) |
| Meeting Room (Kennedy) | `5gocc9hge8e84ndbrrfb7lrmgs@group.calendar.google.com` | `list_events` ("Meeting Room") | Same Kennedy form and contact |
| **EVGR C 153 Dance Studio** | `cal_lo_evgr_building_c_153@o365.stanford.edu` (Outlook/Exchange room) | **Outlook on the web only**, see below. Google Calendar returns 404 `notFound`; the Outlook connector's free/busy returns error 5009 "Unable to resolve e-mail address" | [EVGR Graduate Community Room Reservation Form](https://docs.google.com/forms/d/e/1FAIpQLSf8pWDjsD6Ll9YL1wqfCPt2Wk8nuch4z7MTUzQJ-IIZ5MIIYg/viewform), linked from the [EVGR rules page](https://rde.stanford.edu/studenthousing/reserving-escondido-village-graduate-residences-spaces). EVGR Housing Service Center: Catherine Bennett, `evgrservicecenter@stanford.edu` |

Rules and calendar pages: [Common Space Reservations](https://rde.stanford.edu/studenthousing/common-space-reservations) (GCC, Kennedy, Rains; embedded calendars) and [EVGR reservation rules](https://rde.stanford.edu/studenthousing/reserving-escondido-village-graduate-residences-spaces).

## Checking a Google room calendar (fast path)

1. Call the Google Calendar connector's `list_events` with `calendarId` = the id from the table, `startTime`/`endTime` for the day, and `timeZone: America/Los_Angeles`.
2. If the connector fails, the same calendars are public. Fetch `https://calendar.google.com/calendar/ical/<calendar id>/public/basic.ics`, or open the embedded calendar on the Common Space Reservations page.
3. Read the event titles. Rains/GCC titles often start with the time, e.g. "8PM-10PM: Hacienda: SBSBZ Goodbye Bachata Class". All-day notes such as "GCC Hours: 9AM-8PM" or "Willis - Closed for Renovations" are notices, not bookings.

## Checking EVGR C 153 (Outlook on the web)

1. Open <https://outlook.office.com/calendar> in the browser, signed in to Stanford (`brando9@stanford.edu`) through Stanford SSO.
2. **Add calendar > From directory**, search **"EVGR C 153"**, and add it. It stays added for next time.
3. Go to the date. The room shows **busy blocks only** ("Busy"), with no titles or organizers.

**This room calendar displays in Eastern time: subtract 3 hours for Pacific (e.g., SBSBZ's Fri 12/11 6–9 PM Pacific booking shows as 9 PM–midnight; a Thu 12/10 block shown as 7:30–10:30 PM is 4:30–7:30 PM Pacific). Always check the time zone setting before reporting times.**

Example, Fri 12/11/2026 (as displayed, Eastern): free 3–9 PM, busy 9 PM–midnight, free midnight–1 AM. In Pacific that is free noon–6 PM, busy 6–9 PM, free 9–10 PM. The busy block is SBSBZ's own 6–9 PM booking; the 6–9 PM limit came from EVGR's 3-hour rule, not from another booking.

## Rules and gotchas

- **Pending requests don't show on room calendars.** A submitted form or email is not on the calendar until housing approves it and adds it.
- **events.stanford.edu doesn't list room bookings.** Use the room calendars above.
- **GCC / Havana hours:** the published Havana reservation hours are 9 AM–11 PM. **During finals week they are 9 AM–8 PM** (the Havana calendar showed "GCC Hours: 9AM-8PM" for Dec 7–11, 2026), and Ray's Grill staff remind groups at 7:30 PM.
- **Havana food:** if the event needs food, drinks or alcohol, contact Ray's Grill at the GCC **at least 1 week ahead**. Alcohol in Havana must be bought through Ray's Grill; no hard liquor.
- **EVGR Dance and Yoga Studios:** **3-hour max per reservation**, **once a week per group**. Open 7 AM; close 11 PM Sun–Thu and 1 AM Fri/Sat. Leave **at least 30 minutes** between events. Requests take 3 working days to process.
- **Cleanup:** setup and cleanup must fit inside the reserved time. Housing recommends ending parties or large gatherings about **1 hour before the reservation ends** (30 minutes for small events). EVGR: complete the EVGR Room Condition Checklist on arrival and after the event; your Stanford ID card opens the studio.
- **Havana, Hacienda, Great Room:** the first week of each quarter is for CA/GLO only, and CA/GLO events can bump others with 3 days' notice.
- **Event Manager:** must attend the whole event, plus one more per 25 attendees over 25. At least 50% of attendees must be Stanford graduate students (EVGR).
