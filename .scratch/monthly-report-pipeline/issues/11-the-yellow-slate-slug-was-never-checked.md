# 11: The Yellow Slate slug was never checked

**What to build:** Every Campus's `yellowslate_slug` has to be the slug Yellow Slate's
own listing anchors use. `draft_field_map.py` manufactures it as
`<client-slug>-<slugified campus>` and nothing has ever compared it to the live site. A
wrong one costs that Campus every Placement Screenshot, silently: the slides keep last
month's pictures and nothing in the deck says they are stale.

**Blocked by:** nothing in code. Checking is cheap; correcting is a person's edit.

**Status:** ready-for-human

## How this came up

Candiidus International School, 2026-11. All five Placement Screenshots came back "not
found on any page". The school had not dropped off the listings. The slug was wrong:

| | |
|---|---|
| field map had | `candiidus-international-school-jp-colony-patancheru` |
| `/school/hyderabad/<that>` | 404, "Page Not Found" |
| listing anchors say | `candiidus-international-school-patancheruvu` |
| that page's canonical | `/school/hyderabad/candiidus-international-school-patancheruvu` |

Checked on 2026-12-12 against `/schools/hyderabad/patancheruvu`, where the Campus is the
first of 12 cards. Corrected in that one field map; the other 60 Campus Blocks have not
been looked at.

The failure is quiet in a way the others are not. A missing export skips the Client and
says so. A Campus with no export row keeps the seed's numbers and flags the report. A
wrong slug just places no picture, so the seed's picture stays — a finished-looking deck
with last month's screenshots in it.

## How to check one

The slug is matched against the anchors the page carries, so the page is the authority:

    https://yellowslate.com/school/<city>/<yellowslate_slug>

A 200 with the school's own name in the `<title>` reads; a 404 "Page Not Found" does
not. The city segment is part of the join — the same slug under the wrong city 404s —
so it has to come from that Campus's `search_location`. Yellow Slate's own city slugs
are not all the obvious ones (`vizag`, not `visakhapatnam`).

Beware the near-miss: `candiidus-international-school-patancheru` also answers 200,
because it redirects. Only the canonical slug matches a listing anchor, so a 200 is not
enough on its own — compare it to the canonical URL the page returns.

## All 61 checked, 2026-12-12

Every Campus Block's slug was fetched at `/school/<city>/<slug>`, the city taken from
that Campus's `search_location`, and compared to the canonical URL the page returns.

| | |
|---|---|
| Campus Blocks with a slug | 61 |
| slug the site actually uses | **18** |
| slug nothing answers to | 42 |
| slug answers but redirects elsewhere | 1 (`avb-public-school-ipextension-patparganj` -> `avb-public-school-patparganj`) |

So 43 of 61 were wrong, across 29 of the 45 field maps. Two causes, both from
`draft_field_map.py` building the slug as `<client-slug>-<slugified campus>`:

- **14** are just the Client slug with no locality at all, because the Campus was
  `null` -- a single-Campus deck names no Campus, so there was nothing to append. The
  site always has a locality: `meluha-international-school` against the live
  `meluha-international-school-kokapet`.
- The rest have a locality the site does not use (`acumen-shankarpalle` where the site
  and the CRM both say Mokila), or the deck's short name where the site has the
  school's full one (`acumen-` where the site has `acumen-international-school-`).

23 of the 43 are their Client's only Campus Block, where a run can correct itself
without any choice to make. The other 20 belong to Clients with several, where a
listing page can carry two of them and the run will refuse to choose.

### The run now corrects what it can

`placements.as_the_page_has_it` looks the Campus up by the longest leading part of its
slug that exactly one school on the page answers to, takes the picture of that, writes
the slug it used into `placements.json`, and flags the Monthly Report with the slug to
put in the field map. It never writes the field map. So **one `--fetch` run now prints
the correction for every Campus it can resolve** -- that is the cheapest way to get the
remaining list, and it costs nothing at Decodo.

What it cannot do is choose between two campuses of the same Client on one page, or
find a Campus that has genuinely gone. Those still read "not found on any page".

### What the correction gets right, and the one way it can be wrong

Replayed against the two saved Hyderabad listing pages in `tests/fixtures/pages/`,
19 of the wrong slugs belong to Hyderabad Clients and 5 of them resolve there:

| field map slug | the page's slug | |
|---|---|---|
| `cgr-academy` | `cgr-academy-patighanpur` | right -- the CRM's Area says Patighanpur too |
| `meluha-international-school` | `meluha-international-school-kokapet` | right |
| `vista-international-school` | `vista-international-school-nalagandla` | right |
| `manchester` | `manchester-global-school-kandukur-mandal` | right |
| `suchitra-kompally` | `suchitra-academy-jeedimetla` | **a person should confirm this one** |

The last row is the hazard worth knowing about. `suchitra-kompally` has no match, so the
lookup falls back to its first part, `suchitra`, and exactly one school on the page
answers to it -- Suchitra Academy in Jeedimetla. Jeedimetla is next to Kompally and it
is very probably the same school, but nothing on the page proves that, and a one-token
fallback on a short Client slug is where a different school of a similar name could be
picked. This is why the correction is flagged on the Monthly Report with the slug it
used and never written into the field map: the flag is the place a person catches it.

