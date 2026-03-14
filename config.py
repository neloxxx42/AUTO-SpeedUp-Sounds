import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", 50))
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

# Доступные коэффициенты ускорения
SPEED_FACTORS = {
    "1.25x": 1.25,
    "1.5x": 1.5,
    "2.0x": 2.0,
    "свой": "custom"
}
