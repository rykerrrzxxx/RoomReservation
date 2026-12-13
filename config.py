
import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_db_connection():
    host = os.getenv("DB_HOST") or os.getenv("MYSQLHOST", "localhost")
    port = int(os.getenv("DB_PORT") or os.getenv("MYSQLPORT", "3306"))
    user = os.getenv("DB_USER") or os.getenv("MYSQLUSER", "root")
    password = os.getenv("DB_PASSWORD") or os.getenv("MYSQLPASSWORD", "")
    database = os.getenv("DB_NAME") or os.getenv("MYSQLDATABASE", "railway")

    print("========== DATABASE DEBUG ==========")
    print("DB HOST:", repr(host))
    print("DB PORT:", repr(port))
    print("DB USER:", repr(user))
    print("DB NAME:", repr(database))
    print("====================================")

    return mysql.connector.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        connection_timeout=10
    )
