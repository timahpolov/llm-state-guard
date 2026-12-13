import json
import os
import re
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from openai import OpenAI
from pyvis.network import Network
from world_state import CanonError, apply_scene

load_dotenv()

st.set_page_config(page_title="Mythos & Canon Engine", layout="wide")

# --- Боковая панель: настройки языка, API и фильтров ---
with st.sidebar:
    st.header("Настройки / Settings")
    lang = st.radio("Язык / Language", ["RU", "EN"], horizontal=True)
    is_en = lang == "EN"

    provider = st.selectbox(
        "LLM Provider" if is_en else "Провайдер LLM ",
        ["OpenAI (Official)", "OpenRouter", "Custom / Proxy"],
    )

    presets = {
        "OpenAI (Official)" : ("https://openai.com", "gpt-4o-mini"),
        "OpenRouter": ("https://openrouter.ai", "openai/gpt-4o-mini"),
        "Custom / Proxy": (
            os.getenv("OPENAI_BASE_URL", "https://openai.com"),
            os.getenv("MODEL_NAME", "gpt-4o-mini"),
        ),
    }
    default_url, default_model = presets[provider]

    user_api_key = st.text_input(
        "API Key (optional if set in .env)" if is_en else "API Key (необязательно , если есть в .env)",
        type="password",
        value=os.getenv("OPENAI_API_KEY", ""),
    )

    with st.expander("Advanced Settings" if is_en else "Расширенные настройки"):
        base_url = st.text_input("Base URL", value=default_url)
        model_name = st.text_input("Model", value=default_model)

def get_client():
    if not user_api_key:
        return None
    return OpenAI(api_key=user_api_key, base_url=base_url)


with open("knowledge_base.json", "r", encoding="utf-8") as f:
    kb_data = json.load(f)


def get_stems(text: str) -> set[str]:
    words = re.findall(r"[а-яёa-z0-9]+", text.lower())
    return {w[:5] if len(w) > 5 else w for w in words if len(w) > 2}


def parse_json_safe(text: str) -> dict:
    clean = (
        text.strip()
        .removeprefix("```json")
        .removeprefix("```")
        .removesuffix("```")
        .strip()
    )
    return json.loads(clean)


# Инициализация состояния сессии
for key, default in [
    ("best_match", None),
    ("last_query", ""),
    ("generated_story", ""),
    ("world_state", None),
    ("scene_log", []),
]:
    if key not in st.session_state:
        st.session_state[key] = default

st.title(
    "Mythos & Canon Engine — AI Архитектор Вселенных"
    if not is_en
    else "Mythos & Canon Engine — AI Worldbuilding Studio"
)

tab1, tab2 = st.tabs([
    "1. Поиск архетипов и генерация лора" if not is_en else "1. Archetypes & Lore Generator",
    "2. Симулятор канона (Canon Guard)" if not is_en else "2. Canon Guard Simulator",
])

