from fastapi import HTTPException
from sqlalchemy.orm import Session

from shared.models.models import Role, User
from shared.schemas.schemas import RegisterRequest, TokenOut, UserOut
from shared.utilities.security import create_access_token, hash_password, verify_password


def ensure_roles(db: Session) -> None:
    for name in ("teacher", "student"):
        if not db.query(Role).filter_by(name=name).first():
            db.add(Role(name=name))
    db.commit()


def to_user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id, full_name=user.full_name, email=user.email,
        role=user.role.name, created_at=user.created_at,
    )


def register_user(db: Session, data: RegisterRequest) -> UserOut:
    if db.query(User).filter(User.email == data.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    ensure_roles(db)
    role = db.query(Role).filter_by(name=data.role).one()
    user = User(
        full_name=data.full_name.strip(), email=data.email.lower(),
        hashed_password=hash_password(data.password), role_id=role.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return to_user_out(user)


def authenticate(db: Session, email: str, password: str) -> TokenOut:
    user = db.query(User).filter(User.email == email.lower()).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_access_token(user.id, user.role.name)
    return TokenOut(access_token=token, user=to_user_out(user))
