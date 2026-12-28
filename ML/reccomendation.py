from api import api_function
from data import cuisine_data, data_functions, user_data, restaurant_data, interact_data
import random

from dotenv import load_dotenv
load_dotenv()

#Returns [({restaurant}, acceptance probability)], or just [{restaurant}] when training.
#The list is shorter than 10, or empty, when Google finds few restaurants.
def get_recs(lat, long, distance, model, scaler, connection, user_id, training):

    #(1) Search Google. Raises PlacesAPIError if it fails
    feature_data = api_function.search_restaurants(lat, long, distance)

    if training:
        return random.sample(feature_data, min(10, len(feature_data)))

    if not feature_data:
        return []

    #(2) No model yet (not enough variety in the ratings), so suggest at random without a probability
    if model is None:
        random_sample = random.sample(feature_data, min(10, len(feature_data)))
        return [(restaurant, None) for restaurant in random_sample]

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

    #(4) Get frequency dictionary of all cuisine_stats
    frequency_dict = api_function.find_frequency(connection, user_id)

    #(5) Insert frequency into feature data
    features, unused = api_function.insert_frequency(clean_feature_data, frequency_dict)

    #(6) Scale all feature data so no over dominating feature
    scaled_features = scaler.transform(features)

    #(7) Predict probability of rejection/acceptance
    prob = model.predict_proba(scaled_features)

    #(8) Pair restaurant with ACCEPTANCE probability; sort from highest to lowest
    sorted_restaurant_prob = sorted(zip(feature_data, prob[:, 1]), key=lambda x: x[1], reverse=True)

    #(9) Extract highest probability restaurant; select 5 random restaurants for exploration
    top5 = sorted_restaurant_prob[:5]
    bottom15 = sorted_restaurant_prob[5:]
    random_5_sample = random.sample(bottom15, min(5, len(bottom15)))
    top10 = top5 + random_5_sample
    random.shuffle(top10)

    return top10
