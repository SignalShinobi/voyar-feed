# voyar-feed
Брендований товарний фід VOYAR для каталогу Meta (Facebook/Instagram).
- Фід: `https://signalshinobi.github.io/voyar-feed/feed.xml`
- Картки: `docs/img/`, генерує `scripts/build.py` (дизайн у `scripts/render.py`).
- Поріг для наліпок банків: змінна `BANKS_MIN_PRICE` (за замовчуванням 1000 грн).
- Банки: змінна `BANKS` (зараз abank,pumb,mono; можна додати otp).
- Оновлення: щодня автоматично або вручну — Actions → «Оновити фід» → Run workflow.

## Додатковий фід Google (одяг)
`python scripts/google_apparel.py ЕКСПОРТ.xlsx` створює `docs/google/odiah.xml`: стать, вік, колір, розмір і групи варіантів для Google Merchant Center. Ціни й наявність дає вбудований фід Хорошопу. Фід Meta від цього скрипта не залежить.
