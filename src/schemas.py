from pydantic import BaseModel, Field
from typing import Any, Optional
import uuid
from datetime import datetime

def generate_trace_id():
    return str(uuid.uuid4())

class AgentResult(BaseModel):
    """Строгая схема ответа от MCP-сервера (согласно ТЗ)."""
    status: str = Field(description="Статус операции: 'success' или 'error'")
    data: Optional[Any] = Field(default=None, description="Полезная нагрузка (результат)")
    error_code: Optional[str] = Field(default=None, description="Код ошибки (например, NO_SOLUTION, LICENSE_BUSY)")
    message: str = Field(description="Человекочитаемое описание результата")
    trace_id: str = Field(default_factory=generate_trace_id, description="Уникальный ID для журнала")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "data": {"value": "75.000"},
                "error_code": None,
                "message": "Значение параметра Solgor успешно прочитано.",
                "trace_id": "123e4567-e89b-12d3-a456-426614174000",
                "timestamp": "2026-11-30T12:00:00"
            }
        }
