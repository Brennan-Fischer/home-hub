from database import Base, engine
from models import Photo
from sqlalchemy import inspect

print("Creating database tables...")
Base.metadata.create_all(bind=engine)
print("Tables created successfully")

inspector = inspect(engine)
tables = inspector.get_table_names()
print(f"\nTables in database: {tables}")
if 'photos' in tables:
    print("\nPhoto table columns:")
    for column in inspector.get_columns('photos'):
        nullable = 'Null' if column['nullable'] else 'Not Null'
        print(f"  - {column['name']}: {column['type']} {nullable}")
