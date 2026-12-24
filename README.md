# Sift
**Less noise. Better discoveries.**

Sift helps you choose what to watch on YouTube. Start with familiar channels, try a new angle or explore unfamiliar subjects. Import a Google Takeout history file to build your interest map on your own PC.

## Install on Windows 11 x64

[Download Sift for Chrome and Edge](https://github.com/Balalanca/sift/releases/download/v0.9.7-setup.3-preview/Sift-0.9.7-Setup.exe) · [Installation and troubleshooting](docs/INSTALLATION.md) · [Privacy](docs/PRIVACY.md)

1. Run the [Windows installer](https://github.com/Balalanca/sift/releases/download/v0.9.7-setup.3-preview/Sift-0.9.7-Setup.exe) and click **Install**. The installer shows the next steps and copies the folder path by default. Keep it open while you add Sift. This [preview](https://github.com/Balalanca/sift/releases/tag/v0.9.7-setup.3-preview) is unsigned. Only install it if you trust the source.
2. In Chrome or Edge choose **Menu → Extensions → Manage extensions**. Enable **Developer mode**, click **Load unpacked**, paste the path with **Ctrl + V** and choose **Select Folder**.
3. Open Sift, try the starter collection or import your YouTube watch history. Choose automatic refills or import a local video list. Rate videos with **For me** or **Not for me**. Chrome and Edge share your local profile on this Windows account.

The Windows app is required. The installer lets the extension start it on demand. The portable ZIP needs a running Sift.exe. Updates are manual. Store installation and signed automatic updates are not available.

[Developer setup](docs/DEVELOPER_SETUP.md) · [Progress](docs/PROGRESS.md) · [Roadmap](docs/ROADMAP.md)

<img src="docs/discover-dev.png" alt="Discover showing two synthetic video recommendations" width="320"> <img src="docs/atlas-dev.png" alt="Interest Atlas with nested synthetic topics" width="320">

These development examples use synthetic data. The current Atlas shows every supported subject. Bubble area reflects recent distinct videos with a minimum size for small interests.

## What works locally

* Import JSON watch history or a supported Takeout ZIP. Repeat imports merge events.
* Explore an Atlas of related interests and their monthly activity. Save or rate picks in the popup and click an active positive rating to undo it. The YouTube integration uses explicit feedback only.
* **Refresh picks** rotates local choices without spending search quota. Optional refills and English audio checks have separate limits. Earlier suggestions can reappear in familiar slots with a label. **Find fresh picks** scores public video links against your history locally. Only shortlisted public IDs go to YouTube for metadata checks. These IDs can suggest interests.
* Open Full view for a larger feed, local statistics and an interactive Atlas. See focused picks, tune a subject, group interests or separate a subtopic. Full view also includes an optional local comparison with YouTube. The Windows installer supports automatic local startup on demand.
* **Exploration** at 0% sticks to channels you watch. Up to 50% a pick can introduce a new angle on a familiar channel or show a familiar subject from a new creator. Above 50% both can be new. At 100%, enable English audio verification to skip videos with unknown or non-English audio labels. The summary counts the picks actually shown. Narrow mixes may run short.
* **Include older uploads via Sift** is optional. Enable automatic refills and recurring channel checks first. The gateway checks public upload playlists for more videos from regular channels. Channel IDs and page tokens can reveal interests. At 100%, Sift skips personalized refills.
* Browse the starter collection, import independent JSON catalogues or choose **Find more videos online** to search community submissions. It uses public links and verifies creator metadata with YouTube.
* **Search YouTube** runs only when you submit a public topic after reviewing the [privacy policy](extension/public/privacy.html). The preview supports three new searches per installation and ten shared per Pacific day. Results appear in YouTube order and stay outside local ranking.
* Suggest topics offline with WordNet. Review recent feedback, run a private chronological replay and export or delete the local profile. No browser history permissions. No accounts. Thumbnail requests go directly to YouTube.

```mermaid
flowchart LR
  A[Takeout] --> B[MV3 extension]
  B <-->|Loopback| C[FastAPI]
  C <--> D[(SQLite)]
  C --> E[Local latent vectors]
  E --> F[Interest prototypes]
  F --> G[Discovery ranking]
  H[Independent catalogues] --> G
  I[Manual community search] --> H
  G --> C
```

[Multilingual retrieval experiments](docs/EVALUATION.md) measured .928 mean recall@4 for the selected MiniLM prototypes and .258 for LSA on the same small synthetic diagnostic. These development labels cannot predict viewer satisfaction. The portable and installer previews include the CPU encoder. See [model notes](docs/ML_METHODOLOGY.md), [source constraints](docs/DATA_SOURCES.md) and [full specification](docs/PROJECT_SPECIFICATION.md).

[Chronological evaluation](docs/EVALUATION.md) on 358 eligible MovieLens profiles found no clear gain in ranking quality from adding time decay. This independent movie benchmark does not measure video satisfaction. Use the [local comparison guide](docs/COMPARISON.md) to evaluate actual discoveries without sharing history.

[Windows release notes](docs/RELEASE_NOTES.md) · [Unsigned Windows prerelease](https://github.com/Balalanca/sift/releases/tag/v0.9.7-setup.3-preview)
