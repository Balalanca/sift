# Roadmap
Use the numbered acceptance criteria in [the specification](PROJECT_SPECIFICATION.md#part-xv--implementation-roadmap).

**Current position.** 0.4 adds optional, separate YouTube search. Sift provides offline knowledge expansion, hierarchical interest families, private replay, outcome summaries and release tooling. [Public source and Windows checks](https://github.com/Balalanca/sift/actions) are available. Signed-out YouTube mounting, local Takeout ingestion, reimport and three packaged browser workflows passed. A separate live staging Worker answered repeated and cross-client searches. Long-term uptime and satisfaction remain unproven.

The [0.5.0 Windows preview](https://github.com/Balalanca/sift/releases/tag/v0.5.0-preview) adds offline search drafts, separate search tabs, deeper community retrieval, model validation, Watchlist filtering, thumbnail preferences and a revised Atlas. The packaged flow passed on a disposable Windows runner.

0.5.1 separates starter examples and adds local matching against a broader community index. Measure how often verified matches help different profiles, especially outside technical subjects.

0.5.2 limits learning and discovery to English titles and groups repeated topics into an adaptive Atlas. Evaluate missing topics, ambiguous words, genre coverage and title language errors using synthetic cases and local review.

0.5.3 displays all supported subjects and adds a personal refresh with a local-only alternative. Check quality across repeated refills and track how frequently the source can supply enough distinct creators.

0.5.4 revises navigation and feedback, records refused metadata requests briefly and expands the packaged workflow checks.

**Remaining external acceptance work**

1. The unpacked 0.5.4 extension passed an Edge walkthrough after upgrade. Follow [the private trial](COMPARISON.md). Check actual relevance, unfamiliar creators and repetition. Keep all personal history out of Git.
2. Verify an actual Windows sign-in cycle with startup enabled and disabled on multiple Windows versions. The isolated 0.2 payload upgrade and removal passed. Review distribution rights again before broader release.
3. Keep the staging secret only in the provider. Recheck policies, quota, branding, retention and consent when changing the search flow. Check sustained traffic and shutdown. Respect Wikimedia denials.

**Phase checkpoints**

* 0–2 · Build, secure loopback, transactional Takeout. Verify clean CI and real export variants.
* 3–5 · Compare chronological baselines, dynamic prototypes, lifecycle and overlap. Require reproducible retrieval measurements.
* 6–9 · Validate independent catalogues and graph expansion, enforce atomic shared limits, diversify and adapt through reversible feedback.
* 10–13 · Exercise MV3 workflows in both browsers, including YouTube navigation, privacy controls and Atlas.
* 14–15 · Compare ablations and profile realistic histories. Review threats and recovery.
* 16–17 · Bundle on Windows, test installation, startup, upgrades and removal in clean VMs before release.
