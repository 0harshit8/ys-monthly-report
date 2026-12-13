"""The checking step: hand it a produced Monthly Report, it says what is wrong with it.

Code, never a model reading its own work. It re-reads this month's Master Report rather
than trusting what the run believes it wrote, so a run that wrote the wrong number is
caught by the same check as a run that wrote nothing.

Nothing in here raises. A deck it cannot make sense of comes back as a complaint about
that deck, because a Flagged Report kept for a person beats a run that stopped.
"""

from tools import crops, deck, master_report

# A Client is sent the PDF as an email attachment, and a mail server that will not
# carry 25 MB turns it into a link instead, without telling anyone. Decimal MB, which
# is how a mail client counts: 25 MiB would let a PDF a reviewer is told is 26.2 MB
# through.
PDF_LIMIT = 25_000_000
# The Campus's Lead count, which is the one figure a month-on-month comparison means
# anything for. Qualified and New cover a different period from the total and from
# each other (ADR 0013), so they move freely with nothing wrong.
LEAD_COUNT = "total_leads"
MOST_A_LEAD_COUNT_MAY_MOVE = 0.5


def check(deck_path, seed_path, field_map, export_path):
    """Every complaint about this deck, in plain English. Empty means it passed."""
    flags = []
    # Which Campus a complaint belongs to is only said when there is more than one:
    # in a 47-slide deck "total_leads is blank" sends a reviewer nowhere without it.
    several = len(field_map["campuses"]) > 1
    for campus in field_map["campuses"]:
        # A Campus Block the deck never named has no name to say, and the
        # Client's is what a reviewer can look up (ADR 0011).
        called = campus["campus"] or field_map["client"]
        for flag in _check_campus(deck_path, seed_path, export_path, campus):
            flags.append(f"{called}: {flag}" if several else flag)
    # Neither of these is a Campus's complaint: one field map covers every Campus in
    # it, and one file is one weight however many Campuses are in it.
    return _unreviewed(field_map) + flags + _check_pdf(deck_path)


def _unreviewed(field_map):
    """Whether anybody has checked this Client's field map against a produced deck.

    The run trusts the map, so a confidently wrong one puts a wrong number in a real
    Client's report every month and nothing downstream notices (ADR 0011). The one
    guard is a person reading the first Monthly Report built from that map in full, and
    this says so on every deck until they have written their name into it.
    """
    if field_map.get("reviewed"):
        return []
    return [
        "no person has checked this Client's field map against a produced deck yet, so "
        "this Monthly Report must be read in full before it is sent, and the field "
        'map\'s "reviewed" filled in once it has been'
    ]


def _check_campus(deck_path, seed_path, export_path, campus):
    """Every complaint about one Campus Block, from its own row of the export."""
    flags = []
    # The slides are checked first because they do not need the export. A Campus
    # whose numbers cannot be read would otherwise have its pictures unchecked too.
    flags.extend(_check_rankings(deck_path, seed_path, campus.get("blog_rankings", [])))
    flags.extend(_check_placements(deck_path, seed_path, campus.get("placements", [])))
    try:
        expected = master_report.read_campus(export_path, campus["campus"])
    except master_report.MasterReportProblem as problem:
        return flags + [str(problem)]
    flags.extend(_lead_count_swing(seed_path, campus, expected))
    # `.get`, because a Campus Block need not have a Lead slide at all.
    for field in campus.get("fields", []):
        flags.extend(_check_field(deck_path, seed_path, field, expected))
    return flags


def this_decks_pdf(deck_path):
    """The PDF exported from this deck, or None if there is not one.

    ADR 0012 says the run must never treat a PDF sitting beside a deck as proof it was
    exported from it: a reviewer who corrects a Flagged Report by hand leaves last
    build's PDF behind, and so does a redo of one Client. An older file is therefore
    not this deck's, which is why the run flags the export and this check says nothing.
    """
    pdf = deck_path.with_suffix(".pdf")
    if not pdf.exists() or pdf.stat().st_mtime < deck_path.stat().st_mtime:
        return None
    return pdf


