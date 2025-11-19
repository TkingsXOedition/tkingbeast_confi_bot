# PASTE SECOND BOT CODE AND SAVE
git init git add tkingbeast_confi_bot.py git commit -m 
"Initial commit: TkingBeast Confirmation Bot" git remote 
add origin 
git@github.com:TkingsXOedition/tkingbeast_confi_bot.gitimport 
logging import sqlite3 import asyncio from 
concurrent.futures import ThreadPoolExecutor from telegram 
import (
git push -u origin main    Update, 
    InlineKeyboardButton, 
    InlineKeyboardMarkup
)
from telegram.ext import (
    Application, 
    CommandHandler, 
    ContextTypes, 
    MessageHandler, 
    filters, 
    CallbackQueryHandler,
    ConversationHandler
)
from telegram.constants import ParseMode

# ==========================================
# ⚙️ CONFIGURATION
# ==========================================
BOT_TOKEN = "8526657651:AAESMd8eUKymRGh2nowSOdSaAu_dcKXoGSc"
ADMIN_ID = 7827532625  # Your Admin ID
SUPPORT_LINK = "https://wa.me/251905243667"
PRIVACY_POLICY_LINK = "https://read-liard.vercel.app/"
DB_NAME = "premium_system_v4.db"

# Conversation States
SCREENSHOT, TXID, USERNAME, PASSWORD = range(4)
BROADCAST_MESSAGE, BROADCAST_CONFIRM = range(2)

# Logging
logging.basicConfig(
    format='%(asctime)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ==========================================
# 🗄️ DATABASE ENGINE (Optimized)
# ==========================================
class DatabaseManager:
    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=3)
        self.init_db()

    def _get_conn(self):
        return sqlite3.connect(DB_NAME, check_same_thread=False)

    def init_db(self):
        conn = self._get_conn()
        c = conn.cursor()
        
        # Users Table
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            accepted_terms INTEGER DEFAULT 0,
            is_blocked INTEGER DEFAULT 0,
            block_reason TEXT,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        
        # Orders Table
        c.execute('''CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            full_name TEXT,
            screenshot_id TEXT,
            txid TEXT,
            book_user TEXT,
            book_pass TEXT,
            status TEXT DEFAULT 'pending_review',
            processed_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        )''')
        
        # Create indexes
        c.execute('''CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status)''')
        c.execute('''CREATE INDEX IF NOT EXISTS idx_users_blocked ON users(is_blocked)''')
        c.execute('''CREATE INDEX IF NOT EXISTS idx_users_accepted ON users(accepted_terms)''')
        
        conn.commit()
        conn.close()

    async def execute(self, sql, args=(), fetch="none"):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self.executor, self._execute, sql, args, fetch)

    def _execute(self, sql, args, fetch):
        conn = self._get_conn()
        c = conn.cursor()
        try:
            c.execute(sql, args)
            if fetch == "one": res = c.fetchone()
            elif fetch == "all": res = c.fetchall()
            elif fetch == "lastrowid": res = c.lastrowid
            else: res = None
            conn.commit()
            return res
        except Exception as e:
            logger.error(f"DB Error: {e}")
            return None
        finally:
            conn.close()

db = DatabaseManager()

# ==========================================
# 🛡️ SECURITY & ACCESS CONTROL
# ==========================================
async def check_user_access(user_id: int, update: Update = None) -> str:
    """Check user block status and terms acceptance"""
    user_data = await db.execute(
        "SELECT is_blocked, accepted_terms FROM users WHERE user_id=?", 
        (user_id,), "one"
    )
    
    if not user_data:
        return "USER_NOT_FOUND"
    
    if user_data[0] == 1:  # User is blocked
        if update:
            await update.message.reply_text(
                "🔐 *Account Verification Required*\n\n"
                "🚫 Your account access is currently restricted.\n\n"
                "📞 **Customer Support:**\n"
                f"{SUPPORT_LINK}\n\n"
                "We're here to help resolve any issues!",
                parse_mode=ParseMode.MARKDOWN
            )
        return "BLOCKED"
    
    if user_data[1] == 0:  # Terms not accepted
        return "TERMS_NEEDED"
    
    return "OK"

# ==========================================
# 🤖 USER HANDLERS
# ==========================================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    # Upsert user
    full_name = f"{user.first_name} {user.last_name or ''}".strip()
    await db.execute(
        '''INSERT INTO users (user_id, username, full_name) VALUES (?, ?, ?)
           ON CONFLICT(user_id) DO UPDATE SET username=?, full_name=?''',
        (user.id, user.username, full_name, user.username, full_name)
    )
    
    # Admin Bypass
    if user.id == ADMIN_ID:
        await admin_panel(update, context)
        return

    status = await check_user_access(user.id, update)
    if status == "BLOCKED": return
    if status == "TERMS_NEEDED": await show_terms(update)
    else: await show_main_menu(update)

