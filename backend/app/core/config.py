"""Runtime configuration for Swiggy Campus Circles."""

import os
from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_sqlalchemy_url(raw_url: str) -> str:
    cleaned = raw_url.strip().strip('"').strip("'")
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://") :]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://") :]
    if os.getenv("VERCEL") and cleaned.startswith("sqlite:///") and not cleaned.startswith("sqlite:////tmp/"):
        return "sqlite:////tmp/swiggy_campus.db"
    return cleaned


def _default_database_url() -> str:
    if os.getenv("VERCEL"):
        return "sqlite:////tmp/swiggy_campus.db"
    return "sqlite:///./swiggy_campus.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", "../.env.local", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Swiggy Campus Circles API"
    app_version: str = "2.0.0"

    database_url: str = _default_database_url()

    groq_api_key: str = ""
    groq_model: str = "qwen/qwen3.8-27b"
    groq_timeout_seconds: float = 12.0

    swiggy_mcp_mode: Literal["simulation", "live"] = "simulation"
    swiggy_mcp_url: str = "https://mcp.swiggy.com/food"
    swiggy_mcp_access_token: str = ""
    swiggy_mcp_timeout_seconds: float = 12.0

    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @field_validator("swiggy_mcp_mode", mode="before")
    @classmethod
    def normalize_mcp_mode(cls, val: str) -> str:
        cleaned = str(val or "simulation").strip().lower()
        return cleaned if cleaned in {"simulation", "live"} else "simulation"

    @property
    def sqlalchemy_url(self) -> str:
        return normalize_sqlalchemy_url(self.database_url)

    @property
    def effective_mcp_mode(self) -> Literal["simulation", "live"]:
        if self.swiggy_mcp_mode == "live" and self.swiggy_mcp_access_token.strip():
            return "live"
        return "simulation"

    @property
    def effective_ai_mode(self) -> Literal["groq", "fallback"]:
        return "groq" if self.groq_api_key.strip() else "fallback"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