# ==========================================
# ВКЛАДКА 1: MYTHOS ENGINE
# ==========================================
with tab1:
    cat_labels = {
        "all": "Все категории" if not is_en else "All categories",
        "character": "Персонажи" if not is_en else "Characters",
        "faction": "Фракции" if not is_en else "Factions",
        "politics": "Политика и кризисы" if not is_en else "Politics & Crises",
        "system": "Магия и технологии" if not is_en else "Magic & Tech Systems",
        "economy": "Экономика" if not is_en else "Economy",
        "geography": "География" if not is_en else "Geography",
    }
    selected_cat = st.selectbox(
        "Фильтр по категории закономерностей:" if not is_en else "Filter by pattern category:",
        options=list(cat_labels.keys()),
        format_func=lambda x: cat_labels[x],
    )

    query = st.text_input(
        "Опишите идею персонажа, фракции, конфликта или мира:"
        if not is_en
        else "Describe your character, faction, conflict, or world idea:",
        placeholder=(
            "Например: Империя теряет контроль над окраинами из-за монополии на редкий кристалл..."
            if not is_en
            else "e.g., An empire losing control over borderlands due to a rare crystal monopoly..."
        ),
    )

    if st.button("Найти закономерность и построить граф" if not is_en else "Find Pattern & Build Graph") and query:
        filtered = [x for x in kb_data if selected_cat == "all" or x.get("category") == selected_cat]
        query_stems = get_stems(query)
        scored = []
        for item in filtered:
            tags_str = " ".join(item.get("tags", []) + item.get("tags_en", []))
            full_text = (
                f"{item.get('concept', '')} {item.get('concept_en', '')} "
                f"{item.get('root', '')} {item.get('root_en', '')} "
                f"{item.get('mechanics', '')} {item.get('mechanics_en', '')} {tags_str}"
            )
            score = len(query_stems & get_stems(full_text))
            scored.append((score, item))
        scored.sort(key=lambda x: x[0], reverse=True)
        if scored:
            st.session_state.best_match = scored[0][1]
            st.session_state.last_query = query
            st.session_state.generated_story = ""

    if st.session_state.best_match:
        m = st.session_state.best_match
        concept = m.get("concept_en" if is_en else "concept", m.get("concept"))
        root = m.get("root_en" if is_en else "root", m.get("root"))
        adaptation = m.get("adaptation_en" if is_en else "adaptation", m.get("adaptation"))
        mechanics = m.get("mechanics_en" if is_en else "mechanics", m.get("mechanics"))

        col1, col2 = st.columns([1, 1])
        with col1:
            st.subheader("Найденная закономерность" if not is_en else "Matched Pattern")
            st.markdown(f"**{concept}**")
            st.markdown(
                f"**{'Исторический / мифологический корень' if not is_en else 'Historical / Mythological Root'}:** {root}"
            )
            st.markdown(
                f"**{'Примеры в культуре' if not is_en else 'Pop-Culture Examples'}:** {adaptation}"
            )
            st.markdown(
                f"**{'Драматургическая механика' if not is_en else 'Dramatic Mechanics'}:** {mechanics}"
            )

        with col2:
            net = Network(height="320px", width="100%", bgcolor="#0e1117", font_color="white")
            net.add_node("user", label="Idea" if is_en else "Идея", color="#ff4b4b", size=22)
            net.add_node("concept", label=concept[:30] + "...", color="#ffa421", size=20, title=concept)
            net.add_node("root", label="Root" if is_en else "Корень", color="#00c0f2", size=16, title=root)
            net.add_node("pop", label="Culture" if is_en else "Культура", color="#00d26a", size=16, title=adaptation)
            net.add_node("mech", label="Conflict" if is_en else "Конфликт", color="#a366ff", size=16, title=mechanics)
            net.add_edge("user", "concept")
            net.add_edge("concept", "root")
            net.add_edge("concept", "pop")
            net.add_edge("concept", "mech")
            net.save_graph("graph.html")
            with open("graph.html", "r", encoding="utf-8") as f:
                components.html(f.read(), height=340)

        st.divider()
        genre = st.selectbox(
            "Сеттинг / Жанр:" if not is_en else "Setting / Genre:",
            ["Темное фэнтези", "Научная фантастика / Киберпанк", "Классическая мифология", "Постапокалипсис", "Мистический триллер"]
            if not is_en
            else ["Dark Fantasy", "Sci-Fi / Cyberpunk", "Classical Mythology", "Post-Apocalypse", "Mystic Thriller"],
        )

        if st.button("Сгенерировать лор и завязку" if not is_en else "Generate Lore & Hook"):
            client = get_client()
            if not client:
                st.error(
                    "Укажите API-ключ в боковой панели или .env"
                    if not is_en
                    else "Provide API key in sidebar or .env"
                )
            else:
                with st.spinner("Генерация..." if not is_en else "Generating..."):
                    sys_msg = (
                        "You are an expert narrative designer and worldbuilder. Combine the user's idea with the matched pattern and dramatic mechanics. "
                        "Structure into: 1. Concept & Name, 2. Mythological/Historical Subtext, 3. Core Conflict, 4. Opening Scene."
                        if is_en
                        else "Ты — профессиональный сценарист и архитектор миров. Объедини идею пользователя с закономерностью и механикой. "
                        "Структура: 1. Концепция и название, 2. Историко-мифологический подтекст, 3. Главный конфликт, 4. Стартовая сцена."
                    )
                    usr_msg = f"Genre: {genre}\nIdea: {st.session_state.last_query}\nPattern: {concept}\nRoot: {root}\nMechanics: {mechanics}"
                    resp = client.chat.completions.create(
                        model=model_name,
                        messages=[{"role": "system", "content": sys_msg}, {"role": "user", "content": usr_msg}],
                        temperature=0.8,
                        max_tokens=1500,
                    )
                    st.session_state.generated_story = resp.choices[0].message.content

        if st.session_state.generated_story:
            st.markdown(st.session_state.generated_story)
            if st.button("Перенести этот мир в Симулятор канона ->" if not is_en else "Export World to Canon Guard ->"):
                client = get_client()
                if client:
                    with st.spinner(
                        "Извлечение сущностей мира в JSON..."
                        if not is_en
                        else "Extracting world entities to JSON..."
                    ):
                        extract_prompt = (
                            "Extract 2-3 connected locations, 2-3 alive characters (with location and 1 secret in known_facts), and 1-2 items (with owner or location) from the story."
                            "Return ONLY valid JSON matching: "
                            '{"step": 0, "locations": {"loc1": {"connected_to": ["loc2"]}, "loc2": {"connected_to": ["loc1"]}},'
                            '"characters": {"id1": {"status": "alive", "location": "loc1", "known_facts": ["secret_1"]}},'
                            '"items": {"item1": {"owner": "id1", "location": null}}, "relations": [], "history": []}'
                        )
                        r = client.chat.completions.create(
                            model=model_name,
                            messages=[
                                {"role": "system", "content": extract_prompt},
                                {"role": "user", "content": st.session_state.generated_story},
                            ],
                            temperature=0.2,
                        )
                        raw_world = parse_json_safe(r.choices[0].message.content)
                        st.session_state.world_state = {
                            "step": 0,
                            "locations": raw_world["locations"],
                            "characters": raw_world["characters"],
                            "items": raw_world["items"],
                            "relations": {},
                            "history": [],
                        }
                        st.session_state.scene_log = []
                        st.success(
                            "Мир инициализирован! Перейдите на вкладку «2. Симулятор канона»."
                            if not is_en
                            else "World initialized! Switch to tab 2."
                        )

