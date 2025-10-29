import os
from models import init_db

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///local.db")

# Initialize SQLAlchemy Session class
Session = init_db(DATABASE_URL)

# Create a shared session instance
session = Session()


