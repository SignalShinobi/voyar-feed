"""Дані для фіду Meta з експорту Хорошопу «Excel (розширений)» у data/products.json.
Усі розміри як окремі товари зі спільним item_group_id; одна картка на колір і ціну.
Запуск: python scripts/horoshop.py ЕКСПОРТ.xlsx|URL (у GitHub Actions — секрет HOROSHOP_EXPORT_URL)."""
import collections, datetime, email.utils, html, io, json, os, re, sys, urllib.request
from xml.sax.saxutils import escape
import openpyxl
from groups import LABELS, group as test_group

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SECTION = 'Тактичний одяг'
COLORS_FILE = os.path.join(ROOT, 'data', 'colors.json')   # артикул -> колір, коли його немає ні в полі, ні в назві
MAX_AGE_DAYS = 2   # старіший експорт означає, що автогенерація в Хорошопі не працює
MIN_ITEMS = 1000   # менше означає зламаний експорт: старий фід не чіпаємо

COLUMNS = {   # мова колонок залежить від мови адмінки
    'sku': ['Артикул'], 'parent': ['Батьківський артикул', 'Родительский артикул'],
    'variant': ['Назва модифікації (UA)', 'Название модификации (UA)'],
    'name': ['Назва (UA)', 'Название (UA)'], 'brand': ['Бренд'], 'section': ['Розділ', 'Раздел'],
    'price': ['Ціна', 'Цена'], 'old': ['Стара ціна', 'Старая цена'],
    'shown': ['Відображати', 'Отображать'], 'stock': ['Наявність', 'Наличие'],
    'photo': ['Фото'], 'gallery': ['Галерея'], 'link': ['Посилання', 'Ссылка'],
    'color': ['Колір', 'Цвет'], 'size': ['Розмір', 'Размер'], 'desc': ['Опис товару (UA)', 'Описание товара (UA)'],
}
REQUIRED = [k for k in COLUMNS if k not in ('variant', 'old', 'gallery', 'desc')]
EXCLUDE_NAME = re.compile(r'шарф-сітка', re.I)
# Колір із назви, якщо поле порожнє. Точніші відтінки стоять перед загальними.
NAME_COLORS = [(re.compile(r'(?<!\w)(?:' + p + r')(?!\w)', re.I), c) for p, c in [
    (r'чорн\w+ мультикам|multicam black', 'Чорний мультикам'), (r'мультикам|multicam|mc', 'Мультикам'),
    (r'піксель|мм-?14|mm-?14', 'Піксель'), (r'хижак', 'Хижак'),
    (r'a-tacs au', 'A-TACS AU'), (r'a-tacs fg', 'A-TACS FG'), (r'flecktarn', 'Flecktarn'), (r'dpm', 'DPM'),
    (r'темно-син\w+', 'Темно-синій'), (r'син(?:ій|я|є|і)', 'Синій'),
    (r'олив(?:а|ков\w+)|olive', 'Олива'), (r'койот|coyote', 'Койот'), (r'хакі|khaki', 'Хакі'),
    (r'графіт\w*', 'Графіт'), (r'чорн(?:ий|а|е|і)|black', 'Чорний'), (r'біл(?:ий|а|е|і)', 'Білий'),
    (r'сір(?:ий|а|е|і)', 'Сірий'), (r'лимонн\w+', 'Лимонний'), (r'жовт\w+', 'Жовтий'),
    (r'пурпуров\w+', 'Пурпуровий'), (r'коричнев\w+', 'Коричневий'), (r'tan', 'Tan'), (r'norman', 'Norman'),
    (r'burgundy', 'Burgundy'), (r'stone', 'Stone'), (r'birch', 'Birch'), (r'cane(?:[ -]\d+)?', 'Cane'),
    (r'татарське зілля', 'Татарське зілля'), (r'дотик сонця', 'Дотик сонця'),
]]

with open(COLORS_FILE, encoding='utf-8') as _f:
    FALLBACK_COLORS = json.load(_f)


def text(v):
    return '' if v is None else str(v).strip()


def plain(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def load(src):
    if src.startswith('http'):
        req = urllib.request.Request(src, headers={'User-Agent': 'Mozilla/5.0 (voyar-feed)'})
        with urllib.request.urlopen(req, timeout=120) as r:
            made = r.headers.get('Last-Modified')
            if made:
                age = datetime.datetime.now(datetime.timezone.utc) - email.utils.parsedate_to_datetime(made)
                if age.days >= MAX_AGE_DAYS:
                    sys.exit(f'Експорт застарів ({made}): фід не оновлено')
            src = io.BytesIO(r.read())
    rows = openpyxl.load_workbook(src, read_only=True).worksheets[0].iter_rows(values_only=True)
    head = [text(h) for h in next(rows)]
    cols = {k: [i for i, h in enumerate(head) if h in names] for k, names in COLUMNS.items()}
    missing = [COLUMNS[k][0] for k in REQUIRED if not cols[k]]
    if missing:
        sys.exit('В експорті немає колонок: ' + ', '.join(missing))
    # «Розмір» повторюється для кожного розділу каталогу: беремо перше непорожнє значення
    return [{k: next((text(r[i]) for i in idx if i < len(r) and text(r[i])), '') for k, idx in cols.items()} for r in rows]


def base_name(p):
    """Назва модифікації точніша за спільну (там інший колір), якщо це не просто розмір."""
    return p['variant'] if len(p['variant']) > 12 else p['name']


def color(p):
    vals = [v.strip() for v in re.split(r'[;/]', p['color']) if v.strip()]
    vals = vals or [c for rx, c in NAME_COLORS if rx.search(base_name(p))][:1]
    vals = vals or [v.strip() for v in FALLBACK_COLORS.get(p['sku'], '').split(';') if v.strip()]
    vals = ['Піксель' if v == 'Пиксель' else v for v in vals]
    return '/'.join(list(dict.fromkeys(vals))[:3])   # Google приймає до трьох кольорів




def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('HOROSHOP_EXPORT_URL')
    if not src:
        sys.exit('Вкажіть файл експорту або HOROSHOP_EXPORT_URL')
    sections = [s.strip() for s in os.environ.get('FEED_SECTIONS', SECTION).split(',')]
    out = []
    for p in load(src):
        top, label = p['section'].partition('/')[0], test_group(p['section'], p['name'], p['parent'] or p['sku'])
        if not (top in sections or label) or p['shown'].lower() not in ('1', 'так', 'да'):
            continue
        if not (p['photo'] and p['link'] and float(p['price'] or 0) > 0) or EXCLUDE_NAME.search(p['name']):
            continue
        price, old = int(float(p['price'])), int(float(p['old'] or 0))
        group, col = p['parent'] or p['sku'], color(p)
        name = plain(base_name(p))
        out.append(dict(url=p['link'], sku=p['sku'], group=group, size=p['size'], color=col,
                        name=name, desc=plain(p['desc'])[:3000], img=p['photo'], price=price,
                        old=old if old > price else None, brand=p['brand'] or 'VOYAR',
                        cat=top if top in sections else LABELS[label], label=label, instock=p['stock'].lower() in ('в наявності', 'в наличии'),
                        card='|'.join([group, col, str(price), str(old)])))
    if len(out) < MIN_ITEMS:
        sys.exit(f'Лише {len(out)} варіантів: схоже, експорт зламаний. Фід не змінюю.')
    out.sort(key=lambda x: x['sku'])
    json.dump(out, open(os.path.join(ROOT, 'data', 'products.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(out), 'варіантів,', len({x['card'] for x in out}), 'карток')


if __name__ == '__main__':
    main()
