"""Фід Google Merchant Center лише з одягом: docs/feed-google.xml.

Джерело: експорт Хорошопу «Excel (розширений)», файл або посилання.
Запуск: python scripts/google_apparel.py ЕКСПОРТ.xlsx|URL
У GitHub Actions посилання береться зі змінної середовища HOROSHOP_EXPORT_URL (секрет)."""
import collections, os, re, sys
from xml.sax.saxutils import escape
from horoshop import EXCLUDE_NAME, ROOT, SECTION, base_name, color, load, plain   # спільне з фідом Meta

OUT = os.path.join(ROOT, 'docs', 'feed-google.xml')
MIN_ITEMS = 500   # менше означає зламаний експорт: старий фід не чіпаємо

CATEGORIES = {   # підрозділ -> id категорії Google
    'Штани': 204, 'Футболки та поло': 212, 'Куртки': 203, 'Костюми та комплекти': 7313,
    'Головні убори': 173, 'Кофти та фліски': 212, 'Шкарпетки': 213, 'Шорти': 207,
    'Рукавиці': 170, 'Сорочки та кітелі': 212, 'Термобілизна': 213, 'Убакси': 212,
    'Білизна': 213, 'Жилети': 203, 'Ремені та підтяжки': 169, 'Пончо та дощовики': 203,
}


def in_scope(p):
    top, _, sub = p['section'].partition('/')
    return (top == SECTION and sub in CATEGORIES and p['shown'].lower() in ('1', 'так', 'да')
            and p['stock'].lower() in ('в наявності', 'в наличии')
            and p['photo'] and p['link'] and float(p['price'] or 0) > 0 and not EXCLUDE_NAME.search(p['name']))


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
