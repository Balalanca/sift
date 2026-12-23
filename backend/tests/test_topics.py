from datetime import UTC, datetime, timedelta

from sift.topics import build_atlas, english

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def event(i, title, creator="", age=1):
    return (str(i), title, creator, (NOW - timedelta(days=age)).isoformat())


def test_music_uses_genre_then_supported_artist():
    rows = [
        event(1, "Jazz standards", "Trio One - Topic", 1),
        event(2, "A second tune", "Trio One - Topic", 2),
        event(3, "Jazz concert", "Quartet Two - Topic", 3),
        event(4, "A new song", "Quartet Two - Topic", 5),
        event(5, "Jazz session", "One Off - Topic", 4),
        event(6, "Jazz show", "Old Band - Topic", 48),
        event(7, "Jazz set", "Old Band - Topic", 50),
    ]
    (root,) = build_atlas(rows, NOW)
    assert root["label"] == "Jazz" and root["videos"] == 7
    assert {t["label"] for t in root["children"]} == {"Trio One", "Quartet Two"}
    assert all(t["videos"] == 2 for t in root["children"])


def test_no_artist_promoted_from_unrelated_cluster():
    rows = [event(i, "New track", "Some Artist - Topic", i) for i in range(10)]
    assert not build_atlas(rows, NOW)
    assert not build_atlas([event(1, "Chess openings", age=i) for i in range(12)], NOW)
    assert not build_atlas([event(i, "Chess openings") for i in range(15)], NOW)
    rows = [event(i, "Chess openings", age=i) for i in range(5)]
    (root,) = build_atlas(rows, NOW)
    assert root["label"] == "Chess" and root["children"][0]["label"] == "Openings"
    rows.extend(event(i, "The history of pottery", age=i) for i in range(10, 13))
    big, small = build_atlas(rows, NOW)
    assert big["support"] > small["support"]


def test_english_only():
    assert english("How to play the piano")
    assert not english("Como aprender a tocar el piano")
    assert not english("Cum facem o prajitura pentru copii")
    assert not english("How to play chess", "de")
    assert not english("Как играть в шахматы")


def test_guessed_english_label_on_all_caps():
    assert not english("IL VIAGGIO DI QUESTA NOTTE", "en")
    assert english("HOW TO THROW A CLAY POT", "en")
    assert not english("HOW TO THROW A CLAY POT", "fr")


def test_title_case_guest_credit_does_not_override_language():
    assert not english("IL VIAGGIO DI QUESTA NOTTE feat. IL CORO", "en")
    assert english("THIS IS THE NIGHT feat. THE CHOIR", "en")
