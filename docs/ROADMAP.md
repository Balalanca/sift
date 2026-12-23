# Roadmap
Use the numbered acceptance criteria in [the specification](PROJECT_SPECIFICATION.md#part-xv--implementation-roadmap).

**Current position.** 0.3 provides offline knowledge expansion, hierarchical interest families, private replay, outcome summaries and release tooling. [Public source and Windows checks](https://github.com/Balalanca/sift/actions) are available. Signed-out YouTube mounting, local Takeout ingestion, reimport and three packaged browser workflows passed. A separate live staging Worker answered repeated and cross-client searches. Long-term uptime and satisfaction remain unproven.

**Remaining external acceptance work**

1. Follow [the private trial](COMPARISON.md) with manual browser extension installation. Check actual relevance, unfamiliar creators and repetition. Keep all personal history out of Git.
2. Verify an actual Windows sign-in cycle with startup enabled and disabled, an upgrade from 0.2 and multiple Windows versions. Review third-party terms and release rights before publishing binaries. Include matching SHA-256 files.
3. Keep the staging secret only in the provider. Review API policies, free quotas, branding, retention and client consent before shipping connected builds. Check sustained traffic and shutdown. Until then use local suggestions and independent catalogues. Respect Wikimedia denials.

**Phase checkpoints**

* 0–2 · Build, secure loopback, transactional Takeout. Verify clean CI and real export variants.
* 3–5 · Compare chronological baselines, dynamic prototypes, lifecycle and overlap. Require reproducible retrieval measurements.
* 6–9 · Validate independent catalogues and graph expansion, enforce atomic shared limits, diversify and adapt through reversible feedback.
* 10–13 · Exercise MV3 workflows in both browsers, including YouTube navigation, privacy controls and Atlas.
* 14–15 · Compare ablations and profile realistic histories. Review threats and recovery.
* 16–17 · Bundle on Windows, test installation, startup, upgrades and removal in clean VMs before release.
