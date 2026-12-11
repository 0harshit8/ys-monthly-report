"""Reading the Client tracking sheet, the hand-kept record of this month's blogs.

Outside `tools/` for the same reason `ranking/` and `placements/` are: it reaches the
network, and a test asserts that no module the run's own code lives in imports anything
that does. There is no credential here — the sheet is shared to anyone with the link, so
Google's own export endpoint serves a tab as CSV (ADR 0026).
"""
