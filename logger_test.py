import json
import os
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
from src.prosper_client import ProsperClient
from src.agent.tools import get_tools # Импортируем наши инструменты (если они там есть)

load_dotenv()

# Инициализация
client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://routerai.ru/api/v1"
)
model = os.getenv("DEEPSEEK_MODEL")
prosper = ProsperClient(os.getenv("PROSPER_API_URL"), os.getenv("PROSPER_API_TOKEN"))

# Журнал
journal = {
    "session_start": datetime.now().isoformat(),
    "model": model,
    "interactions": []
}

# Тестовый запрос (тот самый, что мы делали)
user_prompt = "Прочитай параметр PROSPER.PVT.Input.Solgor, затем измени его на 75 и запусти pvt_calculate."

messages = [
    {"role": "system", "content": "Ты — инженерный ассистент. Используй инструменты."},
    {"role": "user", "content": user_prompt}
]

interaction = {
    "user_query": user_prompt,
    "steps": []
}

print("Запуск теста...")
try:
    # Открываем сессию
    prosper.open_session()
    
    # Вызываем LLM
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=[
            {
                "type": "function",
                "function": {
                    "name": "get_prosper_parameter",
                    "description": "Читает значение параметра",
                    "parameters": {"type": "object", "properties": {"tag": {"type": "string"}}, "required": ["tag"]}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "set_prosper_parameter",
                    "description": "Устанавливает значение параметра",
                    "parameters": {"type": "object", "properties": {"tag": {"type": "string"}, "value": {"type": "string"}}, "required": ["tag", "value"]}
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "run_prosper_calculation",
                    "description": "Запускает расчет",
                    "parameters": {"type": "object", "properties": {"command_id": {"type": "string"}}, "required": ["command_id"]}
                }
            }
        ],
        tool_choice="auto"
    )
    
    msg = response.choices[0].message
    messages.append(msg)
    
    # Логируем запрос к LLM
    interaction["llm_response_raw"] = msg.content
    
    if msg.tool_calls:
        for call in msg.tool_calls:
            step_log = {
                "tool_name": call.function.name,
                "arguments": json.loads(call.function.arguments)
            }
            
            # Выполняем (вручную, для лога)
            if call.function.name == "get_prosper_parameter":
                result = prosper.execute_job({"op": "get", "tag": step_log["arguments"]["tag"]})
            elif call.function.name == "set_prosper_parameter":
                result = prosper.execute_job({"op": "set", "tag": step_log["arguments"]["tag"], "value": step_log["arguments"]["value"]})
            elif call.function.name == "run_prosper_calculation":
                result = prosper.execute_job({"op": "run", "command_id": step_log["arguments"]["command_id"]})
            else:
                result = "unknown"
                
            step_log["result"] = result
            interaction["steps"].append(step_log)
            
            # Возвращаем результат в LLM
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "name": call.function.name,
                "content": str(result)
            })
            
        # Второй запрос к LLM для финального ответа
        final_response = client.chat.completions.create(
            model=model,
            messages=messages
        )
        interaction["final_answer"] = final_response.choices[0].message.content
    else:
        interaction["final_answer"] = msg.content

    journal["interactions"].append(interaction)
    journal["session_end"] = datetime.now().isoformat()
    journal["status"] = "completed"

except Exception as e:
    journal["status"] = "failed"
    journal["error"] = str(e)
finally:
    prosper.close_session()

# Сохраняем в файл
with open("agent_journal.json", "w", encoding="utf-8") as f:
    json.dump(journal, f, indent=4, ensure_ascii=False)

print("Готово! Лог сохранен в agent_journal.json")
