"""Environment configuration for the agent."""

import os
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


@dataclass(frozen=True)
class Settings:
    port: int = int(os.getenv("PORT", "8000"))
    environment: str = os.getenv("ENVIRONMENT", "development")
    agent_api_key: str = os.getenv("AGENT_API_KEY", "")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))
    daily_budget_usd: Decimal = Decimal(os.getenv("DAILY_BUDGET_USD", "1.00"))

    def __post_init__(self) -> None:
        if self.rate_limit_per_minute < 1:
            raise ValueError("RATE_LIMIT_PER_MINUTE must be at least 1")
        if not self.daily_budget_usd.is_finite() or self.daily_budget_usd < 0:
            raise ValueError("DAILY_BUDGET_USD must be a finite, non-negative amount")


settings = Settings()
