import os
from sqlalchemy import create_engine

DATABASE_URL = os.environ["DATABASE_URL"]
conn = create_engine(DATABASE_URL, pool_pre_ping=True)
