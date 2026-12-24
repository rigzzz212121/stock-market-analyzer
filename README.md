# Stock Market Analyzer

Интерактивный анализ исторических цен акций на Streamlit и Plotly.

## Запуск в Streamlit Community Cloud

1. Откройте https://share.streamlit.io и войдите через GitHub.
2. Выберите Create app, репозиторий `rigzzz212121/stock-market-analyzer`, ветку `main`, файл `app.py`.
3. В Advanced settings выберите Python 3.12 и нажмите Deploy.

Для локального запуска установите зависимости из requirements.txt и выполните `streamlit run app.py`.

## Возможности

Выбор тикеров и периода, графики цены и SMA, объёмы, корреляция доходностей, таблицы CSV и сравнение стратегии с удержанием. Расчёты выполняются на исторических данных.

Источник: [Cam Nugent, S&P 500 stock data](https://www.kaggle.com/datasets/camnugent/sandp500), CC0: Public Domain. Исходный CSV сжат gzip без изменения строк.
