from api import api_function
from data import cuisine_data, data_functions, user_data, restaurant_data, interact_data
import random

from dotenv import load_dotenv
load_dotenv()

#How well a restaurant fits the setup form. Only used to rank, until there is a model.
#Cuisine matters most (up to 3 points), then price (up to 2), then vegetarian options (1, if wanted)
def preference_score(restaurant, cuisine_rate, preferences):
    if restaurant["price_level"] == 0:      #Google does not know the price
        price_match = 0.5
    else:
        price = min(restaurant["price_level"], 4)       #Count free (5) as $ (4)
        price_match = 1 - abs(price - preferences["price_level"]) / 3

    vegetarian_match = 1 if preferences["vegetarian"] and restaurant["vegan"] else 0

    return 3 * cuisine_rate + 2 * price_match + vegetarian_match


#Best 5, plus up to 5 random others so we keep learning about new places. Expects best first
def pick_suggestions(ranked):
    others = ranked[5:]
    picked = ranked[:5] + random.sample(others, min(5, len(others)))
    random.shuffle(picked)
    return picked


#Returns [({restaurant}, acceptance probability)]. The probability is None when there is no model yet.
#The list is shorter than 10, or empty, when Google finds few restaurants.
#"preferences" is None for users from before the setup form, who all have a model
def get_recs(lat, long, distance, model, scaler, connection, user_id, preferences):

    #(1) Search Google. Raises PlacesAPIError if it fails
    feature_data = api_function.search_restaurants(lat, long, distance)

    if not feature_data:
        return []

    liked = preferences["liked"] if preferences else None
    frequency_dict = api_function.find_frequency(connection, user_id, liked)

    #(2) No model yet, so rank by the setup form. Ties go to the higher rating
    if model is None:
        def score(restaurant):
            cuisine = restaurant["cuisine"]
            rate = frequency_dict[cuisine] if cuisine in frequency_dict else api_function.try_rate(cuisine, 0, 0, liked)
            return preference_score(restaurant, rate, preferences), restaurant["rating"]

        ranked = sorted(feature_data, key=score, reverse=True)
        return pick_suggestions([(restaurant, None) for restaurant in ranked])

    #(3) Clean data (remove name/id from feature data)
    clean_feature_data = []
    for place_dict in feature_data:

        dine_in = place_dict["dineIn"]
        takeout = place_dict["takeout"]
        vegan = place_dict["vegan"]
        price_level = place_dict["price_level"]
        cuisine = place_dict["cuisine"]
        rating = place_dict["rating"]
        rating_count = place_dict["rating_count"]
        open = place_dict["is_open"]
        drive = place_dict["drive_time"]

        restaurnt = [dine_in, takeout, vegan, price_level, cuisine, rating, rating_count, open, drive, "response_placeholder"]
        clean_feature_data.append(restaurnt)

    #(4) Insert frequency into feature data
    features, unused = api_function.insert_frequency(clean_feature_data, frequency_dict, liked)

    #(5) Scale all feature data so no over dominating feature
    scaled_features = scaler.transform(features)

    #(6) Predict probability of rejection/acceptance
    prob = model.predict_proba(scaled_features)

    #(7) Pair restaurant with ACCEPTANCE probability; sort from highest to lowest
    sorted_restaurant_prob = sorted(zip(feature_data, prob[:, 1]), key=lambda x: x[1], reverse=True)

    #(8) Extract highest probability restaurants; add random ones for exploration
    return pick_suggestions(sorted_restaurant_prob)
