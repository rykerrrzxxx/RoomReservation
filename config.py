import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    host = os.getenv("DB_HOST") or os.getenv("MYSQLHOST")
    port = os.getenv("DB_PORT") or os.getenv("MYSQLPORT")
    user = os.getenv("DB_USER") or os.getenv("MYSQLUSER")
    password = os.getenv("DB_PASSWORD") or os.getenv("MYSQLPASSWORD")
    database = os.getenv("DB_NAME") or os.getenv("MYSQLDATABASE")

    print("========== DATABASE DEBUG ==========", flush=True)
    print("CONFIG FILE USED:", os.path.abspath(__file__), flush=True)
    print("DB_HOST ENV:", repr(os.getenv("DB_HOST")), flush=True)
    print("MYSQLHOST ENV:", repr(os.getenv("MYSQLHOST")), flush=True)
    print("ACTUAL DATABASE HOST:", repr(host), flush=True)
    print("DATABASE PORT:", repr(port), flush=True)
    print("DATABASE NAME:", repr(database), flush=True)
    print("====================================", flush=True)

    if not all([host, port, user, password, database]):
        raise RuntimeError("Missing database environment variables.")

    try:
        connection = mysql.connector.connect(
            host=host,
            port=int(port),
            user=user,
            password=password,
            database=database,
            connection_timeout=15
        )

        print("DATABASE CONNECTION SUCCESSFUL!", flush=True)
        return connection

    except mysql.connector.Error as e:
        print("DATABASE CONNECTION FAILED:", repr(e), flush=True)
        raise
