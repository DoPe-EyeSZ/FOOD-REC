import os
import requests
from data import cuisine_data, interact_data, restaurant_data

from dotenv import load_dotenv
load_dotenv()

#Seconds to wait for Google: (to connect, to start answering).
#A search makes one call, so a visitor waits about 9s at most before seeing an error.
GOOGLE_TIMEOUT = (3, 6)


class PlacesAPIError(Exception):
    """Google could not be reached, or it rejected the search."""


price_levels = {
    "PRICE_LEVEL_FREE": 5,
    "PRICE_LEVEL_INEXPENSIVE": 4,
    "PRICE_LEVEL_MODERATE": 3,
    "PRICE_LEVEL_EXPENSIVE": 2,
    "PRICE_LEVEL_VERY_EXPENSIVE": 1
}

#Extract important data so it can be easily accessable
def extract_api_data(data):
    info = []       #Google leaves out "places" when nothing matches

    if "places" in data:

        for place in data["places"]:

            #if "generativeSummary" in place:
                #print(f"Summary: {place["generativeSummary"]["overview"]["text"]} \n")

            id = place["id"]

            name = place["displayName"]["text"]

            address = place.get("formattedAddress", "")     #Only shown on the page, not saved in the database

            rating = place.get("rating", 0)

            rating_count = place.get("userRatingCount", 0)

            price_level = price_levels.get(place.get("priceLevel"), 0)

            takeout = 1 if place.get("takeout", False) else 0

            dineIn = 1 if place.get("dineIn", False) else 0

            vegan = 1 if place.get("servesVegetarianFood", False) else 0

            open_now = place.get("currentOpeningHours", {}).get("openNow")      #None when Google has no hours

            open = 1 if open_now else 0     #The model only knows open or not, so unknown still counts as 0

            cuisine = place.get("primaryType", "restaurant") 



            restaurant = {"id": id, 
                         "name": name, 
                         "rating": rating, 
                         "rating_count": rating_count, 
                         "price_level": price_level, 
                         "takeout":takeout, 
                         "dineIn": dineIn, 
                         "vegan": vegan,
                         "is_open": open,
                         "cuisine": cuisine,
                         "address": address,
                         "hours_known": open_now is not None}     #Only for the page; the model never sees it
            
            info.append(restaurant)
            
                
        #Appends drive time to restaurant info
        for index, value in enumerate(data.get("routingSummaries", [])):

            #Google returns an empty summary when it finds no driving route
            if not value.get("legs"):
                continue

            drive_time = value["legs"][0]["duration"]
            drive_time = drive_time[:len(drive_time)-1]
            info[index]["drive_time"] = int(drive_time)

        #The model and pages need a drive time, so skip places without one
        info = [restaurant for restaurant in info if "drive_time" in restaurant]


    #[{ID, Name, Rating, Review Count, Price Level, Takeout, Dinein, Vegan, Open?, Drive, Cuisine},
    #{ID, Name, Rating, Review Count, Price Level, Takeout, Dinein, Vegan, Open?, Drive, Cuisine}]
    return info      


#How often a user says Try to a cuisine, from 0 to 1. "liked" is the cuisines they selected on the
#setup form. Each cuisine starts with 2 pretend ratings: 2 Try if selected, otherwise 1 Try and 1 Pass.
#Real ratings are added on top, so they outweigh the form over time. The pretend ratings are never saved.
#Users from before the form have no answers (liked is None), so only their real ratings count
def try_rate(cuisine, shown, accepted, liked):
    if liked is None:
        return accepted / shown if shown else 0

    start = 2 if cuisine in liked else 1
    return (accepted + start) / (shown + 2)


#Try rate of each cuisine, using only the rows given
def cuisine_shares(rows, liked=None):
    shown = {}
    accepted = {}

    for row in rows:
        cuisine = row[4]
        shown[cuisine] = shown.get(cuisine, 0) + 1
        accepted[cuisine] = accepted.get(cuisine, 0) + row[-1]

    return {cuisine: try_rate(cuisine, shown[cuisine], accepted[cuisine], liked) for cuisine in shown}


def find_frequency(connection, user_id, liked=None):       #Find how often user accept/skips food
    cuisine_dict = {}
    cuisine_stats = cuisine_data.fetch_all_cuisine(connection, user_id)

    for cuisine in cuisine_stats:
        c = cuisine[1]
        shown = cuisine[2]
        accepted = cuisine[3]
        cuisine_dict[c] = try_rate(c, shown, accepted, liked)

    return cuisine_dict

def insert_frequency(feature_data, freq_dict, liked=None):       #Insert frequency into cleaned data
    features = []
    user_response = []

    for place in feature_data:
        restaurant = list(place)

        #Replaces cuisine w frequency. A cuisine with no ratings yet gets its starting value
        cuisine = restaurant[4]
        restaurant[4] = freq_dict[cuisine] if cuisine in freq_dict else try_rate(cuisine, 0, 0, liked)
        features.append(restaurant[:len(restaurant)-1])
        user_response.append(restaurant[-1])

    return features, user_response


def remove_nameid(feature_data):        #Converts all the values of a restaurant to list; remove name/id
    clean_data = []
    for place in feature_data:
        data = list(place.values())
        clean_data.append(data[2:])
    return clean_data


#Calls on API and returns data from fieldmask
def use_api(lat, lng, max_distance):
    GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY")
    url = 'https://places.googleapis.com/v1/places:searchNearby'        #Url for Google Places

    distance = round((1609.34 * int(max_distance)), 2)      #Convert from miles to meters
        
    #Returned data from API request
    fields = [
        # Rep and cost
        "places.rating",
        "places.userRatingCount",
        "places.priceLevel",
        
        # Environment
        "places.primaryType",           # Cuisine
        "places.generativeSummary.overview",     # AI summary of review
        
        # Service options
        "places.dineIn",
        "places.takeout",
        "places.servesVegetarianFood",  # Vegan
        
        # Distance (Requires routingParameters in the body)
        "routingSummaries",      # Drive Distance

        #Basic Meta Data
        "places.formattedAddress",
        "places.displayName.text",
        "places.id",
        "places.currentOpeningHours.openNow"
    ]


    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": GOOGLE_API_KEY,
        "X-Goog-FieldMask": ",".join(fields)
    }

    params = {
        "maxResultCount": 20,
        "includedPrimaryTypes": ["restaurant", "cafe", "bar", "fast_food_restaurant", "coffee_shop"],
        "locationRestriction": {
            "circle": {
            "center": {"latitude": str(lat), "longitude": str(lng)},
            "radius": distance
            }
        },
        "routingParameters": {
            "origin": {
                "latitude": float(lat),
                "longitude": float(lng)
            },
            "travelMode": "DRIVE"
        },

    }

    return requests.post(url, headers= headers, json=params, timeout=GOOGLE_TIMEOUT)


#Searches Google and returns a list of restaurants (empty if none). Raises PlacesAPIError if the search fails
def search_restaurants(lat, lng, max_distance):
    try:
        response = use_api(lat, lng, max_distance)
    except requests.RequestException as e:
        raise PlacesAPIError(f"Could not reach Google: {e}") from e

    if response.status_code != 200:
        raise PlacesAPIError(f"Google returned {response.status_code}: {response.text[:500]}")

    return extract_api_data(response.json())
