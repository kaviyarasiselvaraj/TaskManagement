import mysql.connector
import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

def get_db_connection():
    connection = mysql.connector.connect(
        host=os.getenv("TIDB_HOST"),
        port=int(os.getenv("TIDB_PORT")),
        user=os.getenv("TIDB_USER"),
        password=os.getenv("TIDB_PASSWORD"),
        database=os.getenv("TIDB_DATABASE"),
        ssl_ca=str(BASE_DIR / os.getenv("TIDB_SSL_CA")),
        ssl_verify_cert=True,
        ssl_verify_identity=True
    )

    return connection