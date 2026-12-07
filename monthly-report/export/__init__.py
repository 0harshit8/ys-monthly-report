"""Turning a finished Monthly Report into the one file a Client is sent.

Outside `tools/` for the reason `ranking/` and `placements/` are: this talks to
PowerPoint over COM (ADR 0012), which is software outside this process, and the run's
own code is kept clear of anything like it.
"""
