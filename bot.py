import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
import sqlite3
import requests

# ===== НАСТРОЙКА ПРОКСИ =====
PROXY_URL = "socks5://user:pass@ip:port"  # Замени на свои данные
# Если прокси без логина/пароля: "socks5://ip:port"

# Настройка сессии с прокси
session = requests.Session()
session.proxies = {
    'http': PROXY_URL,
    'https': PROXY_URL
}
session.verify = True

TOKEN = "8950396004:AAG5KMaoz_PoAZ0jPY2PKr04nBt4iDdo7jU"
bot = telebot.TeleBot(TOKEN)
# ===== ПРИМЕНЯЕМ ПРОКСИ К БОТУ =====
from telebot import apihelper
apihelper.proxy = {'https': PROXY_URL}
# =================================

# ПРАЙС
PRICE_LIST = {
    "Меф Кристалл": {"1г": 7000, "2г": 14000, "3г": 20000, "5г": 32000},
    "Меф Мука": {"1г": 6000, "2г": 12000, "3г": 18000, "5г": 27000},
    "СК / A-PvP Кристалл": {"1г": 6500, "2г": 13000, "3г": 19500, "5г": 28500},
    "Метадон": {"1г": 8000, "2г": 16000, "3г": 24000, "5г": 34000},
    "Гаш": {"1г": 4500, "2г": 9000, "3г": 12000, "5г": 17000},
    "Шишки цельные": {"1г": 4500, "2г": 9000, "3г": 12000},
    "Шишки битые": {"1г": 4000, "2г": 8000, "3г": 11500},
    "MDMA Мука": {"1г": 6000, "2г": 12000, "3г": 18000, "5г": 24000},
    "Амфетамин": {"1г": 7000, "2г": 12000, "3г": 17000, "5г": 30000},
    "Целые бошки": {"1г": 5500, "2г": 10000, "5г": 23000},
    "Героин [Afghan Powder]": {"0.5г": 7500, "1г": 13500, "2г": 25000, "5г": 58000},
    "Кокаин [Bolivia Pure]": {"0.5г": 9000, "1г": 16500, "2г": 31000, "5г": 72000},
    "Pfizer 300mg": {"14шт": 4500, "28шт": 6700}
}

PAYMENT_LINK = "https://funpay.com/users/6236800/"

conn = sqlite3.connect('orders.db', check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS orders 
             (user_id INT, username TEXT, product TEXT, weight TEXT, price INT, status TEXT)''')
conn.commit()

user_state = {}

def product_keyboard():
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    for product in PRICE_LIST.keys():
        markup.add(KeyboardButton(product))
    markup.add(KeyboardButton("❌ Отмена"))
    return markup

def weight_keyboard(product):
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    for w in PRICE_LIST[product].keys():
        markup.add(KeyboardButton(w))
    markup.add(KeyboardButton("◀️ Назад"))
    return markup

@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(message.chat.id, "🔌 ObezvozhenShop активирован.\nВыберите товар из прайса:", reply_markup=product_keyboard())
    user_state[message.chat.id] = {}

@bot.message_handler(func=lambda m: m.text in PRICE_LIST.keys())
def select_product(message):
    product = message.text
    user_state[message.chat.id]['product'] = product
    bot.send_message(message.chat.id, f"✅ {product}\nВыберите вес/количество:", reply_markup=weight_keyboard(product))

@bot.message_handler(func=lambda m: m.text in [w for p in PRICE_LIST for w in PRICE_LIST[p].keys()])
def select_weight(message):
    weight = message.text
    uid = message.chat.id
    product = user_state.get(uid, {}).get('product')
    if not product:
        bot.send_message(uid, "❌ Сначала выберите товар.", reply_markup=product_keyboard())
        return
    price = PRICE_LIST[product][weight]
    username = message.from_user.username or "no_username"
    
    c.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)", 
              (uid, username, product, weight, price, "заказ оформлен"))
    conn.commit()
    
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton("💸 Перейти к оплате", url=PAYMENT_LINK))
    
    bot.send_message(uid, f"""
📦 ВАШ ЗАКАЗ:
Товар: {product}
Вес: {weight}
Сумма: {price} ₽

⬇️ ДЛЯ ОПЛАТЫ ПЕРЕЙДИТЕ ПО ССЫЛКЕ ⬇️
""", reply_markup=telebot.types.ReplyKeyboardRemove())
    
    bot.send_message(uid, f"🔗 Ссылка для оплаты: {PAYMENT_LINK}\n\n❗ ВНИМАНИЕ: Доставка и наличие по регионам / городам уточняйте на сайте после оплаты. При переходе обязательно проверьте, работает ли доставка в ваш город.", reply_markup=markup)
    bot.send_message(uid, "✅ Заказ принят. Все вопросы по оплате, наличию и доставке в ваш регион/город решаются на сайте FunPay.")
    
    user_state[uid] = {}

@bot.message_handler(func=lambda m: m.text == "❌ Отмена" or m.text == "◀️ Назад")
def cancel(message):
    user_state[message.chat.id] = {}
    bot.send_message(message.chat.id, "❌ Отменено. /start - главное меню")

@bot.message_handler(func=lambda m: True)
def ignore_all(message):
    bot.send_message(message.chat.id, "❓ Для оформления заказа нажмите /start и выберите товар из меню.")

print("Бот запущен и работает...")
bot.infinity_polling()
