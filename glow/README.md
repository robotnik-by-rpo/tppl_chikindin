# Инструкция по запуску

В корневой директории pascal находится Makefile. Он имеет следующие таргеты.
### Таргеты
|таргет|описание|
|------|--------|
|run-device FILE="ваш файл с glow кодом" PORT="порт socat"|Запуск программы в режиме device|
|run-sim FILE="ваш файл с glow кодом"|Запуск программы в режиме simulate|
|venv|Создает python виртуальное окружение|
|test-install|Установка pytest|
|test-cor|Получить процент покрытия тестами кода|
|socat|Запускает socat|
|client PORT="порт socat"|Запуск client.py|
|sim|Запуск скрипта simulator.py|

Для проверки работоспособности достаточно запустить 4 таргета: 
* run-device ="ваш файл с выражениями" PORT="порт socat", 
* test-cor, 
* client PORT="порт socat", 
* run-sim FILE="ваш файл с glow кодом"

## Примечание
Таргеты socat, sim и run-(--mode) каждый запускать в отдельном терминале

## Демонстрация кода с пары на устрйостве
```bash
 make run-device FILE=glow/examples/para.glow PORT=<порт>
```