def _check_pdf(deck_path):
    """Whether the PDF beside this deck is too heavy to email.

    The deck is the working file; the PDF is what a Client is sent (ADR 0012), so the
    weight that matters is the PDF's. A deck with no PDF beside it yet is not this
    check's complaint: exporting one is the run's job, and saying so is its own flag.
    """
    pdf = this_decks_pdf(deck_path)
    if pdf is None:
        return []
    weighs = pdf.stat().st_size
    if weighs < PDF_LIMIT:
        return []
    return [
        f"the PDF weighs {weighs / 1_000_000:.1f} MB, so it cannot be emailed as an "
        f"attachment: {PDF_LIMIT / 1_000_000:.0f} MB is the most that goes through"
    ]


def _lead_count_swing(seed_path, campus, expected):
    """Whether this Campus's Lead count has moved too far from last month's.

    Last month's figure is the one in the seed Monthly Report, which is last month's
    deck: there is no separate state store to read it from. This month's is the one in
    the Master Report rather than the one on the slide, so a figure the run wrote
    wrongly is one complaint about that write and not two.

    Once per Campus, not once per mapped field. Global Edge School's deck carries its
    Total Leads in a table and again in a sentence, and one Campus's Lead count moving
    is one piece of news however many places it is printed.
    """
    field = next(
        (one for one in campus.get("fields", []) if LEAD_COUNT in one["holds"]), None
    )
    if field is None or LEAD_COUNT not in expected:
        return []
    try:
        now = _number(expected[LEAD_COUNT])
        before = _number(_seed_values(seed_path, field)[LEAD_COUNT])
    except (KeyError, AttributeError, ValueError):
        # A figure that is blank, missing or not a number is already its own flag.
        return []
    if before == 0:
        if now == 0:
            return []
        return [
            f"the Lead count is {now}, against none at all last month, which is more "
            "than a Lead count is expected to move in a month"
        ]
    move = (now - before) / before
    if abs(move) <= MOST_A_LEAD_COUNT_MAY_MOVE:
        return []
    # One decimal place, because a 50.4% move printed as 50% reads as a flag arguing
    # with itself.
    return [
        f"the Lead count is {now}, {abs(move):.1%} "
        f"{'up from' if move > 0 else 'down from'} last month's {before}, which is "
        f"more than the {MOST_A_LEAD_COUNT_MAY_MOVE:.0%} a Lead count is expected to "
        "move in a month"
    ]


def _check_rankings(deck_path, seed_path, rankings):
    """Every complaint about this Campus Block's Blog Ranking slides.

    The seed's own slides are read alongside the produced ones, because the thing most
    worth catching is a slide that still carries last month's picture: it looks
    finished, so nothing else would notice.
    """
    if not rankings:
        return []
    flags = []
    produced = deck.read_rankings(deck_path, rankings)
    seeded = deck.read_rankings(seed_path, rankings)
    for ranking, now, before in zip(rankings, produced, seeded):
        if now["problem"]:
            flags.append(now["problem"])
            continue
        name = ranking["name"]
        if now["pictures"] != 1:
            flags.append(
                f"the Blog Ranking slide for {name} carries {now['pictures']} "
                "pictures, so it does not have exactly one Ranking Screenshot"
            )
        # A crop that worked while the arrows were never drawn would otherwise ship
        # looking finished.
        if now["arrows"] != 2:
            flags.append(
                f"the Blog Ranking slide for {name} carries {now['arrows']} arrows, "
                "not the two a Ranking Screenshot is marked with"
            )
        if not before["problem"] and now["screenshot"] == before["screenshot"]:
            flags.append(
                f"the Ranking Screenshot for {name} is still the one from the seed"
            )
        # A slide whose text stops at the keyword has nowhere for a label to go, so
        # the run cannot write one and there is nothing to compare with last month.
        # Six of the real Blog Ranking slides read that way; report-rules.md says a
        # Blog Ranking slide carries a label, so this stands until one is added.
        if "label" not in ranking["holds"]:
            flags.append(
                f"the Blog Ranking slide for {name} carries no Blog Ranking label in "
                "brackets, so the run cannot write one: a person has to add it to the "
                "deck"
            )
            continue
        label = now["values"].get("label")
        # Spelt as a person spelt it, not as the vocabulary spells it: the deck's own
        # word is what a reviewer sees, so a flag has to quote it back (ADR 0022).
        if crops.canonical(label) is None:
            flags.append(
                f"the Blog Ranking for {name} reads {label!r}, which is not "
                f"{' or '.join(repr(one) for one in crops.LABELS)}"
            )
            continue
        was = None if before["problem"] else before["values"].get("label")
        if _slipped(was, label):
            flags.append(
                f"the Blog Ranking for {name} has slipped from {was!r} to {label!r} "
                "since last month"
            )
    return flags


