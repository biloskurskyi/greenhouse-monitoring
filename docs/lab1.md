# Лабораторна робота 1. Django, uWSGI, Supervisor, Nginx

## Мета

Створити Django-проєкти для системи моніторингу теплиці і запустити їх через uWSGI під керуванням Supervisor за сервером Nginx.

## Завдання

| Виконавець | Завдання |
|---|---|
| Іванілов | Загальний веб-інтерфейс системи моніторингу та його розгортання (`server/`) |
| Білоскурський | Веб-інтерфейс на Raspberry Pi для адміністрування датчиків (`rpi/`) |

Raspberry Pi моделюється окремим контейнером з Debian.

## Що зроблено

Центральний сервер, застосунок `monitoring`:

- моделі `Zone` (зона теплиці) і `Sensor` (датчик зони з межами норми) — `server/monitoring/models.py`;
- `ZoneList` — список зон з датчиками, `ZoneCreate`, `SensorCreate` — форми додавання — `server/monitoring/views.py`;
- `SensorForm.clean` відхиляє датчик, у якого нижня межа норми не менша за верхню.

Вузол Raspberry Pi, застосунок `edge_admin`:

- модель `Sensor` з GPIO-піном та інтервалом опитування — `rpi/edge_admin/models.py`;
- `SensorList`, `SensorCreate`, `SensorUpdate`, `SensorToggle` (увімкнути або вимкнути датчик) — `rpi/edge_admin/views.py`;
- пін обмежено діапазоном 2–27, один пін не можна призначити двом датчикам.

Розгортання в обох вузлах однакове, файли лежать у `deploy/`:

- `uwsgi.ini` — uWSGI слухає сокет `127.0.0.1:8080`;
- `supervisor.conf` — Supervisor запускає uWSGI і Nginx та перезапускає їх після збою;
- `nginx.conf` — Nginx приймає HTTP (порт 9000 на сервері, 9001 на RPi) і передає запити в сокет через `uwsgi_pass`.

## Порядок запуску і перевірки

Команди з відео. Виконувати з кореня репозиторію (`greenhouse-monitoring/`) у такій послідовності. Потрібен Docker.

1. Показати структуру проєкту: два Django-проєкти `server/` і `rpi/`.
   ```
   find . -type f -not -path '*/migrations/*' -not -name '__init__.py' | sort
   ```
2. Показати налаштування розгортання вузла: uWSGI (сокет `127.0.0.1:8080`), Supervisor (запускає uWSGI і Nginx), Nginx (порт 9001 → сокет).
   ```
   cat rpi/deploy/uwsgi.ini
   cat rpi/deploy/supervisor.conf
   cat rpi/deploy/nginx.conf
   ```
3. Зібрати і запустити обидва вузли у фоні.
   ```
   docker compose up -d --build
   ```
4. Перевірити, що контейнери працюють, і подивитися їхні порти (9000, 9001).
   ```
   docker compose ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"
   ```
5. Подивитися процеси під Supervisor: `nginx` і `uwsgi` мають бути `RUNNING`.
   ```
   docker compose exec server supervisorctl status
   docker compose exec rpi supervisorctl status
   ```
6. Перевірити перезапуск: запам'ятати pid uWSGI, «вбити» процес і переконатися, що Supervisor сам підняв його з новим pid.
   ```
   docker compose exec rpi supervisorctl status uwsgi
   docker compose exec rpi sh -c 'kill -9 $(supervisorctl pid uwsgi)'
   docker compose exec rpi supervisorctl status uwsgi
   ```
7. Відкрити в браузері сервер http://localhost:9000 (зони, форми з перевіркою меж норми) і вузол http://localhost:9001 (датчики, перевірка GPIO-піна, вимкнення й увімкнення).

## Результати

Стан процесів у контейнері (`docker compose exec server supervisorctl status`):

    nginx                            RUNNING   pid 9, uptime 0:00:13
    uwsgi                            RUNNING   pid 10, uptime 0:00:13

Сторінка зон центрального сервера:

![Зони](img/lab1-server.jpg)

Сторінка датчиків на вузлі RPi:

![Датчики RPi](img/lab1-rpi.jpg)

## Висновки

Отримали два незалежні Django-застосунки: один описує теплицю в цілому, другий керує датчиками конкретного вузла. Обидва працюють не через `runserver`, а через ланцюжок Nginx → сокет → uWSGI → Django. Supervisor тримає процеси запущеними, тому після падіння uWSGI сайт піднімається без ручного втручання.
