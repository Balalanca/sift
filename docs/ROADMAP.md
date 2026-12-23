# Roadmap

## 0.9.6 distribution

Use the [Windows installation guide](INSTALLATION.md) for the unsigned Chrome and Edge package. Keep store submissions separate until each assigned ID is bound to the engine and native host, published privacy disclosures match the approved listing and the matching signed Windows installer has passed an upgrade test. Check fresh-profile onboarding with both the local catalogue and the optional refill.


## 0.9 unsigned preview

A regular channel can supply more than the most recent public feed through an optional older-upload setting. Subject novelty follows the requested percentage. Up to 50% the creator or the subject stays familiar. Creator spacing and the distance of new angles change with the slider. The maximum setting keeps strict unfamiliarity and can require a verified English audio label. Public lookup capacity and viable channels still bound inventory.

Use the local reliability command in the developer guide for repeated offline checks. Review short pages, returning suggestions, duplicates within a run and latency separately. Measure live refill performance with explicit consent and report it separately from cached-only coverage. No number of simulated pages establishes preference or a week of uptime.

## 0.8 unsigned preview

This build distinguishes rejected watches from recurring visits, preserves verified English candidates when sampling and isolates a single public feed server error. The watch bar uses explicit neutral surfaces and a red mark. For upgrade checks, verify the version in Settings under Import & data, reload the extension and refresh a YouTube watch page.

Release testing still needs sustained inventory and actual preference data. Across seven days, sample both first and later pages. Record only counts of Sift, YouTube and neither choices, with no titles or identifiers. Compute Sift wins divided by all decided pairs, and report abstentions separately. A zero denominator gives no result. Check the 60% goal separately for first and later pages. Record short pages, repeated IDs and prepared refresh times independently of this score. Synthetic test success cannot establish preference.

## 0.7 unsigned preview

This preview uses the YouTube-inspired palette and replaces the old zoom toggle with focus and Back. Atlas corrections, title comparisons and speculative local page preparation are available. See [the development log](PROGRESS.md) for measured coverage.

Remaining release gates include publisher signing, authenticated updates, verified browser store accounts, independent preference comparisons, multi-version Windows sign-in testing and sustained online inventory under the free allowances. No store submission or automatic download is enabled. Quantify live shortfalls separately from synthetic selection throughput.
Use the numbered acceptance criteria in [the specification](PROJECT_SPECIFICATION.md#part-xv--implementation-roadmap).

## 0.6 integrated update and acceptance criteria

Develop and test these changes together. Verify functionality first, then polish the interface and run a complete installed Edge walkthrough before release.

- Start the local engine invisibly on demand, recover from crashes and exit after inactivity. Preserve existing profiles and startup preferences.
- Broaden the catalogue beyond current sources. Improve niche matches, recent-interest weighting, creator diversity and learning from explicit feedback. Measure relevance and repetition across successive refreshes. Keep search separate from learning.
- Allocate actual recommendation slots by exploration percentage. At 0% use only established interests. At 100% require topics unrelated to both positive and negative signals, including semantic neighbours. Exclude known creators, watched videos and recent discoveries from exploration. Preserve English-only, quality and block filters. Show a shortfall if eligible results run out. Test both endpoints and intermediate splits, including odd batch sizes.
- Refine Atlas labels, adaptive nested subjects, size by recent engagement, emerging and fading interests, corrections, zoom and navigation. Avoid generic categories or fixed bubble counts.
- Keep the compact popup and add a full-page feed, Atlas, insights and controls. Adopt deeper emerald, restrained gold and less white across both surfaces. Check contrast, alignment, zoom and keyboard use.
- Improve first-run speed, offline recovery, installation and updates. Test Windows compatibility and prepare for signing and store distribution subject to external requirements.

**Live check completed manually** — After the early registration refusal, a manual test through the installed client on 23 December returned 24 distinct video IDs for “pottery techniques”. The repeat returned the same ordered IDs with two searches remaining on both responses. The scheduled run itself could not be verified.

**Scope** — 0.6 broadens the public index queries, retains independent catalogue import and keeps YouTube API results separate. Another independent provider, signed automatic updates, browser store publication, sustained real-world relevance and multi-version Windows sign-in testing remain open. No signing keys are distributed with Sift.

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
