from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import Base
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


DEFAULT_USER = {
    "id": 1,
    "name": "jack",
    "email": "user@example.com",
    "target_band": "7.0",
    "weekly_study_hours": 10,
}


def ensure_users_seeded(db: Session) -> None:
    Base.metadata.create_all(bind=db.get_bind(), tables=[User.__table__])
    if db.query(User.id).first() is not None:
        return
    db.add(
        User(
            name=DEFAULT_USER["name"],
            email=DEFAULT_USER["email"],
            target_band=DEFAULT_USER["target_band"],
            weekly_study_hours=DEFAULT_USER["weekly_study_hours"],
        )
    )
    db.commit()


@router.post("/", response_model=UserResponse)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    try:
        ensure_users_seeded(db)
        existing_user = db.query(User).filter(User.email == user.email).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Email already registered.")

        new_user = User(
            name=user.name,
            email=user.email,
            target_band=user.target_band,
            weekly_study_hours=user.weekly_study_hours
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="User database unavailable.") from exc


@router.get("/all", response_model=list[UserResponse])
def get_all_users(db: Session = Depends(get_db)):
    try:
        ensure_users_seeded(db)
        return db.query(User).order_by(User.id.desc()).all()
    except SQLAlchemyError:
        return [DEFAULT_USER]


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    try:
        ensure_users_seeded(db)
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
        return user
    except SQLAlchemyError:
        if user_id == DEFAULT_USER["id"]:
            return DEFAULT_USER
        raise HTTPException(status_code=503, detail="User database unavailable.")
