"""Dias civis de São Paulo; instantes persistidos continuam em UTC."""
from datetime import datetime
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo("America/Sao_Paulo")


def local_day(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if value.tzinfo is None:
        raise ValueError("Registro sem fuso: não é possível determinar seu dia local com segurança.")
    return value.astimezone(LOCAL_TZ).date()


def requested_day(value):
    # Datas sem horário/fuso são dias civis, não instantes UTC.
    if value.tzinfo is None:
        return value.date()
    return local_day(value)


def on_day(value, day):
    try:
        return local_day(value) == requested_day(day)
    except (ValueError, TypeError):
        return False  # Legado incerto é preservado, sem inventar seu fuso.
