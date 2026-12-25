# voyar-feed
Брендований товарний фід VOYAR для каталогу Meta (Facebook/Instagram).
- Фід: `https://signalshinobi.github.io/voyar-feed/feed.xml`
- Картки: `docs/img/`, генерує `scripts/build.py` (дизайн у `scripts/render.py`).
- Поріг для наліпок банків: змінна `BANKS_MIN_PRICE` (за замовчуванням 1000 грн).
- Банки: змінна `BANKS` (зараз abank,pumb,mono; можна додати otp).
- Оновлення: щодня автоматично або вручну — Actions → «Оновити фід» → Run workflow.

## Фід Google Merchant Center (одяг)
- Фід: `https://signalshinobi.github.io/voyar-feed/google/odiah.xml`
- Джерело: експорт Хорошопу «Excel (розширений)» з увімкненою автогенерацією. Посилання на нього зберігається в секреті репозиторію `HOROSHOP_EXPORT_URL`.
- Входить лише одяг у наявності. Категорії та винятки: `CATEGORIES` і `EXCLUDE_NAME` у `scripts/google_apparel.py`.
- Оновлення: щодня або вручну, Actions → «Оновити фід Google». Фід Meta від нього не залежить.
