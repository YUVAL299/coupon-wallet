"""Turning a message or photo into coupon fields.

``ExtractedCoupon`` is what any extractor returns. ``CouponExtractor`` is the interface;
the Claude version lives in ``coupon_wallet.infrastructure.llm``. Nothing here trusts the
extractor: ``to_coupon`` re-validates every field before a Coupon is built.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from coupon_wallet.domain.coupon import Coupon
from coupon_wallet.domain.errors import DomainError, InvalidCouponValueError
from coupon_wallet.domain.value import CouponValue, ValueKind

MAX_IMAGE_BYTES = 5 * 1024 * 1024
ImageMediaType = Literal["image/jpeg", "image/png", "image/webp"]
ALLOWED_IMAGE_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})


class ExtractionError(DomainError):
    """The extractor could not produce a usable result."""


class ExtractedCoupon(BaseModel):
    """Fields read from a message. This class is also the JSON schema sent to the model."""

    is_coupon: bool = Field(description="False if the input is not a coupon, voucher or gift card")
    store: str | None = Field(description="Store or brand name, as written (Hebrew or English)")
    title: str | None = Field(description="Short description of the offer, in Hebrew")
    code: str | None = Field(description="Coupon code exactly as written, or null if none")
    value_kind: Literal["amount", "percent"] | None
    value_number: float | None = Field(description="The amount or the percent, e.g. 50 or 20")
    currency: str | None = Field(
        description="ISO 4217 code for amounts, e.g. ILS; null for percent"
    )
    expires_on: str | None = Field(description="Expiry date as YYYY-MM-DD, or null if not stated")
    conditions: str | None = Field(description="Conditions such as minimum purchase, in Hebrew")
    confidence: Literal["high", "medium", "low"]


@dataclass(frozen=True, slots=True)
class ImageInput:
    data: bytes
    media_type: ImageMediaType

    def __post_init__(self) -> None:
        if self.media_type not in ALLOWED_IMAGE_TYPES:
            raise ExtractionError(f"unsupported image type {self.media_type}")
        if not self.data or len(self.data) > MAX_IMAGE_BYTES:
            raise ExtractionError("image is empty or too large")


class CouponExtractor(ABC):
    @abstractmethod
    async def extract(
        self, *, text: str | None, image: ImageInput | None, today: date
    ) -> ExtractedCoupon: ...


def to_coupon(
    extracted: ExtractedCoupon,
    *,
    owner_id: UUID,
    today: date,
    image_file_id: str | None = None,
) -> Coupon:
    """Build a Coupon from extracted fields, dropping anything that fails validation."""
    if not extracted.is_coupon or not (extracted.store and extracted.store.strip()):
        raise ExtractionError("not a coupon or no store found")

    return Coupon(
        owner_id=owner_id,
        store=_clean(extracted.store, 200) or "",
        title=_clean(extracted.title, 500),
        code=_clean(extracted.code, 200),
        value=_parse_value(extracted),
        expires_on=_parse_date(extracted.expires_on),
        conditions=_clean(extracted.conditions, 2000),
        image_file_id=image_file_id,
    )


def _clean(value: str | None, limit: int) -> str | None:
    if value is None:
        return None
    value = " ".join(value.split())[:limit]
    return value or None


def _parse_value(extracted: ExtractedCoupon) -> CouponValue | None:
    if extracted.value_kind is None or extracted.value_number is None:
        return None
    try:
        number = Decimal(str(extracted.value_number)).quantize(Decimal("0.01"))
        currency = (extracted.currency or "ILS").upper()
        if extracted.value_kind == "percent":
            return CouponValue(ValueKind.PERCENT, number)
        return CouponValue(ValueKind.AMOUNT, number, currency)
    except (InvalidCouponValueError, InvalidOperation):
        return None


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None
