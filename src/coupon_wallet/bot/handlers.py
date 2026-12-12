"""Telegram handlers. They translate Telegram updates into service calls and back.

No business rules live here: those are in the services and the domain classes.
Database calls are synchronous and quick; the slow LLM call is awaited.
"""

from __future__ import annotations

import logging
import secrets
from typing import Any, cast
from uuid import UUID

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatAction, ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from coupon_wallet.bot import presenter, texts
from coupon_wallet.domain import (
    Coupon,
    CouponNotFoundError,
    InvalidCouponStateError,
    InvalidInviteError,
    NotAllowedError,
    User,
)
from coupon_wallet.domain.extraction import ExtractionError, ImageInput
from coupon_wallet.services import (
    AccessService,
    Clock,
    CouponIntakeService,
    RateLimiter,
    WalletService,
)

log = logging.getLogger(__name__)

MAX_TEXT_LENGTH = 4000
MAX_PENDING_DRAFTS = 5


class CouponBot:
    """Registers the handlers and holds the services they call."""

    def __init__(
        self,
        access: AccessService,
        intake: CouponIntakeService,
        wallet: WalletService,
        limiter: RateLimiter,
        clock: Clock | None = None,
    ) -> None:
        self._access = access
        self._intake = intake
        self._wallet = wallet
        self._limiter = limiter
        self._clock = clock or Clock()

    def register(self, app: Application[Any, Any, Any, Any, Any, Any]) -> None:
        private = filters.ChatType.PRIVATE
        app.add_handler(CommandHandler("start", self.start, filters=private))
        app.add_handler(CommandHandler("help", self.help, filters=private))
        app.add_handler(CommandHandler("list", self.list_coupons, filters=private))
        app.add_handler(CommandHandler("invite", self.invite, filters=private))
        app.add_handler(MessageHandler(private & (filters.TEXT & ~filters.COMMAND), self.on_text))
        app.add_handler(MessageHandler(private & filters.PHOTO, self.on_photo))
        app.add_handler(CallbackQueryHandler(self.on_button))
        app.add_error_handler(self.on_error)

    async def on_error(self, update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        # Log the error type only: messages may contain coupon codes.
        log.error("handler failed: %s", type(context.error).__name__, exc_info=context.error)
        if isinstance(update, Update) and update.effective_message:
            await update.effective_message.reply_text(texts.EXTRACTION_FAILED)

    # --- commands ------------------------------------------------------------

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        tg_user, message = update.effective_user, update.effective_message
        if tg_user is None or message is None:
            return
        code = context.args[0] if context.args else None
        try:
            user = self._access.register(tg_user.id, tg_user.first_name or "", code)
        except InvalidInviteError:
            await message.reply_text(texts.INVALID_INVITE if code else texts.NOT_INVITED)
            return
        await message.reply_text(texts.WELCOME.format(name=user.display_name))

    async def help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if await self._user(update) and update.effective_message:
            await update.effective_message.reply_text(texts.HELP)

    async def invite(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = await self._user(update)
        message = update.effective_message
        if user is None or message is None:
            return
        try:
            invite = self._access.create_invite(user)
        except NotAllowedError:
            await message.reply_text(texts.ADMIN_ONLY)
            return
        await message.reply_text(
            texts.INVITE_CREATED.format(code=invite.code), parse_mode=ParseMode.HTML
        )

    async def list_coupons(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        user = await self._user(update)
        message = update.effective_message
        if user is None or message is None:
            return
        coupons = self._wallet.list_active(user)
        if not coupons:
            await message.reply_text(texts.LIST_EMPTY)
            return
        today = self._clock.today_in(user.timezone)
        await message.reply_text(texts.LIST_TITLE.format(count=len(coupons)))
        for coupon in coupons:
            await message.reply_text(
                presenter.coupon_card(coupon, today),
                parse_mode=ParseMode.HTML,
                reply_markup=_manage_buttons(coupon.id),
            )

    # --- new coupons ---------------------------------------------------------

    async def on_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        message = update.effective_message
        if message is None or not message.text:
            return
        await self._read_coupon(update, context, text=message.text[:MAX_TEXT_LENGTH])

    async def on_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        message = update.effective_message
        if message is None or not message.photo:
            return
        photo = message.photo[-1]  # the largest size Telegram offers
        try:
            file = await photo.get_file()
            data = bytes(await file.download_as_bytearray())
            image = ImageInput(data=data, media_type="image/jpeg")  # Telegram photos are JPEG
        except ExtractionError:
            await message.reply_text(texts.IMAGE_TOO_LARGE)
            return
        await self._read_coupon(
            update,
            context,
            text=message.caption,
            image=image,
            image_file_id=photo.file_id,
        )

    async def _read_coupon(
        self,
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        *,
        text: str | None,
        image: ImageInput | None = None,
        image_file_id: str | None = None,
    ) -> None:
        user = await self._user(update)
        message = update.effective_message
        if user is None or message is None:
            return
        if not self._limiter.allow(user.id):
            await message.reply_text(texts.RATE_LIMITED)
            return

        await message.chat.send_action(ChatAction.TYPING)
        try:
            result = await self._intake.read(
                user, text=text, image=image, image_file_id=image_file_id
            )
        except ExtractionError as exc:
            log.info("extraction failed: %s", exc)
            not_coupon = "not a coupon" in str(exc)
            await message.reply_text(texts.NOT_A_COUPON if not_coupon else texts.EXTRACTION_FAILED)
            return

        warnings = []
        if result.low_confidence:
            warnings.append(texts.WARN_LOW_CONFIDENCE)
        if result.duplicate_of:
            warnings.append(texts.WARN_DUPLICATE)
        if result.already_expired:
            warnings.append(texts.WARN_EXPIRED)

        draft_id = _store_draft(context, result.coupon)
        today = self._clock.today_in(user.timezone)
        await message.reply_text(
            presenter.confirmation(result.coupon, today, warnings),
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(texts.BTN_SAVE, callback_data=f"save:{draft_id}"),
                        InlineKeyboardButton(
                            texts.BTN_DISCARD, callback_data=f"discard:{draft_id}"
                        ),
                    ]
                ]
            ),
        )

    # --- buttons -------------------------------------------------------------

    async def on_button(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        if query is None or not query.data:
            return
        await query.answer()
        user = await self._user(update)
        if user is None:
            return
        action, _, arg = query.data.partition(":")

        async def reply(text: str) -> None:
            if update.effective_message:
                await update.effective_message.reply_text(text)

        if action in {"save", "discard"}:
            coupon = _pop_draft(context, arg)
            if coupon is None:
                await query.edit_message_reply_markup(None)
                await reply(texts.DRAFT_GONE)
                return
            if action == "save":
                self._intake.save(user, coupon)
            await query.edit_message_reply_markup(None)
            await reply(texts.SAVED if action == "save" else texts.DISCARDED)
            return

        coupon_id = _parse_uuid(arg)
        if coupon_id is None:
            return
        try:
            if action == "used":
                self._wallet.mark_used(user, coupon_id)
                await query.edit_message_reply_markup(None)
                await reply(texts.MARKED_USED)
            elif action == "del":
                await query.edit_message_reply_markup(_confirm_delete_buttons(coupon_id))
            elif action == "delok":
                self._wallet.delete(user, coupon_id)
                await query.edit_message_text(texts.DELETED)
            elif action == "keep":
                await query.edit_message_reply_markup(_manage_buttons(coupon_id))
        except CouponNotFoundError:
            await query.edit_message_text(texts.NOT_FOUND)
        except InvalidCouponStateError:
            await query.edit_message_reply_markup(None)
            await reply(texts.ALREADY_CHANGED)

    # --- helpers -------------------------------------------------------------

    async def _user(self, update: Update) -> User | None:
        """The registered user, or None after telling an unknown person the bot is invite-only."""
        tg_user = update.effective_user
        if tg_user is None:
            return None
        user = self._access.identify(tg_user.id)
        if user is None and update.effective_message:
            await update.effective_message.reply_text(texts.NOT_INVITED)
        return user


def _manage_buttons(coupon_id: UUID) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(texts.BTN_USED, callback_data=f"used:{coupon_id}"),
                InlineKeyboardButton(texts.BTN_DELETE, callback_data=f"del:{coupon_id}"),
            ]
        ]
    )


def _confirm_delete_buttons(coupon_id: UUID) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(texts.BTN_CONFIRM_DELETE, callback_data=f"delok:{coupon_id}"),
                InlineKeyboardButton(texts.BTN_KEEP, callback_data=f"keep:{coupon_id}"),
            ]
        ]
    )


def _drafts(context: ContextTypes.DEFAULT_TYPE) -> dict[str, Coupon]:
    user_data = cast(dict[str, Any], context.user_data)
    return cast(dict[str, Coupon], user_data.setdefault("drafts", {}))


def _store_draft(context: ContextTypes.DEFAULT_TYPE, coupon: Coupon) -> str:
    """Keep an unsaved coupon in memory until the user taps Save or Discard."""
    drafts = _drafts(context)
    while len(drafts) >= MAX_PENDING_DRAFTS:
        drafts.pop(next(iter(drafts)))
    draft_id = secrets.token_urlsafe(8)
    drafts[draft_id] = coupon
    return draft_id


def _pop_draft(context: ContextTypes.DEFAULT_TYPE, draft_id: str) -> Coupon | None:
    return _drafts(context).pop(draft_id, None)


def _parse_uuid(value: str) -> UUID | None:
    try:
        return UUID(value)
    except ValueError:
        return None
