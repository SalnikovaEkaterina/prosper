from mcp.server.fastmcp import FastMCP
import os
import json
from dotenv import load_dotenv
from src.prosper_client import ProsperClient
from src.schemas import AgentResult

load_dotenv()

prosper = ProsperClient(
    base_url=os.getenv("PROSPER_API_URL", ""),
    token=os.getenv("PROSPER_API_TOKEN", "")
)

def format_result(raw_result, success_msg: str) -> str:
    """Вспомогательная функция для упаковки ответов PROSPER в AgentResult."""
    # Если PROSPER вернул словарь с ошибкой
    if isinstance(raw_result, dict) and "error" in raw_result:
        return AgentResult(
            status="error",
            error_code="PROSPER_API_ERROR",
            message=str(raw_result["error"])
        ).model_dump_json()
    
    # Если PROSPER вернул строку с ошибкой (наш клиент так делает при таймауте)
    if isinstance(raw_result, str) and ("Ошибка" in raw_result or "Таймаут" in raw_result):
        return AgentResult(
            status="error",
            error_code="EXECUTION_FAILED",
            message=raw_result
        ).model_dump_json()

    # Всё ок
    return AgentResult(
        status="success",
        data=raw_result,
        message=success_msg
    ).model_dump_json()


def register_tools(mcp: FastMCP):
    """Регистрирует все инструменты в MCP-сервере."""
    
    @mcp.tool()
    def get_prosper_parameter(tag: str) -> str:
        """
        Читает значение параметра из модели PROSPER по его тегу.
        ВАЖНО: Точные имена тегов, единицы измерения и допустимые диапазоны смотри в файле `prosper_tags.md` в корне проекта.
        Возвращает AgentResult в формате JSON.
        """
        if not prosper.session_id:
            if not prosper.open_session():
                return AgentResult(
                    status="error", error_code="LICENSE_BUSY", 
                    message="Не удалось открыть сессию. Возможно, она занята."
                ).model_dump_json()

        raw_result = prosper.execute_job({"op": "get", "tag": tag})
        return format_result(raw_result, f"Параметр {tag} прочитан.")

    @mcp.tool()
    def set_prosper_parameter(tag: str, value: str) -> str:
        """
        Устанавливает значение параметра в модели PROSPER.
        ВАЖНО: Точные имена тегов, единицы измерения и допустимые диапазоны смотри в файле `prosper_tags.md` в корне проекта.
        Возвращает AgentResult в формате JSON.
        """
        if not prosper.session_id:
            if not prosper.open_session():
                return AgentResult(
                    status="error", error_code="LICENSE_BUSY", 
                    message="Не удалось открыть сессию."
                ).model_dump_json()

        raw_result = prosper.execute_job({"op": "set", "tag": tag, "value": value})
        return format_result(raw_result, f"Параметр {tag} обновлен значением {value}.")

    @mcp.tool()
    def run_prosper_calculation(command_id: str) -> str:
        """
        Запускает расчет в PROSPER. 
        Доступные команды: pvt_calculate, inflow_calculate, system_calculate.
        ВАЖНО: Точные имена тегов, единицы измерения и допустимые диапазоны смотри в файле `prosper_tags.md` в корне проекта.
        Возвращает AgentResult в формате JSON.
        """
        if not prosper.session_id:
            if not prosper.open_session():
                return AgentResult(
                    status="error", error_code="LICENSE_BUSY", 
                    message="Не удалось открыть сессию."
                ).model_dump_json()

        raw_result = prosper.execute_job({"op": "run", "command_id": command_id})
        
        # Если расчет запустился, но упал (completed: false)
        if isinstance(raw_result, dict) and raw_result.get("completed") is False:
            return AgentResult(
                status="error", error_code="NO_SOLUTION", 
                message=f"Расчет {command_id} не выполнен (нет решения)."
            ).model_dump_json()

        return format_result(raw_result, f"Расчет {command_id} успешно запущен.")

    @mcp.tool()
    def close_prosper_session() -> str:
        """Закрывает сессию PROSPER."""
        if prosper.session_id:
            prosper.close_session()
            return AgentResult(status="success", message="Сессия закрыта.").model_dump_json()
        return AgentResult(status="success", message="Сессия уже была закрыта.").model_dump_json()