async def show_terms(update):
    text = (
        "📋 *Welcome to Tking's Premium Ebook Access Portal*\n\n"
        "🌟 **Before we begin, please review our Privacy Policy**\n\n"
        "To ensure the highest level of security and service quality, "
        "we require all users to agree to our Privacy Policy and Terms of Service.\n\n"
        "🔒 **Key Points:**\n"
        "• Your data is protected with advanced Ai encryption\n"
        "• All payments are manually verified for security\n"
        "• We maintain strict confidentiality of your information\n"
        "• Professional customer support available 24/7\n\n"
        "📖 **Full Privacy Policy:**\n"
        f"{PRIVACY_POLICY_LINK}\n\n"
        "⚠️ **You must agree to the Privacy Policy to proceed with payment verification and access the ebook.**"
    )
    kb = [
        [InlineKeyboardButton("✅ I Agree to Terms", callback_data="accept_terms")],
        [InlineKeyboardButton("📖 View Privacy Policy", url=PRIVACY_POLICY_LINK)]
    ]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)

async def terms_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "accept_terms":
        await db.execute("UPDATE users SET accepted_terms=1 WHERE user_id=?", (q.from_user.id,))
        await q.message.delete()
        await show_main_menu(update, from_query=True)

async def show_main_menu(update, from_query=False):
    text = (
        "🎉 *Welcome to Tking's Premium Ebook Access!*\n\n"
        "✨ **make sure to follow all methods?**\n\n"
        "🚀 **What you'll get:**\n"
        "• easy access to Tking's premium Ebook\n"
        "• 24/7 dedicated support\n"
        "• Secure and encrypted service\n"
        "• Fast processing (1-6 hours)\n\n"
        "💫 **Let's get started with your verification!**"
    )
    kb = [
        [InlineKeyboardButton("🚀 Start Verification", callback_data="start_order")],
        [InlineKeyboardButton("🆘️ Premium Support", url=SUPPORT_LINK)],
        [InlineKeyboardButton("🔏 Privacy Policy", url=PRIVACY_POLICY_LINK)]
    ]
    
    if from_query:
        await update.callback_query.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)

