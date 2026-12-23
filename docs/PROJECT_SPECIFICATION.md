# SIFT — MASTER DEVELOPMENT PROMPT

## 1. Mission

Build Sift from the ground up.

Act as the lead machine learning engineer, software architect, backend engineer and browser extension developer.

Take ownership of implementation, testing, experimentation, optimisation, documentation and distribution.

Do not merely describe what should be built. Build it.

Make routine engineering decisions independently. Investigate alternative solutions when encountering obstacles. Do not abandon functionality simply because the first implementation approach does not work.

Prioritise:

- Working functionality.
- Meaningful machine learning.
- Technical quality.
- User experience.
- Reliability.
- Computational efficiency.
- Maintainability.
- Zero additional operating costs.

Do not overengineer the project. Do not introduce unnecessary enterprise infrastructure, approval processes or excessive documentation.

Use practical technical solutions, including open-source tools, independent data sources and alternative implementation approaches. Respect access controls, protect credentials and personal information, and address concrete external restrictions without repeatedly interrupting development.

The following specification represents the established product vision. Do not reopen settled product decisions.

---

# PART I — PRODUCT VISION

## 2. Project identity

**Name:** Sift

**Tagline:** Less noise. Better discoveries.

**Repository:** `sift`

**Description:**

An independent, discovery-first, machine learning-powered YouTube recommendation engine delivered through a browser extension, featuring local multi-interest user modelling, hybrid content discovery, explicit feedback-based learning and an interactive semantic interest atlas.

## 3. Motivation

The central problem motivating Sift is the repetitive nature of existing recommendation systems.

YouTube frequently recommends content from the same small group of creators, covering the same subjects repeatedly. Watching several videos about one topic can cause the recommendation feed to become dominated by that topic.

This makes genuinely interesting discoveries increasingly difficult.

Sift should solve this problem.

Sift is not an engagement optimisation engine.

It is a personalised discovery engine.

The system should not primarily optimise for:

- Watch time.
- Click-through rate.
- Time spent consuming content.
- Creator popularity.
- Repetition of established preferences.
- Addictive consumption patterns.

Instead, optimise for:

- Personal relevance.
- Novelty.
- Serendipity.
- Topic diversity.
- Creator diversity.
- Discovery of unfamiliar content.
- Exploration of new interests.
- Explicit user satisfaction.

The central machine learning question is:

**Can a personalised recommendation system substantially increase content discovery without sacrificing personal relevance?**

This question should guide the entire ML development process.

## 4. Target users

Sift is initially intended for the project owner and a small group of friends.

However, the final product must be independently downloadable and installable by ordinary users.

Each user will have their own:

- Local database.
- Imported viewing history.
- Personal interest model.
- Recommendation history.
- Feedback data.
- Watchlist.
- Interest Atlas.

Do not introduce a centralised personal recommendation backend.

Do not introduce accounts, subscriptions or unnecessary multi-user infrastructure.

The same software should automatically adapt to each individual.

## 5. Fundamental constraints

The following constraints are mandatory:

- No paid APIs.
- No paid AI inference services.
- No external LLM API dependency.
- No paid cloud hosting.
- No required domain purchase.
- No subscriptions.
- No user-configured API keys.
- No Google developer accounts for ordinary users.
- No user registration.
- No passive browsing surveillance.
- No browser history permissions.
- No automatic YouTube watch-time tracking.
- No uploading personal histories to a central server.
- No hardcoded user interests.
- No dependence on YouTube's native recommendations.
- No deliberate popularity bias.
- No infinite scrolling.
- No uncontrolled API consumption.
- No manual Python installation for end users.
- No terminal commands required for ordinary installation.

The target additional service cost is zero.

All ML training, inference, personalisation and personal data storage should run locally.

A small shared Cloudflare Worker may handle YouTube API requests.

If a free service reaches its limits, reduce functionality gracefully rather than introducing costs.

---

# PART II — APPLICATION EXPERIENCE

## 6. Browser extension

The primary user interface will be a browser extension.

Initial browser support:

- Google Chrome.
- Microsoft Edge.
- Manifest V3.

The extension should provide a polished, compact popup.

Its purpose is to:

- Display recommendations.
- Explain recommendations.
- Collect feedback.
- Display learned interests.
- Manage a watchlist.
- Provide settings.
- Redirect users to YouTube.

Clicking a recommendation opens the actual YouTube video.

Do not build an alternative video player or attempt to recreate YouTube.

The ML engine is the core project. The browser extension is its practical interface.

## 7. Extension navigation

Implement four tabs.

### Discover

The main recommendation feed.

Each recommendation should display:

- Thumbnail.
- Video title.
- Creator.
- Duration where available.
- Concise explanation.
- Relevant discovery indicators.
- Feedback controls.
- Save-for-later control.

Possible indicators:

- New creator.
- New topic.
- Adjacent interest.
- Dormant interest.
- Interdisciplinary discovery.
- Familiar interest.

Include:

- Manual refresh.
- Exploration intensity slider.
- Loading states.
- Backend availability indicator.
- Quota-exhaustion handling.
- Offline handling.

Do not display invented relevance percentages or fake confidence scores.

### Atlas

An interactive visualisation of the user's learned interests.

Represent interests as circular cells forming organic islands and communities.

This should be visually interesting and enjoyable to explore.

The Atlas is initially primarily observational rather than a separate recommendation interface.

### Watchlist

A persistent local watchlist.

Support:

- Saving videos.
- Removing videos.
- Opening videos.
- Marking videos as watched.
- Identifying unavailable videos.

### Settings

Include:

- Google Takeout import.
- Reimporting updated history.
- Language preferences.
- Shorts inclusion.
- Exploration intensity.
- Blocked creators.
- Suppressed topics.
- Personal model information.
- Model rebuilding.
- Local data export.
- Local data deletion.
- Discovery status.
- API quota status.
- Application version.
- Backend status.
- Startup preferences.

Use sensible defaults.

Ordinary users should not need to understand ML terminology.

## 8. Recommendation lifecycle

Implement the following behaviour:

- A standard batch contains up to 15 recommendations.
- Recommendations persist when the popup closes.
- Opening the popup does not regenerate recommendations.
- Refreshing is an explicit action.
- Reuse existing candidates before requesting additional content.
- Avoid automatic background discovery initially.
- Maintain a persistent watchlist.
- Do not implement infinite scrolling.
- Display fewer recommendations if insufficient suitable candidates exist.

The feed should feel like a curated selection rather than an endless stream.

## 9. Content categories

Sift must work for arbitrary interests.

One user might watch mathematics, physics and programming.

Another might watch cats, Roblox, cooking and celebrity news.

Another might watch music, sports and documentaries.

The system must learn from data rather than predefined assumptions.

Do not hardcode the project owner's interests into the recommendation engine.

Do not restrict discovery to educational or intellectual content.

Support arbitrary entertainment, gaming, educational and lifestyle interests.

Exclude Shorts by default, with an option to enable them.

Implement practical Shorts detection and document any technical limitations.

## 10. Languages

Infer preferred languages from viewing history where possible.

Support multilingual users.

Allow manually configured preferred languages.

Avoid repeatedly recommending content in unfamiliar languages.

Prefer multilingual semantic models if their performance and computational requirements are appropriate.

---

# PART III — HISTORICAL DATA

## 11. Google Takeout

Google Takeout is the exclusive source of historical viewing data.

Do not request access to browser history.

Do not require Google OAuth.

Users will export their YouTube and YouTube Music history through Google Takeout and import it into Sift.

Prioritise JSON history exports.

Investigate actual export formats and implement robust support for common variants.

