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


def test_price_pickiness_always_shows_all_four_prices():
    rows = [rating(1, price_level=4)] * 2 + [rating(0, price_level=5)] + [rating(1, price_level=2)] + [rating(1, price_level=0)]

    assert user_stats.price_pickiness(rows) == [{"label": "$", "seen": 3, "try_rate": 67},
                                                {"label": "$$", "seen": 0, "try_rate": None},
                                                {"label": "$$$", "seen": 1, "try_rate": 100},
                                                {"label": "$$$$", "seen": 0, "try_rate": None}]
    assert user_stats.unpriced(rows) == 1       # So the counts add up to every rating


def test_risk_taker_is_the_least_reviewed_place_they_said_try_to():
    rows = [rating(1, name="Risk", rating=3.1, rating_count=12),
            rating(1, name="Safer", rating=4.9, rating_count=500),
            rating(1, name="Famous", rating_count=501),
            rating(1, name="No count", rating_count=0),
            rating(0, name="Passed", rating_count=2)]

    assert user_stats.risk_taker(rows)["name"] == "Risk"
    assert user_stats.risk_taker(rows[1:])["name"] == "Safer"
    assert user_stats.risk_taker(rows[2:]) is None


def test_farthest_only_counts_places_they_said_try_to():
    rows = [rating(1, name="Near"), rating(1, name="Far", drive_time=1680), rating(0, name="Too far", drive_time=9000)]

    assert user_stats.farthest_try(rows) == {"name": "Far", "minutes": 28}
    assert user_stats.farthest_try([rating(0)]) is None


def test_longest_streak_restarts_after_a_pass():
    rows = [rating(1)] * 3 + [rating(0)] + [rating(1)] * 4 + [rating(0)] + [rating(1)]

    assert user_stats.longest_streak(rows) == 4
    assert user_stats.longest_streak(rows[-3:]) is None     # Too short to mention


def test_big_name_is_the_most_reviewed_place_they_said_try_to():
    rows = [rating(1, name="Small", rating_count=40), rating(1, name="Big", rating_count=12000),
            rating(0, name="Passed", rating_count=90000)]

    assert user_stats.big_name(rows)["name"] == "Big"
    assert user_stats.big_name(rows[2:]) is None


def test_first_impressions_only_count_the_first_rating_of_each_cuisine():
    rows = [rating(1, "thai_restaurant"), rating(0, "thai_restaurant"), rating(0, "cafe"), rating(1, "cafe"),
            rating(1, "diner"), rating(0, "bar"), rating(1, "restaurant")]

    assert user_stats.first_impressions(rows) == 50
    assert user_stats.first_impressions(rows[:4]) is None


def test_crowd_or_critic_counts_trys_at_highly_rated_places():
    rows = [rating(0, rating=4.6)] * 3 + [rating(1, rating=4.5)] + [rating(0, rating=3.0)] * 5

    assert user_stats.crowd_or_critic(rows) == 25


def test_vegetarian_share_is_only_for_users_who_asked():
    rows = [rating(1, vegan=1), rating(0)] * 2

    assert user_stats.vegetarian_share(rows, 1) == 50
    assert user_stats.vegetarian_share(rows, 0) is None
