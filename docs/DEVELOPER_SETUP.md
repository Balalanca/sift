# Windows development

## Optional local reliability check

Run `.venv/Scripts/python experiments/reliability.py --daily` only with the profile owner's permission. It runs the workspace ranker on a read-only in-memory snapshot for 20 successive refreshes per setting, resetting to the same snapshot between settings. Each daily run also moves through 13 slider positions in one session, preserving simulated impressions as it goes. Use `--slider-only` for that check alone. The engine reuses the same short-lived evidence cache within each sequence. It forces the audio filter at 100% and never requests additional inventory. A short offline page can indicate expired or insufficient cached labels. Counts of previous impressions include picks shown before the replay. Repeats refer only to duplicates within the same setting during this run. Top-five statistics count distinct creators and the largest number of appearances by one creator across the sequence, plus repeated explicit interest labels within each page’s first five. They do not measure satisfaction or detect every semantic overlap. The reports retain counts only. Timing covers local ranking and reading results, excluding UI and network. The first refresh is listed separately from the p95 of subsequent refreshes because the first sequence can include model startup. A single page has no subsequent timing. Keep all personal inputs and results out of source control. Use synthetic fixtures for automated regression tests.

Aggregate reports are stored under `%LOCALAPPDATA%\SiftReliability`. Run `.venv/Scripts/python experiments/reliability.py --summary` to compare them. Each report distinguishes the source fingerprint and installed package version. Re-running on one date does not add another day of coverage. The summary counts dates with all 213 attempts separately so that partial spot checks cannot inflate coverage. Page quality and package checks are reported separately. Gaps are unobserved, and these checks cannot certify continuous uptime or user preference.

For an operator-approved, read-only chronological replay, run `.venv/Scripts/python experiments/holdout.py`. The command copies the local database to memory, withholds the latest fifth of events and removes full-profile snapshots, feedback, preferences and exposure history from the copy. It refits the profile and counts unique recommendations that were first watched later, after 1, 5, 10 and 20 pages at each of four settings. The current public inventory, channel mappings and clock are retained. Results describe overlap with the current catalogue and cannot establish historical availability, satisfaction or lift over YouTube. Keep all results outside Git.

The optional /uploads route resolves each approved recurring channel through channels.list, playlistItems.list and videos.list. It reserves three requests before calling YouTube. The hard ceilings of 40 per installation and 200 globally allow 13 and 66 complete calls per Pacific day respectively. The route shares registration but does not touch the search or audio ledgers. Sift checks one channel per eligible refill, remembers the next page locally, and stops on quota errors. The gateway discards these responses immediately.

Development builds include a separate search tab. Open Discover, expand Search YouTube and choose Keep search open in a separate tab. The tab starts empty and never carries over consent. Use public topics only. The tagged 0.4.0 preview has popup search only.