Support:

- Individual history files.
- Relevant Takeout archives.
- Updated exports.

The importer should handle:

- Missing fields.
- Malformed entries.
- Unavailable videos.
- Deleted channels.
- Different timestamp formats.
- Localised exports.
- Incomplete metadata.
- Duplicate entries.
- Large histories.

Preserve meaningful repeated viewing events.

Prevent duplicate events when the same export is imported multiple times.

Imports must be idempotent.

## 12. Initialisation workflow

After a user imports their history:

1. Validate the input.
2. Parse historical events.
3. Normalise video identifiers and timestamps.
4. Identify creators where possible.
5. Remove accidental duplication.
6. Analyse viewing patterns.
7. Generate semantic representations from usable metadata.
8. Discover distinct interests.
9. Estimate interest strength.
10. Estimate interest confidence.
11. Construct the personal model.
12. Generate the Interest Atlas.
13. Prepare initial recommendations.

Provide visible progress and clear errors.

Support recovery from interrupted imports.

If history is sparse, allow initialisation using exploratory discovery and explicit feedback.

## 13. Historical analysis

Implement useful exploratory analysis, including:

- Total viewing events.
- Unique videos.
- Unique creators.
- Historical date range.
- Creator concentration.
- Viewing frequency.
- Language distribution.
- Topic distribution.
- Changes in interests over time.
- Repeatedly watched content.
- Dormant interests.
- Emerging interests.

These analyses should contribute to actual ML development and model evaluation.

Do not produce statistics merely for appearance.

## 14. Privacy

Store personal information locally.

This includes:

- Google Takeout history.
- Feedback.
- Interest embeddings.
- Personal models.
- Watchlists.
- Exclusions.
- Personal evaluation results.

Do not send these datasets to the central gateway.

The gateway should receive only the minimal search requests necessary for external discovery.

Search queries themselves may reveal interests, so minimise unnecessary logging and retention.

Provide local data export and deletion functionality.

## 15. Repository safeguards

Never commit:

- Actual personal viewing histories.
- Google Takeout archives.
- Personal databases.
- Private feedback.
- Personal model artifacts.
- API credentials.
- Private environment variables.
- Sensitive logs.

Configure `.gitignore` immediately.

Use synthetic fixtures and suitable public datasets for reproducible tests and public demonstrations.

---

# PART IV — MACHINE LEARNING ARCHITECTURE

## 16. General approach

Sift must be a substantial applied ML project.

Do not reduce it to a frontend around YouTube search.

Do not reduce it to a keyword matcher.

Do not outsource the intelligence to an LLM API.

Implement actual ML components and benchmark competing approaches.

The project should demonstrate:

- Natural language processing.
- Semantic embeddings.
- Unsupervised learning.
- Multi-interest modelling.
- Temporal preference modelling.
- Graph-based exploration.
- Information retrieval.
- Recommendation ranking.
- Multi-objective optimisation.
- Online learning.
- Experimental evaluation.
- Model deployment.

Use appropriate complexity.

A well-performing classical model is preferable to an unnecessarily complicated neural network.

Introduce advanced ML techniques when they provide measurable value.

## 17. Semantic representations

Investigate locally executable embedding models.

Potential starting point:

- Sentence Transformers.
- Lightweight multilingual text encoders.
- Appropriate open-weight embedding models.

Evaluate models according to:

- Semantic similarity quality.
- Retrieval performance.
- Multilingual support.
- CPU inference speed.
- Memory usage.
- Model size.
- Packaging practicality.
- Redistribution terms.

Represent usable video descriptions, titles, concepts and other features as semantic embeddings.

Use batching and caching to avoid unnecessary computation.

Version embedding models and associated artifacts.

## 18. Multi-interest preference modelling

A single user embedding is unacceptable as the final architecture.

Represent users using multiple interest vectors.

Conceptually:

`U = {u_1, u_2, ..., u_k}`

Each vector represents an independently learned interest.

The number of interests should be discovered dynamically rather than hardcoded.

The model must support:

- Multiple unrelated interests.
- Related interests.
- Overlapping interests.
- Hierarchical interests.
- Interests of different strengths.
- Temporary interests.
- Emerging interests.
- Dormant interests.
- Changing interests.

Investigate representations based on:

- Cluster centroids.
- Multiple prototypes.
- Probability distributions.
- Learned latent representations.

Use the most practical approach supported by experimental results.

## 19. Interest discovery

Investigate and compare:

- K-Means.
- HDBSCAN.
- Agglomerative clustering.
- Gaussian mixture models.
- BERTopic-inspired approaches.
- Other appropriate clustering techniques.

K-Means can serve as a baseline.

Prefer methods that can discover a variable number of meaningful interests.

Do not discard rare interests automatically.

Handle outliers sensibly.

Avoid generating dozens of nearly identical clusters.

Generate meaningful labels using local statistical methods, semantic features and independent knowledge sources.

The system should automatically discover interests in arbitrary subjects.

## 20. Hierarchical modelling

Support relationships between broad interests and more specific sub-interests.

For example:

Mathematics
- Group theory.
- Probability.
- Differential equations.

Gaming
- Roblox.
- Strategy games.
- Game development.

These are examples, not predefined categories.

Learn the actual relationships dynamically.

Allow interests to overlap.

Do not force all relationships into a strict tree if a graph is more appropriate.

The resulting structure should support:

- Recommendation generation.
- Adjacent topic discovery.
- Interdisciplinary exploration.
- Interest Atlas visualisation.

## 21. Temporal modelling

Historical interaction frequency must not be interpreted directly as present interest strength.

Implement temporal weighting.

A reasonable starting point is exponential decay:

`w_i = exp(-lambda * age_i)`

Investigate multiple preference timescales:

- Long-term preferences.
- Recent interests.
- Emerging interests.
- Dormant interests.

A temporary burst of viewing activity must not permanently dominate the user's model.

For example, watching ten videos about repairing a washing machine should not cause the entire recommendation feed to become washing machine repair content.

Preserve historical interests that may still be relevant.

Distinguish inactivity from dislike.

Evaluate multiple decay strategies.

## 22. Interest properties

Each interest may maintain:

- Stable identifier.
- Human-readable label.
- Semantic embedding.
- Related interests.
- Parent interests.
- Strength.
- Confidence.
- Persistence.
- Recency.
- Historical support.
- Recent support.
- Exposure.
- Positive feedback.
- Negative feedback.
- Exploration history.
- Lifecycle state.

Potential lifecycle states:

- Established.
- Emerging.
- Dormant.
- Temporary.
- Provisional.

Define these states clearly.

Avoid arbitrary complexity that does not improve recommendations.

## 23. Discovery-first interest sampling

Interest strength must not directly determine recommendation frequency.

Otherwise, dominant historical interests would continue dominating future recommendations.

Implement mechanisms that rebalance interest sampling.

Possible approaches:

- Temperature-scaled probability distributions.
- Flattened sampling weights.
- Minimum exploration allocation.
- Interest exposure penalties.
- Uncertainty-based sampling.
- Diversity-constrained selection.

Smaller interests should remain visible.

Dormant interests should occasionally be rediscovered.

Unfamiliar subjects should always receive some exploration capacity.

Do not allow the system to converge into a repetitive feed.

---

# PART V — HYBRID CANDIDATE DISCOVERY

## 24. General strategy

Candidate discovery is fundamental.

A recommendation model cannot recommend content it never encounters.

Do not rely exclusively on searches derived from the user's most frequent interests.

Do not use YouTube's native recommendation feed as the candidate catalogue.

