from config import get_db_connection

def create_user(fullname, email, password):
    connection = get_db_connection()
    cursor = connection.cursor()

    query = """
        INSERT INTO users (fullname, email, password)
        VALUES (%s, %s, %s)
    """

    cursor.execute(query, (fullname, email, password))
    connection.commit()

    cursor.close()
    connection.close()


def get_user_by_email(email):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = "SELECT * FROM users WHERE email = %s"
    cursor.execute(query, (email,))

    user = cursor.fetchone()

    cursor.close()
    connection.close()

    return user
