# seeds

The real Monthly Reports, one folder per month. This is what `--seeds` points at.

A run starts from an existing Monthly Report for each Client (ADR 0006), so these are a
pipeline input, not output. They are **not in git**: 539 MB of real Client decks, the same
reasoning as the Master Report exports, which also live on disk only.

```
seeds/2026-09/<client-slug>.pptx   39 Clients
seeds/2026-10/<client-slug>.pptx   35 Clients
seeds/2026-11/<client-slug>.pptx    3 Clients
```

Point a run at one month: `--seeds monthly-report/seeds/2026-10`. Any month will do as a
seed (ADR 0006); the October set is the fullest recent one.

## The file name is the slug

The run looks for `<client-slug>.pptx` and nothing else, and that slug is also the name of
that Client's field map in `context/field-maps/`. The decks arrived named by hand
(`Kairos International School report ..pptx`, ` Global Edge School monthly Report_.pptx`),
so each was renamed: the trailing "monthly report" words and punctuation dropped, the rest
lowercased and hyphenated. Where a Client's own name was shortened in the original file
name it stays short here — `manchester`, `suchitra`, `akshara`, `sagebrook`, `acumen`,
`knowledgeum`, `tsus`. The slug is the only thing that joins a Client's three
inputs — this deck, its field map, and its Master Report export, saved as
`<client-slug>.csv`. Saving an export under that name is what says whose it is; the
export's own `School Name` column is not matched against anything, because the CRM's
name for a school is usually not the one its deck prints.

## Where they came from

Two archives the Yellow Slate team exported from Drive on 2026-12-06:
`September Reports-20261206T160237Z-1-001.zip` and
`October Reports-20261206T160241Z-1-001.zip`. The September archive also carried nested
`October Reports` and `November Reports` folders, so the three months were sorted out by
the folder each deck sat in.

Four October decks — Global Edge School, Manchester, New Horizon International School and
Vishwashanti Gurukul — differ byte for byte between the two archives, with the same part
count, the same sizes and the same timestamps, which is what a re-save or a re-pack looks
like. The copy from the dedicated October archive was taken. Nobody has compared the two
slide by slide.

`not-a-monthly-report/` holds `CGR Academy Quarterly Report ..pptx`. Quarterly Reports are
out of scope (see the spec), and its slug would have collided with CGR Academy's monthly
one.