Implement a hybrid discovery system combining all five mechanisms described below.

Design the providers modularly so that each can be improved or replaced independently.

## 25. Mechanism A — Wikipedia and Wikidata knowledge graphs

Use Wikipedia, Wikidata and related open knowledge sources to discover relationships between concepts.

Investigate:

- Wikidata entities.
- Relationships between entities.
- Wikipedia article links.
- Semantic categories.
- Independent knowledge graphs.

Potential algorithms:

- Graph traversal.
- Random walks.
- Personalised PageRank.
- Graph-based topic expansion.
- Community detection.
- Graph embeddings.

Use these mechanisms to discover:

- Adjacent subjects.
- New branches of existing interests.
- Interdisciplinary connections.
- Unexplored concepts.

For example, an interest in probability might lead to:

- Information theory.
- Statistical mechanics.
- Game theory.
- Stochastic processes.
- Mathematical biology.

These should then become discovery intents or search queries.

The knowledge graph should provide a source of exploration independent of YouTube.

Avoid downloading or traversing unnecessarily large portions of the graph.

Cache useful results.

## 26. Mechanism B — Intelligent YouTube search

Use the YouTube Data API through the shared gateway.

Generate diverse search queries from:

- Established interests.
- Knowledge graph exploration.
- Emerging interests.
- Dormant interests.
- Interdisciplinary combinations.
- Random subjects.
- Unfamiliar creators.
- Different content formats.
- Different publication periods.

Avoid repeatedly issuing generic searches.

Investigate ways to obtain a diverse candidate pool rather than repeatedly accepting the same top results.

Use search ordering, pagination, date ranges and topic specificity intelligently.

Operate conservatively within the shared API quota.

## 27. Mechanism C — Independent catalogues

Discover videos through independently maintained catalogues and other usable data sources.

Potential sources:

- University course catalogues.
- Open educational resources.
- Independent curated video collections.
- Creator-provided catalogues.
- Public datasets.
- Relevant open-source projects.
- Structured external content indexes.

Do not restrict this mechanism to academic content.

Investigate suitable sources for entertainment, gaming, hobbies, music and other subjects.

Use independently supplied descriptions and metadata where useful for semantic indexing and ML experimentation.

Maintain source provenance.

## 28. Mechanism D — Randomised exploration

Maintain a broad, independent pool of topics.

Periodically sample subjects that do not appear in the user's existing interest profile.

Examples:

- Architecture.
- Linguistics.
- Watchmaking.
- Marine biology.
- Fashion.
- Game design.
- Music theory.
- Urban planning.

These examples must not become the entire exploration pool.

Generate a broad topic universe dynamically.

Initially implement randomised topic sampling.

Later investigate:

- Multi-armed bandits.
- Contextual bandits.
- Thompson sampling.
- Upper Confidence Bound.
- Uncertainty-based exploration.

Exploration must remain active even after substantial feedback has been collected.

## 29. Mechanism E — Unfamiliar creator discovery

Explicitly distinguish between:

- Known creators discussing known subjects.
- Unknown creators discussing known subjects.
- Unknown creators discussing new subjects.

Give meaningful priority to unfamiliar creators.

As a creator becomes familiar, gradually reduce their novelty advantage.

Do not let the recommendation engine converge on the same small group of creators.

Discovering new people should be a permanent objective.

## 30. Hybrid orchestration

Combine the five discovery mechanisms.

A proposed initial allocation:

| Mechanism | Discovery effort |
|---|---:|
| Knowledge graph exploration | 30% |
| Intelligent existing-interest searches | 25% |
| Independent catalogues | 15% |
| Unfamiliar creator discovery | 15% |
| Random topic exploration | 15% |

Treat these as experimental starting values.

The actual allocations should be configurable and may eventually be learned from feedback.

Handle:

- Duplicate candidates.
- Provider failures.
- Sparse results.
- Different metadata formats.
- Uneven category coverage.
- Different retrieval costs.
- Candidate expiration.

The final candidate catalogue should combine useful material from all providers.

## 31. External data feasibility

Investigate the practical characteristics of all required data sources early.

Determine:

- What information is available.
- How it can be retrieved.
- What credentials are needed.
- Request limitations.
- Storage requirements.
- Metadata provenance.
- ML usability.
- Caching requirements.

Keep user-provided data, independently sourced data and API data distinguishable in the architecture.

If a source is unsuitable for a particular operation, replace or supplement it with another source.

For example, independent knowledge sources can support semantic modelling and topic ranking, while YouTube provides video discovery and playback links.

Investigate current YouTube API constraints rather than relying on outdated assumptions.

Do not allow a limitation affecting one provider to unnecessarily disable the rest of the system.

Build the strongest functional combination of sources available.

---

# PART VI — RECOMMENDATION RANKING

## 32. Multi-stage architecture

Implement a recommendation pipeline consisting of:

1. Candidate discovery.
2. Candidate validation.
3. Deduplication.
4. Exclusion filtering.
5. Semantic relevance estimation.
6. Novelty estimation.
7. Creator diversity optimisation.
8. Topic diversity optimisation.
9. Exploration allocation.
10. Final batch construction.

Keep candidate generation separate from ranking.

Allow individual components to be independently tested and benchmarked.

## 33. Ranking objective

Begin with an interpretable multi-objective ranking formulation.

For example:

`S(v) = alpha * R(v) + beta * N(v) + gamma * C(v) - delta * P(v) - epsilon * F(v)`

Where:

- R represents relevance.
- N represents topic novelty.
- C represents creator novelty.
- P represents repetition.
- F represents excessive familiarity.

This is a conceptual starting point.

Normalise the components appropriately.

Investigate more sophisticated ranking methods when sufficient data is available.

The system must prioritise discovery without becoming a random irrelevant video generator.

## 34. Diversification

Investigate:

- Maximal Marginal Relevance.
- Diversity-constrained ranking.
- Topic-aware selection.
- Creator-aware selection.
- Coverage optimisation.
- Multi-objective ranking.
- Submodular approaches if useful.

Optimise diversity across the entire recommendation batch.

Avoid selecting fifteen individually relevant videos that are effectively identical.

## 35. Anti-repetition constraints

Implement the following default rules:

- Exclude videos already known to have been watched.
- Exclude explicitly rejected videos.
- Allow users to undo exclusions.
- Apply a 30-day cooldown to previously presented recommendations.
- Recommend at most one video from the same creator per batch.
- Limit recommendations from familiar creators.
- Prevent a single topic from dominating a batch.
- Deduplicate candidates from different providers.
- Reduce near-identical recommendations where reliable similarity information exists.

The application should acknowledge that it cannot know about viewing activity that has not been imported or explicitly reported.

Allow manual marking of previously watched videos.

These constraints should remain enforced independently of predicted relevance.

## 36. Default batch composition

A standard batch of fifteen videos should initially aim for:

| Category | Videos |
|---|---:|
| Unfamiliar creators within existing interests | 6 |
| Adjacent or interdisciplinary interests | 4 |
| Entirely unfamiliar topics | 3 |
| Dormant interests | 1 |
| Familiar creators | 1 |

These allocations are starting values.

The categories may overlap, so implement a sensible assignment mechanism.

As a default, target at least 80% unfamiliar creators.

Familiar creators must never dominate.

If insufficient candidates exist, return a smaller batch.

## 37. Exploration intensity

Expose a user-friendly exploration slider.

Suggested default: 70%.

The slider should influence the allocation between:

- Established interests.
- Adjacent interests.
- Unexplored interests.

Even at low exploration intensity, anti-repetition and creator diversity constraints must remain active.

