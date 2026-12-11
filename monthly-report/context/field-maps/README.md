# Field maps

One file per Client, named after the Client's slug, which is also the name of that
Client's seed Monthly Report and what `--client` takes. Each says which shape on which
slide holds which value, so the run can replace it without guessing.

Drafted by `tools/draft_field_map.py` reading that Client's own existing Monthly Report,
checked entry by entry against that deck, and then frozen (ADR 0011, ADR 0020). The run
never writes a field map.

There are 45 here, one for every Client with a seed Monthly Report on disk. Three of
them say `needs_a_person` instead of describing a deck: see below.

## What the run replaces

Lead figures, and nothing else, because those are what a Master Report carries:
`total_leads`, `qualified_leads` and `new_leads`. Total Visibility and the blog counts
are printed on the slides and come from nowhere the run can read, so no field map maps
them.

A map holds a figure only where its deck prints one, so most Campus Blocks hold fewer
than three: of the 52 blocks with Lead fields today, 18 hold all three, 26 hold two and
8 hold only `total_leads`. Nine more hold none at all, because their Campus Block has no
Lead slide — the deck decides what a block holds and the run adds nothing to it, so that
is not a gap and not a complaint.

## How the run knows a mapped field has not moved

Someone editing a deck by hand is the thing a frozen map cannot survive, so every field
is anchored to words around it (ADR 0011):

- a figure **in a table cell** is anchored by the label in the neighbouring cell, which
  the map records and the run compares every month;
- a figure **in a sentence** is anchored by the whole sentence: the map holds the
  sentence as a template, and the run refuses the field if the words around the figure
  no longer read that way;
- a **Placement** is anchored by the Yellow Slate link in its own cell.

Every field in every map on disk has one of these. What none of them can do is tell one
Campus's table from another — all 52 labels read `No:of Leads` — so a block pointed at
the wrong Campus's slides is checked against the row its own map names and agrees with
itself. Nothing here catches that; the first-report review is what would.

Everything else a field map holds is about pictures: which shape on which Blog Ranking
slide is the Ranking Screenshot and which two arrows mark it, and which cell on which
Placement slide holds the Placement URL and which shape is the Placement Screenshot.

A Client with several Campuses has one entry per Campus Block, in the order the deck has
them, each filled from its own row of the Master Report. Within one file, no two Blog
Ranking or Placement slides may share a `name`: the run saves each screenshot under that
name and looks it up by it, so a repeat would swap two Campuses' pictures. The run skips
a Client whose map repeats one rather than producing that deck.

## `reviewed`

Null until a person has read the first Monthly Report built from that map in full. The
run flags every deck built from a map whose `reviewed` is null, because a confidently
wrong map puts a wrong number in a real school's report every month and nothing
downstream can catch it: the run trusts the map (ADR 0011).

Fill it in with who checked it and when, once they have:

```json
"reviewed": { "by": "a name", "on": "2027-01-05" }
```

All 42 that describe a deck are null today. Nobody has seen a Monthly Report built from any of them. The three `needs_a_person` files have no `reviewed` at all: there is nothing to review until somebody writes them a map.

## `needs_a_person`

A map may say, instead of describing a deck, why that deck cannot be described. The run
skips that Client and prints the reason. This is for a deck that does not fit the shape a
field map has — not for a value that is merely missing, which the run already flags.

Three decks are like that: `aachi-global-school`, `gitanjali-school` and
`sanskriti-pre-schools`. Each one's file says why. All three are Campus Blocks naming
different schools inside one deck, and one deck is one Client, whose Master Report is
one export file — so there is nowhere to put the second school's numbers.

## Three values no deck carries

These are read between the lines of the deck, and each file's `notes` says so:

- **`campus`** has to match the `Area` column of that Client's Master Report. A deck
  with several Campus Blocks names each one on a title slide. A deck with one does not
  name it at all, so it is taken from that Client's own `/search?q=<locality>` Placement
  URL, and 16 of the 45 have no such link and carry `null`. `null` is not a gap to fill
  in: the run reads the export's only `Area`, which a one-Campus Client's export has
  exactly one of, and flags the block rather than choosing when there are several.
- **`yellowslate_slug`** is the slug in a Campus's `/school/<city>/<slug>` link on
  Yellow Slate's own listing, which is how the browser finds a Campus on a page. No deck
  carries it; it is the Client slug and the Campus name joined.
- **`search_location`** is the city Decodo searches a keyword from. Taken only from a
  `/schools/<city>` link the deck itself carries, and left out otherwise.

The first two fail where a person can see it: a wrong `campus` means that Campus Block
keeps the seed's numbers and the Monthly Report is flagged by that Campus's name, and a
wrong `yellowslate_slug` means the Campus is not found on its page and the slide keeps
the seed's picture, also flagged. A wrong `search_location` would buy a screenshot of the
wrong city's results and say nothing, which is why it is never guessed.

## Which month's deck a map fits

Each file's `read_from` says which month's Monthly Report it was read from — the newest
one on disk for that Client. Shape ids are stable across a re-save, but half the decks
gained or lost slides between September and October while a person was editing them by
hand, so a map read from October need not fit that Client's September deck. Point
`--seeds` at the month each map was read from. Once the run itself produces a Client's
deck, next month's seed is this month's output and the shape stops moving.
