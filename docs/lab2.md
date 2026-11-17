# Лабораторна робота 2. Взаємодія з базами даних

## Мета

Підключити до системи бази даних: MongoDB для зведених даних на центральному сервері та MySQL для поточних показань на вузлі Raspberry Pi.

## Завдання

| Виконавець | Завдання |
|---|---|
| Іванілов | MongoDB: зведені дані в загальній системі (`server/`) |
| Білоскурський | MySQL на Raspberry Pi: дані датчиків у реальному часі (`rpi/`) |

## Що зроблено

Центральний сервер:

- `server/monitoring/mongo.py` — робота з колекцією `summaries` через `pymongo`: `add_summary`, `add_summaries` (вставка), `find_summaries` (вибірка датчика за період), `get_latest_summary` (останній запис), `delete_summaries_before` (видалення старих), `count_summaries`;
- документ колекції — зведення за годину по одному датчику: `sensor_code`, `zone_code`, `kind`, `period_start`, `avg`, `min`, `max`, `count`; на пару `sensor_code` + `period_start` стоїть унікальний індекс;
- команда `seed_summaries` заповнює колекцію тестовими зведеннями за 14 днів для всіх датчиків із довідника;
- сторінка «Зведені дані» (`SummaryList`, `SummaryCleanup`) показує останній запис кожного датчика, вибірку за період і форму видалення старих записів.

Довідник зон і датчиків залишився в SQLite, у MongoDB лежать лише виміри.

Вузол Raspberry Pi:

- база вузла переведена з SQLite на MySQL (`rpi/config/settings.py`, сервіс `rpi-mysql` у `docker-compose.yml`);
- модель `Reading` — одне показання датчика з часом вимірювання;
- команда `simulate_sensors` імітує датчики: раз на секунду перевіряє увімкнені датчики і для тих, у кого минув інтервал опитування, записує нове показання; Supervisor тримає її запущеною поруч з uWSGI;
- сторінка «Показання» (`ReadingList`) виводить 50 останніх рядків.

## Запуск

    docker compose up --build
    docker compose exec server python manage.py seed_summaries

Датчики вузла додаються на http://localhost:9001, після цього симулятор починає писати показання.

## Результати

Колекція MongoDB після заповнення (`docker compose exec mongo mongosh greenhouse`):

    > db.summaries.countDocuments({})
    1008
    > db.summaries.findOne({}, {_id: 0})
    {
      sensor_code: 'a-hum-1',
      zone_code: 'zone-a',
      kind: 'humidity',
      period_start: ISODate('2026-11-03T09:00:00.000Z'),
      avg: 67.83,
      min: 67.54,
      max: 68.11,
      count: 60
    }

Сторінка зведених даних з вибіркою за період:

![Зведені дані](img/lab2-server.jpg)

Таблиця MySQL на вузлі (`select * from edge_admin_reading order by id desc limit 3`):

    id  value  measured_at                 sensor_id
    8   24.83  2026-11-17 09:22:14.110329  1
    7   71.91  2026-11-17 09:22:14.110329  3
    6   60.69  2026-11-17 09:22:14.110329  2

Сторінка показань на вузлі RPi:

![Показання](img/lab2-rpi.jpg)

## Висновки

Дані розділено за призначенням. На вузлі лежать сирі показання з фіксованою структурою, тому там реляційна MySQL. На сервері зберігаються зведення, які зручно читати цілими документами по датчику і періоду, тому там MongoDB. Довідник зон і датчиків сервера невеликий і зв'язаний зовнішнім ключем, для нього вистачає SQLite.