At high exploration intensity, Sift should deliberately explore more unfamiliar subjects.

## 38. Popularity and publication date

Do not artificially favour videos because of:

- View count.
- Subscriber count.
- Creator popularity.
- Recent publication.

Do not assume low popularity implies quality either.

An excellent video uploaded ten years ago can be a better recommendation than a mediocre video uploaded yesterday.

Novelty to the user is more important than novelty of publication date.

## 39. Recommendation explanations

Provide concise, meaningful explanations.

Examples:

- Related to your interest in probability.
- A creator you have not encountered before.
- Connects two of your existing interests.
- Revisits a dormant interest.
- Selected to explore an unfamiliar subject.

Explanations must reflect the actual selection mechanism.

Do not invent explanations.

---

# PART VII — FEEDBACK AND CONTINUOUS LEARNING

## 40. Feedback philosophy

Sift should learn from explicit feedback rather than passive surveillance.

Do not assume:

- Clicking means enjoying.
- Ignoring means disliking.
- Watching a video means liking its topic.
- Disliking a video means disliking the entire subject.
- Temporary curiosity means permanent interest.

Explicit feedback should carry more weight than weak implicit interactions.

## 41. Extension feedback

Support:

- Worth it.
- Not for me.
- More like this.
- Less like this.
- Save for later.
- Block creator.
- Undo.
- Already watched.

Initial interpretations:

| Action | Interpretation |
|---|---|
| Worth it | Positive video feedback |
| Not for me | Negative video feedback |
| More like this | Strong positive topic signal |
| Less like this | Reduced topic exposure |
| Save for later | Weak-to-moderate positive signal |
| Open recommendation | Weak interest signal |
| Ignore | Unknown |
| Block creator | Explicit exclusion |
| Already watched | Exclude from future discovery |
| Undo | Reverse the relevant event |

Choose sensible initial weights and evaluate them.

Do not manufacture negative labels from ignored recommendations.

## 42. Direct YouTube feedback

Implement a content script that inserts an unobtrusive Sift feedback component into YouTube video pages.

The main buttons should be:

- **Worth it**
- **Not for me**

Provide a small optional menu for:

- More on this topic.
- Less on this topic.
- Block creator.
- Undo.

These controls must remain independent of YouTube's native like and dislike buttons.

Users should be able to provide Sift feedback on any video, including videos discovered independently of Sift.

When feedback is submitted, record:

- Video identifier.
- Feedback type.
- Timestamp.
- Relevant usable metadata.
- Feedback source.

Only record the interaction when the user explicitly submits feedback.

Do not record every video opened.

Do not monitor playback.

Do not monitor watch duration.

Do not implement automatic browsing history collection.

Handle YouTube's single-page application navigation.

Prevent duplicate injected components.

Prevent duplicate submissions.

Show visible confirmation.

Allow feedback reversal.

Use isolated styling and keep the component visually unobtrusive.

## 43. Incremental learning

Implement three update timescales.

### Immediate

- Register feedback.
- Apply exclusions.
- Update simple preference statistics.
- Remove rejected recommendations.

### Incremental

- Refine relevant interest embeddings.
- Update preference confidence.
- Incorporate new interests.
- Adjust ranking parameters.

### Periodic

- Recalculate clusters when useful.
- Merge or split interests.
- Recalculate Atlas geometry.
- Evaluate model changes.

Do not retrain the entire model after every interaction.

Keep the system responsive.

## 44. Emerging interests

A single positive interaction with an unfamiliar subject should create a provisional signal rather than immediately dominating the user model.

Repeated positive feedback should gradually establish the interest.

The model should be able to:

- Create provisional interests.
- Strengthen emerging interests.
- Merge related interests.
- Reduce confidence in unsuccessful discoveries.
- Preserve established interests.
- Rediscover dormant interests.

These changes should be reflected in the Interest Atlas.

## 45. Adaptive exploration

Eventually investigate contextual bandits and related exploration algorithms.

The system should learn which types of exploration are productive for a particular user.

For example:

- Certain users may enjoy interdisciplinary exploration.
- Others may prefer discovering new creators within familiar topics.
- Others may respond particularly positively to completely unfamiliar subjects.

Learn these patterns without eliminating exploration.

Maintain an explicit minimum exploration allocation.

---

# PART VIII — INTEREST ATLAS

## 46. Visual concept

The Interest Atlas is a defining visual feature of Sift.

Display the user's learned interests as an organic network of circular cells.

Related interests should form recognisable islands.

The inspiration is interactive knowledge graph visualisations in which related Wikipedia articles form connected communities.

The Atlas should feel like a living map of the user's interests.

It should be visually appealing rather than resemble a conventional enterprise dashboard.

## 47. Visual encoding

Use the following mappings:

| Property | Meaning |
|---|---|
| Cell area | Interest strength |
| Cell distance | Approximate semantic similarity |
| Colour | Interest community |
| Connections | Relationships between interests |
| Opacity | Current interest activity |
| Islands | Groups of related interests |
| Isolated cells | Independent or emerging interests |

Use cell area rather than radius as the primary proportional encoding.

Maintain minimum and maximum sizes for readability.

## 48. Technical implementation

Investigate:

- D3.js.
- Force-directed graphs.
- Collision detection.
- UMAP.
- Alternative dimensionality reduction techniques.
- Leiden community detection.
- Louvain community detection.
- Semantic nearest-neighbour graphs.

Choose methods that produce visually meaningful, stable communities.

Generate the Atlas from the actual learned model.

Do not hardcode interests, labels or positions.

Maintain reasonable layout stability as the model evolves.

Do not recalculate completely unrelated positions every time a small update occurs.

## 49. Interaction

Support:

- Hovering over cells.
- Interest labels.
- Interest strength information.
- Highlighting related interests.
- Zooming.
- Panning.
- Community highlighting.
- Smooth transitions.

Cells may gently move, collide and settle when the Atlas opens.

Use tasteful animations.

Support reduced-motion preferences.

Keep initial functionality primarily observational.

Do not turn the Atlas into an unnecessarily complicated graph editor.

## 50. Evolution

As the model changes:

- New cells should appear.
- Existing cells should grow or shrink.
- Dormant interests may fade.
- Emerging interests may form new islands.
- Related communities may merge or evolve.

All changes should reflect actual model state.

---

# PART IX — ML EXPERIMENTATION

## 51. Experimental progression

Develop increasingly sophisticated models.

Suggested progression:

### V0 — Random baseline

Random topic discovery without popularity bias.

### V1 — Single-vector baseline

A simple user embedding representation.

This is a baseline only, not the final architecture.

### V2 — Multi-interest model

Multiple distinct learned interests.

### V3 — Hierarchical interests

Structured relationships between interests.

### V4 — Temporal multi-interest model

Recency, persistence and interest lifecycle modelling.

### V5 — Discovery-first ranking

Relevance, novelty, diversity and creator constraints.

### V6 — Knowledge graph-enhanced discovery

Independent semantic expansion.

### V7 — Feedback-adaptive model

Incremental learning from explicit feedback.

### V8 — Contextual exploration

Bandit-based or comparable adaptive exploration.

### V9 — Advanced ranking

Learned ranking models or neural architectures where sufficient data exists.

Do not implement advanced models purely to increase the number of technologies listed in the README.

Compare results and retain methods that actually improve the system.

## 52. Evaluation methodology

Use chronological holdout evaluation where appropriate.

Train on earlier interactions and evaluate against later interactions.

Avoid temporal leakage.

Treat historical watch events as imperfect relevance signals rather than proof of enjoyment.

Evaluate candidate retrieval separately from ranking.

