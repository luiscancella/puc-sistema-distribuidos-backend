from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..models.models import Student
from ..schemas.schemas import AuthResponse, SignInRequest, SignUpRequest, StudentOut
from ..services.auth import create_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/sign-up", response_model=AuthResponse, status_code=201)
async def sign_up(body: SignUpRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(Student).where(Student.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already registered")
    student = Student(
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.password),
    )
    db.add(student)
    await db.commit()
    await db.refresh(student)
    token = create_token(str(student.id), student.email)
    return AuthResponse(
        token=token,
        student=StudentOut(id=student.id, name=student.name, email=student.email, groupId=student.group_id),
    )


@router.post("/sign-in", response_model=AuthResponse)
async def sign_in(body: SignInRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Student).where(Student.email == body.email))
    student = result.scalar_one_or_none()
    if not student or not verify_password(body.password, student.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token(str(student.id), student.email)
    return AuthResponse(
        token=token,
        student=StudentOut(id=student.id, name=student.name, email=student.email, groupId=student.group_id),
    )
