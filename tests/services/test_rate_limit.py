from coupon_wallet.services import RateLimiter


def test_blocks_after_limit_and_recovers() -> None:
    now = [0.0]
    limiter = RateLimiter(max_events=2, per_seconds=60, clock=lambda: now[0])
    assert limiter.allow("a")
    assert limiter.allow("a")
    assert not limiter.allow("a")
    assert limiter.allow("b")  # other users are unaffected
    now[0] = 61
    assert limiter.allow("a")
