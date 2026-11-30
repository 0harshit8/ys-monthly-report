"""The checking step: hand it a produced Monthly Report, it says what is wrong with it.

Code, never a model reading its own work. It re-reads this month's Master Report rather
than trusting what the run believes it wrote, so a run that wrote the wrong number is
caught by the same check as a run that wrote nothing.

Nothing in here raises. A deck it cannot make sense of comes back as a complaint about
that deck, because a Flagged Report kept for a person beats a run that stopped.
"""

from tools import deck, master_report


def check(deck_path, seed_path, field_map, export_path):
    """Every complaint about this deck, in plain English. Empty means it passed."""
    flags = []
    for campus in field_map["campuses"]:
        try:
            expected = master_report.read_campus(
                export_path, field_map["client"], campus["campus"]
            )
        except master_report.MasterReportProblem as problem:
            flags.append(str(problem))
            continue
        for field in campus["fields"]:
            flags.extend(_check_field(deck_path, seed_path, field, expected))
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
        number = int(value.replace(",", ""))
    except ValueError:
        return "{name} is not a number ({value})"
    if number < 0:
        return "{name} is negative ({value})"
    return None
