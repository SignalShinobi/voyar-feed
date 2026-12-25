# voyar-feed
Брендований товарний фід VOYAR для каталогу Meta (Facebook/Instagram).
- Фід: `https://signalshinobi.github.io/voyar-feed/feed.xml`
- Картки: `docs/img/`, генерує `scripts/build.py` (дизайн у `scripts/render.py`).
- Поріг для наліпок банків: змінна `BANKS_MIN_PRICE` (за замовчуванням 1000 грн).
- Банки: змінна `BANKS` (зараз abank,pumb,mono; можна додати otp).
- Оновлення: щодня автоматично або вручну — Actions → «Оновити фід» → Run workflow.
