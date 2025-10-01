#tools_provider.py

import json
import logging

logger = logging.getLogger(__name__)

# Глобальная переменная для singleton провайдера
toolProvider = None


def getToolProvider(max_tool_name_length=50):
    """
    Получение экземпляра ToolsProvider (singleton pattern)

    Args:
        max_tool_name_length: Максимальная длина имени инструмента для логирования
    """
    global toolProvider
    if toolProvider is None:
        toolProvider = ToolsProvider(max_tool_name_length=max_tool_name_length)
        logger.info(f"Инициализирован новый ToolsProvider (max_tool_name_length={max_tool_name_length})")
    return toolProvider


class ToolsProvider:
    """Провайдер инструментов для AI Assistant"""

    def __init__(self, max_tool_name_length=50):
        """
        Инициализация провайдера инструментов

        Args:
            max_tool_name_length: Максимальная длина имени инструмента для логирования
        """
        self.tools = {}  # Словарь для хранения инструментов по имени
        self.max_tool_name_length = max_tool_name_length
        logger.debug(f"ToolsProvider инициализирован с max_tool_name_length={max_tool_name_length}")

    def addTool(self, tool):
        """
        Добавление инструмента в провайдер

        Args:
            tool: Объект инструмента, должен иметь методы getToolName() и call()
        """
        tool_name = tool.getToolName()

        # Проверяем длину имени инструмента
        if len(tool_name) > self.max_tool_name_length:
            logger.warning(f"Имя инструмента '{tool_name}' превышает максимальную длину {self.max_tool_name_length}")

        self.tools[tool_name] = tool
        logger.info(f"Добавлен инструмент: {tool_name}")

    def getTools(self):
        """
        Получение описаний всех инструментов для OpenAI API

        Returns:
            list: Список описаний инструментов в формате OpenAI
        """
        tools_list = [tool.getToolDescription() for tool in self.tools.values()]
        logger.debug(f"Получено {len(tools_list)} инструментов")
        return tools_list

    def callTool(self, toolData):
        """
        Вызов инструмента по данным от AI

        Args:
            toolData: Данные от AI о вызове инструмента

        Returns:
            Результат выполнения инструмента
        """
        try:
            function_name = toolData.function.name
            parameters = toolData.function.arguments

            logger.info(f"Вызов инструмента: {function_name} с параметрами: {parameters}")

            tool = self.tools.get(function_name)
            if not tool:
                error_msg = f"Инструмент {function_name} не найден"
                logger.error(error_msg)
                return error_msg

            result = tool.call(json.loads(parameters))
            logger.debug(f"Инструмент {function_name} выполнен успешно")
            logger.debug(f"Результат инструмента: {result}")
            return result

        except Exception as e:
            error_msg = f"Ошибка при вызове инструмента {function_name}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return error_msg