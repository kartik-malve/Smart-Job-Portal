"""Small cache-based rate limiter for sensitive endpoints (login, register, reset)."""
import time
from functools import wraps
from django.core.cache import cache
from django.http import HttpResponse

def client_ip(request):
    return request.META.get("REMOTE_ADDR", "unknown")

def ratelimit(name, limit=10, window=300):
    def deco(view):
        @wraps(view)
        def wrapper(request, *a, **kw):
            if request.method == "POST":
                key = f"rl:{name}:{client_ip(request)}"
                hits = [t for t in cache.get(key, []) if t > time.time() - window]
                if len(hits) >= limit:
                    return HttpResponse("Too many attempts. Please wait a few minutes and try again.", status=429)
                hits.append(time.time())
                cache.set(key, hits, window)
            return view(request, *a, **kw)
        return wrapper
    return deco
