"""Tests for the Claude extractor using a fake client, so no API key or network is needed."""

from datetime import date
from types import SimpleNamespace
from typing import Any

import anthropic
import httpx2
import pytest

from coupon_wallet.domain.extraction import ExtractedCoupon, ExtractionError, ImageInput
from coupon_wallet.infrastructure.llm import ClaudeCouponExtractor
from coupon_wallet.infrastructure.llm.claude_extractor import SYSTEM_PROMPT

RESULT = ExtractedCoupon(
    is_coupon=True,
    store="IKEA",
    title=None,
    code="IK10",
    value_kind="percent",
    value_number=10,
    currency=None,
    expires_on=None,
    conditions=None,
    confidence="high",
)


class FakeMessages:
    def __init__(self, response: Any = None, error: Exception | None = None) -> None:
        self.response = response
        self.error = error
        self.kwargs: dict[str, Any] = {}

    async def parse(self, **kwargs: Any) -> Any:
        self.kwargs = kwargs
        if self.error:
            raise self.error
        return self.response


def fake_client(messages: FakeMessages) -> Any:
    return SimpleNamespace(beta=SimpleNamespace(messages=messages))


def ok_response() -> Any:
    return SimpleNamespace(stop_reason="end_turn", parsed_output=RESULT)


async def test_sends_text_image_and_schema() -> None:
    messages = FakeMessages(ok_response())
    extractor = ClaudeCouponExtractor(fake_client(messages), model="claude-opus-5-5")

    result = await extractor.extract(
        text="10% הנחה", image=ImageInput(b"jpg", "image/jpeg"), today=date(2026, 12, 12)
    )

    assert result == RESULT
    kw = messages.kwargs
    assert kw["model"] == "claude-opus-5-5"
    assert kw["system"] == SYSTEM_PROMPT
    assert kw["output_format"] is ExtractedCoupon
    blocks = kw["messages"][0]["content"]
    assert blocks[0]["type"] == "image"
    assert "2026-12-12" in blocks[1]["text"]
    assert "10% הנחה" in blocks[1]["text"]
    assert kw["fallbacks"] == "default"  # refusal fallback on for Opus


async def test_no_fallback_param_for_haiku() -> None:
    messages = FakeMessages(ok_response())
    extractor = ClaudeCouponExtractor(fake_client(messages), model="claude-haiku-5-5")
    await extractor.extract(text="x", image=None, today=date(2026, 12, 12))
    assert "fallbacks" not in messages.kwargs


async def test_today_is_not_in_system_prompt_so_it_can_be_cached() -> None:
    assert "2026" not in SYSTEM_PROMPT


async def test_refusal_becomes_extraction_error() -> None:
    messages = FakeMessages(SimpleNamespace(stop_reason="refusal", parsed_output=None))
    extractor = ClaudeCouponExtractor(fake_client(messages))
    with pytest.raises(ExtractionError):
        await extractor.extract(text="x", image=None, today=date(2026, 12, 12))


async def test_api_error_becomes_extraction_error() -> None:
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    messages = FakeMessages(error=anthropic.APIConnectionError(request=request))
    extractor = ClaudeCouponExtractor(fake_client(messages))
    with pytest.raises(ExtractionError):
        await extractor.extract(text="x", image=None, today=date(2026, 12, 12))


async def test_empty_input_is_rejected_without_calling_api() -> None:
    messages = FakeMessages(ok_response())
    extractor = ClaudeCouponExtractor(fake_client(messages))
    with pytest.raises(ExtractionError):
        await extractor.extract(text="", image=None, today=date(2026, 12, 12))
    assert messages.kwargs == {}
