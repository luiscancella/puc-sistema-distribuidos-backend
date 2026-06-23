from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import auth, checkins, groups, home, profile, universities
from .services.minio_service import ensure_bucket
from .seed import seed
from .database import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    ensure_bucket()
    await seed()
    yield


app = FastAPI(title="Campus Quest API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(universities.router)
app.include_router(groups.router)
app.include_router(home.router)
app.include_router(profile.router)
app.include_router(checkins.router)