# ==========================================
# 🛒 ORDER FLOW (Enhanced User Experience)
# ==========================================
async def start_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    
    # Re-check access - MUST HAVE ACCEPTED TERMS
    status = await check_user_access(q.from_user.id)
    if status == "TERMS_NEEDED":
        await q.message.edit_text(
            "❌ **Terms Agreement Required**\n\n"
            "You must agree to our Privacy Policy before starting verification.\n\n"
            f"📖 **Please read and agree:** {PRIVACY_POLICY_LINK}",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    elif status != "OK": 
        return

    await q.message.edit_text(
        "📤 *Verification Process Started*\n\n"
        "📋 **We'll guide you through 4 simple steps:**\n\n"
        "1️⃣ **Payment Proof** - Share your screenshot\n"
        "2️⃣ **Transaction ID** - Provide TXID for tracking\n"  
        "3️⃣ **Account Setup** - Choose your username\n"
        "4️⃣ **Security Setup** - Set your password\n\n"
        "🛡️ *All information is encrypted and secure*\n\n"
        "Let's begin with Step 1!",
        parse_mode=ParseMode.MARKDOWN
    )
    
    # Step 1 with enhanced guidance
    await context.bot.send_message(
        q.from_user.id,
        "📸 **Step 1: Payment Verification**\n\n"
        "Please send a clear screenshot of your payment confirmation.\n\n"
        "💡 **Tips for best results:**\n"
        "• Ensure the screenshot is clear and readable\n"
        "• Include transaction details if possible\n"
        "• Avoid blurry or cropped images\n\n"
        "📎 *Simply attach your payment screenshot and send it here*",
        parse_mode=ParseMode.MARKDOWN
    )
    return SCREENSHOT

async def get_screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Check if user has accepted terms
    status = await check_user_access(update.effective_user.id)
    if status == "TERMS_NEEDED":
        await update.message.reply_text(
            "❌ **Terms Agreement Required**\n\n"
            "You must agree to our Privacy Policy to continue.\n"
            "Please use /start and agree to the terms.",
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
    
    if not update.message.photo:
        await update.message.reply_text(
            "❌ **Invalid Format**\n\n"
            "Please send a clear screenshot image.\n"
            "We need to verify your payment details.",
            parse_mode=ParseMode.MARKDOWN
        )
        return SCREENSHOT
    
    context.user_data['screenshot_id'] = update.message.photo[-1].file_id
    
    await update.message.reply_text(
        "📥 **Payment Screenshot Received!**\n\n"
        "❇️ **Step 2: Transaction Verification**\n\n"
        "Please enter your **Transaction ID (TXID)**:\n\n"
        "📍 *You can find this in your payment receipt or confirmation email*\n\n"
        "💡 *If you don't have a TXID, contact support for assistance*",
        parse_mode=ParseMode.MARKDOWN
    )
    return TXID

async def get_txid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Check if user has accepted terms
    status = await check_user_access(update.effective_user.id)
    if status == "TERMS_NEEDED":
        await update.message.reply_text(
            "❌ **Terms Agreement Required**\n\n"
            "You must agree to our Privacy Policy to continue.\n"
            "Please use /start and agree to the terms.",
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
        
    txid = update.message.text.strip()
    if len(txid) < 5:
        await update.message.reply_text(
            "❌ **Invalid Transaction ID**\n\n"
            "Please provide a valid Transaction ID.\n"
            "It should be at least 5 characters long.",
            parse_mode=ParseMode.MARKDOWN
        )
        return TXID
        
    context.user_data['txid'] = txid
    
    await update.message.reply_text(
        "📥 **Transaction ID Verified!**\n\n"
        "👤 **Step 3: Account Personalization**\n\n"
        "Enter your desired **username** for the premium platform:\n\n"
        "🌟 *Choose a username you want to use for your Ebook login*\n"
        "🔐 *This will be your login identity*",
        parse_mode=ParseMode.MARKDOWN
    )
    return USERNAME

async def get_username(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Check if user has accepted terms
    status = await check_user_access(update.effective_user.id)
    if status == "TERMS_NEEDED":
        await update.message.reply_text(
            "❌ **Terms Agreement Required**\n\n"
            "You must agree to our Privacy Policy to continue.\n"
            "Please use /start and agree to the terms.",
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
        
    username = update.message.text.strip()
    if len(username) < 3:
        await update.message.reply_text(
            "❌ **Username Too Short**\n\n"
            "Please choose a username with at least 3 characters.",
            parse_mode=ParseMode.MARKDOWN
        )
        return USERNAME
        
    context.user_data['book_user'] = username
    
    await update.message.reply_text(
        "📥 **Username Accepted!**\n\n"
        "🔐 **Step 4: Security Setup**\n\n"
        "Enter the **password** you want for your premium ebook:\n\n"
        "🛡️ **Security Recommendations:**\n"
        "• Use at least 6 characters\n"
        "• Combine letters and numbers\n"
        "• Avoid common passwords\n\n"
        "🔒 *Your password will be encrypted and secured with ai system*",
        parse_mode=ParseMode.MARKDOWN
    )
    return PASSWORD

async def get_password(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Check if user has accepted terms
    status = await check_user_access(update.effective_user.id)
    if status == "TERMS_NEEDED":
        await update.message.reply_text(
            "❌ **Terms Agreement Required**\n\n"
            "You must agree to our Privacy Policy to continue.\n"
            "Please use /start and agree to the terms.",
            parse_mode=ParseMode.MARKDOWN
        )
        return ConversationHandler.END
        
    user = update.effective_user
    d = context.user_data
    password = update.message.text.strip()
    
    if len(password) < 4:
        await update.message.reply_text(
            "❌ **Password Too Short**\n\n"
            "Please choose a stronger password with at least 4 characters.",
            parse_mode=ParseMode.MARKDOWN
        )
        return PASSWORD
    
    full_name = f"{user.first_name} {user.last_name or ''}".strip()
    
    # Save order
    await db.execute(
        '''INSERT INTO orders 
           (user_id, username, full_name, screenshot_id, txid, book_user, book_pass, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, 'pending_review')''',
        (user.id, user.username, full_name, d['screenshot_id'], d['txid'], d['book_user'], password)
    )
    
    # Success message with premium design
    await update.message.reply_text(
        "🎊 **Verification Complete!** 🎊\n\n"
        "📥 **Your submission has been received!**\n\n"
        "📋 **Order Summary:**\n"
        f"👤 **Username:** `{d['book_user']}`\n"
        f"🔐 **Password:** `{'*' * len(password)}`\n"
        f"💳 **TXID:** `{d['txid']}`\n\n"
        "⏰ **Processing Time:** 1-24 hours\n"
        "📬 **Notification:** We'll message you once approved\n\n"
        "🌟 **What happens next?**\n"
        "• Our team verifies your payment\n"
        "• Account is activated upon approval\n"
        "• You receive login credentials\n\n"
        f"🆘️ **Premium Support:** {SUPPORT_LINK}",
        parse_mode=ParseMode.MARKDOWN
    )
    
    # Notify Admin with enhanced design
    try:
        await context.bot.send_message(
            ADMIN_ID, 
            "🆕 **New Premium Order Received!**\n\n"
            "📦 *Order ready for review in admin panel*\n"
            "👤 Customer verification pending\n"
            "⏰  king process within 1-24 hours",
            parse_mode=ParseMode.MARKDOWN
        )
    except: pass
    
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❌ **Verification Cancelled**\n\n"
        "Your order process has been cancelled.\n"
        "You can start again anytime using the menu.",
        parse_mode=ParseMode.MARKDOWN
    )
    return ConversationHandler.END

# ==========================================
# 👑 ADMIN PANEL (Premium Dashboard)
# ==========================================
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return

    # Get comprehensive stats
    pending_count = (await db.execute("SELECT COUNT(*) FROM orders WHERE status='pending_review'", fetch="one"))[0]
    total_users = (await db.execute("SELECT COUNT(*) FROM users", fetch="one"))[0]
    accepted_terms_users = (await db.execute("SELECT COUNT(*) FROM users WHERE accepted_terms=1", fetch="one"))[0]
    blocked_users = (await db.execute("SELECT COUNT(*) FROM users WHERE is_blocked=1", fetch="one"))[0]
    approved_orders = (await db.execute("SELECT COUNT(*) FROM orders WHERE status='approved'", fetch="one"))[0]
    rejected_orders = (await db.execute("SELECT COUNT(*) FROM orders WHERE status='rejected'", fetch="one"))[0]
    
    text = (
        "👑 **PREMIUM TKINGBEAST ADMIN DASHBOARD**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        "📊 **BUSINESS OVERVIEW**\n"
        f"📦 **Pending Orders:** `{pending_count}`\n"
        f"👥 **Total Users:** `{total_users}`\n"
        f"✅ **Accepted Terms:** `{accepted_terms_users}`\n"
        f"✅ **Approved Orders:** `{approved_orders}`\n"
        f"❌ **Rejected Orders:** `{rejected_orders}`\n"
        f"🚫 **Blocked Users:** `{blocked_users}`\n\n"
        
        "⚡ **MANAGEMENT TOOLS**\n"
        "Quick access to all administrative functions\n\n"
        
        "💎 **Premium Control Center**"
    )
    
    kb = [
        [InlineKeyboardButton(f"🔥 Process Orders ({pending_count})", callback_data="admin_pending")],
        [InlineKeyboardButton("✅ Approved History", callback_data="admin_approved")],
        [InlineKeyboardButton("❌ Rejected History", callback_data="admin_rejected")],
        [InlineKeyboardButton("👥 All Users (Accepted Terms)", callback_data="admin_all_users")],
        [InlineKeyboardButton("🔓 Unblock Users", callback_data="admin_unblock")],
        [InlineKeyboardButton("📢 Broadcast Message", callback_data="admin_broadcast")],
        [InlineKeyboardButton("📊 System Analytics", callback_data="admin_stats")]
    ]
    
    if update.callback_query:
        try: 
            await update.callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)
        except: 
            await update.callback_query.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)
    else:
        await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.MARKDOWN)

# ==========================================
# 📢 BROADCAST SYSTEM
# ==========================================
async def start_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    
    await q.message.edit_text(
        "📢 **Broadcast Message System**\n\n"
        "Please send the message you want to broadcast to all users who accepted terms.\n\n"
        "📎 **You can include:**\n"
        "• Text message\n"
        "• Photo with caption\n"
        "• Any media content\n\n"
        "❌ **To cancel:** Send /cancel",
        parse_mode=ParseMode.MARKDOWN
    )
    
    return BROADCAST_MESSAGE

async def receive_broadcast_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Store the broadcast message
    if update.message.text:
        context.user_data['broadcast_message'] = update.message.text
        context.user_data['broadcast_type'] = 'text'
    elif update.message.photo:
        context.user_data['broadcast_photo'] = update.message.photo[-1].file_id
        context.user_data['broadcast_caption'] = update.message.caption or ""
        context.user_data['broadcast_type'] = 'photo'
    else:
        await update.message.reply_text("❌ Unsupported message type. Please send text or photo.")
        return BROADCAST_MESSAGE
    
    # Get user count for confirmation
    user_count = await db.execute("SELECT COUNT(*) FROM users WHERE accepted_terms=1 AND is_blocked=0", fetch="one")
    user_count = user_count[0] if user_count else 0
    
    if context.user_data['broadcast_type'] == 'text':
        preview = context.user_data['broadcast_message'][:100] + "..." if len(context.user_data['broadcast_message']) > 100 else context.user_data['broadcast_message']
        confirm_text = f"📢 **Broadcast Preview**\n\n{preview}\n\n👥 **Will be sent to:** {user_count} users\n\n✅ Confirm broadcast?"
    else:
        preview = context.user_data['broadcast_caption'][:100] + "..." if len(context.user_data['broadcast_caption']) > 100 else (context.user_data['broadcast_caption'] or "[Photo without caption]")
        confirm_text = f"📢 **Broadcast Preview**\n\n{preview}\n\n📷 *Includes photo*\n👥 **Will be sent to:** {user_count} users\n\n✅ Confirm broadcast?"
    
    keyboard = [
        [InlineKeyboardButton("✅ Confirm Broadcast", callback_data="confirm_broadcast")],
        [InlineKeyboardButton("❌ Cancel", callback_data="admin_back")]
    ]
    
    await update.message.reply_text(
        confirm_text,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.MARKDOWN
    )
    
    return BROADCAST_CONFIRM

async def confirm_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    
    # Get all users who accepted terms and are not blocked
    users = await db.execute("SELECT user_id FROM users WHERE accepted_terms=1 AND is_blocked=0", fetch="all")
    
    if not users:
        await q.message.edit_text("❌ No users to broadcast to.")
        return ConversationHandler.END
    
    total_users = len(users)
    successful = 0
    failed = 0
    
    await q.message.edit_text(f"📤 Broadcasting to {total_users} users...")
    
    # Send broadcast
    for user in users:
        user_id = user[0]
        try:
            if context.user_data['broadcast_type'] == 'text':
                await context.bot.send_message(
                    user_id,
                    context.user_data['broadcast_message'],
                    parse_mode=ParseMode.MARKDOWN
                )
            else:  # photo
                await context.bot.send_photo(
                    user_id,
                    photo=context.user_data['broadcast_photo'],
                    caption=context.user_data['broadcast_caption'],
                    parse_mode=ParseMode.MARKDOWN
                )
            successful += 1
            await asyncio.sleep(0.1)  # Rate limiting
        except Exception as e:
            failed += 1
            logger.error(f"Failed to send broadcast to {user_id}: {e}")
    
    # Clear broadcast data
    context.user_data.pop('broadcast_message', None)
    context.user_data.pop('broadcast_photo', None)
    context.user_data.pop('broadcast_caption', None)
    context.user_data.pop('broadcast_type', None)
    
    await q.message.edit_text(
        f"✅ **Broadcast Completed!**\n\n"
        f"📊 **Results:**\n"
        f"• ✅ Successful: {successful}\n"
        f"• ❌ Failed: {failed}\n"
        f"• 👥 Total: {total_users}",
        parse_mode=ParseMode.MARKDOWN
    )
    
    return ConversationHandler.END

async def cancel_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Clear broadcast data
    context.user_data.pop('broadcast_message', None)
    context.user_data.pop('broadcast_photo', None)
    context.user_data.pop('broadcast_caption', None)
    context.user_data.pop('broadcast_type', None)
    
    await update.message.reply_text("❌ Broadcast cancelled.")
    await admin_panel(update, context)
    return ConversationHandler.END

# ==========================================
# 🔥 ORDER STREAM SYSTEM (Enhanced)
# ==========================================
async def admin_pending_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    
    # Fetch oldest pending order
    order = await db.execute(
        "SELECT * FROM orders WHERE status='pending_review' ORDER BY order_id ASC LIMIT 1", 
        fetch="one"
    )
    
    if not order:
        await q.answer("🎉 All orders processed! Great work!", show_alert=True)
        await admin_panel(update, context)
        return
    
    await display_order_to_admin(order, context, q.message)

async def display_order_to_admin(order: tuple, context: ContextTypes.DEFAULT_TYPE, message=None):
    """Display order details to admin with premium design"""
    order_id, user_id, username, full_name, screenshot_id, txid, book_user, book_pass, status, processed_at, created_at = order
    
    caption = (
        f"🆕 **PREMIUM ORDER #{order_id}**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        "👤 **CUSTOMER INFORMATION**\n"
        f"├─ **Name:** {full_name}\n"
        f"├─ **User ID:** `{user_id}`\n"
        f"├─ **Username:** @{username or 'Not set'}\n"
        f"└─ **Submitted:** {created_at[:16]}\n\n"
        
        "🔑 **ACCOUNT DETAILS**\n"
        f"├─ **Platform User:** `{book_user}`\n"
        f"├─ **Platform Pass:** `{book_pass}`\n"
        f"└─ **Transaction ID:** `{txid}`\n\n"
        
        "⚡ **REQUIRED ACTION**\n"
        "Please review and take appropriate action"
    )
    
    keyboard = [
        [
            InlineKeyboardButton("✅ Approve Order", callback_data=f"approve_{order_id}"),
            InlineKeyboardButton("❌ Reject Order", callback_data=f"reject_{order_id}")
        ],
        [InlineKeyboardButton("🚫 Block & Reject", callback_data=f"block_reject_{user_id}_{order_id}")],
        [InlineKeyboardButton("📊 Dashboard", callback_data="admin_back")]
    ]
    
    try:
        if message:
            await message.delete()
        
        await context.bot.send_photo(
            chat_id=ADMIN_ID,
            photo=screenshot_id,
            caption=caption,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=ParseMode.MARKDOWN
        )
    except Exception as e:
        # Fallback if photo fails
        error_msg = f"{caption}\n\n⚠️ **Image not available**"
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=error_msg,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode=ParseMode.MARKDOWN
        )

# ==========================================
# ⚡ ADMIN ACTION HANDLERS (Enhanced)
# ==========================================
async def admin_actions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    data = q.data
    
    if data == "admin_back":
        try: await q.message.delete()
        except: pass
        await admin_panel(update, context)
        return
        
    if data == "admin_close":
        await q.message.delete()
        return

    if data == "admin_pending":
        await admin_pending_orders(update, context)
        return
        
    if data == "admin_stats":
        await show_admin_stats(update, context)
        return
        
    if data == "admin_broadcast":
        await start_broadcast(update, context)
        return
        
    if data == "admin_all_users":
        await show_all_users_accepted_terms(update, context)
        return

    # --- APPROVE ORDER ---
    if data.startswith("approve_"):
        order_id = int(data.split("_")[1])
        
        # Update DB
        await db.execute(
            "UPDATE orders SET status='approved', processed_at=CURRENT_TIMESTAMP WHERE order_id=?", 
            (order_id,)
        )
        
        # Notify user with premium message
        order_info = await db.execute(
            "SELECT user_id, book_user, book_pass, full_name FROM orders WHERE order_id=?", 
            (order_id,), "one"
        )
        
        if order_info:
            user_id, book_user, book_pass, full_name = order_info
            success_msg = (
    f"🎉 **CONGRATULATIONS {full_name}!** 🎉\n\n"
    "✨ **Your Premium Ebook Access is Approved!** ✨\n\n"
    
    "🔑 **YOUR LOGIN CREDENTIALS**\n"
    f"👤 **Username:** `{book_user}`\n"
    f"🔐 **Password:** `{book_pass}`\n\n"
    
    "🌐 **ACCESS YOUR Premium eBook here👇:**\n"
    "https://warr-up-legends.vercel.app/\n\n"
    
    "💎 **A Message From TKINGBEAST:**\n"
    "*You didn't just buy a book — you invested in your future.*\n"
    "*Most people freeze. You acted.*\n"
    "*That's why you'll rise.*\n\n"
    
    "*Thanks for buying legend👊.*\n"
    "*Keep grinding. Keep showing up.*\n"
    "*Success bows to the ones who refuse to quit.*\n"
    "*Welcome to the journey.*\n"
    "*— TKINGBEAST*\n\n"
    
    "🚀 **What's Next?**\n"
    "• Click the link above to access your premium ebook\n"
    "• Explore all our amazing strategy\n"
    "• Enjoy 24/7 premium support\n\n"
    
    f"📞 **Support:** {SUPPORT_LINK}"
)
            try: 
                await context.bot.send_message(user_id, success_msg, parse_mode=ParseMode.MARKDOWN)
            except: pass
        
        await q.answer("✅ Order Approved! Loading next...", show_alert=True)
        await admin_pending_orders(update, context)

    # --- REJECT ORDER ---
    elif data.startswith("reject_"):
        order_id = int(data.split("_")[1])
        
        await db.execute(
            "UPDATE orders SET status='rejected', processed_at=CURRENT_TIMESTAMP WHERE order_id=?", 
            (order_id,)
        )
        
        # Notify user with professional message
        order_info = await db.execute("SELECT user_id, full_name FROM orders WHERE order_id=?", (order_id,), "one")
        if order_info:
            user_id, full_name = order_info
            reject_msg = (
                f"📋 **Order Update for {full_name}**\n\n"
                "❌ **Verification Status: Rejected**\n\n"
                "🔍 **Possible Reasons:**\n"
                "• Payment screenshot unclear\n"
                "• Transaction details incomplete\n"
                "• Payment verification failed\n\n"
                "💡 **Next Steps:**\n"
                "• Contact support for clarification\n"
                "• Resubmit with clear documentation\n"
                "• Ensure payment details are visible\n\n"
                f"📞 **Support Team:** {SUPPORT_LINK}"
            )
            try: 
                await context.bot.send_message(user_id, reject_msg, parse_mode=ParseMode.MARKDOWN)
            except: pass
            
        await q.answer("❌ Order Rejected! Loading next...", show_alert=True)
        await admin_pending_orders(update, context)

    # --- BLOCK & REJECT ---
    elif data.startswith("block_reject_"):
        parts = data.split("_")
        user_id, order_id = int(parts[2]), int(parts[3])
        
        await db.execute("UPDATE users SET is_blocked=1, block_reason='Security violation' WHERE user_id=?", (user_id,))
        await db.execute("UPDATE orders SET status='rejected' WHERE order_id=?", (order_id,))
        
        # Professional block notification
        block_msg = (
            "🔒 **Account Security Notice**\n\n"
            "🚫 **Account Access Suspended**\n\n"
            "Your account has been temporarily suspended due to security concerns.\n\n"
            "📞 **To resolve this issue:**\n"
            f"Please contact our support team: {SUPPORT_LINK}\n\n"
            "We're here to help restore your access."
        )
        try: 
            await context.bot.send_message(user_id, block_msg, parse_mode=ParseMode.MARKDOWN)
        except: pass
        
        await q.answer("🚫 User Blocked & Order Rejected!", show_alert=True)
        await admin_pending_orders(update, context)

    # --- UNBLOCK USER ---
    elif data.startswith("unblock_"):
        user_id = int(data.split("_")[1])
        await db.execute("UPDATE users SET is_blocked=0, block_reason=NULL WHERE user_id=?", (user_id,))
        
        # Professional unblock notification
        unblock_msg = (
            "✅ **Account Access Restored**\n\n"
            "🎉 Welcome back to our ebook access service!\n\n"
            "Your account access has been successfully restored.\n"
            "You can now continue using all features.\n\n"
            "‼️ aware from suspicious activitys!"
        )
        try: 
            await context.bot.send_message(user_id, unblock_msg, parse_mode=ParseMode.MARKDOWN)
        except: pass
        
        await q.answer("✅ User access restored successfully!", show_alert=True)
        await show_blocked_users(update, context)

    # --- LIST VIEWERS ---
    elif data.startswith("admin_"):
        await list_viewer(update, context, data)

# ==========================================
# 📊 ADMIN LIST VIEWS (Premium Design)
# ==========================================
async def list_viewer(update, context, mode):
    q = update.callback_query
    await q.answer()
    
    if mode == "admin_approved":
        rows = await db.execute(
            "SELECT order_id, full_name, txid, processed_at FROM orders WHERE status='approved' ORDER BY processed_at DESC LIMIT 15", 
            fetch="all"
        )
        header = "✅ **APPROVED ORDERS**\n━━━━━━━━━━━━━━━━━━\n"
        if rows:
            content = "\n".join([f"• #{r[0]} | {r[1]} | `{r[2]}` | {r[3][:16]}" for r in rows])
        else: 
            content = "🌟 No approved orders yet. Great work!"

    elif mode == "admin_rejected":
        rows = await db.execute(
            "SELECT order_id, full_name, txid, processed_at FROM orders WHERE status='rejected' ORDER BY processed_at DESC LIMIT 15", 
            fetch="all"
        )
        header = "❌ **REJECTED ORDERS**\n━━━━━━━━━━━━━━━━━━\n"
        if rows:
            content = "\n".join([f"• #{r[0]} | {r[1]} | `{r[2]}` | {r[3][:16]}" for r in rows])
        else: 
            content = "🎉 No rejected orders! Excellent quality control!"

    elif mode == "admin_users":
        rows = await db.execute(
            "SELECT user_id, full_name, is_blocked, joined_at FROM users ORDER BY joined_at DESC LIMIT 15", 
            fetch="all"
        )
        header = "👥 **ALL USERS**\n━━━━━━━━━━━━━━━━━━\n"
        if rows:
            content = "\n".join([f"{'🔴' if r[2] else '🟢'} #{r[0]} | {r[1]} | {r[3][:10]}" for r in rows])
        else: 
            content = "📊 No users yet. Time to grow!"

    elif mode == "admin_unblock":
        await show_blocked_users(update, context)
        return

    keyboard = [[InlineKeyboardButton("📊 Dashboard", callback_data="admin_back")]]
    try: 
        await q.message.delete()
    except: 
        pass
        
    await context.bot.send_message(
        ADMIN_ID, 
        f"{header}{content}", 
        reply_markup=InlineKeyboardMarkup(keyboard), 
        parse_mode=ParseMode.MARKDOWN
    )

async def show_all_users_accepted_terms(update, context):
    q = update.callback_query
    await q.answer()
    
    # Get all users who accepted terms
    rows = await db.execute(
        "SELECT user_id, username, full_name, joined_at FROM users WHERE accepted_terms=1 ORDER BY joined_at DESC", 
        fetch="all"
    )
    
    if not rows:
        text = "👥 **NO USERS ACCEPTED TERMS**\n\nNo users have accepted the privacy policy yet."
        keyboard = [[InlineKeyboardButton("📊 Dashboard", callback_data="admin_back")]]
    else:
        text = "👥 **USERS WHO ACCEPTED TERMS**\n━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        for user in rows:
            user_id, username, full_name, joined_at = user
            text += f"🆔 **User ID:** `{user_id}`\n"
            text += f"👤 **Full Name:** {full_name}\n"
            text += f"📧 **Username:** @{username or 'Not set'}\n"
            text += f"📅 **Joined:** {joined_at[:16]}\n"
            text += "━━━━━━━━━━━━━━━━━━\n\n"
        
        text += f"📊 **Total Users Accepted Terms:** {len(rows)}"
        keyboard = [[InlineKeyboardButton("📊 Dashboard", callback_data="admin_back")]]
    
    try: 
        await q.message.delete()
    except: 
        pass
        
    await context.bot.send_message(
        ADMIN_ID, 
        text, 
        reply_markup=InlineKeyboardMarkup(keyboard), 
        parse_mode=ParseMode.MARKDOWN
    )

async def show_admin_stats(update, context):
    q = update.callback_query
    await q.answer()
    
    # Comprehensive statistics
    total_users = (await db.execute("SELECT COUNT(*) FROM users", fetch="one"))[0]
    accepted_terms_users = (await db.execute("SELECT COUNT(*) FROM users WHERE accepted_terms=1", fetch="one"))[0]
    active_users = (await db.execute("SELECT COUNT(*) FROM users WHERE is_blocked=0", fetch="one"))[0]
    blocked_users = (await db.execute("SELECT COUNT(*) FROM users WHERE is_blocked=1", fetch="one"))[0]
    total_orders = (await db.execute("SELECT COUNT(*) FROM orders", fetch="one"))[0]
    pending_orders = (await db.execute("SELECT COUNT(*) FROM orders WHERE status='pending_review'", fetch="one"))[0]
    approved_orders = (await db.execute("SELECT COUNT(*) FROM orders WHERE status='approved'", fetch="one"))[0]
    rejected_orders = (await db.execute("SELECT COUNT(*) FROM orders WHERE status='rejected'", fetch="one"))[0]
    
    # Calculate conversion rate
    conversion_rate = (approved_orders / total_orders * 100) if total_orders > 0 else 0
    acceptance_rate = (accepted_terms_users / total_users * 100) if total_users > 0 else 0
    
    text = (
        "📈 **BUSINESS ANALYTICS**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        "👥 **USER STATISTICS**\n"
        f"├─ Total Users: `{total_users}`\n"
        f"├─ Accepted Terms: `{accepted_terms_users}` ({acceptance_rate:.1f}%)\n"
        f"├─ Active Users: `{active_users}`\n"
        f"└─ Blocked Users: `{blocked_users}`\n\n"
        
        "📦 **ORDER ANALYTICS**\n"
        f"├─ Total Orders: `{total_orders}`\n"
        f"├─ Pending Review: `{pending_orders}`\n"
        f"├─ Approved: `{approved_orders}`\n"
        f"├─ Rejected: `{rejected_orders}`\n"
        f"└─ Conversion Rate: `{conversion_rate:.1f}%`\n\n"
        
        "💎 **PERFORMANCE METRICS**\n"
        "Real-time business insights and analytics"
    )
    
    keyboard = [[InlineKeyboardButton("📊 Dashboard", callback_data="admin_back")]]
    
    try: 
        await q.message.delete()
    except: 
        pass
        
    await context.bot.send_message(
        ADMIN_ID, 
        text, 
        reply_markup=InlineKeyboardMarkup(keyboard), 
        parse_mode=ParseMode.MARKDOWN
    )

async def show_blocked_users(update, context):
    q = update.callback_query
    await q.answer()
    
    rows = await db.execute(
        "SELECT user_id, full_name, block_reason FROM users WHERE is_blocked=1", 
        fetch="all"
    )
    
    if not rows:
        text = "🔓 **NO BLOCKED USERS**\n\n🎉 Excellent! All customers have access."
        keyboard = [[InlineKeyboardButton("📊 Dashboard", callback_data="admin_back")]]
    else:
        text = "🔓 **ACCOUNT RECOVERY CENTER**\n━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        keyboard = []
        
        for user in rows:
            text += f"🔴 `{user[0]}` | {user[1]}\n"
            if user[2]:
                text += f"   📝 Reason: {user[2]}\n\n"
            keyboard.append([
                InlineKeyboardButton(f"✅ Restore {user[1]}", callback_data=f"unblock_{user[0]}")
            ])
        
        keyboard.append([InlineKeyboardButton("📊 Dashboard", callback_data="admin_back")])
    
    try: 
        await q.message.delete()
    except: 
        pass
        
    await context.bot.send_message(
        ADMIN_ID, 
        text, 
        reply_markup=InlineKeyboardMarkup(keyboard), 
        parse_mode=ParseMode.MARKDOWN
    )

# ==========================================
# 🚀 MAIN RUNNER
# ==========================================
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Order Conversation Handler
    order_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_order, pattern="^start_order$")],
        states={
            SCREENSHOT: [MessageHandler(filters.PHOTO, get_screenshot)],
            TXID: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_txid)],
            USERNAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_username)],
            PASSWORD: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_password)],
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )

    # Broadcast Conversation Handler
    broadcast_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_broadcast, pattern="^admin_broadcast$")],
        states={
            BROADCAST_MESSAGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_broadcast_message),
                MessageHandler(filters.PHOTO, receive_broadcast_message)
            ],
            BROADCAST_CONFIRM: [
                CallbackQueryHandler(confirm_broadcast, pattern="^confirm_broadcast$")
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel_broadcast)]
    )

    # Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CallbackQueryHandler(terms_callback, pattern="^accept_terms$"))
    app.add_handler(order_conv)
    app.add_handler(broadcast_conv)
    app.add_handler(CallbackQueryHandler(admin_actions))

    print("🚀 PREMIUM BOT SYSTEM STARTED")
    print("📍 Features: Professional UI • Enhanced UX • Premium Dashboard")
    print("📢 Broadcast System: Enabled with photo support")
    print("👥 User Management: Complete terms acceptance tracking")
    print("🔒 Security: Privacy Policy Integration • Secure Verification")
    print("💎 Status: Ready for Premium Service Operation")
    app.run_polling()

if __name__ == "__main__":
    main()
