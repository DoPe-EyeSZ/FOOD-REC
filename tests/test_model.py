"""The training rules. These tests need no database."""
import pytest

from ML import ml_model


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

    def checked_score_model(model, scaler, hidden_rows, shares):
        hidden_cuisines = {row[4] for row in hidden_rows}
        rounds.append(hidden_cuisines & set(shares))
        return real_score_model(model, scaler, hidden_rows, shares)

    monkeypatch.setattr(ml_model, "score_model", checked_score_model)
    ml_model.cross_validate(rows)

    assert rounds == [set()] * 5        # Five rounds, and nothing leaked in any of them
