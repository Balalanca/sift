"""Fixed cross-lingual retrieval diagnostic. No external data or live lookups."""

from itertools import combinations
from time import perf_counter

import numpy as np
from sift.encoder import embed
from sift.model import cluster, encode
from sklearn.cluster import HDBSCAN, AgglomerativeClustering, KMeans
from sklearn.metrics import adjusted_rand_score
from threadpoolctl import threadpool_limits

GROUPS = [
    (
        "Throwing a clay pot",
        "Glazing handmade ceramics",
        "How to fire a kiln",
        "Formar un cuenco de barro en el torno",
        "A potter shapes a vase",
    ),
    (
        "Soccer penalty drills",
        "Football goalkeeper training",
        "How to score a goal",
        "Tirs au but sur le terrain de foot",
        "Stopping a free kick",
    ),
    (
        "Sourdough bread baking",
        "Kneading a loaf",
        "Caring for a sourdough starter",
        "Pan artesanal de masa madre",
        "A baker folds fermented dough",
    ),
    (
        "Night sky photography",
        "Taking photos of galaxies",
        "Astrophotography equipment",
        "Den Sternenhimmel fotografieren",
        "Capturing the Milky Way with a camera",
    ),
    (
        "Playing jazz piano",
        "Keyboard improvisation",
        "Blues piano chord voicings",
        "Improviser au piano jazz",
        "A pianist plays bebop standards",
    ),
    (
        "Cat grooming tips",
        "Caring for a kitten",
        "Training your house cat",
        "Cómo cuidar a tu gato",
        "Kitten feeding guide",
    ),
    (
        "Fixing a bicycle chain",
        "Adjusting bike brakes",
        "Bike repair workshop",
        "Fahrradreifen reparieren",
        "Replacing a broken derailleur",
    ),
    (
        "Drawing comic characters",
        "Ink a manga page",
        "Illustrating graphic novels",
        "Dessiner une bande dessinée",
        "Sketching cartoon heroes",
    ),
    (
        "Growing tomatoes in a garden",
        "Vegetable gardening",
        "How to plant seeds",
        "Cultiver des légumes au potager",
        "Harvesting backyard crops",
    ),
    (
        "Chess opening traps",
        "Winning chess endgames",
        "Tactical checkmate patterns",
        "Ajedrez para principiantes",
        "Rook and pawn tactics",
    ),
    (
        "Deep sea creatures",
        "Marine biology diving",
        "Coral reef fish",
        "La vida bajo el mar",
        "Animals of the ocean floor",
    ),
    (
        "Racing game speedrun",
        "Arcade driving games",
        "Virtual motorsport simulator",
        "Jeux vidéo de course automobile",
        "Beating a time trial in a car simulator",
    ),
]


def main() -> None:
    titles = [title for g in GROUPS for title in g]
    for name, fn in [
        ("term", lambda t: encode(t, False)[1].toarray()),
        ("lsa", lambda t: encode(t)[0]),
        ("mini", embed),
    ]:
        start = perf_counter()
        x = fn(titles)
        print(name, x.shape, "cold_s", round(perf_counter() - start, 3))
        start = perf_counter()
        fn(titles * 5)
        print("warm titles/s", round(300 / (perf_counter() - start)))
        train = x.reshape(len(GROUPS), 5, -1)[:, :3].reshape(36, -1)
        pool = x.reshape(len(GROUPS), 5, -1)[:, 3:].reshape(24, -1)
        truth = np.repeat(np.arange(12), 3)
        for estimator in [
            KMeans(n_clusters=12, random_state=42, n_init=10),
            AgglomerativeClustering(
                n_clusters=None,
                distance_threshold=0.8,
                linkage="average",
                metric="cosine",
            ),
            HDBSCAN(min_cluster_size=2),
        ]:
            labels = estimator.fit_predict(train)
            print(
                type(estimator).__name__,
                len(set(labels) - {-1}),
                "ARI",
                round(adjusted_rand_score(truth, labels), 3),
            )
        for cutoff in (0.32, 0.48, 0.6):
            labels, _ = cluster(train, np.ones(36), cutoff)
            print(
                "dynamic",
                cutoff,
                len(set(labels)),
                round(adjusted_rand_score(truth, labels), 3),
            )
        results = []
        for a, b in combinations(range(12), 2):
            profile = train[(truth == a) | (truth == b)]
            target = {2 * a, 2 * a + 1, 2 * b, 2 * b + 1}
            scores = [pool @ profile.mean(axis=0)]
            for cutoff in (0.32, 0.48, 0.6):
                _, centers = cluster(profile, np.ones(6), cutoff)
                scores.append((pool @ centers.T).max(axis=1))
            results.append(
                [
                    len(target.intersection(np.argsort(-s, kind="stable")[:4])) / 4
                    for s in scores
                ]
            )
        print(
            "mean recall@4 single/dynamic .32/.48/.60",
            np.mean(results, axis=0).round(3),
        )


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
