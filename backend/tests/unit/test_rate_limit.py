from app.core.security import (
    RateBucket,
    SlidingWindowRateLimiter,
    extract_client_ip,
    resolve_rate_bucket,
)


class _FakeClock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def test_rate_limiter_blocks_after_limit_and_recovers_after_window() -> None:
    clock = _FakeClock()
    limiter = SlidingWindowRateLimiter(window_seconds=60, clock=clock)

    assert limiter.check(client_ip="10.0.0.1", bucket=RateBucket.UPLOAD, limit=2).allowed is True
    clock.advance(10)
    assert limiter.check(client_ip="10.0.0.1", bucket=RateBucket.UPLOAD, limit=2).allowed is True

    blocked = limiter.check(client_ip="10.0.0.1", bucket=RateBucket.UPLOAD, limit=2)
    assert blocked.allowed is False
    assert blocked.retry_after_seconds == 50

    clock.advance(51)
    assert limiter.check(client_ip="10.0.0.1", bucket=RateBucket.UPLOAD, limit=2).allowed is True


def test_trusted_proxy_ip_extraction_ignores_leftmost_spoofed_header() -> None:
    ip = extract_client_ip(
        direct_host="127.0.0.1",
        forwarded_for="9.9.9.9, 203.0.113.5",
        trusted_proxy_count=1,
    )
    assert ip == "203.0.113.5"

    direct = extract_client_ip(
        direct_host="198.51.100.2",
        forwarded_for="9.9.9.9",
        trusted_proxy_count=0,
    )
    assert direct == "198.51.100.2"


def test_bucket_resolution_matches_api_spec() -> None:
    assert resolve_rate_bucket("GET", "/api/v1/health") is None
    assert resolve_rate_bucket("GET", "/api/v1/session") is RateBucket.POLL
    assert resolve_rate_bucket("GET", "/api/v1/jobs/abc123") is RateBucket.POLL
    assert resolve_rate_bucket("GET", "/api/v1/jobs/abc123/artifacts.zip") is RateBucket.DOWNLOAD
    assert resolve_rate_bucket("POST", "/api/v1/dataset") is RateBucket.UPLOAD
    assert resolve_rate_bucket("POST", "/api/v1/jobs") is RateBucket.JOB_CREATE
    assert resolve_rate_bucket("DELETE", "/api/v1/session") is RateBucket.DEFAULT