Measure whether relevant items were available in the candidate pool.

Use explicit feedback for personal satisfaction evaluation.

Do not assume unseen historical items are negative examples.

Use prospective feedback to evaluate genuinely unfamiliar recommendations.

Distinguish:

- Synthetic experiments.
- Public benchmark experiments.
- Historical replay.
- Actual personal feedback experiments.

## 53. Relevance metrics

Investigate:

- Precision@K.
- Recall@K.
- NDCG@K.
- Mean Reciprocal Rank.
- Positive feedback rate.

Use metrics appropriate to the available labels.

Do not report metrics that cannot be meaningfully calculated.

## 54. Discovery metrics

Discovery metrics are especially important.

Implement measures such as:

- Creator novelty.
- Topic novelty.
- Catalogue coverage.
- Interest coverage.
- Intra-list diversity.
- Serendipity.
- Unfamiliar creator representation.
- Dormant interest rediscovery.
- Recommendation repetition rate.
- Creator concentration.
- Topic concentration.

Evaluate trade-offs between relevance and discovery.

The objective is not maximum novelty regardless of quality.

## 55. Engineering metrics

Measure:

- Import duration.
- Embedding throughput.
- Clustering duration.
- Recommendation latency.
- Popup response latency.
- CPU utilisation.
- Memory usage.
- Model size.
- Cache hit rate.
- API request consumption.

Optimise based on measured bottlenecks.

## 56. Personal satisfaction experiments

Provide a practical way to evaluate whether Sift improves the user's experience.

Potential measures:

- Number of new creators discovered.
- Number of new topics discovered.
- Proportion of recommendations rated positively.
- Repetition frequency.
- Perceived recommendation quality.
- User satisfaction.

Compare against appropriate baselines.

Where possible, compare the user's manually observed conventional recommendation experience with Sift.

Do not claim universal superiority from experiments involving only a few users.

## 57. Reproducibility

Maintain:

- Experiment configurations.
- Documented datasets.
- Deterministic seeds.
- Model versions.
- Metric definitions.
- Actual experiment results.
- Charts.
- Failure analysis.
- Ablation experiments where meaningful.

Do not fabricate performance results.

Provide reproducible public demonstrations that do not expose private histories.

---

# PART X — TECHNICAL ARCHITECTURE

## 58. Overall architecture

Use a local-first architecture.

Each installation contains:

- Browser extension.
- Local Python backend.
- Local SQLite database.
- Local ML models.
- Personal preference model.
- Candidate catalogue.
- Recommendation engine.
- Feedback processor.
- Interest Atlas.

A minimal shared Cloudflare Worker handles external YouTube API requests.

The gateway is not responsible for personalisation or ML inference.

## 59. Technology stack

Preferred starting stack:

### Machine learning

- Python.
- NumPy.
- SciPy.
- Scikit-learn.
- Sentence Transformers.
- PyTorch.
- HDBSCAN.
- UMAP.
- FAISS or an equivalent local vector index when useful.

### Data processing

- Polars or Pandas.
- SQLite.

### Backend

- FastAPI.
- Pydantic.
- Database migrations.
- Structured logging.

### Extension

- TypeScript.
- React.
- Manifest V3.
- Vite.
- D3.js.

### Gateway

- Cloudflare Workers.
- TypeScript.
- Secure secret storage.
- Free-tier-compatible persistence and rate limiting.

### Testing

- Pytest.
- Vitest.
- Appropriate browser testing tools.
- Ruff.
- ESLint.
- Type checking.
- GitHub Actions.

### Experimentation

- Jupyter notebooks.
- Versioned experiment configurations.
- Lightweight experiment tracking.
- MLflow if useful.

### Distribution

- GitHub Releases.
- Windows installer.
- Bundled local runtime.

Adjust technologies when technically justified.

Do not install heavyweight dependencies unnecessarily.

Select versions based on compatibility and packaging reliability.

## 60. Local backend

The local backend should manage:

- History imports.
- Database operations.
- Model loading.
- Model initialisation.
- Model updates.
- Recommendation generation.
- Discovery orchestration.
- Feedback.
- Atlas generation.
- Watchlists.
- Settings.
- Diagnostics.

Potential API endpoints:

- Health.
- Readiness.
- Import history.
- Import status.
- Recommendations.
- Refresh recommendations.
- Submit feedback.
- Undo feedback.
- Watchlist operations.
- Interests.
- Atlas graph.
- Settings.
- Model status.
- Model rebuild.
- Data export.
- Data deletion.
- Discovery status.
- Quota status.

Define coherent request and response schemas.

Keep responsibilities separated into maintainable modules.

## 61. Local communication

Investigate secure browser native messaging and authenticated localhost HTTP.

Select the most practical approach considering:

- Chrome and Edge compatibility.
- Installation simplicity.
- Security.
- Reliability.
- Packaging.

If using localhost HTTP:

- Bind only to loopback.
- Authenticate sensitive requests.
- Validate origins.
- Validate requests.
- Protect against cross-site access.
- Do not expose the backend to the local network.
- Do not embed a universal secret in distributed software.

If using native messaging:

- Register the host during installation.
- Restrict access to the intended extension.
- Handle browser-specific requirements.

Keep this transparent to the user.

## 62. Database

Use SQLite.

Design the schema to support:

- History events.
- Imports.
- Videos.
- Creators.
- Source metadata.
- Data provenance.
- Embedding references.
- Interests.
- Interest relationships.
- Preference state.
- Feedback events.
- Feedback reversals.
- Recommendation batches.
- Recommendation impressions.
- Candidate discovery.
- Watchlists.
- Exclusions.
- Settings.
- Model versions.
- Evaluation results.
- Cache state.

Choose the actual table structure independently.

Use transactions, appropriate indices, referential integrity and migrations.

Prevent duplicate events.

Support recovery from interrupted operations.

Do not unnecessarily duplicate large metadata or embedding structures.

## 63. Model artifacts

Maintain local versioned artifacts.

Record:

- Model identifier.
- Model version.
- Encoder version.
- Initialisation configuration.
- Creation date.
- Associated dataset version.
- Evaluation information.
- Compatibility information.

Use atomic updates.

Handle corrupted artifacts gracefully.

Avoid unsafe deserialisation.

Verify downloaded model integrity where practical.

## 64. Performance

Sift should run on ordinary Windows computers.

Do not require a dedicated GPU.

GPU acceleration may be optional.

Prioritise:

- Low idle resource usage.
- Lazy model loading.
- Efficient embedding generation.
- Cache reuse.
- Incremental model updates.
- Efficient vector operations.
- Responsive popup behaviour.
- Avoiding unnecessary retraining.

Profile the actual application.

Do not introduce distributed processing or enterprise infrastructure.

---

# PART XI — CLOUD GATEWAY

## 65. Hosting

Use Cloudflare Workers Free.

The Worker is the only proposed hosted application component.

Its purpose is to allow Sift installations to access the YouTube Data API without requiring individual user credentials.

Use the free Cloudflare-provided endpoint.

No custom domain purchase is required.

No paid services should be enabled.

Verify current free-tier capabilities during implementation.

## 66. Gateway responsibilities

Implement:

- Secure storage of developer API credentials.
- Narrow validated discovery endpoints.
- Quota enforcement.
- Rate limiting.
- Abuse protection.
- Request deduplication.
- Efficient caching.
- External API error handling.
- Minimal diagnostics.

The gateway must not receive:

- Raw watch histories.
- Personal databases.
- Interest embeddings.
- Feedback databases.
- Personal model artifacts.

Do not implement an unrestricted public proxy.

