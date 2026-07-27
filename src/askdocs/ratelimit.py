from slowapi import Limiter
from slowapi.util import get_remote_address

from askdocs.config import get_settings

_settings = get_settings()

# Limits are keyed by client IP. `default_limits` guards every route via SlowAPIMiddleware;
# auth routes tighten it with their own decorators. Storage is in-memory here (single dev
# process); a real multi-worker deployment would point storage_uri at Redis so limits are shared.
limiter = Limiter(
    key_func=get_remote_address,
    enabled=_settings.rate_limit_enabled,
    default_limits=[_settings.rate_limit_default],
)
