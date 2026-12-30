"""The Google search. These tests need no database."""
import pytest
import requests

from api import api_function
from api.api_function import PlacesAPIError, search_restaurants


def test_search_returns_restaurants(google):
    google.restaurants = 3

    results = search_restaurants(34.0, -118.0, 5)

    assert len(results) == 3
    assert results[0]["name"] == "Restaurant 0"
    assert results[0]["drive_time"] == 600


def test_missing_address_does_not_break_the_search(google):
    google.restaurants = 1
    data = google.data()
    del data["places"][0]["formattedAddress"]

    assert api_function.extract_api_data(data)[0]["address"] == ""


def test_search_always_sets_a_timeout(google):
    search_restaurants(34.0, -118.0, 5)

    assert google.calls[0]["timeout"] == api_function.GOOGLE_TIMEOUT


def test_timeout_becomes_our_own_error(google):
    google.error = requests.Timeout("too slow")

    with pytest.raises(PlacesAPIError):
        search_restaurants(34.0, -118.0, 5)


def test_rejected_request_becomes_our_own_error(google):
    google.status_code = 403

    with pytest.raises(PlacesAPIError, match="403"):
        search_restaurants(34.0, -118.0, 5)


def test_area_with_no_restaurants_returns_an_empty_list(google):
    google.restaurants = 0

    assert search_restaurants(34.0, -118.0, 5) == []


def test_restaurant_without_a_driving_route_is_skipped(google):
    google.restaurants = 3
    data = google.data()
    data["routingSummaries"][1] = {}

    names = [place["name"] for place in api_function.extract_api_data(data)]

    assert names == ["Restaurant 0", "Restaurant 2"]
