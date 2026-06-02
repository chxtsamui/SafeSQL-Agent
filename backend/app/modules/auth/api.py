from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import create_access_token, get_current_user, verify_password
from app.core.users import get_user_by_username
from app.modules.auth.schemas import CurrentUserResponse, LoginRequest, LoginResponse


router = APIRouter()


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    user = get_user_by_username(payload.username)
    if not user or not verify_password(payload.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    access_token = create_access_token({"sub": user["username"]})
    user_info = CurrentUserResponse(
        username=user["username"],
        role=user["role"],
        department=user["department"],
    )
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        user=user_info,
    )


@router.get("/me", response_model=CurrentUserResponse)
def me(current_user: dict = Depends(get_current_user)) -> CurrentUserResponse:
    return CurrentUserResponse(**current_user)
