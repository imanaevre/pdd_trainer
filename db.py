import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from fastapi.templating import Jinja2Templates

ROOT = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=ROOT / "templates")


def connect():
    url = os.getenv("DATABASE_URL", "dbname=pdd_trainer")
    return psycopg.connect(url, row_factory=dict_row)


def get_db():
    with connect() as db:
        yield db
