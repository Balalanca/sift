"""English title screening and evidence for the public-facing Atlas.

Latent clusters are useful for retrieval, but do not establish topic names.
"""

import re
import sqlite3
from collections import Counter, defaultdict
from datetime import datetime
from functools import lru_cache
from hashlib import sha256

# Subtopics must occur within an observation matching their parent. No single
# artist, uploader or unconstrained TF-IDF keyword can become a root.
MUSIC = {
    "Rock": "rock music|classic rock|rock band|rock concert|hard rock|indie rock|alternative rock|southern rock|rock anthem|punk rock",
    "Hip-hop": "hip hop|rap music|rapper|freestyle rap|rap battle|hiphop",
    "Jazz": "jazz|bebop|swing jazz",
    "Classical": "classical music|symphony|quartet|concerto|sonata|philharmonic|orchestra",
    "Electronic": "techno|drum and bass|dubstep|edm|house music|synthwave|trance music",
    "Metal": "heavy metal|death metal|metalcore|black metal|thrash metal|metal band",
    "Pop": "pop music|indie pop|synth pop|pop songs|k pop|dream pop",
    "Country": "country music|country songs|country singer|bluegrass",
    "Blues": "blues music|blues guitar|delta blues",
    "Soul and R&B": "r&b|soul music|neo soul",
    "Folk": "folk music|folk songs|folk singer",
    "Reggae": "reggae|dancehall",
}
SUBJECTS = {
    "Chess": (
        "chess|checkmate|grandmaster|chessboard|chess960|sicilian defense|queen s gambit",
        {
            "Openings": "opening|openings|gambit|defense|defence|sicilian",
            "Endgames": "endgame|endgames",
            "Tactics": "puzzle|puzzles|tactics|checkmate|sacrifice|brilliant",
            "Blitz": "blitz|bullet|speed chess",
            "Tournaments": "tournament|championship|champion|finals",
        },
    ),
    "Martial arts": (
        "martial arts|mma|ufc|jiu jitsu|karate|taekwondo|kickboxing|muay thai|judo|boxing|bjj",
        {
            "MMA": "mma|ufc",
            "Grappling": "grappling|wrestling|jiu jitsu|judo|bjj",
            "Striking": "boxing|kickboxing|muay thai|karate|taekwondo",
        },
    ),
    "Football": (
        "soccer|football|premier league|champions league|fifa|uefa",
        {
            "Highlights": "goals|highlights",
            "Tactics": "tactics|analysis",
            "League play": "league",
        },
    ),
    "Basketball": ("basketball|nba|wnba", {}),
    "Strength training": (
        "workout|weightlifting|bodybuilding|calisthenics|bench press|deadlift|pull ups|push ups",
        {
            "Bodyweight": "calisthenics|pull ups|push ups",
            "Lifting": "bench press|deadlift|weightlifting",
        },
    ),
    "Strategy games": (
        "strategy game|strategy games|tower defense|real time strategy|turn based|clash royale|clash of clans|civilization vi|starcraft|age of empires",
        {
            "Tower defense": "tower defense",
            "Clash Royale": "clash royale",
            "Clash of Clans": "clash of clans",
            "StarCraft": "starcraft",
            "Age of Empires": "age of empires",
        },
    ),
    "Minecraft": (
        "minecraft|redstone",
        {
            "Survival": "survival|hardcore",
            "Building": "building|builds|house",
            "Redstone": "redstone",
        },
    ),
    "Shooters": (
        "counter strike|cs2|valorant|overwatch|fortnite|call of duty|apex legends",
        {
            "Counter-Strike": "cs2|counter strike",
            "Valorant": "valorant",
            "Fortnite": "fortnite",
            "Overwatch": "overwatch",
        },
    ),
    "Role-playing games": (
        "rpg|mmorpg|mmo|elden ring|world of warcraft|skyrim|baldur s gate",
        {
            "Online worlds": "mmorpg|mmo|world of warcraft",
            "Elden Ring": "elden ring",
            "Skyrim": "skyrim",
        },
    ),
    "Game design": (
        "game design|game dev|gamedev|game development|unity engine|unreal engine|godot",
        {},
    ),
    "Speedrunning": ("speedrun|speedrunning|speedruns", {}),
    "Programming": (
        "programming|developer|python|javascript|typescript|coding|software engineering|web development|rust programming|linux",
        {
            "Python": "python",
            "Web development": "javascript|typescript|web development",
            "Linux": "linux",
        },
    ),
    "Machine learning": (
        "machine learning|neural network|artificial intelligence|llm|chatgpt|deep learning|large language model",
        {
            "Language models": "llm|chatgpt|language model",
            "Neural networks": "neural networks|neural network|deep learning",
        },
    ),
    "Computers": (
        "computer|pc build|laptop|gpu|cpu|graphics card|processor",
        {"Graphics": "gpu|graphics card", "Laptops": "laptop", "PC builds": "pc build"},
    ),
    "Astronomy": (
        "astronomy|black hole|galaxy|telescope|planet|solar system|universe|nasa|spacecraft|spacex",
        {},
    ),
    "Weather": (
        "weather|tornado|hurricane|thunderstorm|storm chasing|weather forecast",
        {
            "Storms": "tornado|hurricane|thunderstorm|storm chasing",
            "Forecasting": "forecast|forecasting",
        },
    ),
    "Marine life": (
        "coral|ocean|reef|shark|whales|deep sea|marine biology",
        {"Coral reefs": "reef|coral", "Diving": "diving|scuba"},
    ),
    "Physics": ("quantum|physics|relativity|thermodynamics|particle accelerator", {}),
    "Mathematics": (
        "mathematics|math|maths|geometry|calculus|algebra|probability|trigonometry",
        {},
    ),
    "History": (
        "medieval|ancient|world war|roman empire|wwii|ww2|cold war|historian",
        {
            "Ancient history": "ancient|roman empire",
            "World wars": "world war|wwii|ww2",
            "Medieval": "medieval",
        },
    ),
    "Geography": ("geography|geopolitics|borders|maps|countries|continents", {}),
    "Psychology": (
        "psychology|psychologist|neuroscience|cognitive science|human behavior|mental health",
        {},
    ),
    "Film and TV": (
        "cinema|film review|movie|movies|film analysis|filmmaking|tv show|season finale|movie trailer|netflix|screenwriting|film making",
        {
            "Film analysis": "film analysis|review|explained",
            "Filmmaking": "filmmaking|screenwriting|cinematography",
            "TV series": "tv show|season finale|netflix",
        },
    ),
    "Comedy": (
        "stand up comedy|standup|comedian|comedy|sketch comedy|sitcom|parody|improv",
        {"Stand-up": "stand up|standup|comedian", "Sketches": "sketch|parody|improv"},
    ),
    "Animation": (
        "animated|animation|anime|manga|cartoon",
        {"Anime": "anime|manga", "Cartoons": "cartoon"},
    ),
    "Cooking": (
        "recipe|recipes|cooking|baking|sourdough|barbecue|chef|homemade|pasta",
        {
            "Baking": "baking|bread|sourdough",
            "Barbecue": "barbecue|grill",
            "Pasta": "pasta",
        },
    ),
    "Pottery": (
        "pottery|ceramic|ceramics|clay|glazing",
        {"Glazing": "glazing|glaze", "Throwing": "wheel|throwing"},
    ),
    "Guitar": (
        "guitar|guitarist|guitar solo|guitar chords",
        {"Lessons": "lessons|tutorial|how to", "Solos": "solo|solos"},
    ),
    "Piano": ("piano|pianist", {}),
    "Music production": (
        "music production|ableton|fl studio|beatmaking|mixing vocals|recording studio",
        {},
    ),
    "Photography": ("photography|photographer|camera lens|photoshoot", {}),
    "Cars": (
        "cars|car review|supercar|automotive|engine swap|car restoration|car repair",
        {},
    ),
    "Motorsport": ("formula 1|formula one|f1|motogp|nascar|rally racing", {}),
    "Aviation": ("aviation|aircraft|airplane|airliner|fighter jet|boeing|airbus", {}),
    "Personal finance": (
        "investing|stock market|personal finance|budgeting|financial independence|index funds",
        {},
    ),
    "Drawing": ("drawing|sketchbook|watercolor|portrait painting|digital painting", {}),
    "Outdoor skills": ("camping|survival shelter|bushcraft|hiking|backpacking", {}),
}


