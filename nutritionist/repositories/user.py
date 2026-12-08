from typing import Optional, List
from tinydb import Query
from models.user import User
from repositories.base_repository import BaseRepository

class UserRepository(BaseRepository):
    def __init__(self):
        super().__init__()
        self.user_table = self.get_table("users")

    def create_user(
        self,
        telegram_id: int,
        name: str,
        sex: str,
        age: int,
        height_cm: str,
        weight_kg: str,
        has_diabetes: str,
        goal: str
    ) -> User:
        user = User(
            telegram_id=telegram_id,
            name=name,
            sex=sex,
            age=age,
            height_cm=height_cm,
            weight_kg=weight_kg,
            has_diabetes=has_diabetes,
            goal=goal
        )
        
        self.user_table.insert(user.model_dump())
        return user

    def get_user_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        UserQuery = Query()
        result = self.user_table.get(UserQuery.telegram_id == telegram_id)
        if isinstance(result, dict):
            return User(**result)
        return None
        
    def update_user(
        self,
        telegram_id: int,
        name: str,
        sex: str,
        age: int,
        height_cm: str,
        weight_kg: str,
        has_diabetes: str,
        goal: str
    ) -> bool:
        """Retorna True somente quando um perfil foi efetivamente alterado."""
        update_data = {
            "name": name,
            "sex": sex,
            "age": age,
            "height_cm": height_cm,
            "weight_kg": weight_kg,
            "has_diabetes": has_diabetes,
            "goal": goal
        }

        def needs_update(record):
            return any(record.get(key) != value for key, value in update_data.items())

        updated_ids = self.user_table.update(
            update_data,
            lambda record: record.get("telegram_id") == telegram_id and needs_update(record),
        )
        return bool(updated_ids)


    def delete_user(self, user_id: int) -> None:
        UserQuery = Query()
        self.user_table.remove(UserQuery.id == user_id)


    def get_all_users(self) -> List[User]:
        UserQuery = Query()
        all_users = self.user_table.all()
        return [User(**user) for user in all_users]
