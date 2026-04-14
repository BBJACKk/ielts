import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import APP_NAME, APP_VERSION, CORS_ORIGINS, AUTO_CREATE_TABLES
from app.database import Base, engine

from app.routers.users import router as users_router
from app.routers.listening import router as listening_router
from app.routers.reading import router as reading_router
from app.routers.writing import router as writing_router
from app.routers.diagnosis import router as diagnosis_router
from app.routers.study_plan import router as study_plan_router
from app.routers.history import router as history_router
from app.routers.speaking import router as speaking_router
from app.routers.mistakes import router as mistakes_router
from app.routers.knowledge import router as knowledge_router
from app.routers.daily_plan import router as daily_plan_router
from app.routers.llm_test import router as llm_test_router

import app.models.user
import app.models.test_record
import app.models.study_plan
import app.models.speaking_record
import app.models.diagnosis_record
import app.models.mistake_record
import app.models.writing_record
import app.models.daily_plan
if AUTO_CREATE_TABLES:
    Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "message": f"{APP_NAME} is running.",
        "version": APP_VERSION
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": APP_NAME,
        "version": APP_VERSION
    }


app.include_router(users_router)
app.include_router(listening_router)
app.include_router(reading_router)
app.include_router(writing_router)
app.include_router(diagnosis_router)
app.include_router(study_plan_router)
app.include_router(history_router)
app.include_router(speaking_router)
app.include_router(mistakes_router)
app.include_router(knowledge_router)
app.include_router(daily_plan_router)
app.include_router(llm_test_router)