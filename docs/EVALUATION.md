# Evaluation

## Constrained ranking after 0.4.0
Run `experiments/selection_speed.py` with PYTHONPATH set to backend. This measures the selector alone with synthetic normalized 384-dimensional vectors, 48 interests, seed 217, one numerical thread, a warm-up and five timed calls. Median elapsed time on the development laptop was 7.54 ms for 150 candidates and 235.18 ms for 5,000 on the previous implementation. Vectorizing the constraints and formatting explanations only for selected titles gave 2.53 and 21.70 ms. A second run under concurrent test load gave 4.51 and 32.56 ms. Import, storage, text encoding and browser rendering are outside this timing.

An additional local regression comparison against the implementation at 7d04307 matched all 120 ordered selections and their explanations on seeded inputs covering both similarity thresholds, repeated creators, exposure penalties, language preferences and empty profiles. These results measure implementation speed and consistency. They do not predict viewer satisfaction.

## 0.3 resource measurements

experiments/stress.py generated 50,000 synthetic views and 12,500 distinct IDs. On the Windows development machine with other tests running, ingestion took 1.856 s. The first 6,000-title rebuild took 76.009 s wall and 271.812 CPU seconds, including .956 s from the clustering checkpoint through persistence. Ranking 15 took .174 s. The repeat import found all duplicates in 1.758 s and rebuilt in 1.232 s (1.219 CPU seconds). All 6,000 title vectors were cached. Median summary read took .246 ms on the second pass. Peak process working set reached 755,392,512 bytes. Private committed memory after the second pass was 1,363,701,760 bytes. This includes Python and native libraries and excludes the browser. Keep the separate tab open during long imports. There is still a meaningful memory cost on low RAM machines.

Packaged browser checks measured 213 ms in Chromium, 209 ms in Edge and 137 ms in Chrome for Testing from extension-page reload to the first visible card with a warm engine, 10 synthetic views and thumbnail requests blocked. These are individual samples, not latency guarantees.


## Chronological external diagnostic

