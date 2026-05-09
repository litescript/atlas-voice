from datetime import datetime, timedelta


def get_time() -> str:
    now = datetime.now()
    return f"It is {now.strftime('%-I:%M %p')}."


def get_today() -> str:
    today = datetime.now()
    return f"Today is {today.strftime('%A, %B %-d, %Y')}."


def get_tomorrow() -> str:
    tomorrow = datetime.now() + timedelta(days=1)
    return f"Tomorrow is {tomorrow.strftime('%A, %B %-d, %Y')}."
