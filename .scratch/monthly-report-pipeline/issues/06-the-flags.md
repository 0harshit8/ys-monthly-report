# 06: The flags — comparing this month with last

**What to build:** The run compares what it found this month with what the seed Monthly
Report said, and flags anything a reviewer should see before sending. A Flagged Report is
still produced and kept: the flag is a reason to look, not a reason to discard.

This is what lets a reviewer sign off the unflagged decks on the strength of the checks
instead of reading all sixty.

**Blocked by:** 03, 04, 05

**Status:** ready-for-agent

- [ ] A Campus Lead count more than 50% away from last month's, either way, flags that
      Monthly Report
- [ ] A Campus found on a later listing page than last month flags that Monthly Report
- [ ] A Campus found at a worse position on the same page flags that Monthly Report
- [ ] A Campus not found on the listing at all flags that Monthly Report
- [ ] A Reported Keyword DataForSEO cannot find flags that Monthly Report
- [ ] A Blog Ranking worse than last month's flags that Monthly Report
- [ ] A produced PDF of 25 MB or more flags that Monthly Report, because it cannot be
      emailed as an attachment
- [ ] Every flag appears in the summary in plain English, naming the Client, the Campus
      and what changed
- [ ] The run never swaps a Reported Keyword or alters a figure in response to a flag
- [ ] Tests cover each flag in turn, with inputs crafted to trigger exactly that one
- [ ] Tests confirm a Monthly Report with no flags is produced clean and says so
