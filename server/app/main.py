from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.sample import router as sample_router
from app.api.routes.video import router as video_router
from app.api.routes.chat import router as chat_router
from app.api.routes.notion import router as notion_router
from app.api.routes.dialogue_summary import router as dialogue_summary_router
from app.api.routes.vector_store import router as vector_store_router

from app.core.config import settings

def create_app() -> FastAPI:
    app = FastAPI(title="MindBridge API", version="0.1.0")

    origins = [
        origin.strip()
        for origin in settings.CORS_ORIGINS.split(",")
        if origin.strip()
    ]
    if not origins:
        origins = [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 라우터 등록
    app.include_router(sample_router)
    app.include_router(video_router)
    app.include_router(chat_router)
    app.include_router(notion_router)
    app.include_router(dialogue_summary_router)
    app.include_router(vector_store_router)
    
    return app


app = create_app()

