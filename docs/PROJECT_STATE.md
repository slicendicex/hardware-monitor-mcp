# Оперативное состояние

| Раздел | Актуальное состояние |
|---|---|
| Current version | v0.1, версия Python-пакета 0.1.0. |
| Last updated | 2026-11-28 |
| Release status | Первая публичная версия исходников v0.1, без релизного тега. |
| Implementation status | Локальный MVP реализован и проверен на Windows. Критерии v0.1 выполнены. |
| Project objective | Предоставлять Local AI Lab аппаратные измерения Windows для исследования локального инференса. |
| Implemented features | Пять read-only MCP-инструментов для CPU, RAM, GPU, сведений о системе и объединённого снимка с UTC. |
| Key files and entry points | Точка запуска — `hardware_monitor.server`. Сборщики — в `src/hardware_monitor/`, тесты — в `tests/`, версии зависимостей — в `pyproject.toml` и `requirements-win314.txt`. |
| Runtime environment | Windows 10 x64, Python 3.14.3. Разработка в WSL Ubuntu. |
| Commands to install, run and test | [Команды PowerShell установки и запуска](../README.md#установка-и-запуск-в-powershell) и [локальной проверки](../README.md#локальная-проверка). |
| Verification status — локально | 28.11.2026, Windows, Python 3.14.3, `python -m pytest -q -p no:cacheprovider --tb=short` в проектной .venv — 15 passed, 1 warning. `pip check` прошёл. Через loopback проверены initialize, tools/list и tools/call всех пяти инструментов. Тест с принудительной остановкой `pythonw.exe` подтвердил завершение фонового процесса и дочернего тестового процесса. На стенде ранее подтверждено чтение реальных показаний CPU и NVIDIA GPU. |
| Verification status — externally verified | По сообщению пользователя, Windows 10 и Python 3.14.3: OpenAI Secure MCP Tunnel через HTTP-прокси; ChatGPT обнаружил и вызвал get_system_info, get_cpu_stats, get_ram_stats, get_gpu_stats и get_snapshot (5/5). Получены реальные показатели CPU, RAM и NVIDIA GPU. |
| Known limitations | Предупреждение pydantic-settings о поле lifespan в SDK. Независимая сверка показателей с HWMonitor пока не завершена. [Ограничения измерений](../CHANGELOG.md#known-limitations). |
| Current task | Исправлен скрипт автозапуска. Задача туннеля ждёт MCP initialize до 60 секунд, а Windows Job Object связывает срок жизни клиента с фоновой задачей. Добавлен локальный журнал без реквизитов. Установленные задачи и параметры DPAPI сохранены. [Управление автозапуском](../README.md#автозапуск-при-входе-в-windows). |
| Next version | v0.2 — непрерывный мониторинг. |
| Next actions | Сквозная проверка после входа в Windows остаётся открытой. Проверить свежий get_snapshot из ChatGPT и отсутствие процесса клиента после остановки установленной задачи. При поручении v0.2 сверить критерии с ROADMAP.md и составить план периодического сбора. |
