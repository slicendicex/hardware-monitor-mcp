# Оперативное состояние

| Раздел | Актуальное состояние |
|---|---|
| Current version | v0.1, версия Python-пакета 0.1.0. |
| Last updated | 2026-11-29 |
| Release status | Первая публичная версия исходников v0.1, без релизного тега. |
| Implementation status | Критерии v0.1 выполнены. Согласованное дополнение LLM Monitor до v0.2 реализовано и проверено на Windows. |
| Project objective | Предоставлять Local AI Lab аппаратные измерения Windows для исследования локального инференса. |
| Implemented features | Пять read-only аппаратных инструментов и три для LM Studio. Фоновый сборщик опрашивает REST и читает поток `lms`. SQLite хранит до 10 000 записей инференса без текста промптов и ответов. [Контракт LLM Monitor](../README.md#llm-monitor). |
| Key files and entry points | Точка запуска — `hardware_monitor.server`. Сборщики — в `src/hardware_monitor/`, тесты — в `tests/`, версии зависимостей — в `pyproject.toml` и `requirements-win314.txt`. |
| Runtime environment | Windows 10 x64, Python 3.14.3. Разработка в WSL Ubuntu. |
| Commands to install, run and test | [Команды PowerShell установки и запуска](../README.md#установка-и-запуск-в-powershell) и [локальной проверки](../README.md#локальная-проверка). |
| Verification status — локально | 29.11.2026, Windows, Python 3.14.3, `python -m pytest -q -p no:cacheprovider --tb=short` — 22 passed, 1 warning. На рабочем loopback-порту доступны 8 инструментов. Реальный инференс через REST на `qwen/qwen3-30b-a3b-2507` дал 15 входных и 2 выходных токена. MCP и прямое чтение SQLite вернули одну и ту же новую запись, а `stream.last_event_at_utc` совпало с её UTC-меткой. Подписка осталась активной в том же процессе `lms.exe`. |
| Verification status — externally verified | Пользователь подтвердил доступность всех восьми инструментов в ChatGPT. 29.11.2026 через существующий OpenAI Secure MCP Tunnel инструменты `get_lmstudio_status` и `get_inference_history` вернули `listening` и новую запись реального инференса. Клиент туннеля сохранил тот же PID и время запуска. |
| Known limitations | Предупреждение pydantic-settings о поле lifespan в SDK. Обрывы CLI могут оставлять пробелы в истории. Сборщик REST рассчитан на локальный API без обязательного токена. Независимая сверка показателей с HWMonitor пока не завершена. [Ограничения измерений](../CHANGELOG.md#known-limitations). |
| Current task | Устранён обрыв LMS CLI при унаследованных `HTTP_PROXY`/`HTTPS_PROXY`. Коллектор добавляет loopback в `NO_PROXY` для дочернего процесса. На `127.0.0.1:8765/mcp` перезапущен сервер через проектный `pythonw.exe` и `ops/windows_startup.py server`. В текущем контексте Планировщик не показал задачу сервера. [ADR-004](decisions/004-llm-monitor.md). |
| Next version | v0.2 — непрерывный мониторинг. |
| Next actions | Автозапуск после входа в Windows остаётся непроверенным. При поручении v0.2 сверить критерии с ROADMAP.md и составить план периодического сбора. |
