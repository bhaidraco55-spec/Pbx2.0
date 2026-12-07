"""Compatibility layer for newer Kurigram versions.

1. Newer Kurigram releases removed the old ``disable_web_page_preview`` argument
   (replaced by ``link_preview_options``). Many plugins still pass it, which raises::

       TypeError: Message.reply() got an unexpected keyword argument 'disable_web_page_preview'

2. Newer Kurigram changed the positional order of ``InlineKeyboardButton`` so
   ``InlineKeyboardButton("text", "data")`` no longer sets ``callback_data`` (the 2nd
   positional argument became ``icon_custom_emoji_id``), which raises::

       ValueError: invalid literal for int() with base 10: 'help_data:bothelp'

This module translates both at runtime, so every plugin keeps working without
editing hundreds of call sites. If the installed Kurigram already behaves the
old way, nothing is patched.
"""

import functools
import inspect

OLD = "disable_web_page_preview"
NEW = "link_preview_options"


def _convert(kwargs: dict, options_cls) -> dict:
    if OLD in kwargs:
        value = kwargs.pop(OLD)
        if value is not None and NEW not in kwargs:
            kwargs[NEW] = options_cls(is_disabled=bool(value))
    return kwargs


def _patch_async(cls, name: str, options_cls) -> None:
    original = getattr(cls, name, None)
    if original is None:
        return
    try:
        params = inspect.signature(original).parameters
    except (TypeError, ValueError):
        return
    # Only patch when the new argument exists and the old one is gone
    if OLD in params or NEW not in params:
        return

    @functools.wraps(original)
    async def wrapper(*args, **kwargs):
        return await original(*args, **_convert(kwargs, options_cls))

    setattr(cls, name, wrapper)


def _patch_init(cls, options_cls) -> None:
    original = cls.__init__
    try:
        params = inspect.signature(original).parameters
    except (TypeError, ValueError):
        return
    if OLD in params or NEW not in params:
        return

    @functools.wraps(original)
    def init(self, *args, **kwargs):
        original(self, *args, **_convert(kwargs, options_cls))

    cls.__init__ = init


def _patch_inline_button() -> None:
    """Make InlineKeyboardButton(text, callback_data) work again."""
    try:
        from pyrogram.types import InlineKeyboardButton
    except ImportError:
        return

    original = InlineKeyboardButton.__init__
    try:
        params = list(inspect.signature(original).parameters)
    except (TypeError, ValueError):
        return
    # params = [self, text, <second positional>, ...]
    if len(params) < 3 or params[2] == "callback_data":
        return

    @functools.wraps(original)
    def init(self, *args, **kwargs):
        if "callback_data" not in kwargs:
            idx = 0 if "text" in kwargs else 1
            if len(args) > idx and isinstance(args[idx], (str, bytes)):
                kwargs["callback_data"] = args[idx]
                args = args[:idx] + args[idx + 1 :]
        original(self, *args, **kwargs)

    InlineKeyboardButton.__init__ = init


def apply_compat() -> None:
    _patch_inline_button()

    try:
        from pyrogram import Client
        from pyrogram.types import CallbackQuery, InputTextMessageContent, Message
        from pyrogram.types import LinkPreviewOptions
    except ImportError:
        # Older Pyrogram/Kurigram without LinkPreviewOptions: old argument still works
        return

    for name in ("reply", "reply_text", "edit", "edit_text"):
        _patch_async(Message, name, LinkPreviewOptions)

    for name in ("send_message", "edit_message_text", "edit_inline_text"):
        _patch_async(Client, name, LinkPreviewOptions)

    _patch_async(CallbackQuery, "edit_message_text", LinkPreviewOptions)
    _patch_init(InputTextMessageContent, LinkPreviewOptions)
