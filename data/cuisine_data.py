
#Creating Table
def create_cuisine_table(connection):
    query = f'''
        CREATE TABLE IF NOT EXISTS cuisine_stats(
            user_id INTEGER,
            cuisine TEXT,
            shown INTEGER DEFAULT 0,
            accepted INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, cuisine),
            FOREIGN KEY (user_id) REFERENCES users(user_id)

        )
    '''
    cursor = connection.cursor()
    cursor.execute(query)
    cursor.close()


#Query through all rows
def fetch_all_cuisine(connection, user_id):
    query = "SELECT * FROM cuisine_stats WHERE user_id = %s"

    cursor = connection.cursor()
    cursor.execute(query, (user_id,))
    rows = cursor.fetchall()
    cursor.close()
    return rows


#Query for specific cuisine
def fetch_cuisine(connection, cuisine, user_id):
    query = "SELECT * FROM cuisine_stats WHERE user_id = %s AND cuisine = %s"

            
    cursor = connection.cursor()
    cursor.execute(query, (user_id, cuisine,))
    row = cursor.fetchone()
    cursor.close()

    return row


#Delete row
def delete_cuisine(connection, cuisine, user_id):
    query = "DELETE FROM cuisine_stats WHERE user_id = %s AND cuisine = %s"

    cursor = connection.cursor()
    cursor.execute(query, (user_id, cuisine,))
    cursor.close()
    print('success')

def delete_cuisines(connection, user_id):
    query = "DELETE FROM cuisine_stats WHERE user_id = %s"

    cursor = connection.cursor()
    cursor.execute(query, (user_id,))
    cursor.close()
    print('success')


#Upsert cuisine information
def upsert_cuisine_stats(connection, cuisine, accepted, user_id):
    query = '''
        INSERT INTO cuisine_stats (user_id, cuisine, shown, accepted)
        VALUES (%s, %s, 1, %s)
        ON CONFLICT(user_id, cuisine)
        DO UPDATE SET
            shown = cuisine_stats.shown + 1,
            accepted = cuisine_stats.accepted + %s
    '''

    cursor = connection.cursor()
    cursor.execute(query, (user_id, cuisine, accepted, accepted))
    cursor.close()


def increment_acceptance(connection, cuisine, user_id):
    query = '''
        UPDATE cuisine_stats
        SET accepted = accepted + 1
        WHERE user_id = %s AND cuisine = %s
    '''

    cursor = connection.cursor()
    cursor.execute(query, (user_id, cuisine))
    cursor.close()
