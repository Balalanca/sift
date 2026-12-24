# Development log
## Installer revision 3

Replaced the external automatic browser launch with a persistent final page. The clipboard option remains independent. The local NSIS build compiled. Release jobs now require the visible steps, correct folder, automatic and manual copy and the full synthetic first run on both browsers before publication.

[Revision 3 passed both first-run tests and was published](https://github.com/Balalanca/sift/actions/runs/51476861600). The public download test pins the resulting installer digest.

## GitHub installer acceptance on Windows

[Clean installation run](https://github.com/Balalanca/sift/actions/runs/51474675231) passed on separate Windows Server 2025 hosts for Chrome and Edge. Each browser downloaded the unsigned 0.9.7 setup 2.1 preview from the public README. The test checked its pinned SHA-256, clicked Install with defaults, verified the clipboard and native registrations, enabled Developer mode and used Load unpacked with the Windows folder picker. The installed extension launched the engine on demand, imported synthetic history, displayed the Atlas, accepted a 15-item catalogue, produced picks at 75% exploration and recorded feedback. A saved pick survived browser restart.

The automatic guide appeared on the Chrome host. The Edge host did not show its title within 15 seconds. A [repeat run](https://github.com/Balalanca/sift/actions/runs/51475365802) passed both browser journeys but neither host showed the guide title within 20 seconds. This check cannot distinguish a background tab from a failed launch. The installed guide opened directly on all four hosts. Added the Start menu fallback to the local README. The test opens the extensions manager and installed popup by address. It does not cover toolbar menu placement, consumer Windows 11 reputation prompts or live YouTube results. The disposable machines use fresh profiles and synthetic fixtures.

## 0.9.7 guided installer revision 2

The installer now offers one Install screen and opens a local guide with a copyable folder path. Chrome and Edge still require Load unpacked. In isolated launches both browsers opened a new tab instead of the internal extensions address. The guide gives menu directions and a manual fallback. This revision keeps the existing app and browser identity. No engine update is needed for current 0.9.7 users.

The first hosted run stopped before publication because the isolated clipboard test did not include LogicLib. The full installer already included it. The corrected test harness compiled locally.

The guide passed in Chrome, Edge and Chromium with network requests blocked, a simulated clipboard, special characters in folder names and three viewport widths. The synthetic source browser test, UI, worker, preview and ranking checks passed along with 161 Python and 20 JavaScript tests. The disposable installer test verified 1,563 file hashes and preserved an unrelated file. The hosted runner tests the native clipboard routine separately and verifies that silent installation leaves its test value untouched.

## 0.9.7 sparse histories

The original 2022 synthetic history could not ground the default familiar mix after a live public refill. Discover now offers a recent import or an explicit move to 75% exploration. The same test on the packaged Edge build returned 11 picks after the change in 25.8 seconds total, without enabling recurring channel lookups. The count and duration depend on stock and hardware. Pick for me now places its navigation above the card.

All 161 Python and 20 JavaScript tests passed. The source smoke test exercises the recovery action, adds fresh independent inventory for the second batch and checks no repeated URLs at 100%. The initial test pool alone could not supply both pages. Synthetic selection p95 was 16.9 ms over 2,020 pages. Worker, layout, feedback, Atlas stress, preview, local package hashes and isolated upgrade and removal checks passed.

## 0.9.6 installation and first feed

New profiles with an imported history and no independent videos can choose an automatic public refill or import a local list. The recurring-channel checkbox starts off. The popup checks for inventory before requesting its first batch, stops waiting on changes in another window and offers setup help when the engine is unavailable. The installation guide covers the shared Chrome and Edge profile, checksums and troubleshooting.

Local checks passed for all 161 Python and 20 JavaScript tests, source Chromium, worker, layout, feedback, Atlas stress and offline preview. Selection p95 was 18.1 ms across the 2,020-page synthetic run while packaging. This measures selection only. Browser store distribution, signing, independent preference comparisons and sustained reliability remain separate release gates.

## 0.9.5 feed frequency

Settings now groups hidden words with two optional local frequency preferences. The ranker makes space after three matches on a page for a reduced subject. It also checks the previous three pages for a rare subject. Both preferences are soft and leave maximum exploration alone. They never add votes. Series inference requires three matching titles and a majority of the creator's catalogue. Home can also recognize repeated specific phrases or longer keywords on a known channel with two recent days of matching evidence. This fallback requires stronger semantic agreement than a named subject.

All 161 Python and 19 JavaScript tests passed. The synthetic rotation check covered 2,020 pages with 9.8 ms selection p95. Expanded filters fit at 320, 360 and 400 px. Source Chromium, packaged Chromium and Edge, feedback, Atlas stress, worker and preview checks passed. The isolated Windows upgrade checked 1,562 file hashes and preserved an unrelated file on removal. All five release checksums matched. The installed engine reported healthy, startup and native registration were preserved and Edge showed 0.9.5 enabled after reload. Finite inventories can still cause late repeats among familiar picks.

## 0.9.4 familiar supply

A recent creator and an independently recognized subject can now support a familiar pick together. The fallback needs two recent days of matching titles from the same creator, a named subject and semantic agreement. It cannot admit an unfamiliar creator to Home. Excluded video IDs no longer contribute evidence through a renamed title. The creator limit remains one per page.

The new operator-only holdout experiment removes the latest fifth of events and clears actions, impressions, preferences and model snapshots on a memory copy before rebuilding. It reports aggregate overlap after 1, 5, 10 and 20 pages. The comparison with a prior ranker was mixed across settings and page depths. A fixed current catalogue cannot establish viewer satisfaction. The separate offline refresh test covered all ten settings and the mixed slider sequence. Pages can include previously presented videos when inventory runs low. Longer-term supply and quality remain under observation.

All 157 Python and 19 JavaScript tests passed. Source and packaged browser smoke tests, layout, Atlas stress, feedback, worker and preview checks passed. The 2,020-page synthetic run measured 17.6 ms selection p95 during packaging. The isolated Windows upgrade checked 1,562 files and preserved an unrelated file. The release hashes matched, the installed engine returned healthy, startup and native registration were verified and Edge showed 0.9.4 enabled after reload.

## 0.9.3 recommendation variety

The first five cards now rotate creators across recent batches. Explicit interests and recurring channel subjects help space related picks. Generic verbs no longer qualify as single-word interests. Above 50%, the target distance increases with exploration. The open slots favor standalone introductions over fragments and make space for the smaller independent catalogue. Maximum exploration skips those ordering preferences. Title screening detects conflicting language labels and checks quoted works independently. Unknown audio is still excluded when maximum exploration audio verification is enabled.

Daily replay now records aggregate creator concentration and repeated interest labels for the first five slots. Personal replays exposed late-page Home pressure that still needs attention. The chronological comparison used a fixed current catalogue with later watches withheld and feedback removed. Catalogue coverage and creator selection limit any inference about future satisfaction.

Local checks passed for 151 Python tests, 19 Node tests, the Worker, layouts, Atlas stress, preview, source Chromium and packaged Chromium and Edge. The synthetic 2,020-page run reported an 11.3 ms selection p95. The isolated Windows upgrade checked 1,562 files and preserved the unrelated file on uninstall. Release hashes, installed health, native registration and Edge reload were checked. No week-long result is claimed.

## 0.9.2 cold starts and recommendation cards

Existing neural profiles can reuse title language decisions, embeddings and local similarity calculations without starting the training stack. Missing inputs can still require classification or inference. New supplies prepare vectors outside the profile write lock. Opening an existing feed schedules one disposable offline page after the response. A changed profile or expired page invalidates it. The standalone language-cache path closes its transaction before discovery reserves a write lock.

The popup draws an animated Sift mark during startup, respects reduced motion and offers Retry on a stalled state read. Cards have three controls, duration on the thumbnail when available, and a reversible For me rating. The local reliability summary distinguishes complete daily attempts from short spot checks.

The release check rejected an outdated frozen ranking module. The fresh executable passed comparison against the source and launcher. Local checks passed for 141 Python tests, 19 Node tests, the Worker simulation, layout, controls, Atlas stress, preview and 2,020 synthetic pages (selection p95 12.3 ms). Biome reported four CSS specificity warnings and informational style suggestions. Source Chromium and packaged Chromium and Edge passed a full restart with a synthetic profile. On this machine the packaged restart to visible cards measured 1,358 ms in Chromium and 1,042 ms in Edge with thumbnails off. These timings exclude native messaging and live inventory.

The isolated Windows upgrade checked 1,562 file hashes and preserved an unrelated file on uninstall. Release checksums matched. The installed upgrade preserved startup and matched extension and engine hashes. Both host registrations, health and the reloaded Edge popup were checked. The ongoing multi-day assessment has no final result yet.

## 0.9.1 refresh performance

The engine reuses unchanged interest comparisons across local refreshes and speculative page preparation. The bounded in-memory cache is scoped to the engine, clears with profile deletion, and keys comparisons by candidate metadata, effective channel evidence, accepted languages, dated watches and active feedback. Page composition, exposure penalties and rotation are recalculated. The extension shows the selected page’s actual creator and angle counts, with a preview while adjusting exploration.

The offline reliability check includes a 13-page slider sequence in addition to independent per-setting runs. It now distinguishes first-page latency from subsequent refresh timing and counts repeated titles separately. Daily checks sample availability when the device is running. They cannot establish continuous uptime.

Measured on synthetic fixtures. Python formatting, lint and type checking, 130 backend tests, 18 JavaScript tests, replay, the Worker simulator and browser layout checks passed. JavaScript lint reported informational suggestions. Rotation completed 2,020 pages with selection p95 of 18.6 ms during the build. Source Chromium and packaged Edge and Chromium passed. The isolated upgrade verified 1,562 file hashes and preserved an unrelated file on removal. All sidecar hashes matched. The silent installed upgrade preserved startup, matched the packaged engine and extension, verified host registration and returned healthy at 0.9.1. Existing browser sessions were left alone.

## 0.9.0 unsigned Windows preview

Added a separate opt-in older-upload path for recurring channels and deployed the capped /uploads endpoint to the existing free staging Worker. Each page reserves three upstream requests. The ledger limits are 40 per installation and 200 globally per Pacific day. Search and audio budgets are unchanged. The new path checks consent and channel eligibility again before storing results. Local upload metadata expires after 28 days on database access. Changing the slider to 100 skips personalized refills.

Home can recognize a series from two recent viewing days on a known channel. Guided selection varies the preferred distance and creator mix, protects deep inventory for later pages and identifies adjacent angles. Novelty on both axes is reserved for settings above 50%. Offline maximum exploration skips IDs without usable audio labels before scoring. The reliability command records only aggregate metrics outside the repository. Offline replay and live label checks were exercised separately. The seven-day assessment has started. No continuous uptime, guaranteed inventory or viewer preference result is claimed.

Measured with synthetic fixtures on Windows. The 129 Python and 18 JavaScript tests passed. Python formatting, lint and types passed. JavaScript lint reported informational suggestions only. Replay, the Worker simulator, feedback layout, four-view layout, Atlas stress and offline preview passed. The selector completed 2,020 pages across 101 slider settings with 22.7 ms p95 on the synthetic fixture during concurrent build work. Source Chromium and packaged Chromium and Edge smoke tests passed. The isolated Windows upgrade checked 1,562 file hashes and preserved an unrelated file during removal. All release sidecar hashes matched. The silent installed upgrade preserved startup and verified the host registrations, engine, extension payload and health. No live browser windows were manipulated.

## 0.8.0 unsigned Windows preview

The watch bar now sets explicit neutral surfaces and red accents. Settings provides a manual reload, and a mismatch between the running manifest and engine versions surfaces a warning. A signed-out, headless Edge check on a public YouTube watch page found one 0.8.0 control and a visible creator. The consent overlay partly covered the control. Separate fixtures checked both themes at eight widths with green page variables, stale markup replacement, feedback and undo. Existing user tabs and the live browser extension manager were left untouched.

Rejected items no longer count toward recurring channel thresholds. Some promotional phrases receive a ranking penalty. At maximum exploration, sampling retains verified English candidates before requesting additional checks. Feed rotation tolerates a single server error while preserving denial and quota backoff. The local comparison filters duplicate input and reports decided choices separately from abstentions.

Measured on Windows. 118 Python and 17 Node tests passed, with formatting, types, lint (informational suggestions only), replay, Worker, layout, Atlas stress, preview, source Chromium and packaged Chromium and Edge checks. Synthetic rotation passed 2,020 pages over all 101 settings with 13.2 ms p95 selection time. In a separate synthetic test with 2,200 candidates and 300 cached English labels, 20 prepared pages returned all 300 unique IDs without lookups. The longest measured transaction was 29.08 ms in the targeted run, excluding preparation and rendering. These tests do not establish live supply, preference or end-to-end speed.

All release checksums matched. Isolated upgrade from 0.2.0 verified 1,562 files and preserved an unrelated file on uninstall. The silent installed upgrade from 0.7.0 preserved startup, matched the packaged engine and extension files, verified both native host registrations and returned 0.8.0 from the health endpoint. No live browser reload, multi-day preference study, independent PC certification, signed update or store release is claimed.

## 0.7.0 unsigned Windows preview

Added reversible Atlas controls for frequency, hiding, grouping and separating supported subtopics. Focused local picks leave the main feed and impression history untouched. The full view offers a tab-only comparison of current picks with manually supplied titles. It makes no search or training calls. The YouTube strip replaces stale markup on injection and uses a red mark, dark or light neutral surfaces and two rating controls.

The Windows engine can prepare one complete page in a temporary in-memory copy after a refresh. It uses cached language checks only, limits preparation to profiles up to 192 MiB and rejects stale results after database changes or two minutes. Public feed imports retain channel IDs and skip re-encoding existing candidates. The optional lookup limits are unchanged.

Measured locally on Windows. Formatting, Python lint and types, 111 backend tests, synthetic replay, 17 Node tests, the Worker suite, Atlas stress, popup layout, feedback layout, offline preview and source Chromium integration passed. Extension lint reported informational suggestions only. The synthetic rotation exercise completed 20 pages at each of 101 settings with the requested split and no repeated IDs. Final selection p95 was 12.8 ms on this fixture, excluding retrieval, encoding, API requests and UI. Real catalogue supply remains finite.

The live signed-out YouTube mount check found one control and creator. Both packaged Edge and Chromium tests passed with temporary profiles. A separate hidden instance restarted after forced termination and exited after inactivity. An isolated upgrade from 0.2.0 verified 1,562 file hashes and preserved an unrelated file on uninstall. The silent installed upgrade preserved startup and passed native host, engine state and extension file checks. Existing browser tabs were left alone. No signing, store publication, signed updater, external beta study, live twenty-page guarantee or clean-VM sign-in certification is claimed.
## Recommendation quality across refreshes

After an earlier batch, familiar slots through 50% exploration use word and phrase similarity to the two closest distinct titles from the same creator. This reranks eligible picks only. The comparison uses up to 1,500 recent titles from 90 days, skips negative actions and scores 64 candidates at a time. Recent channels and near-duplicate titles get a stronger cooldown. Credited tracks can match alternate versions. Numbered subjects can qualify with repeated evidence. Obscured titles move down within the same recommendation category. Language screening now handles lowercase guest credits in all-caps titles. Discovery filters cover more listing and episode formats.

Formatting, lint, type checks, 105 backend tests and synthetic replay passed. Synthetic coverage exercises three consecutive pages at seven exploration levels and checks masked-title ordering. In local Home simulations, later-watch matches improved on each full page across overlapping dates, with a small first-page top-five decline. A separate check with short disjoint outcome windows had few matches, with gains confined to page three. The current catalogue, tuning on overlapping histories and limited labels constrain interpretation. No satisfaction or live supply claims follow from these tests.

## First-page title quality

Guided picks give less weight to weak subject matches from unfamiliar channels. Short stream notices move down the familiar and guided lists. Discovery skips obvious property listings and prefers standalone titles to later installments. Topic evidence preserves recurring names across title separators, avoids phrases spanning those separators and drops generic single-word labels. English screening rechecks ambiguous all-caps titles in lowercase and invalidates the previous language cache.

Formatting, lint, type checks, 91 backend tests and synthetic replay passed. Offline replay on overlapping cutoffs improved first-page later-watch matches, left the top five level overall and reduced cumulative matches across three pages. This version prioritizes the first page. The current catalogue and historical watches cannot establish past availability or satisfaction. The title filters are heuristics. The separate English audio requirement at maximum exploration stays in place.

## Home rotation and guided recommendations

Home leads with subject evidence. Once Sift has offered a creator, recent viewing across distinct days and similarity to multiple examples from that creator help rank subsequent uploads. Moderate similarity to disliked titles lowers a pick's score. Close matches remain excluded. On refresh, when fewer than two pages of unseen creators remain, a bounded preference for creators with multiple eligible uploads helps preserve one-off matches.

Guided exploration keeps familiar subjects eligible on known channels and anchors new subjects to recurring creators. A nearby angle has a distinct explanation. Recent titles and creators incur a four-batch diversity penalty. Higher exploration also checks prior subjects across languages. English audio verification at maximum exploration is unchanged.

Local checks passed for formatting, lint, types, 86 backend tests, synthetic replay, 17 extension tests, layout, feedback, Atlas stress, Worker and preview checks. Extension lint retains nine warnings. Offline chronological comparisons used the current catalogue and overlapping windows. They suggest a small improvement across multiple pages with a mixed first-page result. Later watches are an imperfect proxy for satisfaction. No live refill capacity was measured.

## YouTube palette, Atlas navigation and ranking follow-up

Sift uses dark neutral surfaces, white controls and red accents. The YouTube controls inherit the site's light and dark colors. The Atlas drops the zoom toggle and includes Back, Escape, reselecting a bubble and tapping empty space. Returning restores the map scroll position. Monthly bars have labels. Cards show existing positive feedback and hour-length durations. The popup preserves ranked order within each batch.

A single rejection no longer suppresses every video from a channel. Explicit blocks remain effective. Identical normalized titles do not count as separate evidence in Home, and distinct viewing days increase subject weight. Within a batch, a repeated title is suppressed even from another creator. Ranking limits novelty comparisons to eligible candidates. A local language cache and an impression index reduce repeated work. Local deletion clears the language cache.

81 backend and 17 Node tests passed with format, typing, replay, Worker, layout, feedback, Atlas stress, preview and packaged Chromium smoke checks. Biome completed with warnings. The isolated browser reloaded to cards in 190 ms with thumbnails blocked. In a six-run local comparison at 26% exploration, median ranking time was 1.01 s with warm caches and 3.98 s with language and title caches cleared. This excludes starting the engine and network refills. Synthetic replay recall@4 remained 0.75. These checks do not measure personal satisfaction. Local installation verified by hash and state response. Edge hot reload remains unverified.

## Atlas collisions and stricter Home, local follow-up

The overview moves each whole SVG family inside a small circular range around its packed center. Nearby families deflect on contact, larger ones move less on impact, and reduced motion and focus controls remain available. Synthetic checks tracked the label, rim and nested cells in Chromium. A 36-body simulation ran for two simulated minutes without overlaps or centers leaving their ranges.

At zero exploration, a channel qualifies by itself after four distinct videos across three days within 90 days, with at least one visit within 30 days. Otherwise it needs a visit within 45 days and a subject match. Channel IDs take precedence over names. From 1 to 24 percent, unfamiliar channels have a gradually increasing cap and still need subject evidence. The refill scheduler favors recurring channels at low settings.

77 backend and 17 Node tests passed with lint, typing, formatting, replay, Worker, layout, feedback, Atlas stress and preview checks. Three in-memory Home batches returned 45 distinct videos from known creators. The packaged Chromium smoke test passed. The installed Home refresh returned 15 fresh picks from familiar creators. This measures the selection rules only.

## Discovery controls and Atlas motion, local follow-up

Home requires subject evidence even for recurring creators. Related channel feeds are opt-in. From 1 through 50 percent, new subjects require a recurring channel. Above 50 percent both may be new. At 100 percent Sift shuffles eligible videos and can require an English default audio language via the deployed Worker. That check uses public IDs, skips unknowns and caches labels locally for a day. It has separate daily limits of 500 global batches and 100 per installation. Manual search retains the 10 and 3 limits. Labels can be inaccurate and eligible results can run out.

Discover can shuffle one pick at a time and revisit up to four previous batches. Search and data controls collapse. YouTube offers two feedback buttons. Atlas groups drift against a fixed star field and pause for pointer or keyboard interaction. Reduced motion disables drift. Desktop changes are local and absent from the published installer.

71 backend tests and 15 Node tests passed. Formatting, typing, lint, replay, Worker, layout, feedback, Atlas stress, offline preview and isolated packaged Chromium smoke checks passed. Layout tests cover movement, hover pause, reduced motion, earlier picks and shuffling. A live metadata check returned 33 English labels for 50 IDs. Two installed refreshes each returned 15 fresh picks, taking 18.6 and 1.9 seconds respectively. These timings include reading state. Relevance still needs viewer judgment. Edge reload remains unverified.

## Home ranking and recurring channel supply, local follow-up
The earlier tests measured uniqueness and mix allocation. They did not establish relevance. Home now requires a recurring creator, a specific repeated subject, or a close match to explicit positive feedback when the profile has events or actions. A weak cluster match alone does not qualify. Title evidence uses distinct videos on different days, a 90-day window and a most recent watch within 45 days. Neural subject matches require agreement with two examples. The previous batch's creators have a rotation penalty. Exploration excludes linked uploads, watched subject labels and distinctive phrase overlaps. Changing the slider refreshes the feed immediately for trained profiles.

Takeout imports now preserve canonical channel IDs locally. With automatic refills and separate creator consent enabled, familiar slots can use public channel feeds. Only channel IDs are sent for this lookup. At 100% exploration, new refill runs use independent channels. Search stays separate. The channel links are included in local export and deletion. This update is local and is not included in the published 0.6.1 installer.

62 backend tests and 14 Node tests passed, along with formatting, typing, replay, Worker, layout, feedback, Atlas, preview and packaged Chromium checks. Synthetic fixtures cover misleading high similarity, one-off viewing, recency, creator consent and slider changes. A local in-memory check of ten consecutive Home batches followed by ten other settings returned 300 distinct IDs. This measures evidence and allocation, not whether a viewer enjoyed a video.

## Renewable catalogue, local follow-up
Automatic refills are opt-in for the neural engine. Saving preferences or pressing Refresh picks can start a background task. The first run reads a pinned [public metadata index from sushan98](https://huggingface.co/datasets/sushan98/youtube-creative-commons-15k) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), filters the rows and encodes titles locally. Subsequent runs rotate through public YouTube channel feeds in a shuffled order independent of the profile. No gateway search or community allowance is used. Up to eight feeds are checked per run, with a 30-second pause between runs, 240 requests per UTC day and a week between checks of the same channel. Offline failures leave local picks accessible. Channel feeds can omit duration. English screening and link checks cannot guarantee language or availability.

Refresh samples up to 1,200 unseen candidates before falling back to the full catalogue on a shortage. Exploration never reuses a shown ID. Only if the full pool falls short can an untouched creator from more than 20 batches ago contribute another eligible unseen title. Familiar slots still allow labelled returns after exhausting fresh matches. Empty selections can retry once when new inventory arrives. Each batch has 15 slots, so percentages round to whole videos.

53 Python tests, 14 Node tests, replay, lint, type checks, worker, layout, feedback, atlas, preview and packaged Chromium checks passed. Synthetic coverage includes three selections at each integer percentage and a pending refill at zero community allowance. In separate local, in-memory checks, a 131-batch sweep including all slider settings produced 1,965 distinct IDs. A subsequent 100-batch run at maximum exploration produced 1,500 distinct IDs with a median of 0.69 s and 95th percentile of 1.05 s. The first live background run added 87 entries. Results depend on available inventory and profile. No individual viewing data or public index files are included in Git.

## Local engine follow-up after 0.6.1
Repeated weak character matches could add up to a feedback veto. Score individual pairs before accumulation and ignore similarities below 0.18. For neural profiles with at least 16 topics, discount shared similarity by at most 0.10 before assigning the familiar and exploration buckets. The independent history and action checks still apply. These are heuristics. A finite pool of unseen creators will eventually run out.

49 backend tests passed, including synthetic regression cases for accumulated feedback, shared phrasing and strong individual matches. Ruff, mypy and synthetic replay passed. This follow-up is separate from the published 0.6.1 preview.

## 0.6.1 refresh and watch-page feedback
Refresh picks is a local action. It prioritizes unseen videos, excludes the current batch, and rotates untouched earlier suggestions into familiar slots in oldest-batch order. Returned cards have a Shown earlier label. Find fresh picks is an explicit separate action subject to existing lookup limits. Exploration slots exclude returns. A finite pool can still produce a short batch or no alternatives.

The watch-page control groups Sift feedback in a compact emerald strip. It keeps advanced actions and a keyboard-accessible native menu. It sends feedback only after explicit input. A synthetic browser test covered both themes at eight widths, rating, rejection and undo. A signed-out public page showed one control and creator metadata. Local synthetic tests covered 16 successive engine selections and 12 consecutive interface refreshes at zero online allowance. All 47 Python tests, 14 Node tests, the packaged Chromium workflow, map stress, offline preview and mocked Worker checks passed.

## 0.6 public preview
The [unsigned release](https://github.com/Balalanca/sift/releases/tag/v0.6.0-preview) uses public commit 5c48079. [Source tests](https://github.com/Balalanca/sift/actions/runs/51395353268) and the [Windows build, install and removal checks](https://github.com/Balalanca/sift/actions/runs/51395353309) passed. GitHub reported matching digests for all five files listed in SHA256SUMS. The final local build matched all 1,561 installed files. Local and hosted builds are separate.

## 0.6 follow-up checks
Edge relaunched a windowless engine after idle shutdown and showed the local refresh control in both views. The 50,000-event synthetic benchmark imported in 0.823 s, identified all duplicates in 3.338 s and built the 6,000-title sample in 70.831 s initially and 4.342 s from cache. Timings are single-machine observations during other build activity.

A small synthetic MiniLM probe used chess history, negative pottery feedback, known-creator material and unrelated titles. The observed familiar/unfamiliar counts were 7/0, 7/8 and 0/15 at 0%, 50% and 100%. No rejected-topic or known-creator example appeared. This controlled probe does not predict personal satisfaction.

## 0.6 installed verification
The Windows build from public snapshot 2c70263 passed both hosted workflows. A local disposable upgrade and removal verified 1,561 file hashes and preserved an unrelated file. The packaged synthetic Chromium workflow passed. On one Windows 11 machine the automatic launch probe reached health in 937 ms and exited 120.2 seconds after its last request. The installed Edge walkthrough verified automatic startup without a launcher window, Full view, four sections and Atlas rebuilding. Startup remained enabled and the profile hash matched immediately after installation.

The walkthrough found that the primary refresh button looked unusable when community lookups ran out. At that limit the primary action now refreshes locally, states the reset time and keeps the previous selection on an empty result. The layout fixture checks that this path uses no online lookup.

## 0.6 integrated preview
The installer registers one native host for Edge and Chrome, restricted to the pinned Sift ID. The extension wakes it on explicit interaction. The automatic engine checks for two minutes of inactivity and waits for active requests. Manual and portable operation remain available. Full view opens the current section. Atlas now weights distinct videos by recency, shows activity states and supports zoom, custom labels and restoration.

Exploration uses nearest whole slots out of 15, with half slots rounded up. Retrieval rotates public subject groups, alternates distant and close candidates and keeps private inputs local. Ranking screens recent creators, title overlap, feedback vectors and topic similarity. These tests estimate novelty. They cannot establish that a subject has never interested a viewer. A shorter batch no longer inherits the previous tail. Starter examples stay separate.

Local source checks passed 46 Python tests and 14 Node tests. Three synthetic 100% batches had 45 different creators. Synthetic full-page label editing, zoom and 100% slider checks passed, as did the isolated Chromium workflow, map stress through 55 subjects, offline preview and mocked Worker checks. The repeat live search test is recorded in ROADMAP.md. No claim of improved personal relevance or speed follows from these checks.

## Windows preview verification
The [unsigned 0.5.4 preview](https://github.com/Balalanca/sift/releases/tag/v0.5.4-preview) comes from public snapshot 79d2d83. [Windows packaging and release](https://github.com/Balalanca/sift/actions/runs/51232625947) and [source checks](https://github.com/Balalanca/sift/actions/runs/51232625911) passed. Local isolated upgrade from the pinned 0.2 payload verified 1,560 files and preserved an unrelated sentinel through removal. The Edge walkthrough confirmed all four tabs, chart selection, reload and persistence. The development branch adds singular wording for one remaining lookup and automated Atlas stress coverage.

Offline experiments on one Windows machine imported 50,000 synthetic events in 1.77 seconds and identified 50,000 duplicates on reimport. Building the 6,000-title sample took 90.23 seconds initially and 2.68 seconds from cache. Selecting 15 from 5,000 synthetic vectors took a median 22 ms excluding embedding and networking. These measurements vary with the hardware and do not establish recommendation quality. Synthetic 320-pixel layouts with one to 55 subjects showed no overlapping parent circles or children outside their parents. HTTP 429 left the existing selection usable.

## 0.5.4 Atlas follow-up
A live Edge walkthrough exposed truncated labels on small subjects and unused space in subjects without subtopics. Compact labels retain the complete accessible name and picker text. Focusing a subject with no children now plots its last six active months, including counts and month labels. The narrow-width fixture and offline preview passed with these changes. The live feed preserved its previous batch on a refused video check and showed new suggestions after a subsequent manual refresh.

## 0.5.4 interface and recovery
The green and gold popup uses an original Sift toolbar mark. Discover puts personal refresh first and keeps the local-only path accessible. The Atlas shows nested activity in a single view with selectable subjects, hover and keyboard details, and Overview. Settings puts preferences above reports. The installed engine supplies its version. A refused YouTube metadata request ends the current lookup and the public cache remembers that link for one day without marking saved videos unplayable.

38 Python tests and the expanded packaged Chromium workflow passed. The latter imported a synthetic catalogue, exercised refresh with local inventory, confirmed thumbnail settings, checked persistence after reopening, and exercised feedback, Watchlist, export and deletion with a disposable profile. A signed-out YouTube check found one feedback bar and creator information. External providers can decline requests. A refusal does not establish whether playback will work.

## 0.5.3 functional checks
The Atlas now shows all supported subjects. Area uses recorded view counts, with a minimum radius for small targets. Takeout history does not measure watch duration. Refresh picks checks for a full local pool before using the public index. Local only never requests discovery. Partial refills keep a bounded window of earlier eligible suggestions, with no synthetic impressions. The provider adapter skips isolated transport and server failures and stops on denials, rate limiting, backoff instructions or consecutive failures.

37 backend and 14 Node tests passed locally, plus the Worker simulation, responsive popup checks with 15 subjects, offline preview and isolated packaged Chromium smoke. The tests cover cooldown, local reuse, partial refill, reopen, duplicate creators and provider failure. They do not measure personal satisfaction or guarantee availability.

## 0.5.2 English discovery and nested Atlas
Display labels now come from a vocabulary of subjects and genres. Retrieval clusters still guide ranking. Each parent needs three distinct videos across two dates. The overview includes subjects at or above mean recency-weighted strength with a 45-day half-life. The picker includes quieter subjects. Subtopics, credited artists and recurring channels require two distinct videos across two dates in the last 30 days. Unrecognized genres can leave artists absent. English language tags and title estimates cannot establish spoken language. Raw imports remain available.

Local checks passed for Python, TypeScript, Node, synthetic nested navigation and responsive layout, plus Chromium smoke with the packaged engine and an isolated profile. Packaging verified the Windows archives and unsigned setup. Relevance still requires personal evaluation.

## 0.5.1 personalised discovery and Atlas
The starter set was too small to support personalised retrieval. Discover now separates those examples from fresh matches. Find matches requests fixed public index pages, scores titles against recurring interests and watch titles locally, and discloses that the selected public IDs go to YouTube for creator checks. This is separate from the quota-limited search gateway. Community coverage and relevance still need individual evaluation.

Atlas pages show up to twelve cells, ordered by adjusted strength. Jump to any interest, reset the camera or reload from local history. Added a 128-interest navigation check and a mock provider test for query privacy. The popup gives direct matches priority over looser community suggestions and names only recurring terms that appear in the video title. Regression tests cover unsupported explanations and the Reload control. All 28 Python tests, 14 Node tests, lint, type checks, three popup widths and an isolated packaged Chromium smoke test passed.

## Published 0.5.0
The [unsigned Windows preview](https://github.com/Balalanca/sift/releases/tag/v0.5.0-preview) at public commit 0787bc9 passed [source checks](https://github.com/Balalanca/sift/actions/runs/51221330942) and [Windows packaging and verification](https://github.com/Balalanca/sift/actions/runs/51221331057). GitHub lists six assets including SHA256SUMS.txt. An isolated headless check with 3, 48 and 160 synthetic interests measured zero overlapping cell pairs at each size. Reduced motion suppressed map animations and resetting cleared focus in all three cases.

## 0.5.0 Atlas finish
The initial candidate passed [Windows packaging](https://github.com/Balalanca/sift/actions/runs/51219737332) and [source CI](https://github.com/Balalanca/sift/actions/runs/51219737335). The revised Atlas now uses translucent SVG shells, family-specific cores, linked strands and collision-aware labels. Selecting a topic highlights direct edges and its community. Motion honors reduced-motion preferences. No other popup colours changed. The 14 Node tests, TypeScript, Biome, three-width headless layout checks and a network-isolated interactive sample passed. The sample uses only synthetic data and starts on Atlas.

## 0.5.0 candidate
Added explicit offline search drafts from established, emerging and dormant labels, pairs of subjects, format variations and WordNet. Selecting a draft clears the checkbox and never submits it. Model snapshots record encoder revision, sampling and clustering configuration, import number and creation time. Validate snapshot and Atlas structures before reuse and rebuild malformed arrays from local observations. Settings shows metadata after the next model build.

The engine and layout changes passed hosted checks on 2f72a96 and f67f7e0. Local 0.5 checks passed for 27 Python tests, 14 Node tests, Ruff, mypy, TypeScript, Biome and headless layout checks. The Windows preview workflow now builds a candidate on main when the manifest, packaging scripts or workflow change. Only the exact preview tag can publish a release. The smoke test compares the engine and manifest versions.

## Popup and Atlas after 0.4.0
The development popup groups the exploration slider and separates public searches from local refresh. On the synthetic 400 × 600 layout the first recommendation starts at 296 px, previously 390 px. Text-only mode skips thumbnail requests. Settings saves exploration and filters together. Watchlist filtering runs locally and shows 20 items at a time. The Atlas has community anchors, collision settling, deduplicated edges, hover details, zoom controls and a reset. Local checks passed for 13 Node tests, TypeScript, Biome and an intercepted headless browser exercise at three widths. Synthetic screenshots in the README represent the development branch.

## Ranking, catalogue depth and repeat imports
Vectorized the greedy ranking constraints and delayed explanations until selection. See EVALUATION.md for timings and parity. Manual community discovery now checks up to three pages per query when earlier results contain too few fresh IDs. The existing per-run request and time budgets remain in force. A synthetic exhausted catalogue found 18 fresh IDs on page three and reused cached pages to find the final two on the next pass.

Same-day duplicate imports skip retraining when only an import receipt changes. A corrected title still rebuilds the model. The neural model can also accept new catalogue entries without refitting history. Added a stored thumbnail preference. All 26 Python tests, Ruff and mypy passed locally.

## After the 0.4.0 tag
The development popup can open an empty YouTube search in a separate tab. Following a result there keeps the list available without persisting it. The form never puts the topic or consent in the URL. Corrected singular result and quota wording and the offline message. New tests exercise the standalone form and verify that the authenticated API rejects missing consent, unexpected data and non-boolean consent. Two engine instances sharing the same synthetic profile required only one registration. Local checks passed for 23 Python tests, 11 Node tests, Ruff, mypy, TypeScript and Biome. The separate tab is outside the tagged build.

## Published 0.4.0
The [unsigned Windows prerelease](https://github.com/Balalanca/sift/releases/tag/v0.4.0-preview) is available at public commit e69bdbb. The [hosted workflow](https://github.com/Balalanca/sift/actions/runs/51212898765) passed clean setup, reinstall, browser testing, removal and checksum verification. The six public assets include a digest list. The downloaded extension ZIP matched its published digest. Its eight files matched the locally installed copy after normalizing line endings in the HTML and manifest. Independent Windows builds have different binary hashes.

Rebuilt after the intermediate stylesheet change. The in-place upgrade from 0.3.0 preserved the profile hash and startup entry. All 1,559 installed payload files matched the extracted local package. Chromium, Edge and Chrome for Testing passed isolated workflows with a synthetic YouTube response. The installed engine restarted successfully. An explicit public query received the expected registration limit after the earlier staging checks. Leave the limits intact and retry after the Pacific day changes. The existing browser profile still needs a confirmed extension reload.

## Connected Windows preview 0.4.0
Search YouTube is an optional form with its own public topic, privacy disclosure, terms and consent. The local engine checks consent before registration and keeps search responses separate from model inputs. The Worker retains the 10 shared and 3 per-installation daily limits. No cloud credentials ship. Network registration has a separate limit of three per Pacific day.

All 15 public starter links matched their subjects and creators via oEmbed. Local checks passed for 22 Python tests, 10 Node tests, Ruff, mypy, TypeScript, Biome and a workerd exercise with three clients and one mocked upstream request. Synthetic replay returned 0.75 recall at four across the six baseline combinations. The release guard caught an intermediate CSS change during packaging. Rebuild before installation. The version-specific preview workflow requires Windows setup, reinstall, browser smoke, uninstall and digest verification before prerelease publication.

## Installed workflow verification
Preview run 2 passed setup, reinstall and Chromium smoke on a disposable Windows runner. After removal the registry provider threw on the expected missing startup property. Use a null default for absence, check the exact launcher path while installed and test normal uninstaller self-removal. Verified that the staging configuration matches the deployed Worker and that the isolated test client keeps search results outside training.

## Hosted preview and gateway staging
The full Windows CI run passed on GitHub after enforcing LF. Preview run 1 stopped at the NSIS checksum guard. Try alternate SourceForge mirrors with bounded HTTPS transfers and the original SHA-256 pin. A separately deployed free staging Worker with a restricted encrypted key returned the same 25 results to two clients. The second client's allowance remained at three. The staging budget is ten searches per day and three per installation. The public preview still ships disconnected pending a policy review.

## Hosted Windows validation
The first hosted run passed the backend checks and stopped at Biome. Reproduced the lint failure with a CRLF copy of build.mjs. Pin formatter input to LF on checkout. The installed preview registered startup and handled a local Takeout import and duplicate reimport. Private data and per-user results remain outside this repository.

## 0.3 Windows verification
Repaired the missing PyInstaller invocation in build.ps1. Built the engine from source and ran packaging with -ReuseEngine. The portable ZIP passed integrity checks and all 1,557 files matched the staging directory. Tested a separate NSIS build with registry, shortcut and startup operations disabled both in an empty directory and over the verified 0.2.0 portable contents. Each install matched all 1,557 files. Both removals preserved an unrelated sentinel. These tests do not exercise the production installer on a clean Windows profile.

Chromium with the regular launcher, Edge and Chrome for Testing with the bundled engine passed the extracted workflow including import, 15 cards, persistence, watchlist, Atlas focus, local replay guard, offline topic expansion, delayed YouTube fixture, explicit rejection, undo after reload, private export and deletion. An empty packaged engine in --smoke mode consumed .03125 CPU seconds over 20 idle seconds with a 69,214,208 byte working set after a six-second startup interval. Model use substantially increases memory. See EVALUATION.md. PyInstaller warned about sklearn.utils._heap, tzdata and scipy.special._cdflib. The paths tested here worked.

Local unsigned artifacts in ignored artifacts/ with verified SHA-256

* Sift-0.3.0-Setup.exe — 933ad29fbba946de3a09d074333c708b54b5e741f3e62b9f089c874a19cb358e
* Sift-0.3.0.zip — 099ef6971627eb2ec919b3fb6e75fc712c80b59fce05a60804d959fce1c611d8
* Sift-0.3.0-extension.zip — 9bc5a243ad7fbf2683e951109f0898c5ec42ea2608c892ebf06dc1f09b864ab4

The extension files match the portable build. SHA256SUMS.txt includes the release and installation notes. The hosted preview workflow has not run. No remote, release publication, real account sign-in or changes to Windows startup settings. ROADMAP.md tracks external acceptance.

## 0.3 engine, extension and evaluation
Implemented offline WordNet expansion (82,115 noun concepts), a model hierarchy, distinctiveness weighting, temporary interests, family diversity and inferred language penalties. Atlas now supports keyboard navigation, focus by name and monthly detail. Added a persistent import tab option, private replay, feedback after impression counts and guarded recent undo. See EVALUATION.md for the two chronological MovieLens splits, uncertainty and overlap limits. The largest split retained 358 profiles. No statistically clear NDCG advantage for the prototype variants over the mean. The synthetic diversity comparison reproduced the previous results.

A signed-out public YouTube watch page initially lacked controls due to a late header. Bounded retries fixed it in the observed page, with one control and creator text. Media was blocked and no votes submitted. The isolated browser test now delays the header and submits synthetic feedback. Miniflare running workerd and SQLite exposed unsupported redirect handling. Manual redirect mode and rejection of non-success statuses passed the three-client test with a single mocked upstream request. No live credentials, cloud deployment or history imports.

Twenty-one pytest tests passed with the encoder, including snapshot migration and invalid summary recovery. Without weights, 20 passed and one neural-specific test skipped. Nine Node tests passed. TypeScript, mypy, Biome and source Chromium smoke passed.

## 0.2 Windows preview
Built the per-user NSIS installer and portable ZIP. Archive integrity passed and the verified extraction ran the normal launcher with isolated synthetic data. Edge, Chromium and Chrome for Testing 159 completed the packaged workflow. The smoke test checks MiniLM detection, import, persistence, watchlist, Atlas, public-search controls and feedback via fixture markup. Regular Chrome rejects automated unpacked loading as [documented by Chromium](https://groups.google.com/a/chromium.org/g/chromium-extensions/c/1-g8EFx2BBY). The ZIP's extension files matched the built output. The only PEM was certifi's public CA bundle.

Local artifacts and SHA-256 digests

* Sift-0.2.0-Setup.exe (170,425,861 bytes) — b4240630dfb1e323a41508bfe2dec77c0ff1a4ffb91b4d964cf5f92f4608e232
* Sift-0.2.0.zip (170,962,266 bytes) — 37b858be1887f3d7b75a4bbc1f679dce519db3a6f44ffde8394fd8a3e4073001

Unsigned local builds. The installer compiled but was not run on the owner's machine. The manual preview workflow is prepared for a fresh GitHub runner. No remote configured. Clean install, upgrade, startup and removal are unverified. PyInstaller still warned about sklearn.utils._heap, tzdata and scipy.special._cdflib. Tested paths passed. No startup or browser settings changed on the host. See ROADMAP.md for outstanding validation.

## 0.2 application and experiments
The popup adds deliberate community lookup, reviewed topic suggestions, watchlist availability checks and local outcome counts. The Atlas responds to explicit preferences. Chromium and installed Microsoft Edge both passed isolated packaged smoke tests, including MiniLM detection. Branded Chrome blocked the command-line loading flag. Use the documented manual developer-mode path. Real YouTube and manual Chrome still require checks. Node passed nine tests, including a separate cooldown test independent of concurrent request order.

Evaluated encoders, clustering, discovery controls, stable and drifting bandits, and large imports. The default slider raised unfamiliar creator representation from .691 to .933 in a synthetic comparison while familiar topic share fell from .924 to .630. These numbers do not establish satisfaction. No bandit shipped.

## 0.2 engine and discovery
Implemented schema v2, bounded history sampling, verified multilingual ONNX inference with a local vector cache and a lightweight fallback, reversible feedback prototypes, summary reads, constrained reranking and explicit online discovery. Added an opt-in Wikipedia and Wikidata adapter and local quota checks. A live community search for guitar found 18 items and produced 15 distinct creators in the batch. A separate coral reef search stopped after two successes on an upstream error. Wikimedia returned 403 in follow-up requests. The graph path has fixture coverage only. No private histories were used.

Gateway credentials are generated server-side with issuance limits and revocation. Search results stay in a separate transient view. The deployment remains disabled pending staging, credential provisioning and policy review. Gateway and upstream tests use mocks. Python passed 17 tests locally with weights. A separate earlier run of the then-current 14 tests without weights had 13 passes and one model-specific skip. The 50,000-event import and multilingual comparison are in EVALUATION.md. Developer build scripts fetch only pinned public weights into ignored storage.

## 0.1 archive
## Local engine
Started from an empty Windows repository. Saved the complete specification. Built a transactional SQLite importer, loopback API, experimental LSA profile, replay and ranking with a small local catalogue. Seven backend tests passed on Python 3.13.5. Ruff and mypy passed. Starlette warns about the test client's legacy httpx transport. Real Takeout validation, richer discovery, interface integration and packaging remain open.

## Extension and quota prototype
Integrated the four-tab popup, force-directed Atlas, import and privacy controls, settings, watchlist, manual refresh and explicit YouTube feedback. Added superseded-action restoration, separate unblocking and a character n-gram feedback index for off-catalogue titles. Local catalogue JSON can extend the 15 starter videos. No automatic external discovery. Built a disabled Worker prototype with a daily global reservation ledger. CI is configured but has not run on GitHub.

Seven pytest tests and six Node tests passed. Ruff, mypy, tsc, Biome, npm audit and pip check passed locally. The source Chromium smoke test loaded the built MV3 extension in an isolated profile, imported synthetic JSON over real loopback, checked 15 cards, saved and reloaded a video, rendered the Atlas and submitted a rejection through a local YouTube markup fixture. This does not cover live YouTube layout changes, real histories or Edge.

Current gaps include repeated full snapshot reads on popup state changes, large-history memory profiling, more archive translations, robust creator IDs and unavailable-video checks. Language estimates are diagnostic. Only manual language preferences filter results. Feedback changes ranking, not yet historical cluster geometry. No Wikipedia/Wikidata provider, adaptive bandit, shared provisioning, live YouTube API or credential configuration. Follow docs/ROADMAP.md for next steps.

## Portable Windows preview
Built an unsigned x64 preview with PyInstaller 6.22.3 and a Tk launcher. The ZIP is in ignored artifacts/Sift-preview.zip (70,940,443 bytes). SHA256 4A9E0A8CC9FD6674078D6FDF8F78AEC24536E040619F6E3793E6255C7CA48444. Verified archive integrity and reran the Chromium smoke test with both the bundled engine and the normal launcher from a fresh extraction on the development Windows 11 machine. No autostart setting was changed. To test the launcher set SIFT_BUNDLE to the extracted Sift directory and SIFT_TEST_LAUNCHER to 1.

PyInstaller warned about hidden imports sklearn.utils._heap, tzdata and scipy.special._cdflib. The tested path succeeded. Review before broader release, including third-party notices, startup toggling, shutdown, Windows 10 and 11 clean machines, upgrades, uninstallation and distribution. No installer, signed release or Git remote yet. Startup is opt-in in this preview.
