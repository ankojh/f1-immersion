from functools import lru_cache

from app.adapters.openf1.http_client import OpenF1HttpAdapter
from app.services.openf1_service import OpenF1Service


@lru_cache
def get_openf1_http_adapter() -> OpenF1HttpAdapter:
    return OpenF1HttpAdapter()


@lru_cache
def get_openf1_service() -> OpenF1Service:
    return OpenF1Service(client=get_openf1_http_adapter())
