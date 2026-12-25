"""Додатковий фід Google Merchant Center для одягу з експорту товарів Хорошопу.

Основний фід (ціна, наявність, посилання, фото) формує сам Хорошоп. Цей файл лише
доповнює його за артикулом: стать, вік, колір, розмір, група варіантів, бренд, категорія Google.

Запуск: python scripts/google_apparel.py ЕКСПОРТ.xlsx [ЩЕ.xlsx ...] [--import-out ФАЙЛ.xlsx --import-column НАЗВА]
  --import-out     файл імпорту, який позначає одяг у наявності для фіду Хорошопу
  --import-column  точна назва колонки фідів, як в експорті
Якщо файлів кілька, непорожні значення з наступних доповнюють і замінюють попередні."""
import argparse, collections, os, re, sys
from xml.sax.saxutils import escape
import openpyxl

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FEED_NAME = 'Google Feed for Merchant Center'
SECTION = 'Тактичний одяг'

ALIASES = {
    'sku': ['Артикул'],
    'parent': ['Батьківський артикул', 'Родительский артикул'],
    'name': ['Назва (UA)', 'Название (UA)', 'Назва', 'Название'],
    'section': ['Розділ', 'Раздел'],
    'brand': ['Бренд'],
    'stock': ['Наявність', 'Наличие'],
    'shown': ['Відображати', 'Отображать'],
}
ATTRS = {
    'color': ['Колір', 'Цвет'],
    'camo': ['Камуфляж'],
    'size': ['Розмір', 'Размер'],
    'gender': ['Стать', 'Пол'],
}
# Підрозділ -> id категорії Google
CATEGORIES = {
    'Штани': 204, 'Футболки та поло': 212, 'Куртки': 203, 'Костюми та комплекти': 7313,
    'Головні убори': 173, 'Кофти та фліски': 212, 'Шкарпетки': 213, 'Шорти': 207,
    'Рукавиці': 170, 'Сорочки та кітелі': 212, 'Термобілизна': 213, 'Убакси': 212,
    'Білизна': 213, 'Жилети': 203, 'Ремені та підтяжки': 169, 'Пончо та дощовики': 203,
}
EXCLUDE_NAME = re.compile(r'шарф-сітка', re.I)
# Порядок важливий: точніші відтінки стоять перед загальними
NAME_COLORS = [(re.compile(r'(?<!\w)(?:' + p + r')(?!\w)', re.I), c) for p, c in [
    (r'чорн\w+ мультикам|multicam black', 'Чорний мультикам'),
    (r'мультикам|multicam|mc', 'Мультикам'),
    (r'піксель|мм-?14|mm-?14', 'Піксель'),
    (r'хижак', 'Хижак'), (r'a-tacs au', 'A-TACS AU'), (r'a-tacs fg', 'A-TACS FG'),
    (r'flecktarn', 'Flecktarn'), (r'dpm', 'DPM'),
    (r'темно-син\w+', 'Темно-синій'), (r'син(?:ій|я|є|і)', 'Синій'),
    (r'олив(?:а|ков\w+)|olive', 'Олива'), (r'койот|coyote', 'Койот'), (r'хакі|khaki', 'Хакі'),
    (r'графіт\w*', 'Графіт'), (r'чорн(?:ий|а|е|і)|black', 'Чорний'), (r'біл(?:ий|а|е|і)', 'Білий'),
    (r'сір(?:ий|а|е|і)', 'Сірий'), (r'лимонн\w+', 'Лимонний'), (r'жовт\w+', 'Жовтий'),
    (r'пурпуров\w+', 'Пурпуровий'), (r'коричнев\w+', 'Коричневий'), (r'tan', 'Tan'),
    (r'norman', 'Norman'), (r'burgundy', 'Burgundy'), (r'stone', 'Stone'), (r'birch', 'Birch'),
    (r'cane(?:[ -]\d+)?', 'Cane'), (r'татарське зілля', 'Татарське зілля'), (r'дотик сонця', 'Дотик Сонця'),
]]


def text(v):
    return '' if v is None else str(v).strip()


