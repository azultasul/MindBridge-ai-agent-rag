from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    OPENAI_API_KEY: str
    TAVILY_API_KEY: str = ""
    CORS_ORIGINS: str = ""

    # Notion OAuth
    NOTION_CLIENT_ID: str = ""
    NOTION_CLIENT_SECRET: str = ""
    NOTION_REDIRECT_URI: str = "http://localhost:8000/api/v1/notion/callback"
    FRONTEND_URL: str = "http://localhost:3000"

    # YouTube 쿠키 파일 경로 (IP 차단 우회용)
    YOUTUBE_COOKIES_PATH: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # .env에 정의되지 않은 변수 무시
    )

settings = Settings()
