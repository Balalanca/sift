# Sift
**Less noise. Better discoveries.**

Sift is a local-first YouTube discovery experiment for Windows. It learns separate interests from a Google Takeout export and suggests a finite selection of videos. The question is whether more unfamiliar subjects and creators can surface without losing relevance.

[Preview instructions](docs/INSTALLATION.md) · [Developer setup](docs/DEVELOPER_SETUP.md) · [Progress](docs/PROGRESS.md) · [Roadmap](docs/ROADMAP.md)

<img src="docs/discover-dev.png" alt="Discover showing two synthetic video recommendations" width="320"> <img src="docs/atlas-dev.png" alt="Interest Atlas with nested synthetic topics" width="320">

These development examples use synthetic data. The current Atlas shows every supported subject. Bubble area reflects recent distinct videos with a minimum size for small interests.

## What works locally

* Import JSON watch history or a supported Takeout ZIP. Repeat imports merge events.
* Explore an Atlas of related interests and their monthly activity. Save, rate, undo or block directly from the popup. The YouTube integration uses explicit feedback only.
* **Refresh picks** rotates local choices without consuming quota. Earlier suggestions can reappear in familiar slots with a label. **Find fresh picks** scores public video links against your history locally. Only shortlisted public IDs go to YouTube for metadata checks. These IDs can suggest interests.
* Open Full view for a larger feed, local statistics and a zoomable Atlas. Rename a subject or restore its original label. The Windows installer supports automatic local startup on demand.
* Exploration assigns up to 15 slots to subjects estimated to be unfamiliar. A partial selection stays short.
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

[Windows release notes](docs/RELEASE_NOTES.md) · [Unsigned Windows prerelease](https://github.com/Balalanca/sift/releases/tag/v0.6.1-preview)
