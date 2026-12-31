"""The whole app, used through its pages with a temporary database and a fake Google."""
import re

import psycopg2
import pytest
import requests

from api import api_function
from data import data_functions, user_data
from ML import ml_model
from app import create_app, limiter


def count(db, table):
    with db.cursor() as cursor:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        return cursor.fetchone()[0]


def add_ratings(db, answers):
    """Saves one rating by user 1 for each answer (1 is Try, 0 is Pass)."""
    with db.cursor() as cursor:
        cursor.execute("INSERT INTO restaurants VALUES ('old-place', 1, 1, 0, 3, 'thai_restaurant', 'Old Place')")
        cursor.execute("INSERT INTO cuisine_stats VALUES (1, 'thai_restaurant', %s, %s)", (len(answers), sum(answers)))
        for answer in answers:
            cursor.execute("INSERT INTO user_interactions (user_id, place_id, rating, rating_count, is_open, drive_time, accepted) "
                           "VALUES (1, 'old-place', 4.5, 100, 1, 600, %s)", (answer,))


def search(user, lat="34.0", lng="-118.0", max_distance="5"):
    # The token comes from the delete page because it has a form and never calls Google
    return user.post("/user_submission", token_page="/delete_user", lat=lat, lng=lng, max_distance=max_distance)


# ---------- Accounts ----------

def test_signup_then_logout_then_login(browser, db):
    assert browser.signup().location == "/user_submission"
    assert count(db, "users") == 1

    browser.post("/logout", token_page="/preferences")
    assert browser.get("/statistics").location == "/login"

    login = browser.post("/login", token_page="/login", username="ryan", password="password123")
    assert login.location == "/user_submission"


def test_wrong_password_does_not_log_in(user):
    user.post("/logout", token_page="/delete_user")

    user.post("/login", token_page="/login", username="ryan", password="wrong-password")

    assert user.get("/statistics").location == "/login"


@pytest.mark.parametrize("details", [
    {"username": ""},
    {"username": "x" * 31},
    {"password": "short"},
    {"password_check": "different123"},
])
def test_invalid_signup_is_rejected(browser, db, details):
    assert browser.signup(**details).status_code == 400
    assert count(db, "users") == 0


def test_deleting_an_account_removes_all_its_data(user, db):
    add_ratings(db, [1, 0])

    user.post("/delete_user", token_page="/delete_user", password="password123")

    assert count(db, "users") == 0
    assert count(db, "user_interactions") == 0
    assert count(db, "cuisine_stats") == 0
    assert count(db, "user_preferences") == 0


def test_failed_account_deletion_keeps_everything(user, db, monkeypatch):
    add_ratings(db, [1, 0])

    def broken_delete(connection, user_id):
        raise psycopg2.OperationalError("database problem")

    monkeypatch.setattr(user_data, "delete_user", broken_delete)       # The last of the four deletes
    response = user.post("/delete_user", token_page="/delete_user", password="password123")

    assert response.status_code == 500
    assert count(db, "users") == 1
    assert count(db, "user_interactions") == 2      # The earlier deletes were undone


def test_only_the_logout_button_logs_out(user):
    user.get("/logout")
    assert user.get("/statistics").status_code == 200       # Still logged in

    user.post("/logout", token_page="/delete_user")
    assert user.get("/statistics").location == "/login"


def test_home_page_sends_a_logged_in_user_to_the_app(user):
    assert user.get("/").location == "/user_submission"


def test_only_password_attempts_count_toward_the_delete_limit(user, monkeypatch):
    limiter.reset()
    monkeypatch.setattr(limiter, "enabled", True)

    def attempt():      # Opens the page, then submits a wrong password
        return user.post("/delete_user", token_page="/delete_user", password="wrong").status_code

    assert [attempt() for _ in range(6)] == [302] * 5 + [429]
    assert user.get("/delete_user").status_code == 200


