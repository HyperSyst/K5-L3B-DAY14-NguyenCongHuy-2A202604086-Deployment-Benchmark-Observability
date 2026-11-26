"""
Cost guard (tiêu chí 8).

Yêu cầu:
  • Cộng dồn chi phí LLM (tính theo token) vào Redis
  • Tổng chi phí vượt DAILY_BUDGET_USD (hoặc MONTHLY_BUDGET_USD) → HTTP 402
"""

from datetime import datetime, timedelta, timezone
from typing import NamedTuple

from fastapi import HTTPException

from .config import settings
from .redis_client import r

# Store integer nanodollars. The mock rates are $0.00015 and $0.0006 per 1K tokens.
USD = 1_000_000_000
INPUT_RATE = 150
OUTPUT_RATE = 600


class Reservation(NamedTuple):
    key: str
    amount: int


RESERVE_COST = r.register_script("""
local current = tonumber(redis.call('GET', KEYS[1]) or '0')
local amount = tonumber(ARGV[1])
if current + amount > tonumber(ARGV[2]) then
    return 0
end
redis.call('INCRBY', KEYS[1], amount)
redis.call('EXPIREAT', KEYS[1], ARGV[3])
return 1
""")

SETTLE_COST = r.register_script("""
if redis.call('EXISTS', KEYS[1]) == 1 then
    redis.call('INCRBY', KEYS[1], ARGV[1])
end
""")


def check_budget(input_tokens: int, max_output_tokens: int) -> Reservation:
    """Reserve an upper bound atomically before running the model."""
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    expires_at = int((today + timedelta(days=1)).timestamp())
    key = f"agent:cost:{today.date()}"
    amount = input_tokens * INPUT_RATE + max_output_tokens * OUTPUT_RATE
    allowed = RESERVE_COST(
        keys=[key],
        args=[amount, int(settings.daily_budget_usd * USD), expires_at],
    )
    if not allowed:
        raise HTTPException(status_code=402, detail="Daily budget exceeded")
    return Reservation(key, amount)


def record_cost(reservation: Reservation, input_tokens: int, output_tokens: int) -> float:
    """Replace the reservation with actual usage in the same daily bucket."""
    actual = input_tokens * INPUT_RATE + output_tokens * OUTPUT_RATE
    if actual != reservation.amount:
        SETTLE_COST(keys=[reservation.key], args=[actual - reservation.amount])
    return actual / USD
