from __future__ import annotations
from datetime import date, datetime, time
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, EmailStr


class SignUpRequest(BaseModel):
    name: str
    email: str
    password: str


class SignInRequest(BaseModel):
    email: str
    password: str


class StudentOut(BaseModel):
    id: UUID
    name: str
    email: str
    groupId: Optional[UUID] = None

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    token: str
    student: StudentOut


class UniversityOut(BaseModel):
    id: UUID
    name: str
    shortLabel: Optional[str] = None

    model_config = {"from_attributes": True}


class ScheduleOut(BaseModel):
    id: UUID
    day: str
    startsAt: str
    endsAt: Optional[str] = None

    model_config = {"from_attributes": True}


class CourseOut(BaseModel):
    id: UUID
    shortLabel: str
    name: str
    teacher: str
    location: str
    schedules: List[ScheduleOut] = []

    model_config = {"from_attributes": True}


class CreateGroupRequest(BaseModel):
    universityId: UUID
    name: str
    courseIds: List[UUID]


class GroupIdResponse(BaseModel):
    groupId: UUID


class JoinGroupRequest(BaseModel):
    inviteCode: str


class GroupMember(BaseModel):
    student: StudentOut
    points: int
    isCurrentUser: bool


class GroupDetailResponse(BaseModel):
    id: UUID
    name: str
    university: UniversityOut
    memberCount: int
    memberLimit: int
    inviteCode: str
    weeklyCheckIns: int
    courses: List[CourseOut]
    members: List[GroupMember]


class StreakInfo(BaseModel):
    currentStreak: int
    targetStreak: int = 7
    deadlineLabel: str


class CheckInInfo(BaseModel):
    checkedInToday: bool
    pointReward: int
    dateLabel: str


class GroupMemberBasic(BaseModel):
    student: StudentOut
    points: int


class GroupBasic(BaseModel):
    members: List[GroupMemberBasic]
    courses: List[CourseOut] = []


class HomeResponse(BaseModel):
    streak: StreakInfo
    checkIn: CheckInInfo
    group: Optional[GroupBasic] = None


class ProfileStats(BaseModel):
    checkIns: int
    currentStreak: int
    bestStreak: int
    points: int
    rank: int


class ProfileResponse(BaseModel):
    student: StudentOut
    universityName: Optional[str]
    stats: ProfileStats


class CourseSessionOut(BaseModel):
    id: UUID
    name: str
    shortLabel: str
    location: str


class ClassSessionOut(BaseModel):
    id: UUID
    course: CourseSessionOut
    date: str


class CurrentClassResponse(BaseModel):
    classSession: Optional[ClassSessionOut]


class CheckInResponse(BaseModel):
    checkInPhotoId: UUID
    pointsEarned: int
    streakCount: int


class TooFarError(BaseModel):
    error: str = "TOO_FAR"
    distanceMeters: float


class AlreadyCheckedInError(BaseModel):
    error: str = "ALREADY_CHECKED_IN"


class RegisterPushTokenRequest(BaseModel):
    pushToken: str