# ==========================================
# ВКЛАДКА 2: CANON GUARD SIMULATOR
# ==========================================
with tab2:
    if not st.session_state.world_state:
        st.info(
            "Сначала сгенерируйте историю на вкладке 1 и нажмите «Перенести этот мир в Симулятор канона»."
            if not is_en
            else "Generate a story in Tab 1 and click Export World first."
        )
    else:
        ws = st.session_state.world_state
        st.subheader("Текущее состояние мира (проверено движком)" if not is_en else "Current Verified World State")
        c1, c2, c3 = st.columns(3)
        c1.json({"locations": ws["locations"]})
        c2.json({"characters": ws["characters"]})
        c3.json({"items": ws["items"]})
        beat = st.text_input(
            "Что должно произойти в следующей сцене?" if not is_en else "What happens in the next scene?",
            placeholder=(
                "Например: Олдрик пытается пойти сразу в склеп или рассказать чужой секрет..."
                if not is_en
                else "e.g., Aldric tries to walk straight to the crypt or share a secret he doesn't know..."
            ),
        )
        if st.button("Сгенерировать сцену с проверкой канона" if not is_en else "Generate & Verify Scene") and beat:
            client = get_client()
            if client:
                sys_canon = (
                    'Return only JSON: {"prose": str, "events": list}. '
                    'Allowed events: {"type": "move", "actor": id, "to": loc}, '
                    '{"type": "pick_up_item", "actor": id, "item": id}, '
                    '{"type": "transfer_item", "item": id, "from_actor": id, "to_actor": id}, '
                    '{"type": "share_fact", "from_actor": id, "to_actor": id, "fact": str}, '
                    '{"type": "kill", "actor": id, "target": id}. '
                    'Respect location paths (connected_to) and character known_facts. Use only exact IDs from state.'
                )
                snap = {"locations": ws["locations"], "characters": ws["characters"], "items": ws["items"]}
                msgs = [
                    {"role": "system", "content": sys_canon},
                    {"role": "user", "content": f"State: {json.dumps(snap, ensure_ascii=False)}\nBeat: {beat}"},
                ]
                with st.spinner(
                    "Генерация и проверка логики мира..."
                    if not is_en
                    else "Generating & validating world logic..."
                ):
                    r1 = client.chat.completions.create(model=model_name, messages=msgs, temperature=0.3)
                    raw1 = r1.choices[0].message.content or ""
                    try:
                        out = parse_json_safe(raw1)
                        st.session_state.world_state = apply_scene(ws, out.get("events", []))
                        st.session_state.scene_log.append(
                            {"status": "first_pass", "prose": out.get("prose", ""), "events": out.get("events", [])}
                        )
                        st.rerun()
                    except (CanonError, ValueError, KeyError, TypeError) as err:
                        msgs.append({"role": "assistant", "content": raw1})
                        msgs.append(
                            {
                                "role": "user",
                                "content": f"Rejected by CanonGuard: {err}. Fix events and prose, return valid JSON only.",
                            }
                        )
                        try:
                            r2 = client.chat.completions.create(model=model_name, messages=msgs, temperature=0.3)
                            out2 = parse_json_safe(r2.choices[0].message.content or "")
                            st.session_state.world_state = apply_scene(ws, out2.get("events", []))
                            st.session_state.scene_log.append(
                                {
                                    "status": "fixed_on_retry",
                                    "caught_error": str(err),
                                    "prose": out2.get("prose", ""),
                                    "events": out2.get("events", []),
                                }
                            )
                            st.rerun()
                        except Exception as err2:
                            st.error(f"Сцена отклонена движком канона: {err2}")

        for idx, entry in enumerate(reversed(st.session_state.scene_log), 1):
            with st.container(border=True):
                if entry["status"] == "fixed_on_retry":
                    st.warning(f"CanonGuard поймал и исправил ошибку ИИ: {entry['caught_error']}")
                else:
                    st.success("Сцена прошла проверку канона с первого раза")
                st.write(entry["prose"])
                st.caption(f"События: {entry['events']}")