def test_health_check_is_never_rate_limited(browser, monkeypatch):
    limiter.reset()
    monkeypatch.setattr(limiter, "enabled", True)

    # The default limit is 50 an hour, so 60 checks would fail without the exemption
    assert [browser.get("/healthz").status_code for _ in range(60)] == [200] * 60


def open_login(monkeypatch, trusted_proxies, forwarded_for):
    """Opens the login page once per X-Forwarded-For value, with rate limits on. Returns the status codes."""
    monkeypatch.setenv("TRUSTED_PROXIES", trusted_proxies)
    monkeypatch.setattr(limiter, "enabled", True)
    client = create_app().test_client()
    limiter.reset()
    return [client.get("/login", headers={"X-Forwarded-For": value}).status_code for value in forwarded_for]


def test_visitors_behind_the_proxy_have_separate_limits(monkeypatch):
    # The first visitor uses up the 10 a minute. The second is not affected
    visits = ["203.0.113.1"] * 11 + ["203.0.113.2"]
    assert open_login(monkeypatch, "1", visits) == [200] * 10 + [429, 200]


def test_faked_visitor_ip_does_not_avoid_the_limit(monkeypatch):
    # The visitor sends a new fake IP each time, and the proxy adds the real one at the end
    visits = [f"198.51.100.{n}, 203.0.113.1" for n in range(11)]
    assert open_login(monkeypatch, "1", visits) == [200] * 10 + [429]


def test_forwarded_ip_is_ignored_without_a_proxy(monkeypatch):
    visits = [f"198.51.100.{n}" for n in range(11)]
    assert open_login(monkeypatch, "", visits) == [200] * 10 + [429]


def test_statistics_page_explains_when_there_is_no_data(user, db):
    assert "No data yet" in user.get("/statistics").text

    add_ratings(db, [1, 0])
    page = user.get("/statistics").text
    assert "No data yet" not in page and "Restaurants Reviewed" in page


# ---------- Security ----------

def test_form_without_a_csrf_token_is_rejected(user, db):
    # What another website could send: the right password, but no token
    response = user.client.post("/delete_user", data={"password": "password123"})

    assert response.status_code == 400
    assert count(db, "users") == 1


@pytest.mark.parametrize("values", [
    {"lat": ""},
    {"lat": "91"},
    {"lng": "nan"},
    {"max_distance": "0"},
    {"max_distance": "31"},
    {"max_distance": "abc"},
])
def test_invalid_search_is_rejected_before_calling_google(user, google, values):
    assert search(user, **values).status_code == 400
    assert google.calls == []


def test_edited_restaurant_details_are_ignored(user, db, google):
    google.restaurants = 1
    search(user)

    user.post("/process_response", token_page="/show_restaurant",
              place_id="place-0", response="1", name="Hacked", rating="1", price_level="5")

    with db.cursor() as cursor:
        cursor.execute("SELECT name, price_level FROM restaurants")
        assert cursor.fetchall() == [("Restaurant 0", 3)]


def test_invalid_answer_is_not_saved(user, db):
    search(user)

    response = user.post("/process_response", token_page="/show_restaurant", place_id="place-0", response="2")

    assert response.status_code == 400
    assert count(db, "user_interactions") == 0


# ---------- Preferences form ----------

def submit_preferences(browser, **changes):
    answers = {"cuisines": ["thai", "mexican"], "price_level": "4", "vegetarian": "1", **changes}
    return browser.post("/preferences", token_page="/preferences", **answers)


def test_new_user_must_fill_in_the_form_first(new_user, google):
    assert new_user.get("/user_submission").location == "/preferences"
    assert new_user.get("/statistics").location == "/preferences"
    assert search(new_user).location == "/preferences"
    assert google.calls == []


def test_menu_links_are_hidden_until_the_form_is_done(new_user):
    page = new_user.get("/preferences").text
    assert "Statistics" not in page and "Fetch Suggestions" not in page

    assert submit_preferences(new_user).location == "/user_submission"

    page = new_user.get("/user_submission").text
    assert "Statistics" in page and "Fetch Suggestions" in page
    assert new_user.get("/statistics").status_code == 200


