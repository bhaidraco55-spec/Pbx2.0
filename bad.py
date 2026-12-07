import re
from os import getenv

from dotenv import load_dotenv
from pyrogram import filters

load_dotenv()

# Set SUKH (MongoDB URI) in your .env / hosting config vars. Never hardcode credentials here.
SUKH = getenv("SUKH", "")
