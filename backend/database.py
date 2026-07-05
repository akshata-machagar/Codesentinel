import logging
from motor.motor_asyncio import AsyncIOMotorClient
import psycopg2
from psycopg2.extensions import connection

logger = logging.getLogger("codesentinel.database")

class DatabaseManager:
    def __init__(self):
        self.pg_conn: connection = None
        self.mongo_client: AsyncIOMotorClient = None
        self.mongo_db = None

    def connect_postgres(self, db_url: str):
        try:
            self.pg_conn = psycopg2.connect(db_url)
            self.pg_conn.autocommit = True
            logger.info("Successfully established PostgreSQL transaction channel.")
        except Exception as e:
            logger.error(f"PostgreSQL terminal initialization catastrophic breakdown: {e}")
            raise e

    def connect_mongodb(self, mongo_uri: str):
        try:
            self.mongo_client = AsyncIOMotorClient(mongo_uri)
            # Extract database name from URI string context cleanly
            db_name = mongo_uri.split("/")[-1].split("?")[0] or "codesentinel_traces"
            self.mongo_db = self.mongo_client[db_name]
            logger.info("Successfully established connection to MongoDB cluster pipeline.")
        except Exception as e:
            logger.error(f"MongoDB pipeline failure: {e}")
            raise e

    def close_connections(self):
        if self.pg_conn:
            self.pg_conn.close()
            logger.info("Terminated PostgreSQL transaction channel safely.")
        if self.mongo_client:
            self.mongo_client.close()
            logger.info("Terminated MongoDB cluster client session safely.")

db = DatabaseManager()