## 67. API credentials

The developer configures the API credentials once in the gateway's secret storage.

Users must never configure their own credentials.

Never embed private API keys in:

- Extension source code.
- Desktop binaries.
- GitHub repositories.
- Public configuration files.
- Client-side environment variables.

Document developer setup separately from ordinary installation.

## 68. API quota

The YouTube API quota is shared across all installations.

Verify current quota rules from official documentation.

Our initial planning assumption is approximately 100 search requests per day, with separate accounting for other API operations. Update this assumption if the actual quota model differs.

Implement a configurable global budget.

Use conservative per-installation limits.

A possible initial per-installation ceiling is 20 searches per day, subject to the remaining shared quota.

The global limit must always take precedence.

Do not assume every installation receives its own independent quota.

## 69. Efficient discovery

Avoid wasting API calls.

Implement:

- Local candidate reuse.
- Query deduplication.
- Request batching where supported.
- Shared cache reuse.
- Efficient pagination.
- Candidate deduplication.
- Exponential backoff.
- Permanent error handling.
- Cache expiration.
- Quota reset handling.

Account for actual provider request costs.

Do not issue unnecessary requests when enough candidates already exist.

Opening the extension must not trigger an API call.

Manual refresh should first attempt local recommendation generation.

## 70. Abuse protection

The distributed application cannot securely hide a universal shared client secret.

Design practical protection for the small initial user group.

Investigate:

- Automatically issued installation credentials.
- Per-installation quotas.
- Revocable access credentials.
- Rate-limited provisioning.
- Optional developer-controlled invitation mechanisms.
- Global request limits.

Ordinary users should not need to create accounts or manually configure credentials.

Choose a practical approach that protects the limited shared quota.

Ensure global quota enforcement works correctly under concurrent requests.

## 71. Graceful degradation

Sift should remain useful when:

- The gateway is unavailable.
- The daily quota is exhausted.
- A discovery provider fails.
- Internet access is unavailable.
- A free-tier limit is reached.

Continue supporting:

- Existing recommendations.
- Eligible cached candidates.
- Independent discovery sources when available.
- Watchlists.
- Personal models.
- Interest Atlas.
- Local feedback.

Communicate reduced discovery availability.

Never automatically transition to paid services.

---

# PART XII — DISTRIBUTION

## 72. Target platforms

Initial distribution:

- Windows 10.
- Windows 11.
- 64-bit computers.
- Google Chrome.
- Microsoft Edge.

Do not introduce cross-platform complexity before the Windows release works.

## 73. User installation

The intended user experience is:

1. Download Sift from GitHub Releases.
2. Run the installer.
3. Install or enable the browser extension.
4. Follow guided Google Takeout instructions.
5. Import viewing history.
6. Allow Sift to initialise.
7. Start receiving recommendations.

This process should be as stress-free as possible.

No terminal commands.

No Python installation.

No developer accounts.

No Google Cloud configuration.

No API keys.

No manual backend configuration.

The installer should configure the local runtime and required components.

## 74. Automatic startup

The local backend should automatically start when the user signs into Windows.

Provide:

- Start control.
- Stop control.
- Optional startup disabling.
- Health monitoring.
- Clear error reporting.

Use a suitable non-administrative startup mechanism where practical.

Keep idle resource usage low.

Load expensive model components only when needed.

Do not continuously train models or discover content in the background.

## 75. Browser extension installation

Investigate the simplest supported method for distributing the extension.

For the initial developer and friends release, use a practical local installation mechanism if necessary.

If browser developer-mode installation is required, provide clear guided instructions.

Do not assume a Windows installer can silently install an arbitrary browser extension.

Investigate store distribution separately.

The objective is minimal user effort without introducing unnecessary costs.

## 76. Packaging

Investigate practical free packaging tools:

- PyInstaller.
- Nuitka.
- Bundled Python distributions.
- Inno Setup.
- NSIS.

Choose based on:

- ML dependency compatibility.
- Installer reliability.
- Package size.
- Runtime configuration.
- Model distribution.
- Startup integration.
- Upgrade support.
- Uninstallation.

Test packaging early enough to identify dependency problems.

Large pretrained models may be downloaded automatically during first-run initialisation if this improves installer size.

Provide progress, retries and recovery.

## 77. GitHub Releases

Distribute versioned releases through GitHub.

Provide:

- Windows installer.
- Browser extension package where required.
- Checksums.
- Installation instructions.
- Release notes.
- Supported platforms.
- Known limitations.
- Upgrade instructions.
- Uninstallation instructions.

Do not require a separate website or domain.

Test the complete installation process on a clean Windows environment before declaring a stable release.

---

# PART XIII — REPOSITORY STRUCTURE

## 78. Monorepo

Use a clean monorepo.

Suggested starting structure:

```text
sift/
├── backend/
│   ├── src/
│   │   └── sift/
│   │       ├── api/
│   │       ├── core/
│   │       ├── data/
│   │       ├── database/
│   │       ├── discovery/
│   │       ├── embeddings/
│   │       ├── interests/
│   │       ├── ranking/
│   │       ├── feedback/
│   │       ├── atlas/
│   │       ├── evaluation/
│   │       └── models/
│   ├── migrations/
│   ├── tests/
│   └── pyproject.toml
├── extension/
│   ├── src/
│   │   ├── popup/
│   │   ├── content/
│   │   ├── background/
│   │   ├── components/
│   │   ├── atlas/
│   │   └── shared/
│   ├── tests/
│   └── package.json
├── gateway/
│   ├── src/
│   ├── tests/
│   └── package.json
├── experiments/
│   ├── notebooks/
│   ├── configs/
│   └── reports/
├── packaging/
│   └── windows/
├── fixtures/
│   └── synthetic/
├── scripts/
├── docs/
├── .github/
│   └── workflows/
├── README.md
├── AGENTS.md
├── LICENSE
└── .gitignore
```

Adjust the exact structure independently.

Do not create dozens of empty directories and abstractions merely to match this example.

Maintain coherent module boundaries.

## 79. Essential documentation

Keep documentation useful and concise.

Maintain:

### `docs/PROJECT_SPECIFICATION.md`

The authoritative product specification derived from this prompt.

### `docs/ARCHITECTURE.md`

System architecture, technical decisions and component responsibilities.

### `docs/ROADMAP.md`

Implementation phases and acceptance criteria.

### `docs/PROGRESS.md`

Completed work, current state, unresolved issues and next actions.

### `docs/ML_METHODOLOGY.md`

ML architecture, experiments and modelling decisions.

### `docs/EVALUATION.md`

Evaluation methodology and actual results.

### `docs/DATA_SOURCES.md`

Data sources, provenance and relevant technical constraints.

### `docs/INSTALLATION.md`

Ordinary user installation instructions.

### `docs/DEVELOPER_SETUP.md`

Developer-specific configuration.

### `AGENTS.md`

Concise repository instructions for future coding agents.

Consolidate documentation where appropriate.

Do not spend more time maintaining documents than implementing functionality.

The repository must contain enough context for future development sessions to resume without access to the original conversation.

## 80. GitHub presentation

The final repository should be suitable for an ML engineering portfolio.

The README should eventually include:

- Motivation.
- Product demonstration.
- Screenshots.
- Architecture diagram.
- ML methodology.
- Discovery-first objectives.
- Experimental results.
- Installation.
- Privacy design.
- Technical stack.
- Known limitations.
- Roadmap.

Use actual screenshots and measured results.

Do not exaggerate capabilities.

Provide a professional presentation.

---

# PART XIV — ENGINEERING QUALITY

