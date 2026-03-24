import os
import psycopg
from psycopg_pool import ConnectionPool
from langgraph.checkpoint.postgres import PostgresSaver
from dotenv import load_dotenv
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')
log = logging.getLogger()

def initialize_postgres():
    """
    Explicitly initialize the PostgreSQL database for LangGraph checkpoints.
    This script will:
    1. Connect to the 'postgres' database to ensure the target database exists.
    2. Connect to the target database and create LangGraph tables.
    """
    load_dotenv()
    postgres_url = os.getenv("POSTGRES_URL")

    if not postgres_url:
        log.error("POSTGRES_URL not found in .env file.")
        return

    # Parse connection string to get the database name and the 'postgres' connection
    try:
        # Simple parsing for the DB name (last part of the URL)
        base_url, db_name = postgres_url.rsplit('/', 1)
        # Handle cases with query parameters
        if '?' in db_name:
            db_name = db_name.split('?')[0]
        
        maintenance_url = f"{base_url}/postgres"
        
        log.info(f"Target Database: {db_name}")
        
        # 1. Ensure the database exists
        try:
            with psycopg.connect(maintenance_url, autocommit=True) as conn:
                with conn.cursor() as cur:
                    # Check if DB exists
                    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
                    if not cur.fetchone():
                        log.info(f"Database '{db_name}' not found. Creating it now...")
                        cur.execute(f'CREATE DATABASE "{db_name}"')
                        log.info(f"✅ Database '{db_name}' created successfully.")
                    else:
                        log.info(f"Database '{db_name}' already exists.")
        except Exception as e:
            log.warning(f"Could not verify/create database via 'postgres' maintenance connection: {e}")
            log.info("Proceeding anyway, assuming database might already exist or user has restricted permissions.")

        # 2. Run LangGraph setup
        log.info("Initializing LangGraph checkpoint tables...")
        # Note: PostgresSaver.setup() may run 'CREATE INDEX CONCURRENTLY' which 
        # requires autocommit mode (no transaction block).
        with psycopg.connect(conninfo=postgres_url, autocommit=True) as conn:
            checkpointer = PostgresSaver(conn)
            log.info("Running checkpointer.setup()...")
            checkpointer.setup()
            log.info("✅ LangGraph tables initialized.")
            
    except psycopg.Error as e:
        log.error(f"❌ Failed to connect to PostgreSQL: {e}")
    except Exception as e:
        log.error(f"❌ An unexpected error occurred: {e}")

if __name__ == "__main__":
    initialize_postgres()
