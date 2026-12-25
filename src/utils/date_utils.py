from datetime import date, timedelta


def is_working_day(day, holidays=None):
    holidays = holidays or set()

    return day.weekday() < 5 and day not in holidays


def next_working_day(day, holidays=None):
    holidays = holidays or set()

    next_day = day + timedelta(days=1)

    while not is_working_day(next_day, holidays):
        next_day += timedelta(days=1)

    return next_day


def settlement_date(trade_date, holidays=None):
    """
    T+1 settlement:
    Settlement occurs on the next working day.
    """
    return next_working_day(trade_date, holidays)

def previous_working_day(day, holidays=None):

    holidays = holidays or set()

    previous_day = day - timedelta(days=1)

    while not is_working_day(previous_day, holidays):
        previous_day -= timedelta(days=1)

    return previous_day


def subtract_working_days(day, count, holidays=None):

    if count < 0:
        raise ValueError("Count cannot be negative")

    result = day

    for _ in range(count):
        result = previous_working_day(result, holidays)

    return result