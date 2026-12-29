"""The training rules. These tests need no database."""
import pytest

from api import api_function
from ML import ml_model, reccomendation


def rating(accepted, cuisine="thai_restaurant"):
    # dine in, takeout, vegan, price, cuisine, rating, rating count, open, drive time, accepted
    return (1, 1, 0, 3, cuisine, 4.5, 100, 1, 600, accepted)


@pytest.mark.parametrize("tries, passes, expected", [
    (30, 0, False),     # Same answer every time
    (29, 1, False),     # Only one Pass
    (4, 5, False),      # Only nine ratings
    (2, 8, True),       # Just enough
])
def test_can_train_needs_enough_of_both_answers(tries, passes, expected):
    rows = [rating(1)] * tries + [rating(0)] * passes

    assert ml_model.can_train(rows) is expected


def test_accuracy_is_measured_without_a_data_leak(monkeypatch):
    # Every rating has its own cuisine. If the cuisine of a hidden rating shows up in
    # the acceptance shares, then the hidden answer was used to calculate them.
    rows = [rating(accepted=n % 2, cuisine=f"cuisine-{n}") for n in range(20)]
    real_score_model = ml_model.score_model
    rounds = []

    def checked_score_model(model, scaler, hidden_rows, shares, liked):
        hidden_cuisines = {row[4] for row in hidden_rows}
        rounds.append(hidden_cuisines & set(shares))
        return real_score_model(model, scaler, hidden_rows, shares, liked)

    monkeypatch.setattr(ml_model, "score_model", checked_score_model)
    ml_model.cross_validate(rows)

    assert rounds == [set()] * 5        # Five rounds, and nothing leaked in any of them


# ---------- Setup form answers ----------

LIKED = {"thai_restaurant"}


@pytest.mark.parametrize("cuisine, shown, accepted, expected", [
    ("thai_restaurant", 0, 0, 1.0),         # Selected: starts with 2 Try
    ("italian_restaurant", 0, 0, 0.5),      # Not selected: starts with 1 Try and 1 Pass
    ("thai_restaurant", 4, 1, 0.5),         # (2 + 1) out of (2 + 4)
    ("thai_restaurant", 20, 2, 4 / 22),     # Real ratings outweigh the form
])
def test_try_rate_starts_from_the_form(cuisine, shown, accepted, expected):
    assert api_function.try_rate(cuisine, shown, accepted, LIKED) == expected


def test_try_rate_without_form_answers_uses_only_real_ratings():
    assert api_function.try_rate("thai_restaurant", 4, 1, None) == 0.25
    assert api_function.try_rate("thai_restaurant", 0, 0, None) == 0


def test_model_input_uses_the_starting_value_for_an_unrated_cuisine():
    features, _ = api_function.insert_frequency([rating(1), rating(1, "italian_restaurant")], {}, LIKED)

    assert [row[4] for row in features] == [1.0, 0.5]


def test_preference_score_uses_cuisine_price_and_vegetarian():
    preferences = {"liked": LIKED, "price_level": 4, "vegetarian": 1}

    def score(cuisine_rate=0.5, price_level=1, vegan=0):
        return reccomendation.preference_score({"price_level": price_level, "vegan": vegan}, cuisine_rate, preferences)

    assert score(cuisine_rate=1.0) > score()
    assert score(price_level=4) > score(price_level=3) > score(price_level=1)
    assert score(vegan=1) > score()
    assert score(price_level=4) > score(price_level=0) > score(price_level=1)       # 0 means unknown


def test_best_five_matches_are_always_suggested():
    picked = reccomendation.pick_suggestions(list(range(20)))

    assert len(picked) == len(set(picked)) == 10
    assert {0, 1, 2, 3, 4} <= set(picked)