The other 14 read "not found" here only because these are 2 pages of about 194. A real
run walks up to 15. The ones that will still not resolve are the multi-Campus Clients --
`akshara` has 8 blocks and `global-edge-school` 4, so as soon as two of them sit on one
page there is a choice to make and the run refuses to make it.

### The 43

| field map | blocks | `campus` | `yellowslate_slug` |
|---|---|---|---|
| `acumen` | 1 | Shankarpalle | `acumen-shankarpalle` |
| `akshara` | 8 | LB NAGAR | `akshara-lb-nagar` |
| `akshara` | 8 | Pocharam | `akshara-pocharam` |
| `akshara` | 8 | Karimnagar | `akshara-karimnagar` |
| `akshara` | 8 | Kismatpur | `akshara-kismatpur` |
| `akshara` | 8 | Nadergul | `akshara-nadergul` |
| `akshara` | 8 | Suchitra | `akshara-suchitra` |
| `akshara` | 8 | AS Rao Nagar | `akshara-as-rao-nagar` |
| `akshara` | 8 | Kukatpally | `akshara-kukatpally` |
| `amrita-international` | 1 | `null` | `amrita-international` |
| `avb-public-school` | 1 | Ipextension Patparganj | `avb-public-school-ipextension-patparganj` |
| `bridgewoods-international-school` | 1 | `null` | `bridgewoods-international-school` |
| `casagrand-international-school` | 3 | Kelambakkam | `casagrand-international-school-kelambakkam` |
| `cgr-academy` | 1 | `null` | `cgr-academy` |
| `global-edge-school` | 4 | Kokapet | `global-edge-school-kokapet` |
| `global-edge-school` | 4 | KPHB, Kukatpally | `global-edge-school-kphb-kukatpally` |
| `global-edge-school` | 4 | Vasanthnagar | `global-edge-school-vasanthnagar` |
| `global-edge-school` | 4 | Madhapur | `global-edge-school-madhapur` |
| `horizon-experiential-world-school` | 1 | `null` | `horizon-experiential-world-school` |
| `jain-international` | 1 | `null` | `jain-international` |
| `jbcn-international-school` | 5 | Oshiwara | `jbcn-international-school-oshiwara` |
| `jbcn-international-school` | 5 | Mulund | `jbcn-international-school-mulund` |
| `knowledgeum` | 1 | `null` | `knowledgeum` |
| `lexicon-school` | 1 | Kalyani Nagar | `lexicon-school-kalyani-nagar` |
| `manchester` | 1 | `null` | `manchester` |
| `meluha-international-school` | 1 | `null` | `meluha-international-school` |
| `national-centre-for-excellence` | 3 | CV Raman Nagar | `national-centre-for-excellence-cv-raman-nagar` |
| `national-centre-for-excellence` | 3 | Mandur | `national-centre-for-excellence-mandur` |
| `national-centre-for-excellence` | 3 | Indira Nagar | `national-centre-for-excellence-indira-nagar` |
| `new-horizon-international-school` | 1 | `null` | `new-horizon-international-school` |
| `sagebrook` | 1 | Financial District Nanakram Guda | `sagebrook-financial-district-nanakram-guda` |
| `satya-school` | 1 | Sector 49 | `satya-school-sector-49` |
| `sharanya-narayani` | 1 | `null` | `sharanya-narayani` |
| `suchitra` | 1 | Kompally | `suchitra-kompally` |
| `sunbeam-school` | 1 | `null` | `sunbeam-school` |
| `the-academic-city` | 1 | Nelamangala Town | `the-academic-city-nelamangala-town` |
| `the-infinity-school` | 1 | `null` | `the-infinity-school` |
| `the-peepal-grove-school` | 1 | `null` | `the-peepal-grove-school` |
| `tsus` | 1 | Chokkanahalli | `tsus-chokkanahalli` |
| `vishwa-vidyapeeth` | 2 | Vikramashila | `vishwa-vidyapeeth-vikramashila` |
| `vishwa-vidyapeeth` | 2 | Takshashila | `vishwa-vidyapeeth-takshashila` |
| `vishwashanti-gurukul` | 1 | Loni Kalbhor | `vishwashanti-gurukul-loni-kalbhor` |
| `vista-international-school` | 1 | `null` | `vista-international-school` |

## Done when

- [x] Every `yellowslate_slug` has been checked against the live page
- [x] A wrong slug no longer costs the slide: the run finds the Campus anyway where
      there is no choice to make, and says what the slug should be
- [ ] The 43 are corrected in their field maps, from what the next `--fetch` prints,
      with a note on each saying it was checked
- [ ] The 20 on multi-Campus Clients are checked by hand, because the run will not
      choose between two campuses of one Client on one page
- [x] `draft_field_map.py` says in the drafted map's notes that the slug is a guess
      (it already says this for the Campus name), and how to check it
