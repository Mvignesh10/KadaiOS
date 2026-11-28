"""Business days use Kolkata time while transaction timestamps use UTC."""

from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    KOLKATA = ZoneInfo("Asia/Kolkata")
except ZoneInfoNotFoundError:
    # Windows installations without IANA data can use India's current fixed offset.
    KOLKATA = timezone(timedelta(hours=5, minutes=30), "Asia/Kolkata")


def business_today() -> date:
    return datetime.now(KOLKATA).date()


def utc_stamp(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def business_stamp(day: date, hour: int = 0) -> str:
    return utc_stamp(datetime.combine(day, time(hour), KOLKATA))
