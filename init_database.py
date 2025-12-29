"""
Database Initialization Script for ThoughtMate
===============================================

This script properly sets up the PostgreSQL database with pgvector
and creates the correct schema for langchain-postgres.

Run this ONCE before using ThoughtMate.
"""

import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()


DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://postgres:password@localhost:5433/thought_mate"
)

def init_database():
    """Initialize the database with proper schema"""
    
    print("="*70)
    print("ThoughtMate Database Initialization")
    print("="*70)
    
    try:
        # Connect to database
        engine = create_engine(DATABASE_URL)
        
        print("\n[1] Connecting to database...")
        with engine.connect() as conn:
            # Enable pgvector extension
            print("[2] Enabling pgvector extension...")
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()
            
            # Drop existing tables if they exist (fresh start)
            print("[3] Cleaning up old tables (if any)...")
            conn.execute(text("DROP TABLE IF EXISTS langchain_pg_embedding CASCADE"))
            conn.execute(text("DROP TABLE IF EXISTS langchain_pg_collection CASCADE"))
            conn.commit()
            
            # Create collection table
            print("[4] Creating langchain_pg_collection table...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS langchain_pg_collection (
                    uuid UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name VARCHAR NOT NULL,
                    cmetadata JSONB
                )
            """))
            conn.commit()
            
            # Create embedding table with correct schema
            print("[5] Creating langchain_pg_embedding table...")
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS langchain_pg_embedding (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    collection_id UUID REFERENCES langchain_pg_collection(id) ON DELETE CASCADE,
                    embedding vector(1536),
                    document TEXT,
                    cmetadata JSONB,
                    custom_id VARCHAR
                )
            """))
            conn.commit()
            
            # Create index for faster similarity search
            print("[6] Creating vector similarity index...")
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS langchain_pg_embedding_embedding_idx 
                ON langchain_pg_embedding 
                USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100)
            """))
            conn.commit()
            
            print("\n" + "="*70)
            print("✓ Database initialized successfully!")
            print("="*70)
            print("\nYou can now run ThoughtMate.")
            
    except Exception as e:
        print(f"\n✗ Error initializing database: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure PostgreSQL is running")
        print("2. Check your DATABASE_URL in .env file")
        print("3. Ensure pgvector extension is available")
        print("\nQuick start PostgreSQL with pgvector:")
        print("  docker run -d -p 5432:5432 \\")
        print("    -e POSTGRES_PASSWORD=postgres \\")
        print("    -e POSTGRES_DB=thoughtmate \\")
        print("    pgvector/pgvector:pg16")
        return False
    
    return True


if __name__ == "__main__":
    success = init_database()
    
    if success:
        print("\n" + "="*70)
        print("Next steps:")
        print("="*70)
        print("1. Run: python simple_test.py")
        print("2. Or run: python test_thoughtmate.py")
        print("3. Or open: jupyter notebook thoughtmate_core.ipynb")
    else:
        print("\n" + "="*70)
        print("Please fix the database connection and try again.")
        print("="*70)
