"""Shared setup. pytest loads this file automatically before any test.

A fixture is a function that prepares something a test needs. A test asks for
one by using its name as a parameter, such as `def test_login(client):`.
"""
import os
import re

from dotenv import load_dotenv

TEST_DATABASE = "food_rec_pytest"

# These must be set before importing the app, because config.py reads them on import.
# load_dotenv never replaces a value that is already set, so .env cannot undo them.
os.environ["DATABASE_URL"] = ""
os.environ["POSTGRES_DB_TEST"] = TEST_DATABASE
os.environ["POSTGRES_DB_PROD"] = TEST_DATABASE
os.environ["SECRET_KEY"] = "only-for-tests"
os.environ["GOOGLE_API_KEY"] = "not-a-real-key"
load_dotenv()       # Host, user and password come from .env, or from the workflow in GitHub Actions

import psycopg2
import pytest

from api import api_function
from app import create_app, limiter
from data import (cuisine_data, data_functions, interact_data, preference_data,
                  restaurant_data, user_data, user_model_data)


# ---------- Database ----------

def run_on_server(*commands):
    """Creating or dropping a database has to be done from another database."""
    connection = psycopg2.connect(host=os.environ["POSTGRES_HOST"], user=os.environ["POSTGRES_USER"],
                                  password=os.environ["POSTGRES_PASSWORD"], database="postgres")
    connection.autocommit = True
    with connection.cursor() as cursor:
        for command in commands:
            cursor.execute(command)
    connection.close()


@pytest.fixture(scope="session")
def database():
    """Creates an empty database once per run, and deletes it at the end."""
    drop = f"DROP DATABASE IF EXISTS {TEST_DATABASE} WITH (FORCE)"
    run_on_server(drop, f"CREATE DATABASE {TEST_DATABASE}")

    connection = data_functions.get_connection("prod")
    user_data.create_user_table(connection)
    restaurant_data.create_restaurant_table(connection)
    interact_data.create_interact_table(connection)
    cuisine_data.create_cuisine_table(connection)
    user_model_data.create_user_models_table(connection)
    preference_data.create_preferences_table(connection)
    connection.commit()
    connection.close()

    yield       # The tests run here

    run_on_server(drop)


@pytest.fixture
def db(database):
    """A connection to the temporary database, emptied so tests cannot affect each other."""
    connection = data_functions.get_connection("prod")
    connection.autocommit = True        # Always see what the app has just saved
    with connection.cursor() as cursor:
        cursor.execute("TRUNCATE users, restaurants, user_interactions, cuisine_stats, user_models, user_preferences "
                       "RESTART IDENTITY")
    yield connection
    connection.close()


# ---------- Fake Google ----------

class FakeResponse:
    def __init__(self, status_code, data):
        self.status_code = status_code
        self.data = data
        self.text = str(data)

    def json(self):
        return self.data


class FakeGoogle:
    """Stands in for Google. Tests change these values to choose what "Google" does."""

    def __init__(self):
        self.restaurants = 20       # How many restaurants to return
        self.cuisine = "thai_restaurant"
        self.status_code = 200
        self.error = None           # An exception to raise, such as a timeout
        self.calls = []             # The options of every request the app made

    def post(self, url, **options):
        self.calls.append(options)
        if self.error:
            raise self.error
        return FakeResponse(self.status_code, self.data())

    def data(self):
        if self.restaurants == 0:
            return {}               # Google leaves out "places" when nothing matches

        places = [{"id": f"place-{n}",
                   "displayName": {"text": f"Restaurant {n}"},
                   "formattedAddress": f"{n} Main St, Alhambra, CA",
                   "servesVegetarianFood": True,
                   "rating": 4.5,
                   "userRatingCount": 100 + n,
                   "priceLevel": "PRICE_LEVEL_MODERATE",
                   "primaryType": self.cuisine,
                   "dineIn": True} for n in range(self.restaurants)]
        routes = [{"legs": [{"duration": "600s"}]} for _ in places]
        return {"places": places, "routingSummaries": routes}


@pytest.fixture(autouse=True)
def google(monkeypatch):
    """autouse means every test gets this, so no test can reach the real, paid API."""
    fake = FakeGoogle()
    monkeypatch.setattr(api_function.requests, "post", fake.post)
    return fake


# ---------- Browser ----------

class Browser:
    """A pretend browser: it remembers cookies and sends the CSRF token like a real form."""

    def __init__(self, client):
        self.client = client

    def get(self, url):
        return self.client.get(url)

    def post(self, url, token_page, **form):
        """Opens token_page, takes the secret token out of its form, then submits to url."""
        page = self.client.get(token_page).text
        token = re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)
        return self.client.post(url, data={"csrf_token": token, **form})

    def signup(self, username="ryan", password="password123", password_check=None):
        return self.post("/signup", token_page="/signup", username=username, password=password,
                         password_check=password if password_check is None else password_check)


@pytest.fixture(scope="session")
def app():
    app = create_app()
    app.config["SESSION_COOKIE_SECURE"] = False     # The pretend browser uses http, like run.py
    limiter.enabled = False                         # Tests send many requests quickly
    return app


@pytest.fixture
def browser(app, db):
    """A visitor who is not logged in."""
    return Browser(app.test_client())


@pytest.fixture
def new_user(browser):
    """Has just signed up as user 1, and has not filled in the preferences form."""
    assert browser.signup().status_code == 302
    return browser


@pytest.fixture
def user(new_user):
    """User 1, who likes Thai food at $$ and is ready to search."""
    response = new_user.post("/preferences", token_page="/preferences", cuisines=["thai"], price_level="3")
    assert response.location == "/user_submission"
    return new_user
