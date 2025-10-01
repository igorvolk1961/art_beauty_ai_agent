# telegram_bot.py

import requests
from config import Config
import logging

logger = logging.getLogger(__name__)

TELEGRAM_API_TOKEN = None
TELEGRAM_API_URL = None
WEBHOOK_URL = None
ADMIN_CHAT_ID = None

def start_telegram(telegram_bot_token, webhook_url, admin_chat_id):
    global TELEGRAM_API_TOKEN, TELEGRAM_API_URL, WEBHOOK_URL, ADMIN_CHAT_ID
    TELEGRAM_API_TOKEN = telegram_bot_token
    TELEGRAM_API_URL = f'https://api.telegram.org/bot{TELEGRAM_API_TOKEN}'
    WEBHOOK_URL = webhook_url
    ADMIN_CHAT_ID = admin_chat_id

    # Сначала удаляем старый вебхук
    delete_url = f"{TELEGRAM_API_URL}/deleteWebhook"
    delete_response = requests.get(delete_url).json()
    logger.info(f"Delete webhook response: {delete_response}")

    # Устанавливаем новый вебхук
    url = f"{TELEGRAM_API_URL}/setWebhook"
    payload = {
        'url': WEBHOOK_URL
    }
    response = requests.post(url, json=payload).json()
    logger.info(f"Webhook setup response:{response}")

    # Проверяем информацию о вебхуке
    info_url = f"{TELEGRAM_API_URL}/getWebhookInfo"
    info_response = requests.get(info_url).json()

    logger.info(f"Webhook info:{info_response}")


def send_message(chat_id, text, keyboard=None, parse_mode=None):
    """Отправка сообщения через Telegram API"""
    try:
        url = f"{TELEGRAM_API_URL}/sendMessage"
        data = {
            'chat_id': chat_id,
            'text': text
        }
        if keyboard:
            data['reply_markup'] = {
                'keyboard': keyboard,
                'resize_keyboard': True
            }
        if parse_mode:
            data["parse_mode"] = parse_mode

        response = requests.post(url, json=data, timeout=30)
        logger.info(f"Sent message to {chat_id}: {response.status_code}")
        response.raise_for_status()

        return response.json()
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        return None


def send_message_to_admin(text):
    send_message(ADMIN_CHAT_ID, text, keyboard=None, parse_mode="HTML")