import json
import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(
    api_key=os.environ["OPENAI_API_KEY"],
    base_url=os.getenv("OPENAI_BASE_URL", "https://vsegpt.ru"),
)
MODEL = os.getenv("MODEL_NAME", "openai/gpt-4o-mini" )

with open("knowledge_base.json", "r", encoding="utf-8") as f:
    existing = json.load(f)

CATEGORIES = {
    "character": ("Архетипы персонажей (внутренний конфликт , роль в сюжете)", 4),
    "faction": ("Закономерности фракций и организаций (структура , противоречия)", 6),
    "politics": ("Политические кризисы и интриги (перевороты , расколы , легитимность)", 7),
    "system": ("Системы магии и технологий (цена использования , ограничения , табу)", 7),
    "economy": ("Экономические конфликты (ресурсы, монополии, торговые войны)", 7),
    "geography": ("География и устройство миров (как ландшафт диктует политику и быт)", 7),
}

SYSTEM_PROMPT = """Ты - эксперт по нарративному дизайну, сравнительной мифологии и истории.
Сгенерируй ровно {count} глубоких, небанальных записей для базы знаний по построению вселенных.
Верни Только валидный JSON-массив объектов со следующими полями:
- id (строка вида "{cat}_002", начинай нумерацию с {start_idx})
- category ("{cat}")
- tags (массив из 5-6 ключевых слов на русском в именительном падеже )
- tags_en (массив из 5-6 ключевых слов на английском)
- concept (название закономерности на русском)
- concept_en (название на английском)
- root (реальный исторический , экономический или мифологический прототип на русском)
- root_en (перевод root на английский)
- adaptation (примеры из известных книг, игр или фильмов на русском)
- adaptation_en (перевод adaptation на английский)
- mechanics (драматургическая механика: как это порождает конфликт в сюжете, на русском)                                                                       
- mechanics_en (перевод mechanics на английский)
Используй кавычки «» внутри текста , без markdown-обёрток, только чистый JSON."""

print("Обновляю первые 3 записи до нового формата...")
upgrade_resp = client.chat.completions.create(
    model=MODEL,
    messages=[
        {
            "role": "system",
            "content": "Добавь в каждый объект массива поля category ('character'), tags, tags_en, concept_en, root_en, adaptation_en, mechanics_en. Верни только чистый JSON-массив.",

        },
        {"role": "user", "content": json.dumps(existing[:3], ensure_ascii=False)},
    ],
    temperature=0.3,
)
upgraded_first_three = json.loads(
    upgrade_resp.choices[0].message.content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
)

final_db = upgraded_first_three + [existing[3]]

for cat_key, (cat_desc, count) in CATEGORIES.items():
    start_num = 4 if cat_key == "character" else (2 if cat_key == "faction" else 1)
    print(f"Генерирую {count} записей для категории: {cat_key}...")
    prompt = (
        SYSTEM_PROMPT.replace("{count}", str(count))
        .replace("{cat}", cat_key)
        .replace("{start_idx}", f"{start_num:03d}")
    )
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": f"Категория: {cat_desc}"},
        ],
        temperature = 0.7,
    )
    raw = resp.choices[0].message.content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    final_db.extend(json.loads(raw))

with open("knowledge_base.json", "w", encoding="utf-8") as f:
    json.dump(final_db, f, ensure_ascii=False, indent=2)

print(f"Готово! В knowledge_base.json теперь {len(final_db)}записей.")

