"""The math behind the statistics page. These tests need no database."""
from app import user_stats


def rating(accepted, cuisine="thai_restaurant", **details):
    return {"name": "Place", "cuisine": cuisine, "price_level": 3, "vegan": 0, "rating": 4.0,
            "rating_count": 500, "drive_time": 600, "accepted": accepted, **details}


def test_taste_facts_skip_passes_and_missing_details():
    rows = [rating(1, price_level=4),
            rating(1, "restaurant", price_level=0, rating=0, drive_time=1200),
            rating(0, "sushi_restaurant", price_level=1, rating=5.0, drive_time=6000)]

    assert user_stats.taste_facts(rows) == {"try_rate": 67, "cuisine": "Thai", "price": "$", "drive": 15, "rating": 4.0}


def test_cuisine_charts_sort_each_view_by_its_own_number():
    charts = user_stats.cuisine_charts([(1, "thai_restaurant", 10, 2), (1, "coffee_shop", 5, 4), (1, "restaurant", 3, 0)])

    assert charts["seen"] == [("Thai", 10, 100), ("Coffee Shop", 5, 50), ("Unspecified", 3, 30)]
    assert charts["tried"] == [("Coffee Shop", 4, 100), ("Thai", 2, 50)]
    assert charts["rate"] == [("Coffee Shop", 80, 80), ("Thai", 20, 20)]        # 3 ratings is too few


def test_price_pickiness_needs_enough_ratings_for_a_percentage():
    rows = [rating(1, price_level=4)] * 2 + [rating(0, price_level=5)] * 2 + [rating(1, price_level=2)] + [rating(1, price_level=0)]

    assert user_stats.price_pickiness(rows) == [{"label": "$", "seen": 4, "try_rate": 50},
                                                {"label": "$$$", "seen": 1, "try_rate": None}]


def test_hidden_gem_ignores_passes_and_famous_or_unproven_places():
    rows = [rating(1, name="Gem", rating=4.7, rating_count=500),
            rating(1, name="Famous", rating=4.9, rating_count=5000),
            rating(1, name="Unproven", rating=5.0, rating_count=2),
            rating(0, name="Passed", rating=4.9, rating_count=40)]

    assert user_stats.hidden_gem(rows)["name"] == "Gem"
    assert user_stats.hidden_gem(rows[1:]) is None


def test_farthest_only_counts_places_they_said_try_to():
    rows = [rating(1, name="Near"), rating(1, name="Far", drive_time=1680), rating(0, name="Too far", drive_time=9000)]

    assert user_stats.farthest_try(rows) == {"name": "Far", "minutes": 28}
    assert user_stats.farthest_try([rating(0)]) is None


def test_said_vs_did_finds_a_cuisine_they_like_more_than_their_picks():
    liked = {"italian_restaurant"}
    picks = [rating(1, "italian_restaurant"), rating(0, "italian_restaurant")] * 2
    korean = [rating(1, "korean_restaurant")] * 4

    assert user_stats.said_vs_did(picks + korean, liked) == {
        "picked": 50, "other": 100, "surprise": {"cuisine": "Korean", "rate": 100}}
    assert user_stats.said_vs_did(korean + picks, {"korean_restaurant"})["surprise"] is None
    assert user_stats.said_vs_did(picks + korean[:3], liked) is None        # Too few to compare
    assert user_stats.said_vs_did(picks + korean, set()) is None            # Never filled in the form


def test_first_impressions_only_count_the_first_rating_of_each_cuisine():
    rows = [rating(1, "thai_restaurant"), rating(0, "thai_restaurant"), rating(0, "cafe"), rating(1, "cafe"),
            rating(1, "diner"), rating(0, "bar"), rating(1, "restaurant")]

    assert user_stats.first_impressions(rows) == {"tried": 2, "cuisines": 4}
    assert user_stats.first_impressions(rows[:4]) is None


def test_crowd_or_critic_counts_passes_on_highly_rated_places():
    rows = [rating(0, rating=4.6)] * 3 + [rating(1, rating=4.5)] + [rating(0, rating=3.0)] * 5

    assert user_stats.crowd_or_critic(rows) == 75


def test_vegetarian_share_is_only_for_users_who_asked():
    rows = [rating(1, vegan=1), rating(0)] * 2

    assert user_stats.vegetarian_share(rows, 1) == 50
    assert user_stats.vegetarian_share(rows, 0) is None
