# Roadmap
Use the numbered acceptance criteria in [the specification](PROJECT_SPECIFICATION.md#part-xv--implementation-roadmap).

**Current position.** 0.3 provides offline knowledge expansion, hierarchical interest families, private replay, outcome summaries and release tooling. Signed-out YouTube mounting and three local packaged browser workflows passed. The gateway runs in local workerd against a simulated provider. Real availability and satisfaction remain unproven.

**Remaining external acceptance work**

1. On a volunteer machine follow [the private trial](COMPARISON.md) with an actual Takeout export and manual Chrome extension installation. Use only reported aggregate results to decide whether to revise retrieval, graph expansion or exploration. No private data in Git.
2. Select a GitHub repository and visibility. After authorization run Windows CI and the manual preview workflow on a clean runner. Check upgrade from 0.2, sign-in startup with both settings, removal and Windows versions separately. Review third-party terms and release rights. Publish only verified artifacts with matching SHA-256 files.
3. Before any hosted staging, review provider rules and Free quotas with the owner, confirm a developer-controlled YouTube project and Cloudflare target and configure the secret only in the provider. Validate actual usage and shutdown. Until then use local suggestions and independent catalogues. Respect Wikimedia denials.

**Phase checkpoints**

* 0–2 · Build, secure loopback, transactional Takeout. Verify clean CI and real export variants.
* 3–5 · Compare chronological baselines, dynamic prototypes, lifecycle and overlap. Require reproducible retrieval measurements.
* 6–9 · Validate independent catalogues and graph expansion, enforce atomic shared limits, diversify and adapt through reversible feedback.
* 10–13 · Exercise MV3 workflows in both browsers, including YouTube navigation, privacy controls and Atlas.
* 14–15 · Compare ablations and profile realistic histories. Review threats and recovery.
* 16–17 · Bundle on Windows, test installation, startup, upgrades and removal in clean VMs before release.