For noncommercial research, read the [MovieLens small dataset terms](https://files.grouplens.org/datasets/movielens/ml-latest-small-README.html), download the [archive](https://files.grouplens.org/datasets/movielens/ml-latest-small.zip) to artifacts/ml-latest-small.zip and run experiments/movielens.py with the pinned encoder and backend on PYTHONPATH. The script checks SHA-256, uses movie titles and genres, and caches vectors in ignored artifacts. No ratings are shipped. Cite F. Maxwell Harper and Joseph A. Konstan (2015), [The MovieLens Datasets, History and Context](https://doi.org/10.1145/2827872), ACM TiiS 5(4), Article 19.

Train on at least five ratings ≥4 strictly before the cutoff. Exclude prior movies. Consider only later ratings ≥4 or ≤2.5 on movies with evidence of availability before the cutoff. Keep mixed-label sets with at least five candidates. Test positives are the ≥4 ratings. These are small, selected, already-rated pools. Results measure reranking conditional on coverage. They cannot establish open-catalogue discovery or enjoyment on YouTube. The pretrained encoder and current movie metadata may incorporate later knowledge.

| Method | Precision@5 | Recall@5 | NDCG@5 | NDCG@5 at global cutoff |
|---|---:|---:|---:|---:|
| Expected uniform | .6953 | .3583 | .7235 | .6904 |
| Single mean | .7218 | .3836 | .7617 | .6746 |
| Multiple prototypes | .7268 | .3860 | .7645 | .6497 |
| Time weighted | .7257 | .3859 | .7637 | .6509 |
| Equal mean and time weighted blend | .7279 | .3854 | .7650 | .6861 |

First three columns average 358 profiles with individual 75% time splits, 10,716 later ratings and .872 mean positive coverage. Tied timestamps stay together. The global cutoff of 2015-01-01 UTC retained just 12 profiles, 438 later ratings and .5559 coverage. With 5,000 paired profile resamples (seed 42), the blend's NDCG difference from the mean was +.00334 with a 95% percentile interval of −.00541 to +.01224 on the larger split. All measured lift intervals included zero. Keep the product objective of discovery and diversity. These results give no clear reason to switch to the blend.

## Private replay

Settings can split at the 80th percentile timestamp using the latest 1,000 distinct earlier titles and up to 2,000 current candidates ordered by ID excluding earlier watches. Measure overlap with distinct later first views before comparing random, mean and unweighted multiple prototypes at 15. Require 30 events, at least three matches and over 15 candidates. The current pool may reflect subsequent searches. The replay excludes feedback, leaves impressions unchanged and may populate the local embedding cache. It measures neither historical availability nor causal satisfaction. Counts for worth and reject use active ratings at or after a video’s first impression.


## Discovery trade-offs
Run experiments/tradeoffs.py with the pinned encoder. Seed 42 draws 60 five-topic profiles, using two observed titles per topic and 36 candidates from all twelve groups. Known creator slots are synthetic. Each batch contains 15 items. Diversity is one minus mean pairwise cosine. Every method recovered at least one member of the designated dormant subject in each batch, so that measure did not distinguish methods.

| Selection | Familiar topic share | Distinct topics | Unfamiliar creators | Diversity |
|---|---:|---:|---:|---:|
| Highest cosine only | .924 | 6.13 | .691 | .815 |
| Sift at 0 | .711 | 8.75 | .933 | .825 |
| Sift at 70 | .630 | 9.32 | .933 | .835 |
| Sift at 100 | .534 | 10.28 | .933 | .851 |

Greater discovery reduced familiar topic coverage. Familiarity is only a proxy for relevance. This test cannot determine whether anyone enjoyed the unfamiliar items.

## Adaptive exploration simulation
Four arms have synthetic success probabilities .62, .45, .28 and .18. Compare 100 trials of 200 explicit ratings with stationary probabilities and with a reversal halfway through. Thompson policies maintain 10% uniform exploration. Mean simulated positive rates for the last 100 ratings were .381 uniform, .568 Thompson and .498 discounted Thompson in the stationary case. After reversal they were .382, .332 and .453 respectively. Discounting by .97 helped adaptation but hurt stable performance. Keep the product's explicit slider while evaluating richer drift and sparse feedback. No simulated outcome is a real viewer rating.

## 0.2 multilingual diagnostic
Run experiments/multilingual.py with the pinned encoder installed. Twelve synthetic subject groups each have three observed titles and two held-out titles, one in another language. The 66 possible subject pairs each have four labelled relevant titles among 24 public candidates. Group memberships are synthetic labels. Mean recall@4 uses equal weight per pair. Uniform random expectation is .167. TF-IDF and LSA see the catalogue text at fit time without labels. This is a fixed split with overlapping profiles, not 66 independent users.

| Encoder | Single | Dynamic .32 | Dynamic .48 | Dynamic .60 |
|---|---:|---:|---:|---:|
| Terms | .242 | .242 | .242 | .242 |
| LSA | .254 | .258 | .258 | .258 |
| Quantized multilingual MiniLM | .856 | .936 | .928 | .924 |

On the 36 observed neural titles, adjusted Rand index was 1.000 for K-Means with the true group count supplied, .639 for agglomerative, .970 for HDBSCAN and .904 for the online .48 method. The latter found 15 groups. At .32 it found 10 and scored .785. HDBSCAN warrants a larger comparison. Online prototypes permit incremental updates. These development data informed model selection. No held-out user satisfaction claim follows. CPU throughput varied from 174 to 226 short titles per second on repeat runs.

## Import stress test
Run experiments/stress.py. On the Windows development machine the generated 50,000-event file with 12,500 distinct IDs imported in 2.091 s. Building 12 interests from the 6,000 sampled titles took 47.948 s. Ranking 15 candidates took .100 s. Reimport added zero events, found 50,000 duplicates in 1.604 s and rebuilt in 1.086 s with cached embeddings. Median summary read took .074 ms over 30 calls after reimport. This excludes browser and HTTP overhead. SQLite size was 22,376,448 bytes. Short templated titles limit generalization.

## 0.1 synthetic replay
Run experiments/replay.py with backend on PYTHONPATH. Ten observations precede a fixed catalogue of 12 titles, four labelled relevant by construction. The encoder sees all available titles but no future labels. Recall@4 counts those four retrieved in the top four, divided by four. Seed 42 for SVD and K-Means. No tuning split.

| Method | TF-IDF | Latent |
|---|---:|---:|
| Uniform random expectation | .333 | .333 |
| Single mean | .75 | .75 |
| K-Means, three clusters | .75 | .75 |
| Dynamic, four clusters | .75 | .75 |

On the development machine the mean missed the quartet and picked freight. Dynamic prototypes recovered the quartet but picked wheel alignment and missed coral diving. Shared words can connect unrelated subjects. No measured improvement in aggregate recall here. This tiny diagnostic says nothing about enjoyment. Next evaluate with larger chronological data, topic coverage and explicit ratings.
