import re
from os import getenv

from dotenv import load_dotenv
from pyrogram import filters

load_dotenv()

# MongoDB URI used by the pretender plugin.
# Uses SUKH if set, otherwise falls back to your existing DATABASE_URL.
# Never hardcode credentials here.
SUKH = getenv("SUKH") or getenv("DATABASE_URL", "")
