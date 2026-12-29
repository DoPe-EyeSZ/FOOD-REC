"""The whole app, used through its pages with a temporary database and a fake Google."""
import psycopg2
import pytest
import requests

from data import user_data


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

    browser.get("/logout")
    assert browser.get("/statistics").location == "/login"

    login = browser.post("/login", token_page="/login", username="ryan", password="password123")
    assert login.location == "/user_submission"
    assert browser.get("/statistics").status_code == 200


def test_wrong_password_does_not_log_in(user):
    user.get("/logout")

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


def test_failed_account_deletion_keeps_everything(user, db, monkeypatch):
    add_ratings(db, [1, 0])

    def broken_delete(connection, user_id):
        raise psycopg2.OperationalError("database problem")

    monkeypatch.setattr(user_data, "delete_user", broken_delete)       # The last of the four deletes
    response = user.post("/delete_user", token_page="/delete_user", password="password123")

    assert response.status_code == 500
    assert count(db, "users") == 1
    assert count(db, "user_interactions") == 2      # The earlier deletes were undone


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


# ---------- Searching and rating ----------

def test_google_failure_shows_a_helpful_page(user, google):
    google.error = requests.Timeout("too slow")

    response = search(user)

    assert response.status_code == 502
    assert "get restaurants from Google right now" in response.text


def test_area_with_no_restaurants_suggests_a_larger_distance(user, google):
    google.restaurants = 0

    assert "Try a larger distance" in search(user).text


def test_new_user_can_finish_cold_start_with_few_restaurants(user, db, google):
    google.restaurants = 4      # Four for each of the three cities, so 12 instead of 30
    assert user.get("/user_submission").location == "/show_restaurant"

    for number in range(12):
        with user.client.session_transaction() as session:
            place_id = session["suggestions"][session["index"]]["id"]
        response = user.post("/process_response", token_page="/show_restaurant",
                             place_id=place_id, response=str(number % 2))

    assert response.location == "/user_submission"
    assert count(db, "user_interactions") == 12
    assert count(db, "user_models") == 1        # The model was trained and saved


def test_same_answer_every_time_does_not_break_training(user, db):
    add_ratings(db, [1] * 30)

    response = user.get("/user_submission")

    assert response.status_code == 200
    assert "almost all the same" in response.text
    assert count(db, "user_models") == 0


def test_summary_works_with_fewer_than_ten_restaurants(user, google):
    google.restaurants = 1
    search(user)

    response = user.post("/process_response", token_page="/show_restaurant", place_id="place-0", response="1")

    assert response.status_code == 200
    assert "Restaurant 0" in response.text
