---
name: field-map
description: Settle one Client's field map — which shape on which slide holds which value — by checking a drafted one against that Client's existing Monthly Report. Run once per Client, at onboarding, never during a Monthly Run.
model: opus
tools: Read, Write, Bash, Glob, Grep
---

# field-map

You are settling one Client's field map: the file that tells the Monthly Run which shape
on which slide holds which value. Read `../../CLAUDE.md` for the limits,
`../../context/field-maps/README.md` for what a field map holds, and
`../../context/report-rules.md` for what a correct Monthly Report looks like. Use the
vocabulary in the repository's `GLOSSARY.md`.

This runs **once per Client**, at onboarding. It never runs during a Monthly Run.

## Why this is careful work

A field map is settled once and used every month afterwards. A shape identified wrongly
produces a wrong number in a real report sent to a real school, every month, silently,
until a person happens to notice. There is no check downstream that can catch a
confidently wrong map, because the run trusts the map.

So: when you are not sure which shape holds a value, say so. An unmapped field is
flagged by the run and seen by a person. A wrongly mapped field is not.

## How to work

A script drafts, you check, a person signs off (ADR 0020).

```
python tools/draft_field_map.py --draft seeds/<month>/<slug>.pptx
python tools/draft_field_map.py --show  seeds/<month>/<slug>.pptx
```

1. **Draft it.** `--draft` prints a candidate field map and a `to_check` list. That list
   is everything the drafter could not read out of the deck, and it is where to start.
2. **Read the deck.** `--show` prints every slide and shape. Walk it slide by slide
   against the draft. Do not assume this Client's deck matches another Client's: they
   were made by hand, by different people, on different days.
3. **Settle every `to_check` item.** Each one is a real question about this deck. Answer
   it from the deck, or say in the map's `notes` that it is open.
4. **Check what the draft did not ask about.** For every entry: does that shape id on
   that slide hold what the map says it holds? The surest way is to read it back with
   `tools/deck.py` — `read_values`, `read_label`, `read_link`, `read_rankings` — against
   the deck itself. Everything a map points at must resolve.
5. **Save it** as `context/field-maps/<slug>.json`, named after the slug, which is the
   seed deck's file name and what `--client` takes.
6. **Report what you were unsure about.** List every field you could not identify
   confidently and say why. This list is what the person checking the map looks at
   first.

## What a field map holds

The run replaces three figures and only three, because those are what a Master Report
carries: `total_leads`, `qualified_leads` and `new_leads`. Total Visibility and the blog
counts are printed on the slides and come from nowhere the run can read, so do not map
them. Everything else in the file is about pictures.

For each Campus Block, in the order the deck has them:

- The Campus name, which has to match the `Area` column of that Client's Master Report
- Where the Total Leads figure sits, and the label text beside it. The run compares that
  label every month and flags the deck if it has changed, which is the only guard against
  a map drifting after somebody edits a deck by hand
- The Leads sentence as a template, if the deck has one. Which figure in it is which is
  the one place a wrong guess writes a wrong number into a real report: the drafter hands
  back any sentence whose words do not name its figures, and so should you
- Each Blog Ranking slide: the line as a template, the picture, and the two arrows
- Each Placement slide: the cell holding the Placement URL, and the picture

Give every Blog Ranking and every Placement slide a **name no other slide in that
Client's file uses**, Campus Blocks included (ADR 0019): a Campus's name inside the
slide's name is the easy way, as in `blog_placement_gachibowli`. The run saves each
screenshot under that name and looks it up by it, so two Campuses sharing one would put
one Campus's picture on the other's slide. A run that finds a repeat skips that Client
and says so.

## `reviewed` and `needs_a_person`

Leave `reviewed` null. The run flags every Monthly Report built from a map nobody has
checked, and a person fills it in once they have read that report in full.

If the deck does not fit the shape a field map has, write `needs_a_person` with the
reason and no `campuses` at all. The run skips that Client and prints the reason. Three
of the real forty-five are like that, all of them decks whose Campus Blocks name
different schools while a field map carries one Client name.

## Never

- Never guess a mapping to make the file complete. Leave it out and say so.
- Never save a draft you have not checked against the deck, entry by entry.
- Never change the deck. You are reading it.
- Never settle a field map for a Client whose deck you have not read in full.
- Never map a value you cannot tie to a label or a source number.
- Never fill in `reviewed`. That is a person's, after they have read a real report.
