# ДЗ 6. Статический анализ и CI

Для запуска нужны Python 3.13 и JDK 21. Команды выполняются в корне проекта.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-analysis.txt
```

```bash
black --check --diff src &&
flake8 src --extend-ignore=CCR001 &&
flake8 src --select=CCR001 --max-cognitive-complexity=7 &&
pyrefly check --config pyrefly.toml &&
vulture src vulture_whitelist.py &&
bandit -r src &&
python -m pytest
```

Системные тесты запускают приложенный JAR с временной базой. Переменная `SERVER_URL` позволяет указать адрес учебного сервера.

[Аналитический отчёт](REPORT.md) содержит разбор изменений и результаты локальных запусков. В GitHub Actions отчёт `static-analysis.md` публикуется в сводке запуска и в артефакте `static-analysis-report`.
