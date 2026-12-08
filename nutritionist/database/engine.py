from tinydb import TinyDB
from config import DB_PATH


class Engine:
    db = TinyDB(DB_PATH)
