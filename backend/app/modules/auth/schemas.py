from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class CurrentUserResponse(BaseModel):
    username: str
    role: str
    department: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user: CurrentUserResponse