def test_preferences_are_saved_apart_from_ratings(new_user, db):
    submit_preferences(new_user)

    with db.cursor() as cursor:
        cursor.execute("SELECT user_id, cuisines, price_level, vegetarian FROM user_preferences")
        assert cursor.fetchall() == [(1, ["mexican", "thai"], 4, 1)]
    assert count(db, "user_interactions") == 0
    assert count(db, "cuisine_stats") == 0


@pytest.mark.parametrize("changes", [
    {"cuisines": []},
    {"cuisines": ["thai", "made-up"]},
    {"price_level": ""},
    {"price_level": "5"},
])
def test_invalid_preferences_are_rejected(new_user, db, changes):
    assert submit_preferences(new_user, **changes).status_code == 400
    assert count(db, "user_preferences") == 0


def test_existing_user_with_a_model_skips_the_form(new_user, db):
    add_ratings(db, [1, 0] * 10)
    connection = data_functions.get_connection("prod")
    ml_model.train_save_model(connection, 1, coldstart=False, prod_mode=True)
    connection.close()

    assert new_user.get("/user_submission").status_code == 200
    assert search(new_user).location == "/show_restaurant"


# ---------- Searching and rating ----------

def rate_all_suggestions(user):
    """Answers Try and Pass in turn until the summary page, and returns that page."""
    while True:
        with user.client.session_transaction() as session:
            index = session["index"]
            place_id = session["suggestions"][index][0]["id"]
        response = user.post("/process_response", token_page="/show_restaurant",
                             place_id=place_id, response=str(index % 2))
        if response.status_code != 302:
            return response


def test_model_takes_over_after_20_ratings(user, db):
    for ratings_so_far in (10, 20):
        assert user.get("/user_submission").status_code == 200
        assert count(db, "user_models") == 0
        assert search(user).location == "/show_restaurant"

        summary = rate_all_suggestions(user)
        assert summary.status_code == 200
        assert "chance you'd say Try" not in summary.text       # No prediction without a model
        assert count(db, "user_interactions") == ratings_so_far

    user.get("/user_submission")
    assert count(db, "user_models") == 1

    search(user)
    summary = rate_all_suggestions(user).text
    assert "chance you'd say Try" in summary
    assert "You said Try" in summary and "You said Pass" in summary


def test_training_and_suggestions_both_use_the_form(user, db, monkeypatch):
    add_ratings(db, [1, 0] * 10)
    used = []
    real_find_frequency = api_function.find_frequency

    def recorded(connection, user_id, liked=None):
        used.append(liked)
        return real_find_frequency(connection, user_id, liked)

    monkeypatch.setattr(api_function, "find_frequency", recorded)
    user.get("/user_submission")        # Trains
    search(user)                        # Suggests

    assert used == [{"thai_restaurant"}, {"thai_restaurant"}]


def test_liked_cuisine_ranks_first_without_a_model(user, db, google, monkeypatch):
    # 5 Thai places at the end of Google's list, behind 15 Italian ones
    data = google.data()
    for place in data["places"][:15]:
        place["primaryType"] = "italian_restaurant"
    monkeypatch.setattr(google, "data", lambda: data)

    search(user)

    with user.client.session_transaction() as session:
        cuisines = [restaurant["cuisine"] for restaurant, probability in session["suggestions"]]
    assert cuisines.count("thai_restaurant") == 5

def test_google_failure_shows_a_helpful_page(user, google):
    google.error = requests.Timeout("too slow")

    response = search(user)

    assert response.status_code == 502
    assert "get restaurants right now" in response.text


def test_area_with_no_restaurants_suggests_a_larger_distance(user, google):
    google.restaurants = 0

    assert "Try a larger distance" in search(user).text


