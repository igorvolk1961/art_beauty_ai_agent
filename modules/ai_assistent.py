# ai_assistant.py

from openai import OpenAI
from datetime import date
import logging
from modules.tools_provier import getToolProvider, toolProvider

logger = logging.getLogger(__name__)

# Глобальные переменные для хранения состояния AI клиента

ai_client = None

# Словарь для хранения истории чатов по user_id
ai_chats = {}

# Конфигурация по умолчанию
base_url = "https://api.deepseek.com"
model_name = "deepseek-chat"
CONFIG= {
   "system_prompt": "",
   "knowledge_base": "",
   "max_messages_history": 20,
   "max_tool_calls": 5,
   "stream": False
}

toolProvider = getToolProvider()

def initialize_openai(ai_api_key, base_url, model_name, system_prompt, knowledge_base,
                      max_messages_history, max_tool_calls, stream):
    """
    Инициализация OpenAI Assistant API

    Args:
        ai_api_key: API ключ для доступа к сервису
        base_url: URL API (по умолчанию "https://api.deepseek.com")
        model_name: название модели (по умолчанию "deepseek-chat")
        system_prompt: Системный промпт для ассистента
        knowledge_base: База знаний для ассистента
        max_messages_history: максимальное количество сообщений в истории (по умолчанию 20)
        max_tool_calls: максимальное количество вызовов инструментов за один запрос (по умолчанию 5)
        stream: использовать ли потоковую передачу (по умолчанию False)
    """
    global ai_client, Config

    try:
        ai_client = OpenAI(
            api_key=ai_api_key,
            base_url=base_url
        )
        global CONFIG
        CONFIG["model_name"] = model_name
        CONFIG["system_prompt"] = system_prompt
        CONFIG["knowledge_base"] = knowledge_base
        CONFIG["max_messages_history"] = max_messages_history
        CONFIG["max_tool_calls"] = max_tool_calls
        CONFIG["stream"] = stream

        logger.info(
            f"AI Assistant API успешно инициализирован. Модель: {model_name}, URL: {base_url}")
        logger.info(
            f"Конфигурация: max_messages_history={max_messages_history}, max_tool_calls={max_tool_calls}")

        return True
    except Exception as e:
        logger.error(f"Ошибка при инициализации OpenAI: {str(e)}")
        ai_client = None
        return False


def get_openai_assistant_reply(user_id: int, message: str) -> str:
    """
    Получает ответ от OpenAI Assistant с поддержкой инструментов

    Args:
        user_id: ID пользователя для изоляции истории чатов
        message: Сообщение от пользователя

    Returns:
        str: Ответ ассистента или сообщение об ошибке
    """
    try:
        logger.info(f"Обработка сообщения от пользователя {user_id}: {message}")

        # Проверяем инициализацию клиента и конфигурации
        if ai_client is None or 'CONFIG' not in globals():
            logger.error("AI клиент не инициализирован")
            return "Извините, сервис временно недоступен."

        # Проверяем подключение к OpenAI
        try:
            models = ai_client.models.list()
            logger.debug(f"Успешное подключение к OpenAI. Доступные модели: {[model.id for model in models]}")
        except Exception as e:
            logger.error(f"Ошибка подключения к OpenAI API: {str(e)}")
            return "Извините, произошла ошибка подключения к сервису."

        # Получаем или создаем тред для пользователя
        if user_id not in ai_chats:
            logger.info(f"Создание нового чата для пользователя {user_id}")
            ai_chat = [
                {
                    "role": "system",
                    "content": CONFIG["system_prompt"] + f"""

Используй следующую информацию: 

Сегодня {date.today()}, день недели: {date.today().strftime('%A')}

Вопросы и ответы:
{CONFIG["knowledge_base"]}
"""
                }
            ]
            ai_chats[user_id] = ai_chat
        else:
            logger.debug(f"Использование существующей истории чата для пользователя {user_id}")

        messages = ai_chats[user_id]
        messages.append({"role": "user", "content": message})

        logger.debug(f"Отправка запроса к AI с {len(messages)} сообщениями в истории")

        # Первый запрос к AI
        response = ai_client.chat.completions.create(
            model=CONFIG["model_name"],
            messages=messages,
            tools=toolProvider.getTools(),
            stream=CONFIG["stream"]
        )

        llm_message = response.choices[0].message
        messages.append(llm_message)

        logger.debug(f"Получен ответ от AI. Tool calls: {len(llm_message.tool_calls) if llm_message.tool_calls else 0}")

        # Обработка tool calls (если AI запросил использование инструментов)
        tool_call_count = 0
        while llm_message.tool_calls and len(llm_message.tool_calls) > 0:
            logger.info(f"Обработка tool call #{tool_call_count}")

            # Проверяем ограничение по количеству вызовов инструментов
            if tool_call_count > CONFIG["max_tool_calls"]:
                logger.warning(
                    f"Превышено максимальное количество tool calls ({CONFIG['max_tool_calls']}) для пользователя {user_id}. Функция не выполнена")
                break
            tool_call_count += 1

            toolData = llm_message.tool_calls[0]
            logger.debug(f"Вызов инструмента: {toolData.function.name}")

            # Вызываем инструмент через провайдер
            tool_result = toolProvider.callTool(toolData)
            logger.debug(f"Результат инструмента: {tool_result}")

            # Добавляем результат вызова инструмента в историю
            bot_message = {
                "role": "tool",
                "tool_call_id": toolData.id,
                "content": str(tool_result)
            }
            messages.append(bot_message)

            # Повторный запрос к AI с результатами инструмента
            response = ai_client.chat.completions.create(
                model=CONFIG["model_name"],
                messages=messages,
                tools=toolProvider.getTools(),
                stream=CONFIG["stream"]
            )
            llm_message = response.choices[0].message
            messages.append(llm_message)

        answer = llm_message.content
        logger.info(
            f"Успешно сгенерирован ответ для пользователя {user_id}. Длина ответа: {len(answer)} символов, tool calls: {tool_call_count}")

        # Очистка истории (для предотвращения переполнения)
        if len(messages) > CONFIG["max_messages_history"]:
            logger.debug(
                f"Очистка истории чата для пользователя {user_id} с {len(messages)} до {CONFIG['max_messages_history']} сообщений")
            # Сохраняем системное сообщение и последние сообщения
            system_message = messages[0] if messages else None
            recent_messages = messages[-(CONFIG["max_messages_history"] - 1):] if system_message else messages[-CONFIG[
                "max_messages_history"]:]

            if system_message:
                ai_chats[user_id] = [system_message] + recent_messages
            else:
                ai_chats[user_id] = recent_messages

        return answer

    except Exception as e:
        logger.error(f"Критическая ошибка при общении с Assistant для пользователя {user_id}: {str(e)}", exc_info=True)
        return "Извините, произошла ошибка при обработке вашего запроса."


logger.info("Модуль AI Assistant загружен")