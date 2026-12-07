"""Compatibility layer for newer Kurigram versions.

Newer Kurigram releases removed the old ``disable_web_page_preview`` argument
(it was replaced by ``link_preview_options``). A lot of plugins in this repo still
pass ``disable_web_page_preview=...``, which raises::

    TypeError: Message.reply() got an unexpected keyword argument 'disable_web_page_preview'

This module translates the old argument to the new one at runtime, so every
plugin keeps working without editing hundreds of call sites. If the installed
Kurigram still supports the old argument, nothing is patched.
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


def apply_compat() -> None:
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