Use Python 3.13 x64 with Tk and Node 22.17 or newer in the 22 line. At the repository root in PowerShell run

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r backend/requirements.lock
npm.cmd ci
npm.cmd run build
$env:PYTHONPATH="backend"
.venv/Scripts/python scripts/fetch_encoder.py
.venv/Scripts/python scripts/build_wordnet.py
.venv/Scripts/python -m sift
```

Load extension/dist unpacked as described in INSTALLATION.md. The health probe is http://127.0.0.1:49321/health. Stop the service before running the browser test. The browser test sets a fresh LOCALAPPDATA for its child and blocks external page loads.

```powershell
.venv/Scripts/ruff format --check backend experiments packaging
.venv/Scripts/ruff check backend experiments packaging
.venv/Scripts/mypy --config-file backend/pyproject.toml backend/sift
.venv/Scripts/python -m pytest backend
$env:PYTHONPATH="backend"
.venv/Scripts/python experiments/replay.py
.venv/Scripts/python experiments/rotation.py
npm.cmd run lint
npm.cmd test
node tests/worker.mjs
node_modules/.bin/playwright.cmd install chromium --no-shell
node tests/layout.mjs
node tests/feedback-layout.mjs
node tests/atlas-stress.mjs
node tests/preview.mjs
node tests/check-preview.mjs
node tests/setup-guide.mjs
node tests/smoke.mjs
```

The layout test intercepts every browser request, uses synthetic state, checks four views at three widths and writes screenshots under artifacts. The preview script bundles the actual popup with a synthetic in-memory adapter into artifacts/sift-preview.html. Open that file to inspect the interface without the engine or a browser extension reload. The check fails on any network request. Neither the preview nor its fixtures ship in the extension.

The WordNet step downloads the pinned archive and compiles the offline graph. Skip it to test without suggestions. The fetch step is optional in development. It downloads two pinned public files to ignored artifacts/encoder. Without them the application uses LSA. For the 0.2 diagnostics, run experiments/multilingual.py, experiments/stress.py and experiments/tradeoffs.py with the virtual environment and PYTHONPATH as above.

After changing the inline Sift mark in popup.html, run node scripts/icon.mjs to render its toolbar PNG locally with Playwright. Check in both files.

For [PyInstaller](https://pyinstaller.org/en/stable/) packaging, start with a clean artifacts/v097/dist output path. Install packaging/windows/requirements.lock into the virtual environment. Run packaging/windows/compiler.ps1 to fetch and verify [NSIS](https://nsis.sourceforge.io/Download), then packaging/windows/build.ps1 to create both deliverables. Each full build uses a fresh PyInstaller work folder. Both full and -ReuseEngine builds compare the packaged Python modules and launcher against the current source before creating archives. Use this comparison only with trusted local builds. Without the compiler only the portable archive builds. Set SIFT_BUNDLE to the absolute extracted Sift directory before running tests/smoke.mjs against the executable. Leave it unset for source tests. SIFT_BROWSER=msedge selects installed Edge. SIFT_TEST_LAUNCHER=1 runs the normal bundled launcher. The optional preview GitHub workflow builds both packages on a disposable Windows runner and tests setup, reinstall and removal before artifact upload. Manual runs and changes to the manifest, packaging scripts or preview workflow on main only upload artifacts. Pushing the exact v0.9.7-setup.3-preview tag also publishes a GitHub prerelease after Windows verification, clean Chrome and Edge first-run tests and checksum validation.

Run packaging/windows/verify-files.ps1 after a full build to compile a separate test-only installer under artifacts with no registry or shortcut operations. The script compares payload hashes, runs the test uninstaller and checks preservation of an extra file. With the original verified 0.2.0 ZIP available, add -Upgrade to prepopulate the target. A fresh runner is still required for real Windows integration. The normal build also runs packaging/windows/release.py to compare extension bytes, prepare a browser ZIP and write checksums and instructions. Use the same build for every asset. Review notices, Git status and logs before any publication.

The opt-in node tests/youtube.mjs check visits a public watch page in a temporary signed-out Chromium profile, blocking media. It inspects mounting only. Avoid automatic retries on provider denials. tests/smoke.mjs uses local fixture markup, synthetic history and an isolated profile, including a full engine restart, feed restoration, export and deletion. The logged reload interval measures a test browser page with thumbnails blocked. See EVALUATION.md for the optional external research archive.

The 0.5 engine uses the staging gateway only on explicit YouTube search. Set ORIGIN to an empty string in backend/sift/gateway.py for a disconnected build. The unit tests use a fake store and upstream. tests/worker.mjs runs workerd and SQLite through Miniflare with a mocked provider. For the developer's separately hosted test service, gateway/staging.toml records the deployed limits of 10 daily upstream attempts globally and 3 per installation. The generic wrangler.toml disables workers.dev. Do not deploy that file over staging. Use Wrangler 4 with the explicit staging config and confirm the target account and plan before changes. Keep YOUTUBE_KEY restricted to YouTube Data API v3 and encrypted in Worker secrets. Never put it in a repository, build, command argument or browser extension.

Provisioning allows three credentials per network address per Pacific day and up to 256 active credentials. REVOKED takes comma-separated credential digests. A single SQLite Durable Object serializes misses. Duplicate queries reuse a cached response. On exhaustion the gateway pauses upstream calls. Staging was tested with an empty client database and a public query. See DATA_SOURCES.md and extension/public/privacy.html for display and retention. Never use private topics for testing.

Independent JSON catalogues contain 1–5000 objects with id (11-character YouTube identifier), title, creator and optional seconds and language. Use independently supplied metadata. Do not mix API responses into training data.

## Distribution checks before a store build

1. Confirm the publisher identity and the final extension ID for each browser. Compare the ID with the backend origin and the native host allowlist. Do not relax either to a wildcard. Keep the unpacked channel working during migration.
2. Test the installer with sign-in enabled and disabled on clean Windows profiles. Check first launch from the toolbar, a second launch after idle expiry, an interrupted request, an in-place update and uninstall. Preserve history and unrelated files. Review any native host registration left behind.
3. Review the nine extension files, permissions, notices, public privacy disclosure and independent data rights. Capture only synthetic screenshots. Verify that opening YouTube alone starts no learning or lookup.
4. Sign the final executable and installer with the publisher's approved signing service. Keep signing credentials outside source and build artifacts. Verify the publisher and signature on clean machines, then regenerate checksums for the signed files.
5. Keep updates manual until a signed update channel can authenticate the publisher, reject downgrades and recover from an interrupted install. Test extension and engine compatibility across adjacent versions before enabling independent updates.

The unsigned preview has no store identity or automatic updater. Publishing a store listing or accepting publisher terms is separate from the GitHub prerelease.
