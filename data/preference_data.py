#The cuisines on the setup form: saved name -> (label on the page, Google types that count as it)
CUISINES = {
    "american": ("American", ["american_restaurant", "hamburger_restaurant", "barbecue_restaurant", "steak_house", "diner", "bar_and_grill"]),
    "chinese": ("Chinese", ["chinese_restaurant", "dim_sum_restaurant", "dumpling_restaurant", "hot_pot_restaurant"]),
    "italian": ("Italian", ["italian_restaurant", "pizza_restaurant"]),
    "japanese": ("Japanese", ["japanese_restaurant", "sushi_restaurant", "ramen_restaurant", "japanese_curry_restaurant"]),
    "korean": ("Korean", ["korean_restaurant", "korean_barbecue_restaurant"]),
    "mexican": ("Mexican", ["mexican_restaurant", "taco_restaurant"]),
    "thai": ("Thai", ["thai_restaurant"]),
    "vietnamese": ("Vietnamese", ["vietnamese_restaurant"]),
    "indian": ("Indian", ["indian_restaurant"]),
    "mediterranean": ("Mediterranean", ["mediterranean_restaurant", "greek_restaurant", "middle_eastern_restaurant"]),
    "fast_food": ("Fast food", ["fast_food_restaurant", "hamburger_restaurant"]),
    "coffee": ("Coffee", ["coffee_shop", "cafe"]),
}

#Saved number -> label. Same numbers as restaurants.price_level, so the two can be compared
PRICE_RANGES = {
    4: "$ (under $10)",
    3: "$$ ($11-30)",
    2: "$$$ ($31-60)",
    1: "$$$$ (over $60)",
}


#Creating table. Deleting a user also deletes their row here
def create_preferences_table(connection):
    query = '''
        CREATE TABLE IF NOT EXISTS user_preferences(
            user_id INTEGER PRIMARY KEY,
            cuisines TEXT[] NOT NULL,
            price_level INTEGER NOT NULL CHECK (price_level BETWEEN 1 AND 4),
            vegetarian INTEGER NOT NULL CHECK (vegetarian IN (0, 1)),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
        )
    '''

    cursor = connection.cursor()
    cursor.execute(query)
    cursor.close()


#Submitting the form twice, such as with a double click, keeps the first answers
def save_preferences(connection, user_id, cuisines, price_level, vegetarian):
    query = '''
        INSERT INTO user_preferences (user_id, cuisines, price_level, vegetarian)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (user_id) DO NOTHING
    '''

    cursor = connection.cursor()
    cursor.execute(query, (user_id, cuisines, price_level, vegetarian))
    cursor.close()


#Returns None if the user has not filled in the form.
#"liked" is the set of Google types for the cuisines they selected
def fetch_preferences(connection, user_id):
    query = "SELECT cuisines, price_level, vegetarian FROM user_preferences WHERE user_id = %s"

    cursor = connection.cursor()
    cursor.execute(query, (user_id,))
    row = cursor.fetchone()
    cursor.close()

    if row is None:
        return None

    liked = {google_type for cuisine in row[0] for google_type in CUISINES[cuisine][1]}
    return {"liked": liked, "price_level": row[1], "vegetarian": row[2]}
