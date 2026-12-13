import os
from config import get_db_connection

print("USER MODEL LOADED FROM:", os.path.abspath(__file__), flush=True)

def create_user(fullname, email, password):
    connection = None
    cursor = None

    try:
        print("CREATE USER: USING CONFIG CONNECTION", flush=True)
        connection = get_db_connection()
        cursor = connection.cursor()

        query = """
            INSERT INTO users (fullname, email, password)
            VALUES (%s, %s, %s)
        """

        cursor.execute(query, (fullname, email, password))
        connection.commit()

    except Exception:
        if connection:
            connection.rollback()
        raise

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


def get_user_by_email(email):
    connection = None
    cursor = None

    try:
        print("GET USER: USING CONFIG CONNECTION", flush=True)
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT *
            FROM users
            WHERE email = %s
            LIMIT 1
        """

        cursor.execute(query, (email,))
        return cursor.fetchone()

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
