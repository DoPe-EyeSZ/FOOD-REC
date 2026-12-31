import psycopg2
from config import POSTGRES_HOST, POSTGRES_DB_TEST, POSTGRES_DB_PROD, POSTGRES_USER, POSTGRES_PASSWORD, DATABASE_URL

# Error and commit rules for every function in the data folder:
#   - Database errors are not caught here. They reach the route, which logs them and shows an error page.
#   - Nothing is committed here. The caller commits once the whole action has worked,
#     so a failure halfway through saves nothing.

def get_connection(db_type = "test"):

    if DATABASE_URL and not DATABASE_URL.startswith("postgresql://localhost"):
        return psycopg2.connect(DATABASE_URL)

    #For local testing
    if db_type == "test":
        database = POSTGRES_DB_TEST
    else:
        database = POSTGRES_DB_PROD
        
    connection = psycopg2.connect(host = POSTGRES_HOST, 
                                  database = database, 
                                  user = POSTGRES_USER, 
                                  password = POSTGRES_PASSWORD)
    return connection


def join_interaction_restaurant(connection, user_id):
    query = '''
        SELECT r.dine_in, r.take_out, r.vegan_option, r.price_level, r.cuisine,
        i.rating, i.rating_count, i.is_open, i.drive_time, i.accepted
        FROM restaurants r
        JOIN user_interactions i
        ON r.place_id = i.place_id
        WHERE i.user_id = %s
    '''

    cursor = connection.cursor()
    cursor.execute(query, (user_id,))
    data = cursor.fetchall()
    cursor.close()
    return data


#Every rating a user made, oldest first, for the statistics page. Separate from
#join_interaction_restaurant because the model depends on that one's columns
def fetch_rating_history(connection, user_id):
    query = '''
        SELECT r.name, r.cuisine, r.price_level, r.vegan_option,
        i.rating, i.rating_count, i.drive_time, i.accepted
        FROM restaurants r
        JOIN user_interactions i
        ON r.place_id = i.place_id
        WHERE i.user_id = %s
        ORDER BY i.id
    '''
    keys = ["name", "cuisine", "price_level", "vegan", "rating", "rating_count", "drive_time", "accepted"]

    cursor = connection.cursor()
    cursor.execute(query, (user_id,))
    data = [dict(zip(keys, row)) for row in cursor.fetchall()]
    cursor.close()
    return data


def join_recent_restaurants(connection, user_id, count):
    query = '''
        SELECT r.name, r.dine_in, r.take_out, r.vegan_option, r.price_level, r.cuisine,
        i.rating, i.rating_count, i.is_open, i.drive_time, i.accepted
        FROM restaurants r
        JOIN user_interactions i
        ON r.place_id = i.place_id
        WHERE i.user_id = %s
        ORDER BY i.id DESC 
        LIMIT %s
    '''

    cursor = connection.cursor()
    cursor.execute(query, (user_id, count))
    data = cursor.fetchall()
    cursor.close()
    return data
