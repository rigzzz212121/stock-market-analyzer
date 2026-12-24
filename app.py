from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from stock_core import load_data, indicators, compare, evaluate, normalized, DEFAULT, SPLIT

def chart(fig, **kwargs):
    st.plotly_chart(fig, config={"displayModeBar": True, "toImageButtonOptions": {"format": "png"}}, **kwargs)


st.set_page_config(page_title="Stock Market Analyzer", layout="wide")
st.title("Stock Market Analyzer")
st.caption("Исторический анализ акций · дневные данные 2013–2018")

@st.cache_data
def get_data():
    return load_data()

raw, clean = get_data()
st.sidebar.header("Общие фильтры")
names = st.sidebar.multiselect("Тикеры", sorted(clean.Name.unique()), default=DEFAULT)
dates = st.sidebar.date_input("Период", (clean.date.min().date(), clean.date.max().date()),
                              min_value=clean.date.min().date(), max_value=clean.date.max().date())
fast = st.sidebar.slider("Короткое окно SMA", 5, 40, 20, 5)
slow = st.sidebar.slider("Длинное окно SMA", 45, 120, 50, 5)
if not names or len(dates) != 2:
    st.info("Выберите хотя бы один тикер и обе даты.")
    st.stop()
start, end = map(pd.Timestamp, dates)
history = indicators(clean[clean.Name.isin(names)], fast, slow)
view = history[history.date.between(start, end)].copy()
if view.empty:
    st.warning("За выбранный период данных нет.")
    st.stop()

overview, results = st.tabs(["Обзор данных", "Результаты анализа"])
with overview:
    a,b,c,d = st.columns(4)
    a.metric("Строк", f"{len(view):,}".replace(",", " "))
    b.metric("Тикеров", view.Name.nunique())
    c.metric("Среднее close, $", f"{view.close.mean():.2f}")
    d.metric("Медианный объём", f"{view.volume.median():,.0f}".replace(",", " "))
    st.subheader("Качество данных")
    original = raw[raw.Name.isin(names) & raw.date.between(start, end)]
    q1, q3 = view.volume.quantile([.25,.75])
    out = ((view.volume < q1-1.5*(q3-q1)) | (view.volume > q3+1.5*(q3-q1))).sum()
    st.write(f"Пропуски в исходных полях: {int(original.isna().sum().sum())}. "
             f"Полные дубликаты: {int(original.duplicated().sum())}. "
             f"Объёмы за границами 1,5 IQR: {out}. Выбросы сохранены.")
    ticker = st.selectbox("Тикер для графика цены", names)
    one = view[view.Name == ticker]
    fig = go.Figure()
    for col, label in [("close","Закрытие"),("SMA_fast",f"SMA {fast}"),("SMA_slow",f"SMA {slow}")]:
        fig.add_scatter(x=one.date, y=one[col], mode="lines", name=label)
    fig.update_layout(title="Цена и скользящие средние", xaxis_title="Дата", yaxis_title="Цена, $")
    chart(fig, width="stretch")
    fig = px.bar(one, x="date", y="volume", title="Объём торгов",
                 labels={"date":"Дата","volume":"Акции"})
    chart(fig, width="stretch")
    x,y = st.columns(2)
    with x:
        chart(px.histogram(view, x="close", color="Name", nbins=40,
                        title="Распределение цены", labels={"close":"Цена, $"}), width="stretch")
    with y:
        chart(px.box(view, x="Name", y="volume", title="Объёмы по тикерам",
                        labels={"Name":"Тикер","volume":"Акции"}), width="stretch")
    counts = view.groupby("Name", as_index=False).size()
    chart(px.bar(counts, x="Name", y="size", title="Число сессий по тикерам",
                 labels={"Name":"Тикер","size":"Сессии"}), width="stretch")
    pivot = view.pivot(index="date", columns="Name", values="close").sort_index()
    corr = pivot.pct_change(fill_method=None).corr()
    chart(px.imshow(corr, zmin=-1,zmax=1, color_continuous_scale="RdBu_r",
                              title="Корреляция дневных доходностей"), width="stretch")
    st.subheader("Таблица данных")
    query = st.text_input("Поиск по тикеру или дате")
    table = view[["date","Name","open","high","low","close","volume"]]
    if query:
        table = table[table.astype(str).apply(lambda c: c.str.contains(query, case=False, regex=False)).any(axis=1)]
    sort = st.selectbox("Сортировать по", list(table.columns))
    ascending = st.checkbox("По возрастанию", value=True)
    table = table.sort_values(sort, ascending=ascending)
    pages = max(1, (len(table)+49)//50)
    page = st.number_input("Страница", min_value=1, max_value=pages, value=1, step=1)
    st.dataframe(table.iloc[(page-1)*50:page*50], width="stretch")
    st.download_button("Скачать CSV", table.to_csv(index=False).encode("utf-8-sig"), "stocks.csv", "text/csv")

with results:
    st.subheader("Сравнение доходности")
    norm = normalized(view)
    if not norm.empty:
        chart(px.line(norm, render_mode="svg", title="Динамика при общей базе 100",
                        labels={"value":"Индекс","date":"Дата","Name":"Тикер"}), width="stretch")
    # Тестовый интервал фиксирован и не пересекается с ранним периодом.
    test_start = max(start, SPLIT)
    if end <= test_start:
        st.info("Для проверки стратегии выберите период, заканчивающийся после 09.08.2016.")
        st.stop()
    metrics = compare(history, test_start, end)
    if metrics.empty:
        st.info("Недостаточно наблюдений для оценки.")
        st.stop()
    selected = st.selectbox("Тикер для проверки стратегии", names, key="result_ticker")
    res = evaluate(history[history.Name == selected], test_start, end)
    if res is None:
        st.info("Недостаточно наблюдений для выбранного тикера.")
        st.stop()
    base, strat = res["Удержание"], res["SMA"]
    a,b,c = st.columns(3)
    a.metric("SMA, %", f'{100*strat["return"]:.2f}', f'{100*(strat["return"]-base["return"]):.2f} п.п.')
    b.metric("Удержание, %", f'{100*base["return"]:.2f}')
    c.metric("Просадка SMA, %", f'{100*strat["drawdown"]:.2f}')
    equity = pd.DataFrame({k:v["equity"] for k,v in res.items()})
    chart(px.line(equity, render_mode="svg", title="Капитал на тестовом периоде",
                            labels={"value":"Капитал, начальный = 1","date":"Дата"}), width="stretch")
    st.dataframe(metrics.round(2), width="stretch")
    if start < SPLIT:
        with st.expander("Ранний период для сравнения"):
            early = compare(history, start, SPLIT - pd.Timedelta(days=1))
            st.caption("Параметры фиксированы. Ранний период служит для сравнения с тестовым.")
            if not early.empty:
                st.dataframe(early.round(2), width="stretch")
    st.download_button("Скачать метрики", metrics.to_csv(index=False).encode("utf-8-sig"), "metrics.csv")
    delta = strat["return"] - base["return"]
    st.write(f"Для {selected} разница доходности SMA и удержания составляет {100*delta:.2f} п.п. "
             "Сигнал берётся с предыдущего закрытия. Комиссия 0,1% за смену позиции и при закрытии. "
             "При изменении периода результаты пересчитываются.")
    st.caption("Тест начинается не ранее 09.08.2016. SMA использует историю до начала выбранного периода. "
               "Результаты условны и не учитывают налоги, дивиденды и проскальзывание.")


