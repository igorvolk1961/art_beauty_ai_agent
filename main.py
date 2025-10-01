# main.py

from config import Config
from flask import Flask, request, jsonify
from flask_cors import CORS, cross_origin
from modules.telegram_bot import start_telegram
from modules.beauty_salon_bot import process_message, getBeautySalonTool
from modules.googl_service import initialize_sheets
from modules.ai_assistent import initialize_openai
from modules.tools_provier import getToolProvider
import os
import threading
import logging

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
allowed_origins = [
#        cfg["external_web_site_url"],
        "https://project15435586.tilda.ws",
        "https://web.telegram.org"
]
CORS(app,
     origins=allowed_origins,
     methods=["GET", "POST", "OPTIONS"],
     allow_headers=["Content-Type", "Authorization"],
     supports_credentials=False)

def run_flask(port):
    """Запуск Flask в отдельном потоке"""
    app.run(
        host='0.0.0.0',
        port=port,
        debug=True,
        threaded=True,
        use_reloader=False
    )


@app.route('/health', methods=['GET'])
def get_health():
    return {'status': 'ok'}


@app.route('/', methods=['POST'])
#@cross_origin(origins=["https://project15435586.tilda.ws", "https://web.telegram.org"])
def webhook():
    try:
        data = request.get_json()
        logger.info(f"Received: {data}")

        # Обработка сообщения от Telegram
        if 'message' in data:
            message = data['message']
            if 'chat' in message:
              chat_id = message['chat']['id']
              text = message.get('text', '')
              process_message(chat_id, text, True)

              return jsonify({"status": "ok"})
            elif 'clientId' in data:
                chat_id = data['clientId']
                text = message
                reply = process_message(chat_id, text, False)
                return {"reply":reply}
            else:
                return {"reply":"Зайдте позже"}
        else:
            logger.warning(f"Unexpected data structure: {data}")
            return jsonify({"status": "ignored"})


    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    print('Запуск приложения')
    print('=' * 50)

    with open("config.cfg", "r", encoding="utf-8") as f:
        cfg = Config(f)


    # Сначала инициализируем Telegram
    telegram_bot_token = cfg["telegram_bot_token"]
    webhook_url = cfg["webhook_url"]
    admin_chat_id = cfg["admin_chat_id"]

    # Запускаем Flask в отдельном потоке
    flask_thread = threading.Thread(
        target=run_flask,
        args=(cfg["flask_port"],),
        daemon=True
    )
    flask_thread.start()

    # Затем настраиваем Telegram webhook
    start_telegram(telegram_bot_token, webhook_url, admin_chat_id)

    # Инициализируем Google-таблицы
    filename = "google_credentials.json"
    gogle_credentials_path = os.path.abspath(filename)
    google_table_id = cfg["google_table_id"]
    initialize_sheets(gogle_credentials_path, google_table_id)

    # Инициализируем AI-ассистента
    system_prompt_path = cfg["system_prompt_path"]
    with open(system_prompt_path, "r", encoding="utf-8") as f1:
        system_prompt = f1.read()
    knowledge_base_path = cfg["knowledge_base_path"]
    with open(knowledge_base_path, "r", encoding="utf-8") as f2:
        knowledge_base = f2.read()

    toolProvider = getToolProvider(1)

    toolProvider.addTool(getBeautySalonTool())

    initialize_openai(
       ai_api_key = cfg["deepseek_api_key"],
       base_url = cfg["ai_api_base_url"],
       model_name = cfg["model_name"],
       system_prompt = system_prompt,
       knowledge_base = knowledge_base,
       max_messages_history = cfg["max_messages_history"],
       max_tool_calls = cfg["max_tool_calls"],
       stream = False
    )

    # Держим основной поток активным
    try:
        flask_thread.join()
    except KeyboardInterrupt:
        print("Приложение остановлено")