# Лабораторная работа № 9: телеметрия сервиса «Кофейня»

Сервис заказов на FastAPI с JSON-логами и метриками, сбор метрик в Prometheus, панель мониторинга в Grafana и оповещение `ServiceDown`.

## Запуск

Нужен Docker с Compose. Если Docker не установлен, откройте репозиторий в GitHub Codespaces: окружение описано в `.devcontainer`.

```bash
docker compose up --build -d
python demo.py
```

`demo.py` создаёт пять заказов и завершает первые три. Чтобы на графиках появились линии, повторите его несколько раз с паузами:

```bash
for i in 1 2 3 4 5 6 7 8
do
  python demo.py
  sleep 6
done
```

В PowerShell:

```powershell
1..8 | ForEach-Object {
  py demo.py
  Start-Sleep -Seconds 6
}
```

| Адрес | Что там |
|---|---|
| http://localhost:8000/docs | документация API |
| http://localhost:8000/metrics | метрики сервиса |
| http://localhost:9090/targets | состояние цели `app` |
| http://localhost:9090/alerts | оповещение `ServiceDown` |
| http://localhost:3000/d/coffee-lab9 | панель «Кофейня», вход admin / admin |

## Журнал одного заказа

```bash
docker compose logs --no-log-prefix app | grep "ID заказа"
```

## Проверка оповещения

```bash
docker compose stop app    # через 30–45 секунд ServiceDown перейдёт в Firing
docker compose start app   # оповещение снимется
```

Заказы хранятся в памяти процесса и после перезапуска `app` пропадают.

## Файлы

- `main.py` – эндпоинты, JSON-логи и метрики
- `demo.py` – тестовые запросы
- `prometheus/` – опрос `app:8000` раз в 5 секунд и правило оповещения
- `grafana/` – источник данных, загрузка панели и её экспорт `dashboard.json`
