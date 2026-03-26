import logging
import asyncio
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# ============== KONFIGURASI ==============
# Ganti dengan token dari @BotFather
BOT_TOKEN = "8688237846:AAHELmvf2-1ey9TSpKJ7hdOfALVcyzWyXwk"

# Ganti dengan link Adsterra 
ADSTERRA_LINK = "https://www.profitablecpmratenetwork.com/kqfhq8g8?key=c071febea740ce726b657c77f4dafd7a"

# ID Telegram admin untuk menerima notifikasi withdraw
# Cara dapat ID: chat ke @userinfobot, nanti dapat angka ID nya
ADMIN_ID = "7133296170"  

# Data user (sementara, nanti bisa upgrade ke database)
users = {}

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ============== FUNGSI BANTU ==============
def get_user(user_id):
    """Ambil data user atau buat baru"""
    if user_id not in users:
        users[user_id] = {
            'points': 0,
            'ads_watched': 0,
            'last_ad': None,
            'join_date': datetime.now(),
            'username': ''
        }
    return users[user_id]

def update_username(user_id, username):
    """Update username user"""
    if user_id in users:
        users[user_id]['username'] = username
    else:
        get_user(user_id)
        users[user_id]['username'] = username

# ============== COMMAND START ==============
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler untuk perintah /start"""
    user = update.effective_user
    user_data = get_user(user.id)
    update_username(user.id, user.username or "Unknown")
    
    # Keyboard tombol
    keyboard = [
        [InlineKeyboardButton("💰 Dapatkan Poin", callback_data="watch_ad")],
        [InlineKeyboardButton("📊 Status Saya", callback_data="status")],
        [InlineKeyboardButton("🎁 Tukar Poin", callback_data="reward")],
        [InlineKeyboardButton("👥 Referral", callback_data="referral")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    # Pesan sambutan
    welcome_text = f"""
🎉 *Halo @{user.username or 'Pengguna'}!* 🎉

Selamat datang di *Bot Penghasil Uang*!

✨ *Cara Kerja:*
1. Klik tombol *Dapatkan Poin*
2. Lihat iklan yang muncul
3. Dapatkan *10 Poin* setiap iklan
4. Tukar poin dengan hadiah!

📊 *Poin kamu saat ini:* {user_data['points']}

🚀 *Mulai sekarang dan kumpulkan poinmu!*

💡 *Tips:* Semakin sering lihat iklan, semakin banyak poin!
"""
    
    await update.message.reply_text(
        welcome_text,
        parse_mode='Markdown',
        reply_markup=reply_markup
    )
    
    logger.info(f"User baru: @{user.username} (ID: {user.id})")

# ============== TAMPILKAN IKLAN ==============
async def watch_ad(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler untuk menampilkan iklan"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user_data = get_user(user_id)
    update_username(user_id, query.from_user.username or "Unknown")
    
    # Cek cooldown (30 detik)
    if user_data['last_ad']:
        time_diff = (datetime.now() - user_data['last_ad']).total_seconds()
        if time_diff < 30:
            remaining = int(30 - time_diff)
            await query.edit_message_text(
                f"⏳ *Tunggu {remaining} detik* sebelum iklan berikutnya!\n\n"
                f"Manfaatkan waktu ini untuk istirahat sebentar 😊",
                parse_mode='Markdown'
            )
            await asyncio.sleep(2)
            await show_menu(query, user_id)
            return
    
    # Tombol iklan
    keyboard = [
        [InlineKeyboardButton("👆 KLIK UNTUK LIHAT IKLAN 👆", url=ADSTERRA_LINK)],
        [InlineKeyboardButton("✅ Saya Sudah Lihat", callback_data="claim_reward")],
        [InlineKeyboardButton("◀️ Kembali ke Menu", callback_data="menu")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        "🎬 *Iklan Siap Ditampilkan!*\n\n"
        "📢 *Cara Mendapatkan Poin:*\n"
        "└─ Klik tombol 👆 di atas\n"
        "└─ Iklan akan terbuka di browser\n"
        "└─ Tutup iklan setelah muncul\n"
        "└─ Klik tombol '✅ Saya Sudah Lihat'\n\n"
        "💰 *Hadiah:* 10 Poin per iklan\n"
        "⏱️ *Cooldown:* 30 detik\n\n"
        "*Selamat menonton! 🚀*",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

# ============== KLAIM POIN ==============
async def claim_reward(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler untuk klaim poin setelah lihat iklan"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user_data = get_user(user_id)
    
    # Tambah poin
    user_data['points'] += 10
    user_data['ads_watched'] += 1
    user_data['last_ad'] = datetime.now()
    
    # Hitung progress ke hadiah berikutnya
    next_reward = 100 - (user_data['points'] % 100)
    if user_data['points'] % 100 == 0:
        next_reward = 100
    
    await query.edit_message_text(
        f"✅ *BERHASIL!* ✅\n\n"
        f"✨ *+10 Poin*\n"
        f"💰 *Total Poin:* {user_data['points']}\n"
        f"📺 *Iklan Ditonton:* {user_data['ads_watched']}\n\n"
        f"🎯 *Butuh {next_reward} poin lagi* untuk hadiah berikutnya!\n\n"
        f"Terus kumpulkan poinmu! 🔥",
        parse_mode='Markdown'
    )
    
    await asyncio.sleep(2)
    await show_menu(query, user_id)

# ============== STATUS AKUN ==============
async def show_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler untuk melihat status"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user_data = get_user(user_id)
    
    # Hitung progress
    points = user_data['points']
    progress_100 = min(points % 100, 100)
    
    # Buat progress bar
    bar_length = 10
    filled = int(progress_100 / 100 * bar_length)
    bar = "▓" * filled + "░" * (bar_length - filled)
    
    status_text = f"""
