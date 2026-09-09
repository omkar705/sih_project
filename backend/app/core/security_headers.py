"""Defensive API security headers middleware for hardened offline deployments.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Header Ownership Architecture:
- Nginx (Edge / Ingress Reverse Proxy): Owns browser-facing document security headers,
  including Content-Security-Policy (CSP), Strict-Transport-Security (HSTS),
  Permissions-Policy, and Referrer-Policy.
- FastAPI (Backend Application Server): Owns API-level payload headers, specifically
  MIME-sniffing prevention (X-Content-Type-Options), framing defense (X-Frame-Options),
  and investigative payload cache prevention (Cache-Control: no-store).
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Injects defensive API-level HTTP security headers into all API responses."""

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next) -> Response:
        response: Response = await call_next(request)

        # Prevent MIME-type sniffing on API JSON responses
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Frame protection / clickjacking defense
        response.headers["X-Frame-Options"] = "DENY"

        # Prevent browser or intermediate caching of sensitive investigative intelligence payloads
        if "Cache-Control" not in response.headers:
            response.headers["Cache-Control"] = "no-store, max-age=0"

        return response