def normalized(text: str) -> str:
    return re.sub(r"[^a-z0-9&]+", " ", text.lower()).strip()


def pattern(terms: str) -> re.Pattern[str]:
    return re.compile(r"\b(?:" + terms + r")\b")


ROOTS = {name: pattern(terms) for name, terms in MUSIC.items()}
ROOTS.update({name: pattern(terms) for name, (terms, _) in SUBJECTS.items()})


LANGUAGES = (
    r"hindi|urdu|tamil|telugu|bengali|marathi|malayalam|kannada|punjabi|arabic|"
    r"french|spanish|italian|german|russian|portuguese|japanese|korean|mandarin|"
    r"indonesian|vietnamese|thai|polish|turkish|romanian|dutch|greek|tagalog"
)
AUDIO_LABEL = re.compile(
    rf"\b(?:in (?:{LANGUAGES})(?:\s*[-–—|:()\[\]#]|\s*$)|(?:{LANGUAGES}) (?:dub(?:bed)?|audio|voiceover|narration)\b)",
    re.I,
)
QUOTED_WORK = re.compile(r"""\s[-–—]\s*["“]([^"”]{4,120})["”]\s*$""")


@lru_cache(maxsize=32768)
def ambiguous_audio(title: str) -> bool:
    # Feed-level English labels can refer to the surrounding series.
    if AUDIO_LABEL.search(title):
        return True
    if '"' in title or "“" in title:
        match = QUOTED_WORK.search(title)
        if match:
            work = match[1]
            if len(work.split()) >= 3:
                return True
    return False


