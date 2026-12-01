from typing import List

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from database import get_db
from modules.auth import service
from shared.models.models import Role, User
from shared.schemas.schemas import LoginRequest, RegisterRequest, TokenOut, UserOut
from shared.utilities.security import get_current_user, require_teacher

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    return service.register_user(db, data)


@router.post("/login", response_model=TokenOut)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    return service.authenticate(db, data.email, data.password)


@router.post("/token", response_model=TokenOut, include_in_schema=False)
def login_form(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """OAuth2 form login so the Swagger 'Authorize' button works."""
    return service.authenticate(db, form.username, form.password)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return service.to_user_out(user)


@router.post("/logout")
def logout(_: User = Depends(get_current_user)):
    # JWTs are stateless; the client discards the token.
    return {"success": True, "message": "Logged out"}


@router.get("/students", response_model=List[UserOut])
def list_students(_: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Teachers need the student roster to assign assessments."""
    students = db.query(User).join(Role).filter(Role.name == "student").order_by(User.full_name).all()
    return [service.to_user_out(s) for s in students]