📊 *STATUS AKUN*

👤 *Username:* @{query.from_user.username or 'Belum diatur'}
🆔 *User ID:* `{user_id}`
💰 *Total Poin:* *{points}*
📺 *Iklan Ditonton:* *{user_data['ads_watched']}*
📅 *Bergabung:* {user_data['join_date'].strftime('%d %B %Y')}

🎁 *HADIAH YANG TERSEDIA:*
└─ 100 poin = Rp 5.000 (OVO/DANA)
└─ 200 poin = Rp 10.000 (Pulsa)
└─ 500 poin = Rp 25.000 (E-Wallet)

📈 *PROGRESS KE HADIAH 100 POIN:*
└─ [{bar}] {progress_100}%

🎯 *Butuh {100 - progress_100} poin lagi* untuk hadiah pertama!
"""
    
    keyboard = [
        [InlineKeyboardButton("🔄 Refresh", callback_data="status")],
        [InlineKeyboardButton("◀️ Kembali ke Menu", callback_data="menu")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        status_text,
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

# ============== TUKAR POIN ==============
async def show_reward(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler untuk menampilkan menu tukar poin"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user_data = get_user(user_id)
    points = user_data['points']
    
    keyboard = []
    
    # Tampilkan tombol sesuai poin yang dimiliki
    if points >= 100:
        keyboard.append([InlineKeyboardButton("💵 Rp 5.000 (100 poin)", callback_data="reward_100")])
    if points >= 200:
        keyboard.append([InlineKeyboardButton("💵 Rp 10.000 (200 poin)", callback_data="reward_200")])
    if points >= 500:
        keyboard.append([InlineKeyboardButton("💵 Rp 25.000 (500 poin)", callback_data="reward_500")])
    
    if not keyboard:
        keyboard.append([InlineKeyboardButton("❌ Belum ada hadiah yang tersedia", callback_data="no_action")])
    
    keyboard.append([InlineKeyboardButton("◀️ Kembali ke Menu", callback_data="menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    reward_text = f"""
🎁 *TUKAR POIN*

💰 *Poin kamu:* *{points}*

📋 *Daftar Hadiah:*
└─ 100 poin = Rp 5.000
└─ 200 poin = Rp 10.000  
└─ 500 poin = Rp 25.000

⚡ *Cara Tukar:*
1. Pilih hadiah di bawah
2. Admin akan menghubungi kamu
3. Kirim nomor DANA/OVDAMU

⚠️ *Penting:* Proses withdraw 1x24 jam
"""
    
    await query.edit_message_text(
        reward_text,
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

# ============== KLAIM HADIAH ==============
async def claim_reward_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler untuk klaim hadiah"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    reward_type = query.data
    
    reward_map = {
        'reward_100': {'poin': 100, 'nominal': 'Rp 5.000'},
        'reward_200': {'poin': 200, 'nominal': 'Rp 10.000'},
        'reward_500': {'poin': 500, 'nominal': 'Rp 25.000'}
    }
    
    reward = reward_map.get(reward_type)
    user_data = get_user(user_id)
    
    if user_data['points'] >= reward['poin']:
        user_data['points'] -= reward['poin']
        
        # Kirim notifikasi ke admin
        try:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=f"🆕 *WITHDRAW REQUEST!*\n\n"
                     f"👤 *User:* @{query.from_user.username or 'No username'}\n"
                     f"🆔 *ID:* `{user_id}`\n"
                     f"💰 *Hadiah:* {reward['nominal']}\n"
                     f"📊 *Sisa poin:* {user_data['points']}\n"
                     f"📺 *Total iklan:* {user_data['ads_watched']}\n\n"
                     f"📝 *Tindakan:* Hubungi user untuk proses transfer",
                parse_mode='Markdown'
            )
            logger.info(f"Withdraw request: @{query.from_user.username} - {reward['nominal']}")
        except Exception as e:
            logger.error(f"Gagal kirim notifikasi ke admin: {e}")
        
        await query.edit_message_text(
            f"✅ *PERMINTAAN WITHDRAW TERKIRIM!*\n\n"
            f"🎁 *Hadiah:* {reward['nominal']}\n"
            f"💰 *Sisa poin:* {user_data['points']}\n\n"
            f"📌 *Langkah Selanjutnya:*\n"
            f"1. Admin akan menghubungi kamu dalam 1x24 jam\n"
            f"2. Siapkan nomor DANA/OVDAMU\n"
            f"3. Konfirmasi ke admin setelah menerima\n\n"
            f"Terima kasih telah menggunakan bot kami! 🙏",
            parse_mode='Markdown'
        )
    else:
        await query.edit_message_text(
            f"❌ *GAGAL!*\n\n"
            f"Poin kamu: *{user_data['points']}*\n"
            f"Poin yang dibutuhkan: *{reward['poin']}*\n\n"
            f"Kurang *{reward['poin'] - user_data['points']} poin lagi!*\n\n"
            f"Terus kumpulkan poin dengan lihat iklan ya! 🚀",
            parse_mode='Markdown'
        )
    
    await asyncio.sleep(3)
    await show_menu(query, user_id)

# ============== REFERRAL ==============
async def show_referral(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler untuk menampilkan menu referral"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user_data = get_user(user_id)
    
    # Buat link referral (format: t.me/botusername?start=ref_userid)
    bot_username = context.bot.username
    referral_link = f"https://t.me/{bot_username}?start=ref_{user_id}"
    
    referral_text = f"""
