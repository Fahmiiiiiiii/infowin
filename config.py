import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Telegram Bot Token
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# API URLs
API_SEND_CODE_URL = os.getenv("API_SEND_CODE_URL")
API_REGISTER_URL = os.getenv("API_REGISTER_URL")
API_LOGIN_URL = "https://www.didihub222.org/api/main/user/email/login"
API_AMPLOP_TAKE_URL = "https://www.didihub222.org/api/main/redPackage/take"
API_WINGGO_URL = "https://didihub9.top/api/main/lottery/rounds?page=1&count=10&type=2"
API_USER_INFO_URL = "https://www.didihub222.org/api/main/user/info" # New API URL
