import streamlit as st
import requests

st.title("Вероятность дтп")

intersection_lst = {"Перекрёсток": 1.0, "Не перекрёсток": 0.0}
weather_lst = {"Ясно": "clear", "облачно": "cloudy", "Дождь":"raining", "Снегопад":"snowing",
               "Туман":"fog","Другое":"other", "Ветер":"wind", "Не указано":"not stated"}
primary_collision_factor_lst = {"Нарушение правил ПДД":"vehicle code violation", "Другое неправильное вождение": "other improper driving",
                                "Кроме водителя": "other than driver", "Неизвестно": "unknown", "Заснул": "fell asleep",
                                "Не указано":"not stated"}
road_surface_lst = {"Сухая":"dry", "Мокрая":"wet", "Заснеженная или обледенелая":"snowy or icy",
                    "Скользкая, грязная и т.д":"slippery (muddy, oily, etc.)","Не указано":"not stated"}
lighting_lst = {"Дневной свет":"daylight","Сумерки-Рассвет":"dusk-dawn", "Темно-Уличные фонари":"dark-street lights",
                "Темно-Уличные фонари не работают":"dark-street lights not functioning", "Не указано":"not stated"}
party_sobriety_lst = {"Не пил":"had not been drinking", "Был пьян, под влиянием": "had been drinking, under influence",
                      "Был пьян, не под влиянием":"had been drinking, not under influence","Был пьян, ухудшение неизвестно": "had been drinking, impairment unknown",
                      "Неизвестно ухудшение":"impairment unknown", "Не оценивался":"not applicable",
                      "Не указано":"not stated"}


with st.form(key='Условия'):
    intersection = intersection_lst[st.selectbox("Является ли перекрестком", list(intersection_lst.keys()))]

    weather_display = st.selectbox("Погодные условия:", list(weather_lst.keys()))
    weather = weather_lst[weather_display]

    party_count = st.number_input("Количество участников ДТП:", min_value=1, step=1)

    primary_collision_display = st.selectbox("Основной фактор аварии:", list(primary_collision_factor_lst.keys()))
    primary_collision_factor = primary_collision_factor_lst[primary_collision_display]

    road_surface_display = st.selectbox("Состояние дорожного покрытия:", list(road_surface_lst.keys()))
    road_surface = road_surface_lst[road_surface_display]

    lighting_display = st.selectbox("Освещение:", list(lighting_lst.keys()))
    lighting = lighting_lst[lighting_display]

    distance = st.number_input("Расстояние от главной дороги (м):", min_value=0.0, step=0.5)

    party_sobriety_display = st.selectbox("Трезвость водителя:", list(party_sobriety_lst.keys()))
    party_sobriety = party_sobriety_lst[party_sobriety_display]

    collision_day_of_week = st.number_input("День недели (0=Пн ... 6=Вс):", min_value=0, max_value=6, step=1)
    collision_month = st.number_input("Месяц (1-12):", min_value=1, max_value=12, step=1)

    submit = st.form_submit_button("🔍 Оценить риск ДТП")

data = {
    "intersection": intersection,
    "weather_1": weather,
    "party_count": party_count,
    "primary_collision_factor": primary_collision_factor,
    "road_surface": road_surface,
    "lighting": lighting,
    "distance": distance,
    "party_sobriety": party_sobriety,
    "collision_day_of_week": collision_day_of_week,
    "collision_month": collision_month,
}
if submit:
    response = requests.post("http://127.0.0.1:8000/client", json = data, timeout = 5)

    try:
        if response.status_code == 200:
            result = response.json()
            prob = result.get("probability", 0)
            risk = result.get("risk_level", 0)
            if risk == "Низкий риск":
                st.success(f"Участник дтп не виновен с вероятностью {(1 - prob) * 100}")
            else:
                st.error(f"Участник дтп виновен c вероятностью {prob * 100}")
        else:
            st.error(f"Ошибка API {response.status_code} - {response.text}")
    except Exception as e:
        st.error(f"Не удалось подключиться к API {e}")
