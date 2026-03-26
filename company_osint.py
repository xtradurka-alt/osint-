import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import requests
import json
from datetime import datetime

# Налаштування сторінки
st.set_page_config(page_title="Компанія під мікроскопом", layout="wide")
st.title("🔍 Компанія під мікроскопом")
st.markdown("OSINT-інструмент для фінансового аналізу компаній")

# -------------------------------------------------------------------
# Бокова панель: налаштування API
# -------------------------------------------------------------------
st.sidebar.header("Налаштування API")

use_mock = st.sidebar.checkbox("Використовувати демо-дані (без реальних API)", value=True)

if not use_mock:
    smida_token = st.sidebar.text_input("Токен SMIDA API", type="password")
    youcontrol_token = st.sidebar.text_input("Токен YouControl API (демо)", type="password")
    st.sidebar.markdown(
        "*Для отримання ключів зверніться до [SMIDA API](https://smida.gov.ua/) та [YouControl](https://youcontrol.com.ua/)*"
    )
else:
    st.sidebar.info("Демо-режим: використовуються згенеровані дані.")

# -------------------------------------------------------------------
# Введення назви компанії
# -------------------------------------------------------------------
company_name = st.text_input("Введіть назву компанії", placeholder="Наприклад: ПриватБанк")

if st.button("Проаналізувати"):
    if not company_name:
        st.warning("Введіть назву компанії.")
        st.stop()

    with st.spinner("Завантаження даних..."):
        # -------------------------------------------------------------------
        # 1. Отримання даних (реальні API або демо)
        # -------------------------------------------------------------------
        if use_mock:
            # Генеруємо демо-фінансові дані для вибраної компанії
            np.random.seed(hash(company_name) % 2**32)
            years = [2020, 2021, 2022, 2023]
            revenue = np.random.normal(100, 20, len(years)).cumsum() + 200
            profit = revenue * np.random.uniform(0.05, 0.15, len(years))
            assets = revenue * np.random.uniform(1.2, 2.5, len(years))
            liabilities = assets * np.random.uniform(0.3, 0.8, len(years))
            # Коефіцієнти
            debt_to_equity = liabilities / (assets - liabilities)
            current_ratio = np.random.uniform(0.8, 2.5, len(years))
            # Дані про власників, судові справи тощо (для ризику)
            court_cases = np.random.poisson(lam=2, size=1)[0]
            tax_debt = np.random.choice([0, 100000, 500000], p=[0.7, 0.2, 0.1])
            # Формуємо DataFrame
            financial_df = pd.DataFrame({
                'Рік': years,
                'Дохід (тис. грн)': revenue,
                'Чистий прибуток (тис. грн)': profit,
                'Активи (тис. грн)': assets,
                'Зобов’язання (тис. грн)': liabilities,
                'Коефіцієнт боргу до власного капіталу': debt_to_equity,
                'Коефіцієнт поточної ліквідності': current_ratio
            })
            # Додаткові показники
            extra_data = {
                'Кількість судових справ (за 3 роки)': court_cases,
                'Податковий борг (грн)': tax_debt,
                'Дата останньої звітності': datetime(2024, 3, 31),
                'Кількість працівників': np.random.randint(50, 5000)
            }
        else:
            # Тут має бути код для реальних API-запитів до SMIDA та YouControl
            # Для прикладу – заглушка, яка повертає ті самі демо-дані
            st.warning("Реальне API не налаштовано. Використовуються демо-дані.")
            # Можна викликати функції:
            # smida_data = get_smida_data(company_name, smida_token)
            # youcontrol_data = get_youcontrol_data(company_name, youcontrol_token)
            # ... потім об'єднати в DataFrame
            # Але для демонстрації залишаємо ті ж демо-дані
            financial_df = pd.DataFrame({
                'Рік': [2020, 2021, 2022, 2023],
                'Дохід (тис. грн)': [1500, 1800, 2100, 2500],
                'Чистий прибуток (тис. грн)': [120, 150, 200, 220],
                'Активи (тис. грн)': [3000, 3500, 4000, 4500],
                'Зобов’язання (тис. грн)': [1800, 2000, 2200, 2500],
                'Коефіцієнт боргу до власного капіталу': [1.5, 1.33, 1.22, 1.25],
                'Коефіцієнт поточної ліквідності': [1.2, 1.3, 1.4, 1.35]
            })
            extra_data = {
                'Кількість судових справ (за 3 роки)': 3,
                'Податковий борг (грн)': 250000,
                'Дата останньої звітності': datetime(2024, 3, 31),
                'Кількість працівників': 1200
            }

        # -------------------------------------------------------------------
        # 2. Оцінка ризику
        # -------------------------------------------------------------------
        # Використовуємо останній рік для розрахунку
        last_year = financial_df.iloc[-1]
        risk_score = 0

        # Коефіцієнт боргу до власного капіталу (норма <1)
        d2e = last_year['Коефіцієнт боргу до власного капіталу']
        if d2e < 0.5:
            risk_score -= 20
        elif d2e > 1:
            risk_score += 20
        elif d2e > 2:
            risk_score += 30

        # Рентабельність (чистий прибуток / дохід) – норма >5%
        margin = last_year['Чистий прибуток (тис. грн)'] / last_year['Дохід (тис. грн)'] * 100
        if margin < 0:
            risk_score += 40
        elif margin < 5:
            risk_score += 20
        elif margin > 15:
            risk_score -= 10

        # Зростання доходу за останні 2 роки (негативне зростання -> ризик)
        revenue_growth = (financial_df['Дохід (тис. грн)'].iloc[-1] / financial_df['Дохід (тис. грн)'].iloc[-2] - 1) * 100
        if revenue_growth < 0:
            risk_score += 30
        elif revenue_growth < 5:
            risk_score += 10
        else:
            risk_score -= 10

        # Поточна ліквідність (норма >1.5)
        liquidity = last_year['Коефіцієнт поточної ліквідності']
        if liquidity < 0.8:
            risk_score += 30
        elif liquidity < 1.2:
            risk_score += 15
        elif liquidity > 2:
            risk_score -= 10

        # Судові справи
        if extra_data['Кількість судових справ (за 3 роки)'] > 10:
            risk_score += 20
        elif extra_data['Кількість судових справ (за 3 роки)'] > 3:
            risk_score += 10

        # Податковий борг
        if extra_data['Податковий борг (грн)'] > 500000:
            risk_score += 30
        elif extra_data['Податковий борг (грн)'] > 0:
            risk_score += 15

        # Остаточна оцінка
        risk_level = "Низький" if risk_score <= 0 else "Середній" if risk_score < 40 else "Високий" if risk_score < 70 else "Критичний"
        risk_color = "green" if risk_level == "Низький" else "orange" if risk_level == "Середній" else "red"

        # -------------------------------------------------------------------
        # 3. Відображення результатів
        # -------------------------------------------------------------------
        st.subheader(f"📊 Фінансові показники компанії: **{company_name}**")

        # Таблиця з фінансовими даними
        st.write("**Фінансові звіти (тис. грн):**")
        st.dataframe(financial_df.style.format({
            'Дохід (тис. грн)': '{:,.0f}',
            'Чистий прибуток (тис. грн)': '{:,.0f}',
            'Активи (тис. грн)': '{:,.0f}',
            'Зобов’язання (тис. грн)': '{:,.0f}',
            'Коефіцієнт боргу до власного капіталу': '{:.2f}',
            'Коефіцієнт поточної ліквідності': '{:.2f}'
        }))

        # Додаткові показники
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Кількість судових справ (3 роки)", extra_data['Кількість судових справ (за 3 роки)'])
        col2.metric("Податковий борг", f"{extra_data['Податковий борг (грн)']:,}")
        col3.metric("Кількість працівників", f"{extra_data['Кількість працівників']:,}")
        col4.metric("Дата останньої звітності", extra_data['Дата останньої звітності'].strftime("%d.%m.%Y"))

        # Графіки
        st.subheader("📈 Динаміка ключових показників")
        # Графік доходу та прибутку
        fig1 = go.Figure()
        fig1.add_trace(go.Bar(x=financial_df['Рік'], y=financial_df['Дохід (тис. грн)'], name='Дохід'))
        fig1.add_trace(go.Scatter(x=financial_df['Рік'], y=financial_df['Чистий прибуток (тис. грн)'], name='Прибуток', mode='lines+markers', yaxis='y2'))
        fig1.update_layout(
            title='Дохід та чистий прибуток',
            yaxis=dict(title='Дохід (тис. грн)'),
            yaxis2=dict(title='Прибуток (тис. грн)', overlaying='y', side='right')
        )
        st.plotly_chart(fig1, use_container_width=True)

        # Коефіцієнти
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=financial_df['Рік'], y=financial_df['Коефіцієнт боргу до власного капіталу'], name='Борг/ВК', mode='lines+markers'))
        fig2.add_trace(go.Scatter(x=financial_df['Рік'], y=financial_df['Коефіцієнт поточної ліквідності'], name='Поточна ліквідність', mode='lines+markers'))
        fig2.update_layout(title='Фінансові коефіцієнти')
        st.plotly_chart(fig2, use_container_width=True)

        # Оцінка ризику
        st.subheader("⚠️ Оцінка ризику")
        st.markdown(f"**Рівень ризику:** :{risk_color}[**{risk_level}**]")
        st.markdown(f"**Інтегральний бал:** {risk_score} / 100")
        st.progress(min(risk_score / 100, 1.0))

        # Пояснення критеріїв
        with st.expander("Деталі оцінки ризику"):
            st.markdown("""
            **Критерії, що впливають на бал:**
            - **Коефіцієнт боргу до власного капіталу** (>1 → +20 балів, >2 → +30)
            - **Рентабельність** (<0% → +40, <5% → +20)
            - **Зростання доходу** (негативне → +30, менше 5% → +10)
            - **Поточна ліквідність** (<0.8 → +30, <1.2 → +15)
            - **Судові справи** (>10 справ → +20, >3 → +10)
            - **Податковий борг** (>500 тис. → +30, >0 → +15)
            
            **Підсумок:**
            - 0 і менше → Низький ризик
            - 1–39 → Середній ризик
            - 40–69 → Високий ризик
            - 70+ → Критичний ризик
            """)

        # Завантаження даних у CSV
        csv = financial_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Завантажити фінансові дані (CSV)",
            data=csv,
            file_name=f"{company_name}_financial.csv",
            mime="text/csv"
        )