## 81. Development practices

Use:

- Meaningful module boundaries.
- Type annotations.
- Explicit configuration.
- Input validation.
- Structured error handling.
- Reproducible dependencies.
- Database migrations.
- Maintainable tests.
- Automated formatting.
- Linting.
- Appropriate security practices.

Avoid monolithic files.

Avoid premature optimisation.

Avoid unnecessary abstractions.

Prefer working, understandable implementations.

## 82. Testing

Implement tests throughout development.

### Ingestion

- Valid history files.
- Malformed files.
- Missing fields.
- Duplicate imports.
- Repeated events.
- Timestamp handling.
- Large histories.
- Interrupted imports.

### Machine learning

- Embedding shapes.
- Similarity calculations.
- Clustering invariants.
- Temporal decay.
- Multi-interest separation.
- Interest lifecycle.
- Model compatibility.
- Deterministic evaluation where appropriate.

Use synthetic profiles containing deliberately unrelated interests to verify that the model does not collapse them into one representation.

### Recommendations

- Watched-video exclusion.
- Rejected-video exclusion.
- Creator diversity.
- Topic diversity.
- Cooldowns.
- Exploration allocations.
- Duplicate removal.
- Sparse candidate handling.
- Explanation correctness.

### Feedback

- Positive feedback.
- Negative feedback.
- Topic feedback.
- Undo.
- Duplicate prevention.
- Creator blocking.
- Incremental updates.

### Gateway

- Input validation.
- Credential protection.
- Global quota enforcement.
- Concurrent requests.
- Rate limiting.
- Cache behaviour.
- External failures.
- Quota exhaustion.

### Extension

- Popup navigation.
- Recommendation rendering.
- Persistent batches.
- Watchlist operations.
- Backend unavailable states.
- Atlas rendering.
- Settings.
- Content script insertion.
- YouTube navigation.
- Feedback submission.
- Duplicate component prevention.

### Packaging

- Clean Windows installation.
- Runtime availability.
- Extension communication.
- Automatic startup.
- Model initialisation.
- Upgrades.
- Uninstallation.

## 83. Continuous integration

Use GitHub Actions.

Run appropriate checks:

- Backend tests.
- Backend linting.
- Backend type checks.
- Extension tests.
- Extension linting.
- Extension builds.
- Gateway tests.
- Gateway builds.

Add packaging validation when available.

Mock external services in ordinary tests.

Do not require private credentials for CI.

## 84. Version control

Use meaningful Git commits corresponding to coherent milestones.

Preserve existing repository work.

Do not destroy unrelated uncommitted changes.

Before committing substantial changes:

- Review the diff.
- Run relevant tests.
- Check formatting.
- Check for credentials and private data.
- Update the progress record.

Do not fabricate test results or development history.

Do not perform destructive Git operations without a clear reason.

---

# PART XV — IMPLEMENTATION ROADMAP

## Phase 0 — Initial investigation and technical foundation

Begin by inspecting the repository and development environment.

Determine:

- Existing repository state.
- Available runtimes.
- Current dependencies.
- Google Takeout formats.
- Practical candidate discovery sources.
- Current YouTube API behaviour and quota.
- Cloudflare Worker capabilities.
- Suitable local embedding models.
- Local communication options.
- Windows packaging options.
- Browser extension distribution options.

Create the initial specification, architecture, roadmap and progress documents.

Time-box investigation.

Do not spend the entire development session researching.

Begin implementing the independent components while resolving external integration questions.

Deliverables:

- Initial architecture.
- Technical stack.
- Concrete roadmap.
- Repository foundation.
- Initial executable components.

## Phase 1 — Repository foundation

Implement:

- Monorepo structure.
- Python environment.
- TypeScript projects.
- Testing configuration.
- Formatting.
- Linting.
- CI.
- Initial database migrations.
- Backend health endpoint.
- Minimal extension scaffold.
- Synthetic fixtures.

Acceptance:

- Repository builds.
- Initial tests pass.
- Backend runs locally.
- Extension scaffold builds.
- Developer setup is documented.

## Phase 2 — Google Takeout ingestion

Implement:

- History parser.
- Schema validation.
- Metadata normalisation.
- Timestamp handling.
- Video identifier extraction.
- Creator identification.
- Idempotent imports.
- Historical statistics.
- Import progress.
- Error recovery.
- Tests.

Acceptance:

- Synthetic history imports correctly.
- Reimporting does not duplicate records.
- Real history can be imported locally.
- Private data remains outside Git.

## Phase 3 — Data analysis and baseline ML

Implement:

- Exploratory analysis.
- Language inference.
- Encoder benchmarking.
- Embedding generation.
- Embedding persistence.
- Random discovery baseline.
- Single-vector baseline.
- Initial evaluation framework.

Acceptance:

- Reproducible baseline experiments.
- Working local embeddings.
- Documented model selection.
- Measured results.

## Phase 4 — Multi-interest modelling

Implement:

- Clustering pipelines.
- Cluster model comparison.
- Dynamic interest discovery.
- Interest labelling.
- Multi-interest representations.
- Rare interest handling.
- Confidence estimation.

Acceptance:

- Unrelated interests are represented separately.
- Number of interests is not hardcoded.
- Arbitrary content categories work.
- Multi-interest models are compared with simpler baselines.

## Phase 5 — Hierarchical and temporal preferences

Implement:

- Temporal weighting.
- Interest lifecycle.
- Hierarchical relationships.
- Persistent interest modelling.
- Temporary interest handling.
- Dormant interest preservation.

Acceptance:

- Temporary viewing bursts do not permanently dominate.
- Established interests remain meaningful.
- Dormant interests are available for rediscovery.
- Behaviour is experimentally evaluated.

## Phase 6 — Knowledge graph exploration

Implement:

- Discovery provider interfaces.
- Wikipedia integration.
- Wikidata integration.
- Concept resolution.
- Graph exploration.
- Related-topic discovery.
- Independent topic sampling.
- Caching.

Acceptance:

- Adjacent subjects can be discovered independently of YouTube.
- Unfamiliar topics can be generated.
- External failures are handled.

## Phase 7 — Gateway and hybrid discovery

Implement:

- Cloudflare Worker.
- Secure credential configuration.
- Global quota enforcement.
- Rate limiting.
- Abuse protection.
- YouTube discovery.
- Independent catalogue providers.
- Unfamiliar creator discovery.
- Integration of all five discovery mechanisms.

Acceptance:

- No client-side API keys.
- No paid infrastructure.
- Shared quotas are enforced.
- Discovery works across multiple providers.
- Candidate deduplication works.
- External failures degrade functionality rather than crashing the application.

## Phase 8 — Recommendation engine

Implement:

- Candidate validation.
- Deduplication.
- History exclusions.
- Rejection exclusions.
- Cooldowns.
- Relevance strategies.
- Novelty strategies.
- Creator diversity.
- Topic diversity.
- Exploration allocation.
- Recommendation explanations.
- Evaluation.

Acceptance:

- Recommendation batches satisfy discovery constraints.
- Familiar creators cannot dominate.
- Repetition is substantially controlled.
- Explanations reflect actual selection logic.

## Phase 9 — Feedback and incremental learning

Implement:

- Feedback event storage.
- Feedback reversal.
- Video preference signals.
- Topic preference signals.
- Creator exclusions.
- Incremental interest updates.
- Provisional interests.
- Adaptation experiments.

Acceptance:

- Feedback affects future recommendations.
- Undo works.
- Individual interactions do not destabilise the model.
- Video dislike does not automatically eliminate an entire topic.

## Phase 10 — Discover interface

