# 10: The Campus name join

**What to build:** A field map's `campus` has to equal the `Area` column of that
Client's Master Report export, and for most Clients nobody has checked that it does.
Until it is settled, those Campus Blocks keep the seed's numbers and the Monthly
Report is flagged.

**Blocked by:** nothing in code. What is left needs the six multi-Campus Clients' real
exports.

**Status:** ready-for-human

## How this came up

The sibling problem is fixed. The export's `School Name` column used to be matched
against the field map's `client`, and the two disagree for most of the roster — the CRM
says "Acumen International School" where the deck says "Acumen". That match is gone: one
export file is one Client, said by the slug a person saved it under, and a row is picked
by its `Area` alone (see the commit that removed it).

With that out of the way, `Area` is what is left, and it is the same shape of problem.

## 20 of the 45 names were never Campus names

The count this issue opened with said 45 Campus Blocks carry a name "drafted from the
deck's own title slides". That was wrong about 20 of them, and their own field maps said
so all along:

> The Campus name 'Shankarpalle' was read from this deck's own `/search?q=` link,
> because a deck with one Campus Block carries no Campus title slide. It has to match
> the Area column of this Client's Master Report, and nothing in the deck says it does.

A deck with one Campus has no Campus title slide, because there is nothing to tell
apart. So `draft_field_map.py` took a word out of the deck's Yellow Slate search link
instead and put it in the `campus` field. That word is a search term. It was never the
deck's name for a Campus, and it was then being matched, letter for letter, against the
CRM's `Area` column.

Acumen is the proof. Its one row says `Mokila`; `Shankarpalle` matched nothing, so the
Campus Block kept last month's Lead figures. Kairos and Tatva matching their exports was
luck, not a check — nothing in either deck ever said it would.

**All 20 are now `null`**, which is what those decks actually say: one Campus Block, no
name. The rule built for the other 16 then applies unchanged — read the export's only
`Area`, refuse rather than guess if the export carries more than one row (ADR 0011).
Nothing new in code; Candiidus went first, in the slug commit, and the other 19 followed.

Where the 61 Campus Blocks stand now:

| | |
|---|---|
| `campus` named, from a real Campus title slide (6 multi-Campus decks) | 25 |
| `campus` `null`, because the deck never names a Campus | 36 |

Three further field maps carry no Campus Block at all — Aachi, Gitanjali and Sanskriti
Pre Schools, each one deck covering several differently-named schools. They wait on a
person for a different reason, and are `needs_a_person` already.

Every real export on disk now reads:

| Client | field map `campus` | export `Area` | |
|---|---|---|---|
| `kairos-international-school` | `null` | Financial District | reads |
| `tatva-global-school` | `null` | Bachupally | reads |
| `acumen` | `null` | Mokila | reads |
| `cgr-academy` | `null` | Patighanpur | reads |

## What is left, and it is a smaller thing than it was

The 25 named Campus Blocks sit on six decks: Akshara (8), JBCN (5), Global Edge (4),
Casagrand (3), NCFE (3), Vishwa Vidyapeeth (2). Those names came out of the decks' own
Leads tables — "Global Edge School **Kokapet**", "JBCN International School **Parel**" —
so which Campus Block goes with which row is already settled by the deck. None of the
six has an export on disk.

What is not settled is **spelling**. `read_campus` compares the two words exactly, case
included, so the likely failures are:

- Akshara's deck says `LB NAGAR`. An `Area` of `LB Nagar` does not match today.
- Global Edge's deck says `KPHB, Kukatpally`. An `Area` of `Kukatpally` does not match.

This is a punctuation-and-casing job, not a which-Campus job, and it cannot be done
without those six exports. A disagreement here is also cheap to see: the run already
flags the Campus whose row was not found, and separately notes every `Area` in the
export that no Campus Block covers, so both sides of a mismatch are named.

## Known wart, not blocking

36 of the 45 Clients now have a nameless Campus Block, and several flag messages
interpolate `campus["campus"]` straight into their text, so they read "None was not
found on any page of …". The Client and the slide are named in the same line, so nothing
is ambiguous — it is just noise. It predates this change (the first 16 had it) and is
worth a one-line fallback to the Client name in `monthly_report.py`.

## Done when

- [x] A single-block field map with `campus: null` reads the export's only `Area`, and an
      export with more than one row for such a Client is refused rather than guessed at
- [x] The 20 names that came from a `/search?q=` link rather than a Campus title slide
      are `null`, with each field map recording what the field used to hold and why
- [ ] The 25 names that did come from a Campus title slide have been checked against the
      six multi-Campus Clients' real exports, once those are on disk
- [ ] Each disagreement is either corrected in the field map or recorded as two genuinely
      different campuses, by somebody who knows the schools