def test_same_answer_every_time_does_not_break_training(user, db):
    add_ratings(db, [1] * 20)

    response = user.get("/user_submission")

    assert response.status_code == 200
    assert "almost all the same" in response.text
    assert count(db, "user_models") == 0


def test_cards_show_the_address_and_vegetarian_label(user, google):
    google.restaurants = 1
    search(user)

    card = user.get("/show_restaurant").text
    summary = rate_all_suggestions(user).text

    for page in (card, summary):
        assert "0 Main St, Alhambra, CA" in page
        assert "Vegetarian options available" in page


def test_card_shows_progress_and_status(user, google):
    google.restaurants = 3
    search(user)

    first = user.get("/show_restaurant").text
    assert "1 of 3" in first
    assert "Hours unknown" in first     # The fake Google sends no opening hours
    assert "Currently Closed" not in first
    assert "10 min" in first

    with user.client.session_transaction() as session:
        place_id = session["suggestions"][0][0]["id"]
    user.post("/process_response", token_page="/show_restaurant", place_id=place_id, response="1")
    assert "2 of 3" in user.get("/show_restaurant").text


def test_summary_does_not_call_unknown_hours_closed(user, google):
    google.restaurants = 1
    search(user)

    summary = rate_all_suggestions(user).text

    assert "Hours unknown" in summary
    assert "Currently closed" not in summary


def test_card_handles_a_missing_rating_and_price(user, google):
    google.restaurants = 1
    search(user)
    with user.client.session_transaction() as session:
        suggestions = session["suggestions"]
        suggestions[0][0].update(rating=0, rating_count=0, price_level=0)
        session["suggestions"] = suggestions

    card = user.get("/show_restaurant").text
    assert "No ratings yet" in card
    assert "Price unknown" in card


def test_statistics_page_shows_taste_facts(user, db):
    add_ratings(db, [1, 1, 1, 0])

    page = user.get("/statistics").text

    assert "75%" in page
    assert "<strong>Thai</strong> Most tried cuisine" in page
    assert "<strong>$$</strong> Usual price" in page
    assert "<strong>10 min</strong> Average drive" in page


def test_statistics_page_works_when_every_answer_is_pass(user, db):
    add_ratings(db, [0, 0])

    page = user.get("/statistics")

    assert page.status_code == 200
    assert "<strong>–</strong> Most tried cuisine" in page.text
    assert "Keep rating" in page.text       # Only 2 ratings, so no acceptance rate yet


def test_statistics_page_shows_the_chart_and_fun_facts(user, db):
    add_ratings(db, [1, 1, 1, 0])       # 10 minutes away, 4.5 stars, 100 reviews

    page = user.get("/statistics").text

    assert "<strong>Old Place</strong>, which only has <strong>100 reviews</strong>" in page
    assert "<strong>10 min</strong> for Old Place" in page
    assert "You said Try to <strong>75%</strong> of places rated 4.5" in page
    assert "Your longest streak is <strong>3</strong>" in page
    assert "<strong>Old Place</strong>, with 100 reviews" in page
    assert "(4 seen)" in page
    assert page.count("(0 seen)") == 3          # All four prices are always listed
    assert "Vegetarian options" not in page     # This user did not ask for them


def test_each_address_stays_with_its_own_restaurant(user, google):
    google.restaurants = 5
    search(user)

    summary = rate_all_suggestions(user).text

    # On the summary, each name must come right before its own address
    found = re.findall(r"Restaurant (\d+)</h2>\s*<p class=\"restaurant-address\">(\d+) Main St", summary)
    assert len(found) == 5
    assert all(name == address for name, address in found)


def test_summary_works_with_fewer_than_ten_restaurants(user, google):
    google.restaurants = 1
    search(user)

    response = user.post("/process_response", token_page="/show_restaurant", place_id="place-0", response="1")

    assert response.status_code == 200
    assert "Restaurant 0" in response.text
