import json
import os
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
from src.prosper_client import ProsperClient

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

# Схемы инструментов
tools_schema = [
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
            "description": "Запускает расчет (pvt_calculate, inflow_calculate, system_calculate)",
            "parameters": {"type": "object", "properties": {"command_id": {"type": "string"}}, "required": ["command_id"]}
        }
    }
]

# Промпты для трех разных расчетов
# Мы просим модель сначала выставить базовые параметры, если они по нулям, 
# а потом запустить расчет.

system_prompt = """
Ты — инженерный ассистент по работе с ПО PROSPER (IPM 10).
Твоя задача — помогать пользователю с расчетами.

ПРАВИЛА РАБОТЫ:
1. Перед тем как вызывать инструменты `get_prosper_parameter`, `set_prosper_parameter` или `run_prosper_calculation`, ОБЯЗАТЕЛЬНО прочитай файл `prosper_tags.md` (он лежит в корне проекта), чтобы узнать точные имена тегов, их единицы измерения и допустимые диапазоны.
2. Никогда не выдумывай теги, если их нет в справочнике. Спроси пользователя.
3. Если API PROSPER возвращает ошибку, проанализируй её и сообщи пользователю понятным языком.
"""

prompts = {
    "pvt": "Проверь параметры PVT (температура, давление, состав). Если они равны нулю или отсутствуют, установи правдоподобные значения для газоконденсатной смеси (например, T=100, P=300). Затем запусти pvt_calculate.",
    
    "inflow": "Для расчета притока (IPR) задай параметры пласта (давление, температуру, скин-фактор). Если они пустые, установи базовые значения (например, давление пласта 250, температура 90). Затем запусти inflow_calculate.",
    
    "system": "Для расчета системы (IPR + VLP) проверь наличие данных для притока и фонтанных труб. Если параметры по нулям, задай давление на устье и забое (например, 20 и 150). Затем запусти system_calculate."
}

try:
    prosper.open_session()
    
    # Проходим по всем трем сценариям
    for calc_type, prompt in prompts.items():
        print(f"\n=== ЗАПУСК СЦЕНАРИЯ: {calc_type.upper()} ===")
        
        messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt}
        ]
        
        interaction = {
            "calc_type": calc_type,
            "user_query": prompt,
            "steps": []
        }
        
        for step_num in range(8): # Увеличиваем лимит шагов, так как нужно записать много параметров
            print(f"Шаг {step_num + 1}...")
            
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                tools=tools_schema,
                tool_choice="auto"
            )
            
            msg = response.choices[0].message
            messages.append(msg)
            
            if msg.tool_calls:
                for call in msg.tool_calls:
                    step_log = {
                        "tool_name": call.function.name,
                        "arguments": json.loads(call.function.arguments)
                    }
                    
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
                    
                    messages.append({
                        "role": "tool",
                        "tool_call_id": call.id,
                        "name": call.function.name,
                        "content": str(result)
                    })
            else:
                interaction["final_answer"] = msg.content
                break
                
        journal["interactions"].append(interaction)

    journal["status"] = "completed"

except Exception as e:
    journal["status"] = "failed"
    journal["error"] = str(e)
    print(f"Ошибка: {e}")

finally:
    prosper.close_session()
    journal["session_end"] = datetime.now().isoformat()

    # Сохраняем в файл
    with open("agent_journal.json", "w", encoding="utf-8") as f:
        json.dump(journal, f, indent=4, ensure_ascii=False)

    print("\nГотово! Лог сохранен в agent_journal.json")
