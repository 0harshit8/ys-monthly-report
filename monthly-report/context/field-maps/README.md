# Field maps

One file per Client, named after the Client. Each says which shape on which slide holds
which value, so the run can replace it without guessing.

Written once by Claude reading that Client's existing Monthly Report (ADR 0011), checked
by a human the first time, then frozen. The run never writes a field map.

A Client with several Campuses has one entry per Campus Block, in the order the deck has
them, each filled from its own row of the Master Report. Within one file, no two Blog
Ranking or Placement slides may share a `name`: the run saves each screenshot under that
name and looks it up by it, so a repeat would swap two Campuses' pictures. The run skips
a Client whose map repeats one rather than producing that deck.
