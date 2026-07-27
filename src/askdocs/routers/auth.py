from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from askdocs import security
from askdocs.config import get_settings
from askdocs.deps import SessionDep
from askdocs.models import User
from askdocs.ratelimit import limiter
from askdocs.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit(get_settings().rate_limit_register)
async def register(request: Request, data: RegisterIn, session: SessionDep) -> UserOut:
    user = User(email=data.email.lower(), password_hash=security.hash_password(data.password))
    session.add(user)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered") from None
    return UserOut.model_validate(user)


@router.post("/login")
@limiter.limit(get_settings().rate_limit_login)
async def login(request: Request, data: LoginIn, session: SessionDep) -> TokenOut:
    user = await session.scalar(select(User).where(User.email == data.email.lower()))
    # Always verify a hash (a dummy one if the user is absent) so timing does not leak
    # whether the email exists.
    password_hash = user.password_hash if user else security.DUMMY_HASH
    valid = security.verify_password(data.password, password_hash)
    if user is None or not valid:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    return TokenOut(access_token=security.create_access_token(user.id))
