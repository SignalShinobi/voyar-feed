# voyar-feed
Брендований товарний фід VOYAR для каталогу Meta (Facebook/Instagram).
- Фід: `https://feed.voyar.com.ua/feed-fb.xml`
- Картки: `docs/img/`, генерує `scripts/build.py` (дизайн у `scripts/render.py`).
- Поріг для наліпок банків: змінна `BANKS_MIN_PRICE` (за замовчуванням 1000 грн).
- Банки: змінна `BANKS` (зараз abank,mono; можна додати pumb, otp).
- Дані: експорт Хорошопу «Excel (розширений)» з автогенерацією; посилання в секреті `HOROSHOP_EXPORT_URL`. Скрипт `scripts/horoshop.py`.
- Склад: розділ «Тактичний одяг», усі розміри (кожен окремий товар зі спільним `item_group_id`); одна картка на колір і ціну. Інші розділи: змінна `FEED_SECTIONS`.
- Групи для тесту попиту: `custom_label_0` (правила в `scripts/groups.py`). Плитоноски, РПС, напашники й зимові сітки входять у фід лише за цими правилами, без балістики.
- Оновлення: щодня о 06:30 за Києвом або вручну — Actions → «Оновити фід» → Run workflow.

## Фід Google Merchant Center (одяг)
- Фід: `https://feed.voyar.com.ua/feed-google.xml`, генерує `scripts/google_apparel.py` з того самого експорту Хорошопу.
- Фото звичайні, без дизайну: Google не дозволяє рекламний текст на фото.
- Склад: одяг у наявності. Категорії: `CATEGORIES` у скрипті.
- Оновлення: щодня о 06:45 за Києвом або вручну — Actions → «Оновити фід Google» → Run workflow.
