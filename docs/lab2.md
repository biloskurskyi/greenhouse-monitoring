# Лабораторна робота 2. Взаємодія з базами даних

## Мета

Підключити до системи бази даних: MongoDB для зведених даних на центральному сервері та MySQL для поточних показів на вузлі Raspberry Pi.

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
- модель `Reading` — один вимір датчика з часом вимірювання;
- команда `simulate_sensors` імітує датчики: раз на секунду перевіряє увімкнені датчики і для тих, у кого минув інтервал опитування, записує новий вимір; Supervisor тримає її запущеною поруч з uWSGI;
- сторінка «Покази» (`ReadingList`) виводить 50 останніх рядків.

## Порядок запуску і перевірки

Команди з відео. Виконувати з кореня репозиторію (`greenhouse-monitoring/`) у такій послідовності. Якщо бази порожні, спершу додати через браузер зону `zone-a` і датчики `a-temp-1`, `a-hum-1`, `a-soil-1` на сервері (http://localhost:9000), а датчики з тими самими кодами — на вузлі (http://localhost:9001).

1. Показати нові сервіси в `docker-compose.yml`: MongoDB для сервера і MySQL для вузла.
   ```
   grep -n -A3 'mongo:\|rpi-mysql:' docker-compose.yml
   ```
2. Показати функції роботи з колекцією `summaries` (pymongo).
   ```
   grep -n '^def ' server/monitoring/mongo.py
   ```
3. Показати модель `Reading`: один вимір датчика на вузлі.
   ```
   sed -n '/class Reading/,/ordering/p' rpi/edge_admin/models.py
   ```
4. Показати, що Supervisor тепер запускає ще й симулятор датчиків.
   ```
   cat rpi/deploy/supervisor.conf
   ```
5. Запустити сервер, вузол, MongoDB і MySQL і дочекатися готовності.
   ```
   docker compose up -d --build --wait
   docker compose ps --format "table {{.Name}}\t{{.Status}}"
   ```
6. Заповнити MongoDB годинними зведеннями за 14 днів.
   ```
   docker compose exec server python manage.py seed_summaries
   ```
7. Перевірити MongoDB: кількість документів, один документ, унікальний індекс `sensor_code + period_start`.
   ```
   docker compose exec mongo mongosh greenhouse --quiet --eval "db.summaries.countDocuments({})"
   docker compose exec mongo mongosh greenhouse --quiet --eval "db.summaries.findOne({}, {_id: 0})"
   docker compose exec mongo mongosh greenhouse --quiet --eval "db.summaries.getIndexes().map(i => i.key)"
   ```
8. Подивитися ті самі покази вузла прямо в таблиці MySQL: останні 6 рядків і їхню кількість. Якщо повторити команду, число росте.
   ```
   docker compose exec rpi-mysql mysql -urpi -prpi-dev-password greenhouse_rpi -e "select * from edge_admin_reading order by id desc limit 6; select count(*) from edge_admin_reading;"
   ```
9. Відкрити в браузері зведення http://localhost:9000/summaries/ (вибірка за період, видалення старих) і покази вузла http://localhost:9001/readings/.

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

Сторінка показів на вузлі RPi:

![Покази](img/lab2-rpi.jpg)

## Висновки

Дані розділено за призначенням. На вузлі лежать сирі покази з фіксованою структурою, тому там реляційна MySQL. На сервері зберігаються зведення, які зручно читати цілими документами по датчику і періоду, тому там MongoDB. Довідник зон і датчиків сервера невеликий і зв'язаний зовнішнім ключем, для нього вистачає SQLite.
