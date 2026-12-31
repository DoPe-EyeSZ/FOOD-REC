"""The numbers on the statistics page. Nothing here uses the database or Flask, so it is easy to test.

"rows" is a user's rating history from data_functions.fetch_rating_history, oldest first.
A result is None when there are too few ratings to say anything fair.
"Try" means the user was interested. It does not mean they went there.
"""
from collections import Counter

PRICE_LABELS = {5: "Free", 4: "$", 3: "$$", 2: "$$$", 1: "$$$$"}

MIN_RATINGS = 4         # Fewer than this is too few for a percentage
HIGH_RATING = 4.5
GEM_REVIEWS = (10, 500)     # Few enough to be little known (Google mostly returns places with thousands), but enough to trust


def percent(part, whole):
    return round(100 * part / whole)


def try_percent(rows):
    """How often these rows were a Try, or None if there are too few."""
    if len(rows) < MIN_RATINGS:
        return None
    return percent(sum(row["accepted"] for row in rows), len(rows))


def minutes(seconds):
    return max(1, round(seconds / 60))


def cuisine_name(cuisine):
    """thai_restaurant -> Thai. Google uses plain "restaurant" when it does not know the cuisine."""
    if cuisine == "restaurant":
        return "Unspecified"
    return cuisine.replace("_restaurant", "").replace("_", " ").title()


def known_cuisines(rows):
    return [row for row in rows if row["cuisine"] != "restaurant"]


def taste_facts(rows):
    """What the places they said Try to have in common."""
    tried = [row for row in rows if row["accepted"]]
    cuisines = [row["cuisine"] for row in known_cuisines(tried)]
    prices = [row["price_level"] for row in tried if row["price_level"]]    # 0 means Google did not know
    ratings = [row["rating"] for row in tried if row["rating"]]             # 0 means no ratings yet

    def most_common(values):
        return Counter(values).most_common(1)[0][0] if values else None

    return {
        "try_rate": percent(len(tried), len(rows)) if rows else None,
        "cuisine": cuisine_name(most_common(cuisines)) if cuisines else None,
        "price": PRICE_LABELS.get(most_common(prices)),
        "drive": minutes(sum(row["drive_time"] for row in tried) / len(tried)) if tried else None,
        "rating": round(sum(ratings) / len(ratings), 1) if ratings else None,
    }


def cuisine_charts(cuisine_rows, limit=6):
    """The three views of the cuisine chart. cuisine_rows is (user id, cuisine, shown, accepted).

    Each bar is (name, number, width). Counts are drawn relative to the longest bar.
    """
    def count_bars(counts):
        top = sorted((c for c in counts if c[1]), key=lambda c: c[1], reverse=True)[:limit]
        return [(name, number, percent(number, top[0][1])) for name, number in top]

    rates = [(cuisine_name(cuisine), percent(accepted, shown))
             for _, cuisine, shown, accepted in cuisine_rows if shown >= MIN_RATINGS]
    rates.sort(key=lambda r: r[1], reverse=True)

    return {
        "seen": count_bars([(cuisine_name(c), shown) for _, c, shown, _ in cuisine_rows]),
        "tried": count_bars([(cuisine_name(c), accepted) for _, c, _, accepted in cuisine_rows]),
        "rate": [(name, rate, rate) for name, rate in rates[:limit]],
    }


def price_pickiness(rows):
    """For each price, cheapest first: how many places they saw, and how often they said Try."""
    prices = []
    for level in (4, 3, 2, 1):
        seen = [row for row in rows if min(row["price_level"], 4) == level]     # Count free (5) as $ (4)
        if seen:
            prices.append({"label": PRICE_LABELS[level], "seen": len(seen), "try_rate": try_percent(seen)})
    return prices


def crowd_or_critic(rows):
    """How often they Pass on places that most people rate highly."""
    try_rate = try_percent([row for row in rows if row["rating"] >= HIGH_RATING])
    return None if try_rate is None else 100 - try_rate


def hidden_gem(rows):
    """The best-rated place they said Try to that few people have reviewed."""
    fewest, most = GEM_REVIEWS
    gems = [row for row in rows if row["accepted"] and row["rating"] >= HIGH_RATING
            and fewest <= row["rating_count"] <= most]
    return max(gems, key=lambda row: (row["rating"], -row["rating_count"])) if gems else None


def farthest_try(rows):
    tried = [row for row in rows if row["accepted"]]
    if not tried:
        return None
    place = max(tried, key=lambda row: row["drive_time"])
    return {"name": place["name"], "minutes": minutes(place["drive_time"])}


def said_vs_did(rows, liked):
    """Compares the cuisines picked on the setup form with real answers.

    "surprise" is a cuisine they did not pick but say Try to more often than their picks.
    """
    if not liked:       # Users from before the setup form
        return None

    rows = known_cuisines(rows)
    picked = try_percent([row for row in rows if row["cuisine"] in liked])
    others = [row for row in rows if row["cuisine"] not in liked]
    other = try_percent(others)
    if picked is None or other is None:
        return None

    surprise = None
    for cuisine in sorted({row["cuisine"] for row in others}):
        rate = try_percent([row for row in others if row["cuisine"] == cuisine])
        if rate is not None and rate > picked and (surprise is None or rate > surprise["rate"]):
            surprise = {"cuisine": cuisine_name(cuisine), "rate": rate}

    return {"picked": picked, "other": other, "surprise": surprise}


def first_impressions(rows):
    """Of the cuisines they have seen, how many got a Try the very first time."""
    first = {}
    for row in known_cuisines(rows):
        first.setdefault(row["cuisine"], row["accepted"])       # Oldest first, so later rows change nothing
    if len(first) < MIN_RATINGS:
        return None
    return {"tried": sum(first.values()), "cuisines": len(first)}


def vegetarian_share(rows, wants_vegetarian):
    """Only for users who asked for vegetarian options. Says nothing about anyone's diet."""
    if not wants_vegetarian or len(rows) < MIN_RATINGS:
        return None
    return percent(sum(row["vegan"] for row in rows), len(rows))


def all_stats(rows, cuisine_rows, preferences):
    """Everything the page shows. "preferences" is None for users from before the setup form."""
    preferences = preferences or {"liked": set(), "vegetarian": 0}
    return {
        "restaurants": len(rows),
        "cuisines": len(cuisine_rows),
        "taste": taste_facts(rows),
        "charts": cuisine_charts(cuisine_rows),
        "prices": price_pickiness(rows),
        "critic": crowd_or_critic(rows),
        "gem": hidden_gem(rows),
        "farthest": farthest_try(rows),
        "said": said_vs_did(rows, preferences["liked"]),
        "first": first_impressions(rows),
        "vegetarian": vegetarian_share(rows, preferences["vegetarian"]),
    }
