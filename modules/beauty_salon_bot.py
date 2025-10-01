from modules.telegram_bot import send_message, send_message_to_admin
from modules.googl_service import save_application_to_sheets
from modules.ai_assistent import get_openai_assistant_reply
import logging

logger = logging.getLogger(__name__)

# Состояния пользователей
user_states = {}
widget_states = {}

KEYBORD1 = [["Быстрая запись", "Консультация"]]
KEYBORD2 = [["Отменить"]]


def process_message(chat_id, text, is_telegram_bot):
    logger.info(f"Processing message from {chat_id}: {text}")

    if text == '/start':
        send_message(chat_id,
"""Приветcтвую Вас в чате салона красоты \"ArtBeauty\".
Выберите, пожалуйста, нужное действие в меню, либо напишите, что бы Вы хотели
""", KEYBORD1)
    if text == 'Быстрая запись':
        user_states[chat_id] = {'mode': 'booking', 'step': 'name', 'data': {}}
        send_message(chat_id,"Как Вас зовут?", KEYBORD2)
    elif text == 'Консультация':
        user_states[chat_id] = {'mode': 'consult'}
        send_message(chat_id, "Задайте, пожалуйста, ваш вопрос по услугам салона:")
    elif text == 'Отменить':
        del user_states[chat_id]
        send_message(chat_id,
    """У Вас есть какие-то вопросы?
    Выберите, пожалуйста, нужное действие в меню, либо напишите, что бы Вы хотели
        """, KEYBORD1)
    elif chat_id in user_states:  # Выполняется быстрая запись
        state = user_states[chat_id]
        if state['mode'] == 'booking':
          step = state['step']
        if step == 'name':
            state['data']['name'] = text
            state['step'] = 'phone'
            send_message(chat_id, f"Очень приятно, {text}! Введите, пожалуйста, Ваш номер телефона:", KEYBORD2)
        elif step == 'phone':
            state['data']['phone'] = text
            state['step'] = 'service'
            send_message(chat_id, "Какую услугу Вы хотите получить?", KEYBORD2)
        elif step == 'service':
            state['data']['service'] = text
            state['step'] = 'date'
            send_message(chat_id, "Когда вам удобно прийти? (например, завтра в 14:00)", KEYBORD2)
        elif step == 'date':
            state['data']['date'] = text
            state['step'] = 'master'
            send_message(chat_id,
                         "Выберите, пожалуйста, категорию мастера:\n1. Стилист\n2. Топ-Стилист\n3. Ведущий Стилист\n4. Арт-Директор",
                         KEYBORD2)
        elif step == 'master':
            state['data']['master'] = text
            state['step'] = 'comment'
            send_message(chat_id,
                         "Есть ли у Вас какие-нибудь дополнительные пожелания?", KEYBORD2)
        elif step == 'comment':
            state['data']['comment'] = text
            state['step'] = ''

            # Завершаем запись и сохраняем в Google Sheets
            try:
                from datetime import datetime

                booking_info = save_booking_data(state['data']['name'], state['data']['phone'], state['data']['service'],
                                                 state['data']['date'], state['data']['master'], state['data']['comment'])
                reply = f"""
Отлично! Ваша заявка принята:

{booking_info}

Мы свяжемся с вами в ближайшее время для подтверждения записи!
        """

                keyboard = [['Быстрая запись'], ['Консультация']]
                send_message(chat_id, reply, keyboard)

                logger.info(f"Booking completed and saved: {state['data']}")
                del user_states[chat_id]  # Быстрая запись завершена

            except Exception as e:
                logger.error(f"Error saving booking: {e}")
                del user_states[chat_id]
        else:
           reply = get_openai_assistant_reply(user_id=chat_id, message=text)
           send_message(chat_id, reply, KEYBORD1)
        return ""
    else:
       reply = get_openai_assistant_reply(user_id=chat_id, message=text)
       if is_telegram_bot:
         send_message(chat_id, reply, KEYBORD1)
       logger.debug(f"assistant reply: {reply}")
       return reply




def save_booking_data(name: str, phone: str, service: str, datetime: str, master_category: str, comment: str = None):
    """
    Функция для сохранения данных бронирования
    """
    booking_data = {
        'name': name,
        'phone': phone,
        'service': service,
        'datetime': datetime,
        'master': master_category,
        'comment': comment if comment else ''
    }

    # Сохраняем в Google Sheets
    if save_application_to_sheets(booking_data):
        # Формируем сообщение для клиента
        booking_info = f"""
Имя: {booking_data['name']}
Телефон: {booking_data['phone']}
Услуга: {booking_data['service']}
Дата: {booking_data['datetime']}
Мастер: {booking_data['master']}
Комментарии: {booking_data['comment']}
"""

        # Отправляем уведомление админу
        admin_text = f"""
НОВАЯ ЗАЯВКА через бота!

{booking_info}
"""
        send_message_to_admin(admin_text.strip())

        return booking_info.strip()
    else:
        return "Извините, произошла ошибка при сохранении записи. Пожалуйста, попробуйте позже или свяжитесь с нами по телефону."

class BeautySalonTool:
    def getToolName(self):
        return "create_record_in_google_sheets"

    def getToolDescription(self):
        return {
        "type": "function",
        "function": {
            "name": "create_record_in_google_sheets",
            "description": "Сделать в GoogolSheets запись клиента на обслуживание в Салоне Красоты.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Имя клиента",
                    },
                    "phone": {
                        "type": "string",
                        "description": "Телефон клиента",
                    },
                    "service": {
                        "type": "string",
                        "description": "Ожидаемая услуга",
                    },
                    "datetime": {
                        "type": "string",
                        "description": "Дата и время обсоуживания",
                    },
                    "master": {
                        "type": "string",
                        "description": "Категория мастера",
                    },
                    "comment": {
                        "type": "string",
                        "description": "Комментарии",
                    }
                },
                "required": ["name", "phone", "service", "date", "master"]
            },
        }
    }

    def call(self, parameters):
        try:
          if (verify_phone_number(parameters["phone"])):

            result =  save_booking_data(parameters["name"],
                                 parameters["phone"],
                                 parameters["service"],
                                 parameters["datetime"],
                                 parameters["master"],
                                 parameters["comment"] if "comment" in parameters else None)
            return result
          else:
            logger.info("Не верный номер телефона. Не удалось сохранить данные")
            return "Не верный номер телефона. Не удалось сохранить данные"
        except Exception as e:
            logger.info("Не удалось сохранить данные")
            return "Не удалось сохранить данные";


def getBeautySalonTool():
    return BeautySalonTool()


import re


def verify_phone_number(phone_str):
    """
    Проверяет валидность номера телефона.

    Параметры:
        phone_str (str): Строка с номером телефона для проверки

    Возвращает:
        bool: True если номер валиден, иначе False
    """
    pattern = r'^(\+7|8)?[-\s]?(\(\d{3}\)|\d{3})?[-\s]?(\d{3}[-\s]?\d{2}[-\s]?\d{2}|\d{3}[-\s]?\d{4})$'
    return bool(re.match(pattern, phone_str.strip()))