@lru_cache(maxsize=16384)
def recheck_case(title: str) -> bool:
    # Feed imports can carry a guessed English label. All-caps text hides
    # language cues from langid, so check it again in normal case.
    return (
        re.sub(r"\b(?:feat|ft|featuring)\b", "", title, flags=re.I).isupper()
        and len(title.split()) >= 4
        and not re.search(
            r"\b(THE|WITH|THIS|HOW|WHY|WHAT|YOUR|REACTION|OFFICIAL)\b", title
        )
    )


@lru_cache(maxsize=16384)
def english(title: str, language: str = "") -> bool:
    if language and language.lower().replace("_", "-").split("-")[0] != "en":
        return False
    if ambiguous_audio(title):
        if AUDIO_LABEL.search(title):
            return False
        work = QUOTED_WORK.search(title)
        if work and not english(work[1]):
            return False
    if recheck_case(title):
        return english(title.lower())
    if language and language.lower().startswith("en"):
        return True
    if any(len(part) > 35 and "_" in part for part in title.split()):
        return False
    import langid

    clean = re.sub(r"https?://\S+|#\S+", " ", title)
    if not re.search("[a-zA-Z]", clean) or re.search(r"[^\W\d_a-zA-ZÀ-ÿ]", clean):
        return False
    words = normalized(clean).split()
    if not words or set(words).intersection(
        "el los las para una que como con por del este pentru din sau despre cum sunt der und das les une avec des sur pour".split()
    ):
        return False
    if len(words) <= 6 and set(words).intersection(
        "glazing ceramic ceramics clay lesson lessons quartet classical pottery reef wheel chess guitar cooking minecraft how why the".split()
    ):
        return True
    return bool(langid.classify(clean)[0] == "en")


