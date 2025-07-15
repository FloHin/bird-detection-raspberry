from dotenv import load_dotenv
from telegram import Bot
import os
import asyncio

print("Start python...")

load_dotenv()

TELEGRAM_API_BOT = os.getenv('TELEGRAM_API_BOT')
TELEGRAM_API_USER_ID = os.getenv('TELEGRAM_API_USER_ID')

import requests
message = "hello from your telegram bot"
url = f"https://api.telegram.org/bot{TELEGRAM_API_BOT}/sendMessage?chat_id={TELEGRAM_API_USER_ID}&text={message}"
print(requests.get(url).json()) # this sends the message


bot = Bot(token=TELEGRAM_API_BOT)
asyncio.run(bot.send_message(chatId=TELEGRAM_API_USER_ID, text='USP-Python has started up!'))