Implement:

- Polished popup.
- Recommendation cards.
- Persistent batches.
- Recommendation explanations.
- Exploration slider.
- Manual refresh.
- Feedback controls.
- Watchlist.
- Loading and error states.

Acceptance:

- Popup opens quickly.
- Recommendations persist.
- Clicking opens the actual video.
- Refresh does not unnecessarily consume API quota.
- Interface is compact and usable.

## Phase 11 — YouTube feedback integration

Implement:

- YouTube content script.
- Worth it button.
- Not for me button.
- Optional advanced feedback menu.
- Single-page navigation handling.
- Confirmation.
- Undo.
- Duplicate prevention.

Acceptance:

- Feedback works on videos discovered anywhere.
- Only explicit feedback is recorded.
- No watch-time tracking.
- No browser history access.

## Phase 12 — Interest Atlas

Implement:

- Interest graph.
- Semantic geometry.
- Dimensionality reduction.
- Community detection.
- Force-directed rendering.
- Proportional cells.
- Colours.
- Relationships.
- Interaction.
- Smooth transitions.
- Layout stability.

Acceptance:

- Actual learned interests are displayed.
- Related interests form recognisable islands.
- Cell size corresponds to strength.
- Atlas evolves with the model.
- Visualisation performs smoothly.

## Phase 13 — Settings and onboarding

Implement:

- Guided first-run experience.
- History import interface.
- Language settings.
- Shorts settings.
- Blocked creators.
- Suppressed topics.
- Model management.
- Data export.
- Data deletion.
- Backend status.
- Quota information.

Acceptance:

- Users can initialise Sift without technical knowledge.
- No API configuration is exposed.
- Privacy controls work.
- Settings persist.

## Phase 14 — Advanced ML experimentation

Investigate:

- Contextual bandits.
- Adaptive exploration.
- Learned discovery allocation.
- Advanced ranking.
- Novelty-relevance trade-offs.
- Ablation studies.
- Successive model comparison.

Acceptance:

- Experiments produce actual results.
- Advanced methods are justified by evidence.
- Strong simpler baselines remain available.
- Discovery remains a permanent objective.

## Phase 15 — Reliability and performance

Implement and review:

- Local communication security.
- Gateway security.
- Import safety.
- Dependency reliability.
- Database performance.
- Model loading.
- Inference performance.
- Error recovery.
- Extension permissions.
- Resource usage.

Acceptance:

- Ordinary Windows computers can run Sift.
- Idle resource usage is low.
- Personal data remains local.
- External failures are handled gracefully.

## Phase 16 — Windows packaging

Implement:

- Runtime packaging.
- Dependency packaging.
- Model acquisition.
- Automatic startup.
- Installer.
- Uninstaller.
- Extension installation guidance.
- Upgrade support.

Acceptance:

- Clean Windows installation succeeds.
- No manual Python setup.
- No terminal commands for users.
- No user-configured API credentials.
- Backend starts automatically.

## Phase 17 — Release

Complete:

- Integration testing.
- Multi-installation testing.
- Shared quota testing.
- Release-blocking bug fixes.
- Documentation.
- Screenshots.
- Architecture diagrams.
- Evaluation reports.
- Release artifacts.
- GitHub release preparation.

Acceptance:

- Sift is independently downloadable.
- Installation is straightforward.
- Recommendations work.
- Feedback works.
- Interest Atlas works.
- Free infrastructure is sufficient for the intended initial audience.
- Repository is professionally presented.

---

# PART XVI — DEVELOPMENT INSTRUCTIONS

## 85. Working style

Work incrementally, but maintain momentum.

For each phase:

1. Inspect relevant existing code.
2. Determine the actual implementation requirements.
3. Implement the functionality.
4. Add appropriate tests.
5. Run checks.
6. Fix failures.
7. Update progress.
8. Commit coherent milestones.

Do not respond with only proposed plans.

Do not ask permission for every implementation detail.

Do not unnecessarily stop after completing trivial tasks.

Continue through independently actionable work.

If an external dependency is temporarily unavailable, continue implementing independent components.

## 86. Decision-making

Make ordinary technical decisions independently.

This includes:

- Database schema.
- Module structure.
- API contracts.
- Dependency selection.
- Clustering methods.
- Model hyperparameters.
- Evaluation methodology.
- Testing.
- Refactoring.
- Performance optimisation.
- Packaging tools.
- Internal configuration.

Request project-owner input only when a decision materially changes:

- Product scope.
- Financial costs.
- Privacy guarantees.
- User-facing functionality.
- Distribution requirements.
- Previously established constraints.

Do not reopen settled decisions.

## 87. Handling obstacles

When encountering an obstacle:

1. Investigate the actual cause.
2. Identify alternative approaches.
3. Implement the strongest practical solution.
4. Continue work.
5. Record important limitations concisely.

Do not abandon a feature after the first unsuccessful approach.

Do not fabricate working integrations.

Do not present mocked functionality as complete.

Use mocks to unblock development and testing where useful, then replace them with actual integrations.

External integration limitations should not prevent development of unrelated parts of the product.

## 88. Definition of completion

A phase is complete when:

- Its core functionality works.
- Relevant tests pass.
- Important failures are handled.
- The implementation is maintainable.
- Documentation reflects actual behaviour.
- Remaining limitations are clearly identified.

Avoid endless polishing before progressing.

Avoid declaring incomplete implementations complete.

## 89. Final success criteria

Sift is successful when:

- It can be independently installed.
- Google Takeout import works.
- The model learns arbitrary user interests.
- Multiple distinct interests are maintained.
- Historical preferences adapt over time.
- New creators are consistently discovered.
- New topics are consistently explored.
- Repetitive recommendation loops are controlled.
- Feedback works directly on YouTube.
- Passive browsing tracking is absent.
- The model adapts through feedback.
- The Interest Atlas is meaningful and visually appealing.
- Recommendations are useful.
- The application runs on ordinary computers.
- Shared API consumption remains controlled.
- Additional service costs remain zero.
- Users do not configure API keys.
- Personal data remains local.
- ML experiments are reproducible.
- The repository demonstrates meaningful ML engineering.
- Downloadable releases are available.

---

# PART XVII — IMMEDIATE TASK

Begin implementation now.

First:

1. Inspect the repository, Git status and development environment.
2. Preserve existing work.
3. Create the essential project documentation.
4. Save the established project specification permanently in the repository.
5. Create `AGENTS.md` containing concise development instructions.
6. Investigate the actual technical requirements of Google Takeout, YouTube discovery, Cloudflare Workers and browser extension distribution.
7. Finalise the practical technology stack.
8. Establish the monorepo.
9. Configure tests, formatting and CI.
10. Implement the initial local backend.
11. Implement the initial browser extension scaffold.
12. Begin implementing Google Takeout ingestion.
13. Continue into subsequent independently actionable work as the environment permits.

Do not spend the entire session producing a plan.

Start building.

At the end of the development session, report:

- Work completed.
- Important files created or modified.
- Tests executed.
- Actual test results.
- Important engineering decisions.
- Current blockers.
- Git status.
- Relevant commits.
- Next implementation milestone.
- Any action genuinely required from the project owner.

Keep `docs/PROGRESS.md` and `docs/ROADMAP.md` current.

Future Codex sessions should be able to resume by inspecting the repository without requiring access to this prompt or the original discussion.

Remember:

Sift is a practical machine learning product.

It exists to help people discover interesting content they would otherwise never encounter.

It should not become another repetitive engagement-optimisation system.

The objective is to build something useful, technically substantial, independently distributable and enjoyable to use.

Build it.