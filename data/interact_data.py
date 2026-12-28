#Creating table
def create_interact_table(connection):
    query = '''
        CREATE TABLE IF NOT EXISTS user_interactions(
            id SERIAL PRIMARY KEY,
            user_id INTEGER,
            place_id TEXT,
            rating REAL,
            rating_count INTEGER,
            is_open INTEGER CHECK (is_open IN (0, 1)),
            drive_time INTEGER,
            accepted INTEGER CHECK(accepted IN (0, 1)),
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (place_id) REFERENCES restaurants(place_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id)
    
        )
    '''

    cursor = connection.cursor()
    cursor.execute(query)
    cursor.close()


#Inserting interaction
def insert_user_interaction(connection, place_id, rating, rating_count, is_open, drive_time, accepted, user_id):
    query = '''
    INSERT INTO user_interactions (user_id, place_id, rating, rating_count, is_open, drive_time, accepted) 
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    '''

    cursor = connection.cursor()
    cursor.execute(query, (user_id, place_id, rating, rating_count, is_open, drive_time, accepted))
    cursor.close()
    print("interaction saved")


#Deleting interaction
def delete_user_interaction(connection, id):
    query = "DELETE FROM user_interactions WHERE id = %s"

    cursor = connection.cursor()
    cursor.execute(query, (id,))
    cursor.close()


def delete_user_interactions(connection, user_id):
    query = "DELETE FROM user_interactions WHERE user_id = %s"

    cursor = connection.cursor()
    cursor.execute(query, (user_id,))
    cursor.close()
    print('success')


#Fetching data
def fetch_user_interaction(connection, id, user_id):
    query = "SELECT * FROM user_interactions WHERE id = %s AND user_id = %s"

    cursor = connection.cursor()
    cursor.execute(query, (id, user_id))
    data = cursor.fetchone()
    cursor.close()
    return data


def fetch_user_interactions(connection, user_id):
    query = "SELECT * FROM user_interactions WHERE user_id = %s"

            
    cursor = connection.cursor()
    cursor.execute(query, (user_id,))
    data = cursor.fetchall()
    cursor.close()
    return data
