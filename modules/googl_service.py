import os
from google.oauth2 import service_account
from googleapiclient.discovery import build
import logging

logger = logging.getLogger(__name__)

sheets_service = None
GOOGLE_SHEETS_SPREADSHEET_ID = None

def initialize_sheets(credentials_path, google_sheets_id):
    """Инициализация Google Sheets API"""
    global sheets_service, GOOGLE_SHEETS_SPREADSHEET_ID
    GOOGLE_SHEETS_SPREADSHEET_ID = google_sheets_id
    try:
        if not os.path.exists(credentials_path):
            raise FileNotFoundError(f"Файл учетных данных Google Sheets не найден: {credentials_path}")

        scopes = ['https://www.googleapis.com/auth/spreadsheets']

        creds = service_account.Credentials.from_service_account_file(
            credentials_path, scopes=scopes
        )

        sheets_service = build('sheets', 'v4', credentials=creds)
        logger.info("Google Sheets API успешно инициализирован")
        return True
    except Exception as e:
        logger.error(f"Ошибка при инициализации Google Sheets: {str(e)}")
        sheets_service = None
        return False


def save_application_to_sheets(data: dict):
    """
    Сохраняет заявку в Google Таблицу.
    Колонки:
    A - Имя
    B - Телефон
    C - Желаемая услуга
    D - Дата и время желаемой записи
    E - Категория мастера
    F - Комментарии/пожелания
    """
    try:
        logger.info(f"Attempting to save to Google Sheets: {data}")

        # Подготовка данных в правильном порядке согласно заголовкам таблицы
        row = [
            data.get('name', ''),  # A: Имя
            data.get('phone', ''),  # B: Телефон
            data.get('service', ''),  # C: Желаемая услуга
            data.get('datetime', ''),  # D: Дата и время желаемой записи
            data.get('master', ''),  # E: Категория мастера
            data.get('comment', '')  # F: Комментарии/пожелания
        ]

        # Добавление строки в таблицу
        range_name = 'Лист1!A:F'  # Используем только колонки A-F
        value_input_option = 'USER_ENTERED'
        insert_data_option = 'INSERT_ROWS'

        value_range_body = {
            'values': [row]
        }

        result = sheets_service.spreadsheets().values().append(
            spreadsheetId=GOOGLE_SHEETS_SPREADSHEET_ID,
            range=range_name,
            valueInputOption=value_input_option,
            insertDataOption=insert_data_option,
            body=value_range_body
        ).execute()

        logger.info(f"Successfully saved to Google Sheets: {result}")
        return True

    except Exception as e:
        logger.error(f"Error in save_application_to_sheets: {str(e)}", exc_info=True)
        return False