def read(path, products):
    """Зливає рядки файлу у products за артикулом."""
    ws = openpyxl.load_workbook(path, read_only=True).worksheets[0]
    rows = ws.iter_rows(values_only=True)
    head = [text(h) for h in next(rows)]
    cols = {k: [i for a in names for i, h in enumerate(head) if h == a] for k, names in ALIASES.items()}
    for k, names in ATTRS.items():   # «Колір» або «[Тактичний одяг] Колір»
        cols[k] = [i for i, h in enumerate(head) if re.sub(r'^\[[^\]]*\]\s*', '', h) in names]
    if not cols['sku']:
        sys.exit(f'{path}: немає колонки «Артикул»')
    for r in rows:
        rec = {}
        for k, idx in cols.items():
            v = next((text(r[i]) for i in idx if i < len(r) and text(r[i])), '')
            if v:
                rec[k] = v
        if rec.get('sku'):
            products.setdefault(rec['sku'], {}).update(rec)


def in_scope(p):
    top, _, sub = p.get('section', '').partition('/')
    return (top.strip() == SECTION and sub.strip() in CATEGORIES
            and p.get('shown', '1').lower() in ('1', 'так', 'да', 'yes')
            and not EXCLUDE_NAME.search(p.get('name', '')))


def in_stock(p):
    return p.get('stock', '').lower() in ('в наявності', 'в наличии')


def color(p):
    vals = [v.strip() for k in ('camo', 'color') for v in p.get(k, '').split(';') if v.strip()]
    if not vals:
        vals = [c for rx, c in NAME_COLORS if rx.search(p.get('name', ''))][:1]
    vals = [re.sub(r'\s*\(ММ-14\)', '', v) for v in vals]
    return '/'.join(list(dict.fromkeys(vals))[:3])   # Google приймає до трьох кольорів


def gender(p):
    name = p.get('name', '').lower()
    if 'жіноч' in p.get('gender', '').lower() or re.search(r'жіноч|\bpani\b', name):
        return 'female'
    if 'чоловіч' in p.get('gender', '').lower() or 'чоловіч' in name:
        return 'male'
    return 'unisex'


def item(p, group_sizes):
    sku = p['sku']
    group = p.get('parent') or sku
    f = [('id', sku), ('age_group', 'adult'), ('gender', gender(p)), ('color', color(p)), ('size', p.get('size', '')),
         ('item_group_id', group if group_sizes[group] > 1 else ''),
         ('google_product_category', str(CATEGORIES[p['section'].partition('/')[2].strip()]))]
    if p.get('brand'):
        f += [('brand', p['brand']), ('mpn', re.sub(r'^(?:CM|KB)-', '', sku))]
    else:
        f.append(('identifier_exists', 'no'))
    return '  <item>\n' + ''.join(f'   <g:{k}>{escape(v)}</g:{k}>\n' for k, v in f if v) + '  </item>\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--out', default=os.path.join(ROOT, 'docs', 'google', 'odiah.xml'))
    ap.add_argument('--import-out')
    ap.add_argument('--import-column')
    a = ap.parse_args()
    if a.import_out and not a.import_column:
        ap.error('--import-out потребує --import-column')
    products = {}
    for f in a.files:
        read(f, products)
    items = sorted((p for p in products.values() if in_scope(p)), key=lambda p: p['sku'])
    if not items:
        sys.exit('Одягу не знайдено: перевірте назви колонок і розділів')
    sizes = collections.Counter(p.get('parent') or p['sku'] for p in items)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">\n'
                ' <channel>\n  <title>VOYAR: одяг, додаткові дані</title>\n  <link>https://voyar.com.ua/</link>\n'
                '  <description>Додатковий фід для Google Merchant Center</description>\n')
        f.writelines(item(p, sizes) for p in items)
        f.write(' </channel>\n</rss>\n')
    stock = [p for p in items if in_stock(p)]
    print(f'{len(items)} варіантів у додатковому фіді, з них у наявності {len(stock)}')
    print('у наявності без кольору:', sum(not color(p) for p in stock), '| без розміру:', sum(not p.get('size') for p in stock),
          '| без бренду:', sum(not p.get('brand') for p in stock))
    if a.import_out:
        wb = openpyxl.Workbook()
        wb.active.append(['Артикул', a.import_column])
        for p in stock:
            wb.active.append([p['sku'], FEED_NAME])
        wb.save(a.import_out)
        print(len(stock), 'рядків імпорту')


if __name__ == '__main__':
    main()
