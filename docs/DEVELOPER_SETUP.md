# Windows development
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
npm.cmd run lint
npm.cmd test
node tests/worker.mjs
node_modules/.bin/playwright.cmd install chromium --no-shell
node tests/smoke.mjs
```

The WordNet step downloads the pinned archive and compiles the offline graph. Skip it to test without suggestions. The fetch step is optional in development. It downloads two pinned public files to ignored artifacts/encoder. Without them the application uses LSA. For the 0.2 diagnostics, run experiments/multilingual.py, experiments/stress.py and experiments/tradeoffs.py with the virtual environment and PYTHONPATH as above.

For [PyInstaller](https://pyinstaller.org/en/stable/) packaging, start with a clean artifacts/v03/dist output path. Install packaging/windows/requirements.lock into the virtual environment. Run packaging/windows/compiler.ps1 to fetch and verify [NSIS](https://nsis.sourceforge.io/Download), then packaging/windows/build.ps1 to create both deliverables. Without the compiler only the portable archive builds. Set SIFT_BUNDLE to the absolute extracted Sift directory before running tests/smoke.mjs against the executable. Leave it unset for source tests. SIFT_BROWSER=msedge selects installed Edge. SIFT_TEST_LAUNCHER=1 runs the normal bundled launcher. The optional preview GitHub workflow builds both packages on a disposable Windows runner and tests setup, reinstall and removal before artifact upload. No automatic release.

Run packaging/windows/verify-files.ps1 after a full build to compile a separate test-only installer under artifacts with no registry or shortcut operations. The script compares payload hashes, runs the test uninstaller and checks preservation of an extra file. With the original verified 0.2.0 ZIP available, add -Upgrade to prepopulate the target. A fresh runner is still required for real Windows integration. The normal build also runs packaging/windows/release.py to compare extension bytes, prepare a browser ZIP and write checksums and instructions. Use the same build for every asset. Review notices, Git status and logs before any publication.

The opt-in node tests/youtube.mjs check visits a public watch page in a temporary signed-out Chromium profile, blocking media. It inspects mounting only. Avoid automatic retries on provider denials. tests/smoke.mjs uses local fixture markup, synthetic history and an isolated profile, including export and deletion. The logged reload interval measures a test browser page with thumbnails blocked. See EVALUATION.md for the optional external research archive.

The Worker is disabled. The unit tests use a fake store and upstream. tests/worker.mjs runs workerd and SQLite through Miniflare with a mocked provider. For future staging, bind the single SQLite Durable Object in gateway/wrangler.toml and configure YOUTUBE_KEY only as a Worker secret. GLOBAL_LIMIT and INSTALL_LIMIT default to 90 and 10. REVOKED takes comma-separated credential digests. A single global object serializes misses, so test latency and actual Free plan concurrency before enabling. Provisioning allows three credentials per network address per Pacific day and up to 256 active credentials. Duplicate queries reuse a cached response. On exhaustion the gateway pauses upstream calls. Review privacy, current API display, branding, feedback controls, consent and retention policies before deployment. Only then set the public workers.dev origin in backend/sift/gateway.py and rebuild. No credentials in the client.

Independent JSON catalogues contain 1–5000 objects with id (11-character YouTube identifier), title, creator and optional seconds and language. Use independently supplied metadata. Do not mix API responses into training data.