def english_titles(db: sqlite3.Connection, titles: list[str]) -> set[str]:
    """Invalidate only the ambiguous titles affected by the new screen."""
    indexed = {
        sha256(
            (("en-v4:" if ambiguous_audio(t) else "en-v3:") + t).encode()
        ).digest(): t
        for t in set(titles)
        if t
    }
    keys = list(indexed)
    labels: dict[bytes, int] = {}
    for start in range(0, len(keys), 400):
        chunk = keys[start : start + 400]
        labels.update(
            db.execute(
                "SELECT digest,accepted FROM title_language WHERE digest IN ("
                + ",".join("?" * len(chunk))
                + ")",
                chunk,
            )
        )
    missing = [(k, int(english(indexed[k]))) for k in keys if k not in labels]
    if missing:
        db.executemany("INSERT OR REPLACE INTO title_language VALUES(?,?)", missing)
        labels.update(missing)
    return {indexed[k] for k, v in labels.items() if v == 1}


def build_atlas(rows: list[tuple[str, str, str, str]], now: datetime) -> list[dict]:
    # Each title contributes to at most one root. Duplicate plays do not
    # satisfy the distinct-video requirement, even on different dates.
    groups: dict[str, list] = defaultdict(list)
    artists: dict[str, set[str]] = defaultdict(set)
    tracks = []
    for vid, title, creator, stamp in rows:
        text = normalized(title)
        root = next((k for k, p in ROOTS.items() if p.search(text)), None)
        artist = re.sub(r"\s*-\s*Topic$", "", creator, flags=re.I).strip()
        # Credit only a dedicated music channel or a title attributed to that channel.
        if not (
            creator.lower().endswith(" - topic")
            or (
                artist
                and text.startswith(normalized(artist) + " ")
                and re.search(r"\s[-–—]\s", title)
            )
        ):
            artist = ""
        if root in MUSIC and artist:
            artists[artist.casefold()].add(root)
        tracks.append((vid, text, stamp, artist, root, creator.strip()))
    for vid, text, stamp, artist, root, channel in tracks:
        genres = artists.get(artist.casefold(), set())
        if not root and artist and len(genres) == 1:
            root = next(iter(genres))
        if not root:
            continue
        sub = (
            artist
            if root in MUSIC
            else next(
                (
                    label
                    for label, terms in SUBJECTS[root][1].items()
                    if pattern(terms).search(text)
                ),
                "",
            )
        )
        if (
            root not in MUSIC
            and not sub
            and channel
            and len(channel) <= 36
            and not re.search(r"[_@]|https?://", channel)
        ):
            sub = channel
        groups[root].append((vid, stamp, sub))
    result = []

    def node(label: str, items: list, leaf: bool) -> dict | None:
        dates = {s[:10] for _, s, _ in items}
        ids = {v for v, _, _ in items}
        if len(ids) < (2 if leaf else 3) or len(dates) < 2:
            return None
        lasts: dict[str, str] = {}
        for v, s, _ in items:
            lasts[v] = max(s, lasts.get(v, ""))
        ages = [max(0, (now - datetime.fromisoformat(s)).days) for s in lasts.values()]
        if leaf and (
            sum(a <= 30 for a in ages) < 2
            or len(
                {
                    s[:10]
                    for _, s, _ in items
                    if (now - datetime.fromisoformat(s)).days <= 30
                }
            )
            < 2
        ):
            return None
        return dict(
            label=label,
            support=len(items),
            videos=len(ids),
            days=len(dates),
            lastDays=min(ages),
            strength=sum(2 ** (-a / 45) for a in ages),
            months=dict(sorted(Counter(s[:7] for _, s, _ in items).items())),
            state="Dormant"
            if min(ages) > 90
            else "Fading"
            if min(ages) > 30
            else "Emerging"
            if sum(a <= 14 for a in ages) > len(ages) / 2
            else "Established",
            links=[],
            children=[],
        )

    for name, items in groups.items():
        parent = node(name, items, False)
        if not parent:
            continue
        buckets: dict[str, list] = defaultdict(list)
        for record in items:
            if record[2] and normalized(record[2]) != normalized(name):
                buckets[record[2].casefold()].append(record)
        for subset in buckets.values():
            child = node(subset[0][2], subset, True)
            if child:
                parent["children"].append(child)
        parent["children"].sort(key=lambda c: -c["strength"])
        result.append(parent)
    return sorted(result, key=lambda c: -c["strength"])