def _slipped(before, now):
    """Whether a Blog Ranking label is worse than the one last month's deck carried.

    `crops.LABELS` is in order, best first: being cited in Google's AI Overview beats
    being above the school's own website, which beats being the organic result below
    it.

    Both months go through `crops.canonical` first, because a label is typed by hand
    and last month's spelling is not this month's. Until ADR 0022 a seed reading
    'After school website' matched nothing, so the comparison was skipped and a Client
    who had slipped was told nothing — silently, on 37 of the 310 real slides. A label
    that means none of the three still says nothing about last month.
    """
    before, now = crops.canonical(before), crops.canonical(now)
    if before is None or now is None:
        return False
    return crops.LABELS.index(now) > crops.LABELS.index(before)


def _check_placements(deck_path, seed_path, placements):
    """Every complaint about this Campus Block's Placement slides.

    The same two things that matter about a Ranking Screenshot matter here: that the
    slide has its picture at all, and that the picture is this month's. A slide still
    carrying last month's Yellow Slate page looks finished, so nothing else would
    notice it.
    """
    if not placements:
        return []
    flags = []
    produced = deck.read_placements(deck_path, placements)
    seeded = deck.read_placements(seed_path, placements)
    for placement, now, before in zip(placements, produced, seeded):
        if now["problem"]:
            flags.append(f"the Placement slide for {placement['name']}: {now['problem']}")
            continue
        name = placement["name"]
        if now["pictures"] != 1:
            flags.append(
                f"the Placement slide for {name} carries {now['pictures']} pictures, "
                "so it does not have exactly one Placement Screenshot"
            )
        if not before["problem"] and now["screenshot"] == before["screenshot"]:
            flags.append(
                f"the Placement Screenshot for {name} is still the one from the seed"
            )
    return flags


def _check_field(deck_path, seed_path, field, expected):
    flags = _check_label(deck_path, field)

    try:
        produced = deck.read_values(deck_path, field)
    except deck.FieldMapProblem as problem:
        return flags + [str(problem)]
    seeded = _seed_values(seed_path, field)

    for name in field["holds"]:
        if name not in expected:
            flags.append(
                f"{name} is mapped in the deck but this month's Master Report "
                "does not carry it"
            )
            continue
        value = produced[name]
        complaint = _number_complaint(value)
        if complaint:
            flags.append(complaint.format(name=name, value=value))
            continue
        if value == expected[name]:
            continue
        if value == seeded.get(name):
            flags.append(f"{name} still holds the seed's value ({value})")
        else:
            flags.append(
                f"{name} says {value} but this month's Master Report "
                f"says {expected[name]}"
            )
    return flags


def _check_label(deck_path, field):
    """Whether the label beside a mapped field still reads as the field map says."""
    try:
        found = deck.read_label(deck_path, field)
    except deck.FieldMapProblem as problem:
        return [str(problem)]
    mapped = field.get("label")
    if mapped is None or found == mapped:
        return []
    return [
        f"the label beside {field['name']} has changed: the field map says "
        f"{mapped!r}, the deck says {found!r}"
    ]


def _seed_values(seed_path, field):
    """What the seed held, so a field the run failed to replace can be named as such."""
    try:
        return deck.read_values(seed_path, field)
    except deck.FieldMapProblem:
        return {}


def _number_complaint(value):
    if value == "":
        return "{name} is blank"
    try:
        number = _number(value)
    except ValueError:
        return "{name} is not a number ({value})"
    if number < 0:
        return "{name} is negative ({value})"
    return None


def _number(value):
    """A figure as the export or the deck wrote it, as a number."""
    return int(value.replace(",", ""))