👥 *REFERRAL PROGRAM*

🎁 *Dapatkan bonus dengan mengajak teman!*

📋 *Cara Kerja:*
1. Bagikan link referralmu ke teman
2. Teman klik link dan mulai menggunakan bot
3. Kamu dapat *10 poin bonus* setiap teman aktif!

🔗 *LINK REFERRALMU:*
`{referral_link}`

📊 *Statistik:*
├─ Total referral: *0*
└─ Bonus referral: *0 poin*

💡 *Tips:* Share link ke grup atau media sosialmu!
"""
    
    keyboard = [
        [InlineKeyboardButton("📋 Copy Link", callback_data="copy_link")],
        [InlineKeyboardButton("◀️ Kembali ke Menu", callback_data="menu")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        referral_text,
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

# ============== MENU UTAMA ==============
async def show_menu(query, user_id):
    """Menampilkan menu utama"""
    user_data = get_user(user_id)
    
    keyboard = [
        [InlineKeyboardButton(f"💰 Dapatkan Poin ({user_data['points']} poin)", callback_data="watch_ad")],
        [InlineKeyboardButton("📊 Status Saya", callback_data="status")],
        [InlineKeyboardButton("🎁 Tukar Poin", callback_data="reward")],
        [InlineKeyboardButton("👥 Referral & Bonus", callback_data="referral")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        f"🏠 *MENU UTAMA*\n\n"
        f"💰 *Poin kamu:* {user_data['points']}\n"
        f"📺 *Iklan ditonton:* {user_data['ads_watched']}\n\n"
        f"👇 *Pilih menu di bawah:*",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler untuk kembali ke menu"""
    query = update.callback_query
    await query.answer()
    await show_menu(query, query.from_user.id)

async def no_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler untuk tombol yang tidak memiliki aksi"""
    query = update.callback_query
    await query.answer("Fitur sedang dalam pengembangan!")
    await asyncio.sleep(1)
    await show_menu(query, query.from_user.id)

# ============== MAIN ==============
def main():
    """Menjalankan bot"""
    print("=" * 50)
    print("🤖 BOT PENGHASIL UANG - STARTING...")
    print("=" * 50)
    print(f"📱 Bot akan berjalan di: https://t.me/namabotkamu")
    print("⚠️  Pastikan BOT_TOKEN dan ADMIN_ID sudah diisi!")
    print("=" * 50)
    
    # Buat aplikasi
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Tambah command handler
    app.add_handler(CommandHandler("start", start))
    
    # Tambah callback handler
    app.add_handler(CallbackQueryHandler(watch_ad, pattern="watch_ad"))
    app.add_handler(CallbackQueryHandler(claim_reward, pattern="claim_reward"))
    app.add_handler(CallbackQueryHandler(show_status, pattern="status"))
    app.add_handler(CallbackQueryHandler(show_reward, pattern="reward"))
    app.add_handler(CallbackQueryHandler(show_referral, pattern="referral"))
    app.add_handler(CallbackQueryHandler(claim_reward_handler, pattern="reward_"))
    app.add_handler(CallbackQueryHandler(menu, pattern="menu"))
    app.add_handler(CallbackQueryHandler(no_action, pattern="no_action"))
    app.add_handler(CallbackQueryHandler(menu, pattern="copy_link"))  # placeholder
    
    # Jalankan bot
    print("\n✅ Bot berjalan! Tekan Ctrl+C untuk berhenti.\n")
    app.run_polling()

if __name__ == "__main__":
    main()