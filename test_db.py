from database import engine, Base
from sqlalchemy import text

# Test connection
try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))
        print("✅ Database connection successful!")
        print(f"   Result: {result.fetchone()}")
except Exception as e:
    print(f"❌ Database connection failed: {e}")