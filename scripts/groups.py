"""Групи товарів для тесту попиту в Meta. Мітка потрапляє у фід як custom_label_0,
за нею в Commerce Manager створюються набори товарів."""
import re

LABELS = {   # мітка -> напис на картці (для товарів поза «Тактичним одягом»)
    'termobilyzna': 'Термобілизна', 'zymovyi-odiah': 'Зимовий одяг', 'rukavytsi-shapky': 'Рукавиці та шапки',
    'plytonosky-rps': 'Плитоноски та РПС', 'napashnyky': 'Напашники', 'zymovi-sitky': 'Маскувальні сітки',
}
# Моделі, відібрані вручну: з назви не видно, що вони для холодного сезону
PICKED = {'KB-6001120208', 'KB-7292-S', 'CM-10095(S)'}   # 4W Stretch, BR Pro GenY 2, Plast Hood


def rx(p):
    return re.compile(p, re.I)


WINTER = rx(r'зим|утепл|бушлат|пухов|7 ?level|level 7|lvl ?7|patrol system|climaguard|soft ?shell|omni-heat|loftliner|woobie')
NOT_WINTER = rx(r'літн|демісез')
CAPS = rx(r'шапк|балаклав|баф|підшоломник')
# Деталі окремо не показуємо; на фото наборів із підсумками видно магазини для зброї
RPS_PARTS = rx(r'лямк|плечові ремені|ремені плечові|камербанд|набір')
# Балістика й зброя не йдуть у тест: у правилах Meta про балістику не сказано, а зброю заборонено
BALLISTIC = rx(r'баліст|бронеплит|клас\w* захист|захист\w* \d клас')


def group(section, name, parent):
    top, _, sub = section.partition('/')
    if top == 'Тактичний одяг':
        if sub == 'Термобілизна':
            return 'termobilyzna'
        if sub == 'Рукавиці' or sub == 'Головні убори' and CAPS.search(name):
            return 'rukavytsi-shapky'
        if parent in PICKED or (sub in ('Куртки', 'Костюми та комплекти', 'Штани')
                                and WINTER.search(name) and not NOT_WINTER.search(name)):
            return 'zymovyi-odiah'
    elif section in ('Бронезахист/Плитоноски', 'РПС та підсумки/РПС'):
        if not RPS_PARTS.search(name) and not BALLISTIC.search(name):
            return 'plytonosky-rps'
    elif section == 'РПС та підсумки/Напашні сумки':
        if not BALLISTIC.search(name):
            return 'napashnyky'
    elif section in ('Маскування/Маскувальні сітки', 'Маскування/Маскувальні сітки з основою'):
        if re.search(r'зимов|альпійськ', name, re.I) and 'індивідуальн' not in name.lower():
            return 'zymovi-sitky'
    return ''
