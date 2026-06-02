from typing import TypedDict

from app.core.auth import get_password_hash


class MockUser(TypedDict):
    username: str
    hashed_password: str
    role: str
    department: str


def _build_user(username: str, role: str, department: str) -> MockUser:
    return {
        "username": username,
        "hashed_password": get_password_hash("123456"),
        "role": role,
        "department": department,
    }


MOCK_USERS: dict[str, MockUser] = {
    "intern": _build_user("intern", "intern", "marketing"),
    "analyst": _build_user("analyst", "business_analyst", "data"),
    "admin": _build_user("admin", "data_admin", "data"),
}


def get_user_by_username(username: str) -> MockUser | None:
    return MOCK_USERS.get(username)
