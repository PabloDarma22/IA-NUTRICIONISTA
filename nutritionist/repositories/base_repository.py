from tinydb.table import Table
from nutritionist.database.engine import Engine

class BaseRepository(Engine):
    def get_table(self, table_name: str) -> Table:
        return self.db.table(table_name)
