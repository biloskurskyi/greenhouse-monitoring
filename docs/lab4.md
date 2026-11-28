# Лабораторна робота 4. Тестування у Django

## Мета

Написати модульні тести для обох застосунків, запустити їх і виправити знайдені помилки.

## Завдання

| Виконавець | Завдання |
|---|---|
| Іванілов | 5 модульних тестів центрального сервера (`server/monitoring/tests.py`) |
| Білоскурський | 5 модульних тестів вузла Raspberry Pi (`rpi/edge_admin/tests.py`) |

## Що зроблено

Тести написані на `django.test.TestCase`: кожен тест виконується у власній транзакції на окремій тестовій базі (SQLite на сервері, `test_greenhouse_rpi` у MySQL на вузлі).

Центральний сервер:

| Тест | Що перевіряє |
|---|---|
| `test_pages_load` | сторінки зон і форм відкриваються з кодом 200 і своїм шаблоном |
| `test_sensor_with_wrong_norm_fails` | форма відхиляє датчик, у якого нижня межа норми більша за верхню |
| `test_sensor_created` | правильна форма створює датчик, він з'являється у списку зони |
| `test_watering_forecast_follows_drying_line` | на рівномірному висиханні 1 % за годину прогноз дає швидкість 1.0 і точний час перетину норми |
| `test_watering_forecast_is_not_in_the_past` | якщо ґрунт уже сухіший за норму, час поливу не може бути раніше останнього виміру |

Вузол Raspberry Pi:

| Тест | Що перевіряє |
|---|---|
| `test_pages_load` | чотири сторінки вузла відкриваються з кодом 200 і своїм шаблоном |
| `test_gpio_pin_out_of_range_fails` | форма відхиляє GPIO-пін 40 |
| `test_sensor_created` | правильна форма створює увімкнений датчик |
| `test_toggle_disables_sensor` | POST на перемикач вимикає датчик |
| `test_state_reports_overheating` | на зростаючих показах вище 28 °C стан «вище норми», тренд «росте» |

## Порядок запуску і перевірки

Команди з відео. Виконувати з кореня репозиторію (`greenhouse-monitoring/`) у такій послідовності.

1. Показати список тестів обох застосунків.
   ```
   grep -n 'class \|def test_' rpi/edge_admin/tests.py server/monitoring/tests.py
   ```
2. Показати тести вузла: форма відхиляє GPIO-пін 40, перемикач вимикає датчик, на зростаючих показах понад 28 °C стан «вище норми» і тренд «росте».
   ```
   sed -n '/def test_gpio_pin_out_of_range_fails/,/def test_state_reports_overheating/p' rpi/edge_admin/tests.py
   sed -n '/def test_state_reports_overheating/,$p' rpi/edge_admin/tests.py
   ```
3. Показати тести прогнозу поливу на сервері: відповідь на рівномірному висиханні відома наперед.
   ```
   sed -n '/def test_watering_forecast_follows_drying_line/,$p' server/monitoring/tests.py
   ```
4. Запустити систему і дочекатися готовності.
   ```
   docker compose up -d --build --wait
   ```
5. Запустити 5 тестів сервера (тестова база SQLite). Очікуваний результат: `Ran 5 tests ... OK`.
   ```
   docker compose exec server python manage.py test monitoring -v 2
   ```
6. Запустити 5 тестів вузла (тестова база `test_greenhouse_rpi` у MySQL). Очікуваний результат: `Ran 5 tests ... OK`.
   ```
   docker compose exec rpi python manage.py test edge_admin -v 2
   ```
7. Показати виправлення, яке знайшли тести: прогноз поливу більше не повертає час у минулому (ознака `overdue`), а сторінка в такому разі пише «полити зараз».
   ```
   sed -n '/^def forecast_watering/,/^def analyze_sensor/p' server/monitoring/analytics.py
   grep -n -B1 -A3 'overdue' server/templates/analytics.html
   ```

## Результати

Перший запуск на сервері знайшов помилку в `forecast_watering`:

    FAIL: test_watering_forecast_is_not_in_the_past
    AssertionError: Timestamp('2026-11-02 06:00:00+0200', tz='Europe/Kyiv') not greater than or equal to Timestamp('2026-11-02 15:00:00+0200', tz='Europe/Kyiv')
    Ran 5 tests in 0.027s
    FAILED (failures=1)

Коли вологість уже опустилась нижче норми, функція повертала момент перетину в минулому, і сторінка писала «буде досягнуто» з датою, що вже пройшла. Виправлення: момент обмежено часом останнього виміру, у результат додано ознаку `overdue`, сторінка в такому разі показує «полити зараз».

Після виправлення:

    Ran 5 tests in 0.029s
    OK

Тести вузла RPi помилок не знайшли:

    Ran 5 tests in 0.074s
    OK

## Висновки

Тести форм і сторінок повторюють дії користувача і ловлять поломки при зміні моделей чи адрес. Корисніше за все виявився тест розрахункової функції на вхідних даних, для яких відповідь відома наперед: він показав помилку, якої на тестових даних генератора не видно, бо там ґрунт завжди поливають вчасно.
