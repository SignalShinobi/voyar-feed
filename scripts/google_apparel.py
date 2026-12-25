"""Фід Google Merchant Center лише з одягом: docs/google/odiah.xml.

Джерело: експорт Хорошопу «Excel (розширений)», файл або посилання.
Запуск: python scripts/google_apparel.py ЕКСПОРТ.xlsx|URL
У GitHub Actions посилання береться зі змінної середовища HOROSHOP_EXPORT_URL (секрет)."""
import collections, datetime, email.utils, html, io, json, os, re, sys, urllib.request
from xml.sax.saxutils import escape
import openpyxl

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'docs', 'google', 'odiah.xml')
SECTION = 'Тактичний одяг'
COLORS_FILE = os.path.join(ROOT, 'data', 'google_colors.json')   # артикул -> колір, коли його немає ні в полі, ні в назві
MAX_AGE_DAYS = 2   # старіший експорт означає, що автогенерація в Хорошопі не працює
MIN_ITEMS = 500   # менше означає зламаний експорт: старий фід не чіпаємо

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
CATEGORIES = {   # підрозділ -> id категорії Google
    'Штани': 204, 'Футболки та поло': 212, 'Куртки': 203, 'Костюми та комплекти': 7313,
    'Головні убори': 173, 'Кофти та фліски': 212, 'Шкарпетки': 213, 'Шорти': 207,
    'Рукавиці': 170, 'Сорочки та кітелі': 212, 'Термобілизна': 213, 'Убакси': 212,
    'Білизна': 213, 'Жилети': 203, 'Ремені та підтяжки': 169, 'Пончо та дощовики': 203,
}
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


def in_scope(p):
    top, _, sub = p['section'].partition('/')
    return (top == SECTION and sub in CATEGORIES and p['shown'].lower() in ('1', 'так', 'да')
            and p['stock'].lower() in ('в наявності', 'в наличии')
            and p['photo'] and p['link'] and float(p['price'] or 0) > 0 and not EXCLUDE_NAME.search(p['name']))


def base_name(p):
    """Назва модифікації точніша за спільну (там інший колір), якщо це не просто розмір."""
    return p['variant'] if len(p['variant']) > 12 else p['name']


def color(p):
    vals = [v.strip() for v in re.split(r'[;/]', p['color']) if v.strip()]
    vals = vals or [c for rx, c in NAME_COLORS if rx.search(base_name(p))][:1]
    vals = vals or [v.strip() for v in FALLBACK_COLORS.get(p['sku'], '').split(';') if v.strip()]
    vals = ['Піксель' if v == 'Пиксель' else v for v in vals]
    return '/'.join(list(dict.fromkeys(vals))[:3])   # Google приймає до трьох кольорів


def gender(p):
    name = p['name'].lower()
    return 'female' if re.search(r'жіноч|\bpani\b', name) else 'male' if 'чоловіч' in name else 'unisex'


def title(p):
    t = plain(base_name(p))
    if p['size'] and not re.search(r'(?<!\w)' + re.escape(p['size']) + r'(?!\w)', t):
        t = f"{t[:125]}, розмір {p['size']}"
    return t[:150]


def item(p, grouped):
    price, old = float(p['price']), float(p['old'] or 0)
    f = [('id', p['sku']), ('title', title(p)), ('description', (plain(p['desc']) or title(p))[:2000]),
         ('link', p['link']), ('image_link', p['photo'])]
    extra = [u.strip() for u in p['gallery'].split(';') if u.strip() and u.strip() != p['photo']]
    f += [('additional_image_link', u) for u in extra[:5]]
    f += [('availability', 'in_stock'), ('condition', 'new'), ('price', f'{max(price, old):.2f} UAH')]
    if old > price:
        f.append(('sale_price', f'{price:.2f} UAH'))
    group = p['parent'] or p['sku']
    f += [('google_product_category', str(CATEGORIES[p['section'].partition('/')[2]])),
          ('product_type', p['section'].replace('/', ' > ')), ('age_group', 'adult'), ('gender', gender(p)),
          ('color', color(p)), ('size', p['size']), ('item_group_id', group if grouped[group] > 1 else '')]
    if p['brand']:
        f += [('brand', p['brand']), ('mpn', re.sub(r'^(?:CM|KB)-', '', p['sku']))]
    else:
        f.append(('identifier_exists', 'no'))
    return '  <item>\n' + ''.join(f'   <g:{k}>{escape(v)}</g:{k}>\n' for k, v in f if v) + '  </item>\n'


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('HOROSHOP_EXPORT_URL')
    if not src:
        sys.exit('Вкажіть файл експорту або HOROSHOP_EXPORT_URL')
    items = sorted((p for p in load(src) if in_scope(p)), key=lambda p: p['sku'])
    if len(items) < MIN_ITEMS:
        sys.exit(f'Лише {len(items)} товарів одягу: фід не оновлено')
    grouped = collections.Counter(p['parent'] or p['sku'] for p in items)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">\n'
                ' <channel>\n  <title>VOYAR: одяг</title>\n  <link>https://voyar.com.ua/</link>\n'
                '  <description>Одяг VOYAR для Google Merchant Center</description>\n')
        f.writelines(item(p, grouped) for p in items)
        f.write(' </channel>\n</rss>\n')
    print(f'{len(items)} варіантів | без кольору {sum(not color(p) for p in items)}'
          f' | без розміру {sum(not p["size"] for p in items)} | без бренду {sum(not p["brand"] for p in items)}')


if __name__ == '__main__':
    main()
