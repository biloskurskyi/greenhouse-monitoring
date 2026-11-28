# Лабораторна робота 5. Робота з Edge

## Мета

Передати дані датчиків з вузла Raspberry Pi до бази даних центрального сервера за протоколом MQTT.

## Завдання

| Виконавець | Завдання |
|---|---|
| Іванілов | Отримує дані з брокера Mosquitto, зберігає в MongoDB і показує результат (`server/`) |
| Білоскурський | Віддає дані датчиків з бази MySQL на Raspberry Pi через Mosquitto (`rpi/`) |

## Що зроблено

    симулятор → MySQL (RPi) → publish_readings → Mosquitto → subscribe_readings → MongoDB → сторінка статусу

Брокер — стандартний Eclipse Mosquitto 2, окремий сервіс `mosquitto` у `docker-compose.yml`, налаштування в `mosquitto/mosquitto.conf`.

Вузол Raspberry Pi:

- у `Reading` додано поле `published`;
- команда `publish_readings` раз на секунду бере з MySQL невідправлені покази, публікує кожен у топік `greenhouse/<зона>/<датчик>` з QoS 1 і після підтвердження брокера позначає рядок відправленим;
- якщо брокер недоступний, покази залишаються в черзі в MySQL і відправляються після відновлення зв'язку;
- Supervisor запускає publisher поруч із симулятором та uWSGI; сторінка «Покази» показує розмір черги.

Повідомлення:

    greenhouse/zone-a/a-temp-1 {"sensor": "a-temp-1", "zone": "zone-a", "kind": "temperature", "value": 24.88, "measured_at": "2026-11-17T09:33:30.812155+00:00"}

Центральний сервер:

- команда `subscribe_readings` підписується на `greenhouse/#` і кожне повідомлення передає в `mongo.add_reading_to_summary`;
- `add_reading_to_summary` одним `find_one_and_update` з `upsert` оновлює годинне зведення датчика: `$inc` для кількості й суми, `$min`, `$max`, останнє значення і час; потім перераховує середнє;
- сторінка «Статус датчиків» (`SensorStatus`) показує останнє значення кожного датчика і статус: «онлайн», якщо останнє повідомлення не старше 30 секунд, інакше «немає даних»;
- аналітика з лабораторної 3 працює на тих самих зведеннях, тож тепер рахується і за живими даними.

## Порядок запуску і перевірки

Команди з відео. Виконувати з кореня репозиторію (`greenhouse-monitoring/`) у такій послідовності.

1. Показати брокер Eclipse Mosquitto 2: окремий сервіс у compose і його налаштування.
   ```
   grep -n -A4 'mosquitto:' docker-compose.yml; cat mosquitto/mosquitto.conf
   ```
2. Показати publisher вузла: QoS 1, рядок позначається відправленим лише після підтвердження брокера.
   ```
   cat rpi/edge_admin/management/commands/publish_readings.py
   ```
3. Показати subscriber сервера: підписка на `greenhouse/#` і запис у MongoDB.
   ```
   cat server/monitoring/management/commands/subscribe_readings.py
   ```
4. Запустити сервер, вузол, Mosquitto, MongoDB і MySQL і дочекатися готовності.
   ```
   docker compose up -d --build --wait
   ```
5. Перевірити процеси: на вузлі `nginx`, `uwsgi`, `simulator`, `publisher`; на сервері `nginx`, `uwsgi`, `subscriber`. Усі мають бути `RUNNING`.
   ```
   docker compose exec rpi supervisorctl status
   docker compose exec server supervisorctl status
   ```
6. Подивитися живі повідомлення в брокері (топік `greenhouse/<зона>/<датчик>`). Зупинити — `Ctrl+C`.
   ```
   docker compose exec mosquitto mosquitto_sub -t 'greenhouse/#' -v
   ```
7. Зупинити брокер приблизно на 25 секунд: на http://localhost:9001/readings/ росте «у черзі на відправлення». Потім запустити його знову: черга спадає до 0.
   ```
   docker compose stop mosquitto
   docker compose start mosquitto
   ```
8. Зупинити вузол: через 30 секунд на http://localhost:9000/status/ датчики мають статус «немає даних».
   ```
   docker compose stop rpi
   ```
9. Подивитися годинне зведення, зібране з MQTT-повідомлень.
   ```
   docker compose exec mongo mongosh greenhouse --quiet --eval "db.summaries.findOne({sensor_code: 'a-hum-1'}, {_id: 0})"
   ```
10. Запустити вузол знову: дані знову йдуть, статус «онлайн».
    ```
    docker compose start rpi
    ```

## Результати

Датчики на сервері, вузол працює:

![Онлайн](img/lab5-online.jpg)

Вузол зупинено (`docker compose stop rpi`), через 30 секунд:

![Немає даних](img/lab5-offline.jpg)

Зведення в MongoDB, зібране з повідомлень:

    {
      sensor_code: 'a-hum-1',
      period_start: ISODate('2026-11-17T09:00:00.000Z'),
      count: 128,
      kind: 'humidity',
      last_measured_at: ISODate('2026-11-17T09:33:35.859Z'),
      last_value: 60.77,
      max: 64.46,
      min: 59.69,
      sum: 7931.45,
      zone_code: 'zone-a',
      avg: 61.96
    }

Зупинка брокера на 25 секунд: у черзі на вузлі накопичилось 13 показів, після запуску брокера черга спорожніла, втрат немає.

![Покази на вузлі](img/lab5-rpi.jpg)

## Висновки

Вузол і сервер не знають адрес один одного, обидва звертаються лише до брокера, тому другий вузол для нової зони підключається без змін на сервері. Сирі покази залишаються на вузлі, на сервер потрапляє потік, з якого він сам будує зведення. Черга в MySQL і QoS 1 захищають від втрати даних під час обриву зв'язку; ціна — можливі повтори повідомлення, які трохи завищують лічильник у зведенні.

Обмеження: брокер приймає анонімні підключення без TLS, для роботи поза локальною мережею потрібні логін, пароль і шифрування.
