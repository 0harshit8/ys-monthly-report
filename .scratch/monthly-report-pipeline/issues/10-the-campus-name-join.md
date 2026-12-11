# 10: The Campus name join

**What to build:** A field map's `campus` has to equal the `Area` column of that
Client's Master Report export, and for most Clients nobody has checked that it does.
Until it is settled, those Campus Blocks keep the seed's numbers and the Monthly
Report is flagged.

**Blocked by:** nothing in code. This needs the real exports and, in places, a person.

**Status:** ready-for-human

## How this came up

The sibling problem is fixed. The export's `School Name` column used to be matched
against the field map's `client`, and the two disagree for most of the roster — the CRM
says "Acumen International School" where the deck says "Acumen". That match is gone: one
export file is one Client, said by the slug a person saved it under, and a row is picked
by its `Area` alone (see the commit that removed it).

With that out of the way, `Area` is what is left, and it is the same shape of problem:

| | |
|---|---|
| Campus Blocks across the 45 field maps | 61 |
| `campus` named, drafted from the deck's own title slides | 45 |
| `campus` `null`, because a single-Campus deck never names it | 16 |

Measured against the four real `2026-11` exports on disk:

| Client | field map `campus` | export `Area` | |
|---|---|---|---|
| `kairos-international-school` | Financial District | Financial District | reads |
| `tatva-global-school` | Bachupally | Bachupally | reads |
| `acumen` | Shankarpalle | Mokila | no row |
| `cgr-academy` | `null` | Patighanpur | no row |

Two of four. Nobody has seen the other 41 exports, so the real rate is unknown.

Three of four since the `null` half was built: only Acumen is left, and it is the half
that needs a person.

## The two halves, and they are not the same

**The 16 `null` ones were mechanical, and are done.** A Campus Block with no name reads
the export's only `Area`; an export carrying more than one leaves the block alone and
flags the report, because nothing on disk says which row is its. Same reasoning as the
`School Name` match that went before it, and "exactly one row" is enforced rather than
assumed. CGR Academy, the one `null` Client with a real export on disk, reads now.

**The named ones need a person.** `Shankarpalle` against `Mokila` is not a missing name,
it is a different one, and the two are adjacent places near Hyderabad. Either the deck
and the CRM are calling one campus by two names, or they are two campuses. Nothing on
disk says which, and a wrong answer puts one campus's Lead figures on another's slide
every month — the failure ADR 0011 and ADR 0026 both exist to prevent.

## Done when

- [x] A single-block field map with `campus: null` reads the export's only `Area`, and an
      export with more than one row for such a Client is refused rather than guessed at
- [ ] Every named `campus` has been checked against that Client's real export, once the
      exports are on disk
- [ ] Each disagreement is either corrected in the field map or recorded as two genuinely
      different campuses, by somebody who knows the schools
