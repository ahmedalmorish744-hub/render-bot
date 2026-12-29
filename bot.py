#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
╔═══════════════════════════════════════════════════════════════╗
║  🤖 بوت النشر الخارق 2026 - النسخة العالمية الاحترافية 🌐⚡  ║
║  Spintax + Ghost Swarm + Load Balancer + Human Delay         ║
║  كشيدة + Variation Selectors + Tag Chars + RTLO + edit_hide  ║
║  Exponential Backoff + Arabic Homoglyphs + 50+ Unicode Style ║
╚═══════════════════════════════════════════════════════════════╝
"""

import os
import re
import json
import time
import random
import sqlite3
import asyncio
import logging
import hashlib
import unicodedata
import urllib.request
from threading import Thread
from datetime import datetime, timedelta
from collections import deque

from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession
from telethon.errors import (
    SessionPasswordNeededError, FloodWaitError, PhoneCodeInvalidError, PhoneCodeExpiredError,
    UserAlreadyParticipantError, InviteHashExpiredError, InviteHashInvalidError,
    ChannelPrivateError, ChannelInvalidError
)
from telethon.tl.functions.messages import ImportChatInviteRequest
from telethon.tl.functions.channels import JoinChannelRequest
from telethon.tl.types import InputMediaContact, Chat, Channel, User
from telethon.tl.functions.channels import GetParticipantsRequest
from telethon.tl.types import ChannelParticipantsSearch
from flask import Flask, jsonify

# محرك التشفير الخارق (26 طبقة متقدمة)
from hyper_encryption import HyperEncryptionEngine

# محرك الأنماط النصية الخارق (26 نمط بصري مستوحى من FSymbols)
from fancy_text import FancyTextEngine, fancy_engine

# 🔬 محرك التشويش التكيفي - 7 طبقات ذكية لتجاوز بوتات الحماية
from adaptive_obfuscation import AdaptiveObfuscationEngine, adaptive_engine, quick_obfuscate

# 🫥 محرك الإخفاء المتقدم - Spintax + Zero-Width Stego + Diacritic Stego
from stego_engine import stego_engine, SEND_MODES

# 👥 نظام تعدد المستخدمين + لوحة الأدمن + العزل التام بين المستخدمين
import multiuser
from multiuser import (
    set_current_user, get_current_user,
    register_user, is_banned as mu_is_banned, is_user_admin,
    set_banned as mu_set_banned, set_admin as mu_set_admin,
    list_all_users, get_user_stats, get_user_accounts, get_user_groups,
    export_user_groups_txt, migrate_to_multiuser,
    get_accounts_for_current, get_groups_for_current,
    count_groups_for_current, count_messages_for_current,
    insert_account as mu_insert_account, insert_group as mu_insert_group,
    insert_message as mu_insert_message, delete_account as mu_delete_account,
    get_messages_for_current, get_message_by_id_for_current,
    get_all_active_sessions_grouped,
)

# 🔥 v7.0 SUPER: محرك سوبر مستوحى من مستودعات متقدمة
# (VoxHash Multi-Account Sender) - warmup + health + pace + spintax batch
try:
    import super_engine as _super
    _super_engine_inst = None  # يُهيّأ في init_db بعد DB_PATH
except Exception as _se_err:
    logger.warning(f"⚠️ super_engine import failed (non-fatal): {_se_err}")
    _super = None
    _super_engine_inst = None

# ═══════════════════════════════════════════════
#  الإعدادات الأساسية
# ═══════════════════════════════════════════════
API_ID = int(os.environ.get('API_ID', '0'))
API_HASH = os.environ.get('API_HASH', '')
BOT_TOKEN = os.environ.get('BOT_TOKEN', '')
PORT = int(os.environ.get('PORT', '10000'))

ADMIN_IDS_RAW = os.environ.get('ADMIN_IDS', os.environ.get('ADMIN_ID', '0'))
ADMIN_IDS = [int(x.strip()) for x in ADMIN_IDS_RAW.split(',') if x.strip().isdigit()]

def is_admin(user_id):
    """أدمن؟ (بيئة + جدول users)"""
    return multiuser.is_user_admin(DB_PATH, user_id)

def is_user_allowed(user_id):
    """هل يُسمح للمستخدم باستخدام البوت؟ مسجّل وغير محظور"""
    if is_admin(user_id):
        return True
    if multiuser.is_banned(DB_PATH, user_id):
        return False
    return True  # مسجّل تلقائياً عند أول تفاعل

if not ADMIN_IDS:
    logging.error("⚠️ يجب تعيين ADMIN_IDS أو ADMIN_ID في متغيرات البيئة")
    exit(1)

if not all([API_ID, API_HASH, BOT_TOKEN]):
    logging.error("⚠️ يجب تعيين API_ID, API_HASH, BOT_TOKEN")
    exit(1)

# ═══════════════════════════════════════════════
#  إعداد السجلات
# ═══════════════════════════════════════════════
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════
#  ⚡ v7.6 Turbo SQLite — قاعدة بيانات فورية بلا تجميد
#  المشكلة كانت: كل عملية كتابة تفتح اتصالاً جديداً بوضع journal العادي،
#  وأي تنازع على القفل يعطّل حلقة الأحداث حتى 5 ثوانٍ كاملة (database is locked)
#  → البوت "يعلق" عند الضغط على الأزرار أثناء النشر/الاستيراد/الجدولة.
#  الحل: رفع مهلة الانتظار افتراضياً لكل اتصال (10 ثوانٍ بدل 5)
#  + تفعيل وضع WAL في init_db (قراءات متزامنة مع الكتابة - لا انتظار إطلاقاً للقراءة)
# ═══════════════════════════════════════════════
_orig_sqlite_connect = sqlite3.connect

def _turbo_sqlite_connect(*args, **kwargs):
    kwargs.setdefault('timeout', 10)
    return _orig_sqlite_connect(*args, **kwargs)

sqlite3.connect = _turbo_sqlite_connect

def _enable_wal_mode(db_path):
    """⚡ v7.6: تفعيل WAL مرة واحدة — يبقى محفوظاً داخل ملف القاعدة نفسه."""
    try:
        conn = _orig_sqlite_connect(db_path, timeout=15)
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA synchronous=NORMAL')
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.debug(f"⚠️ WAL mode: {e}")
        return False

# ═══════════════════════════════════════════════
#  المتغيرات العامة
# ═══════════════════════════════════════════════
user_clients = {}
# 👥 v5.0: ربط acc_id بـ owner_id لفلترة النشر per-user
user_clients_owner = {}
temp_sessions = {}
is_posting_active = False
is_joining_active = False  # علم الانضمام التلقائي
join_progress_msg = None  # رسالة تقدم الانضمام
join_cancelled = False  # إلغاء الانضمام
join_queue = []  # طابور الروابط - يحفظ الروابط للانضمام التالي
scheduled_tasks = {}  # {schedule_id: asyncio.Task}
hyper_encryption = None  # يُهيّأ في init_db()

# ═══════════════════════════════════════════════
#  إعدادات النشر الشبحي 👻
# ═══════════════════════════════════════════════
GHOST_POST_ENABLED = True        # تفعيل النشر الشبحي
GHOST_POST_LIFETIME = 20         # ثواني قبل التعديل/الحذف
GHOST_POST_MODE = 'replace'      # 'replace' = تعديل بنص مختلف | 'delete' = حذف | 'empty' = تفريغ

# ═══════════════════════════════════════════════
#  🆕 نظام Spintax - تنويع تلقائي للرسائل
# ═══════════════════════════════════════════════
def parse_spintax(text):
    """تحليل صيغة Spintax: {خيار1|خيار2|خيار3} لتنويع الرسائل تلقائياً
    مثال: {مرحباً|أهلاً|سلام} بكم في {قناتنا|مجموعتنا}
    → مرحباً بكم في قناتنا  أو  أهلاً بكم في مجموعتنا  ...إلخ
    يدعم تداخل متعدد: {{خيار1|خيار2}|خيار3}
    """
    while '{' in text and '}' in text:
        new_text = re.sub(r'\{([^{}]*)\}', lambda m: random.choice(m.group(1).split('|')), text)
        if new_text == text:
            break
        text = new_text
    return text

# ═══════════════════════════════════════════════
#  🆕 نظام موازنة التحميل - Load Balancer
# ═══════════════════════════════════════════════
class AccountLoadBalancer:
    """توزيع ذكي للرسائل عبر الحسابات - يمنع الحظر ويقلل FloodWait
    يختار الحساب الأقل استخداماً تلقائياً
    يحترم حدود: 40 رسالة/ساعة و 10 رسائل/دقيقة لكل حساب
    """
    def __init__(self):
        self.usage = {}  # {acc_id: [timestamps]}
        self.max_per_hour = 40
        self.max_per_minute = 10

    def get_available_client(self):
        """الحصول على العميل الأقل تحميلاً"""
        now = time.time()
        best_acc = None
        best_score = float('inf')
        for acc_id in user_clients:
            if acc_id not in self.usage:
                self.usage[acc_id] = []
            # تنظيف الطوابع القديمة
            self.usage[acc_id] = [t for t in self.usage[acc_id] if now - t < 3600]
            # حساب النقاط = عدد الرسائل في الساعة
            hourly = len(self.usage[acc_id])
            minute_count = len([t for t in self.usage[acc_id] if now - t < 60])
            if hourly < self.max_per_hour and minute_count < self.max_per_minute:
                if hourly < best_score:
                    best_score = hourly
                    best_acc = acc_id
        if best_acc is not None:
            self.usage[best_acc].append(now)
            return user_clients[best_acc], best_acc
        # إذا كل الحسابات مشغولة - اختر عشوائي
        if user_clients:
            acc_id = random.choice(list(user_clients.keys()))
            if acc_id not in self.usage:
                self.usage[acc_id] = []
            self.usage[acc_id].append(now)
            return user_clients[acc_id], acc_id
        return None, None

    def get_stats(self):
        """إحصائيات التحميل لكل حساب"""
        now = time.time()
        stats = {}
        for acc_id in user_clients:
            if acc_id not in self.usage:
                self.usage[acc_id] = []
            hourly = len([t for t in self.usage[acc_id] if now - t < 3600])
            minute = len([t for t in self.usage[acc_id] if now - t < 60])
            stats[acc_id] = {'hourly': hourly, 'minute': minute}
        return stats

load_balancer = AccountLoadBalancer()

# ═══════════════════════════════════════════════
#  🆕 تأخير بشري - Human Delay
# ═══════════════════════════════════════════════
async def human_delay(min_sec=None, max_sec=None):
    """محاكاة تأخير بشري واقعي - يمنع بوتات الحماية من كشف النمط الآلي
    يشمل: تأخير عشوائي + 10% احتمال توقف أطول (محاكاة تشتت)
    """
    if get_setting('human_delay_enabled', 'on') != 'on':
        return
    if min_sec is None:
        min_sec = int(get_setting('human_delay_min', '3'))
    if max_sec is None:
        max_sec = int(get_setting('human_delay_max', '15'))
    delay = random.uniform(min_sec, max_sec)
    # 10% احتمال توقف أطول (محاكاة تشتت انتباه)
    if random.random() < 0.1:
        delay += random.uniform(5, 15)
    # 5% احتمال توقف قصير جداً (محاكاة إرسال سريع)
    if random.random() < 0.05:
        delay = random.uniform(0.5, 2)
    await asyncio.sleep(delay)

# ═══════════════════════════════════════════════
#  🆕 إرسال مع تراجع أسي - Exponential Backoff
# ═══════════════════════════════════════════════
async def send_with_backoff(client, chat_id, message, max_retries=5, **kwargs):
    """إرسال مع تراجع أسي وتشويش عشوائي - احترافي ضد FloodWait
    يستخدم: exponential backoff + jitter + تبديل الحساب عند الحاجة
    """
    base_delay = 1
    for attempt in range(max_retries):
        try:
            return await client.send_message(int(chat_id), message, **kwargs)
        except FloodWaitError as e:
            jitter = random.uniform(0, 5)
            total_wait = e.seconds + jitter
            logger.warning(f"⏸ FloodWait: {e.seconds}s, محاولة {attempt+1}/{max_retries}")
            await asyncio.sleep(total_wait)
        except Exception as e:
            if get_setting('exponential_backoff', 'on') == 'on':
                delay = min(base_delay * (2 ** attempt) + random.uniform(0, 1), 300)
            else:
                delay = base_delay
            logger.error(f"❌ خطأ إرسال (محاولة {attempt+1}): {e}")
            await asyncio.sleep(delay)
    raise Exception(f"فشل بعد {max_retries} محاولات")

# ═══════════════════════════════════════════════
#  قاعدة البيانات
# ═══════════════════════════════════════════════
# ☁️ v4.3: قرص دائم إذا توفر (Render paid disk) - يحل مشكلة ضياع الجلسات جذرياً
if os.environ.get('DB_PATH'):
    DB_PATH = os.environ['DB_PATH']
elif os.path.isdir('/var/data'):
    try:
        with open('/var/data/.write_test', 'w') as _t:
            _t.write('ok')
        DB_PATH = '/var/data/bot_database.db'
    except Exception:
        DB_PATH = 'bot_database.db'
else:
    DB_PATH = 'bot_database.db'

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content TEXT, media_path TEXT, msg_type TEXT DEFAULT 'text',
        media_data TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_string TEXT, phone TEXT,
        status TEXT DEFAULT 'active',
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER, group_name TEXT,
        username TEXT, member_count INTEGER,
        added_by TEXT,
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS posting_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        account_id INTEGER, group_id INTEGER,
        message_id INTEGER, status TEXT,
        posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS join_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        link TEXT, group_id INTEGER, group_name TEXT,
        status TEXT, joined_by TEXT,
        joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS blacklist (
        group_id TEXT PRIMARY KEY,
        group_name TEXT,
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS scheduled_posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message_id INTEGER,
        post_time TEXT NOT NULL,
        repeat_type TEXT DEFAULT 'once',
        repeat_interval INTEGER DEFAULT 0,
        post_mode TEXT DEFAULT 'fast',
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_run TEXT DEFAULT NULL,
        next_run TEXT DEFAULT NULL)''')
    if get_setting('fast_post_delay') is None:
        set_setting('fast_post_delay', '3')
    # ⚡ v7.6: تفعيل وضع WAL — قراءات متزامنة مع الكتابة (أهم إصلاح لتعليق الأزرار)
    try:
        _enable_wal_mode(DB_PATH)
        logger.info("⚡ v7.6 Turbo SQLite: WAL mode ✅")
    except Exception as _we:
        logger.debug(f"⚠️ WAL: {_we}")
    if get_setting('message_interval') is None:
        set_setting('message_interval', '3')
    if get_setting('join_interval') is None:
        set_setting('join_interval', '30')
    if get_setting('join_per_account_limit') is None:
        set_setting('join_per_account_limit', '15')
    if get_setting('join_human_delay') is None:
        set_setting('join_human_delay', 'on')
    if get_setting('encryption') is None:
        set_setting('encryption', 'on')
    if get_setting('anti_detect') is None:
        set_setting('anti_detect', 'on')
    if get_setting('use_jitter') is None:
        set_setting('use_jitter', 'on')
    if get_setting('obfuscation_enabled') is None:
        set_setting('obfuscation_enabled', 'on')
    if get_setting('yaytext_messletters_obfuscation') is None:
        set_setting('yaytext_messletters_obfuscation', 'on')
    if get_setting('ghost_post_enabled') is None:
        set_setting('ghost_post_enabled', 'on')
    if get_setting('ghost_post_lifetime') is None:
        set_setting('ghost_post_lifetime', '20')
    if get_setting('ghost_post_mode') is None:
        set_setting('ghost_post_mode', 'replace')
    # 🆕 إعدادات الأنظمة المتقدمة
    if get_setting('spintax_enabled') is None:
        set_setting('spintax_enabled', 'on')
    if get_setting('variation_selectors_enabled') is None:
        set_setting('variation_selectors_enabled', 'on')
    if get_setting('tag_characters_enabled') is None:
        set_setting('tag_characters_enabled', 'on')
    if get_setting('human_delay_enabled') is None:
        set_setting('human_delay_enabled', 'on')
    if get_setting('human_delay_min') is None:
        set_setting('human_delay_min', '3')
    if get_setting('human_delay_max') is None:
        set_setting('human_delay_max', '15')
    if get_setting('load_balancer_enabled') is None:
        set_setting('load_balancer_enabled', 'on')
    if get_setting('ghost_swarm_enabled') is None:
        set_setting('ghost_swarm_enabled', 'off')
    if get_setting('ghost_swarm_stages') is None:
        set_setting('ghost_swarm_stages', '3')
    if get_setting('ghost_swarm_interval') is None:
        set_setting('ghost_swarm_interval', '10')
    if get_setting('kashida_enabled') is None:
        set_setting('kashida_enabled', 'on')
    if get_setting('kashida_intensity') is None:
        set_setting('kashida_intensity', '0.3')
    if get_setting('arabic_homoglyph_enabled') is None:
        set_setting('arabic_homoglyph_enabled', 'on')
    if get_setting('rtlo_enabled') is None:
        set_setting('rtlo_enabled', 'off')
    if get_setting('edit_hide_enabled') is None:
        set_setting('edit_hide_enabled', 'on')
    if get_setting('super_encryption_enabled') is None:
        set_setting('super_encryption_enabled', 'off')
    if get_setting('exponential_backoff') is None:
        set_setting('exponential_backoff', 'on')
    # 🆕 إعدادات نظام AntiGuardian - تجاوز بوتات الحماية المتقدمة
    if get_setting('anti_guardian_enabled') is None:
        set_setting('anti_guardian_enabled', 'on')
    if get_setting('fullwidth_latin_enabled') is None:
        set_setting('fullwidth_latin_enabled', 'on')
    if get_setting('latin_extended_enabled') is None:
        set_setting('latin_extended_enabled', 'on')
    if get_setting('anti_guardian_mode') is None:
        set_setting('anti_guardian_mode', 'smart')  # smart/stealth/aggressive
    # 🆕 إعدادات نظام StealthObfuscator - تشويش خفي 100%
    if get_setting('stealth_obfuscator_enabled') is None:
        set_setting('stealth_obfuscator_enabled', 'on')
    # 🆕 محرك التشفير الخارق (HyperEncryptionEngine) - 18 طبقة
    if get_setting('encryption_strength') is None:
        set_setting('encryption_strength', 'medium')  # light/medium/aggressive/insane
    if get_setting('hyper_encryption_enabled') is None:
        set_setting('hyper_encryption_enabled', 'on')

    # 🆕 محرك الأنماط النصية الخارق (FancyTextEngine) - 26 نمط بصري
    if get_setting('fancy_text_enabled') is None:
        set_setting('fancy_text_enabled', 'on')
    if get_setting('fancy_text_style') is None:
        set_setting('fancy_text_style', 'strikethrough')  # النمط الافتراضي
    if get_setting('fancy_text_zalgo_intensity') is None:
        set_setting('fancy_text_zalgo_intensity', 'medium')  # light/medium/heavy/insane

    # 🔬 Adaptive Obfuscation Engine - محرك التشويش التكيفي
    if get_setting('adaptive_obfuscation_enabled') is None:
        set_setting('adaptive_obfuscation_enabled', 'on')
    if get_setting('adaptive_obfuscation_profile') is None:
        set_setting('adaptive_obfuscation_profile', 'medium')  # light/medium/aggressive/insane

    # 🫥 Stego Engine v2.0 - وضع الإرسال الموحد (normal/spintax/stego - كلها تحافظ على نصك)
    if get_setting('send_mode') is None:
        set_setting('send_mode', 'normal')  # الوضع الافتراضي - نص عادي
    stego_engine.set_mode(get_setting('send_mode', 'normal'))

    # تهيئة محرك التشفير الخارق
    global hyper_encryption
    hyper_encryption = HyperEncryptionEngine(
        settings_getter=get_setting,
        settings_setter=set_setting
    )
    logger.info(f"🛡 محرك التشفير الخارق جاهز (المستوى: {get_setting('encryption_strength', 'medium')})")
    logger.info(f"✨ محرك الأنماط النصية جاهز ({len(fancy_engine.STYLES)} نمط، الحالي: {get_setting('fancy_text_style', 'strikethrough')})")

    conn.commit()
    conn.close()
    # 👥 v5.0: migration تعدد المستخدمين + جدول users + owner_id
    try:
        fb = ADMIN_IDS[0] if ADMIN_IDS else 0
        multiuser.migrate_to_multiuser(DB_PATH, fallback_owner=fb)
        logger.info(f"👥 نظام تعدد المستخدمين جاهز (المالك الافتراضي: {fb})")
        # 🩺 v5.3.3: تحقق صريح من وجود owner_id في كل الجداول
        verify_conn = sqlite3.connect(DB_PATH)
        verify_c = verify_conn.cursor()
        for table in ['accounts', 'groups', 'messages', 'scheduled_posts', 'posting_history', 'join_history', 'blacklist', 'settings']:
            try:
                verify_c.execute(f'PRAGMA table_info({table})')
                cols = [r[1] for r in verify_c.fetchall()]
                if 'owner_id' not in cols:
                    logger.error(f"❌ الجدول {table} ليس به عمود owner_id بعد migration!")
                    # محاولة إضافته يدوياً
                    try:
                        verify_c.execute(f'ALTER TABLE {table} ADD COLUMN owner_id INTEGER DEFAULT 0')
                        verify_conn.commit()
                        logger.info(f"✅ تمت إضافة owner_id إلى {table} يدوياً")
                    except Exception as e2:
                        logger.error(f"❌ فشل إضافة owner_id لـ {table}: {e2}")
            except Exception as e:
                logger.warning(f"⚠️ التحقق من {table}: {e}")
        verify_conn.commit()
        verify_conn.close()
    except Exception as e:
        logger.error(f"⚠️ خطأ في migration تعدد المستخدمين: {e}", exc_info=True)

    # 🔥 v7.0 SUPER: تهيئة محرك سوبر بعد قاعدة البيانات + migration
    global _super_engine_inst
    try:
        if _super is not None:
            _super.migrate_super_engine_schema(DB_PATH)
            _super_engine_inst = _super.init_super_engine(
                DB_PATH, get_setting, set_setting,
                get_accounts_fn=lambda: get_all_accounts(),
                get_clients_fn=lambda: user_clients,
            )
            logger.info("🔥 v7.0 SUPER engine جاهز: warmup + health + pace + spintax-batch + auto-pause")
        else:
            logger.warning("⚠️ v7.0 SUPER engine غير متاح (فشل الاستيراد)")
    except Exception as e:
        logger.error(f"⚠️ v7.0 SUPER engine init failed (non-fatal): {e}", exc_info=True)
        _super_engine_inst = None

    logger.info("✅ قاعدة البيانات جاهزة")

def get_setting(key, default=None, owner_id=None):
    """قراءة إعداد - مرتبط بالمستخدم الحالي عبر CURRENT_USER contextvar.
    إذا مرر owner_id صراحة يقرأ من مستخدم آخر (للأدمن).
    🛡 v7.1: أصلح bug conn.close() قبل fallback — كان يسبب فشل صامت للقراءة
    لو الإعداد غير موجود للمستخدم الحالي وكان فيه إعداد عام (owner_id=0)."""
    oid = owner_id if owner_id is not None else get_current_user()
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        # 🔧 v5.2: تحديد مستخدم صراحةً. لو owner_id=0 (سياق افتراضي) نقرأ الإعداد العام (الأدمن)
        # لو الجدول يحوي owner_id نقرأ دائماً scoped — لا fallback عام لتسريب البيانات
        try:
            c.execute('PRAGMA table_info(settings)')
            cols = [r[1] for r in c.fetchall()]
            if 'owner_id' in cols:
                c.execute('SELECT value FROM settings WHERE key=? AND owner_id=?', (key, oid))
                row = c.fetchone()
                if row:
                    conn.close()
                    return row[0]
                # 🔧 v5.2: لو لم نجد إعداداً للمستخدم الحالي، نقرأ من owner_id=0 (إعداد عام)
                # 🛡 v7.1: لا نغلق conn قبل الفallback — كنا نستخدم cursor بعد الإغلاق
                if oid != 0:
                    c.execute('SELECT value FROM settings WHERE key=? AND owner_id=0', (key,))
                    row = c.fetchone()
                    conn.close()
                    if row:
                        return row[0]
                    return default
                conn.close()
                return default
        except Exception as _inner_e:
            logger.debug(f"get_setting inner error for key={key}: {_inner_e}")
            try:
                conn.close()
            except Exception:
                pass
        # المسار القديم (قبل migration)
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('SELECT value FROM settings WHERE key=?', (key,))
            row = c.fetchone()
            conn.close()
            return row[0] if row else default
        except Exception:
            return default
    except Exception as _outer_e:
        logger.debug(f"get_setting outer error for key={key}: {_outer_e}")
        return default

def set_setting(key, value, owner_id=None):
    """كتابة إعداد - مرتبط بالمستخدم الحالي."""
    oid = owner_id if owner_id is not None else get_current_user()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    # لو الجدول يحوي owner_id، نكتب per-user؛ وإلا نكتب المفتاح القديم
    try:
        c.execute('PRAGMA table_info(settings)')
        cols = [r[1] for r in c.fetchall()]
        if 'owner_id' in cols:
            # upsert مركب: احذف أي إدخال مطابق (owner_id, key) ثم أدرج
            c.execute('DELETE FROM settings WHERE key=? AND owner_id=?', (key, oid))
            c.execute('INSERT INTO settings (key, value, owner_id) VALUES (?, ?, ?)', (key, value, oid))
            conn.commit()
            conn.close()
            return
    except Exception:
        pass
    # المسار القديم
    c.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, value))
    conn.commit()
    conn.close()

def vault_mark_dirty():
    """☁️ v4.3: تعليم الحاجة لنسخة سحابية جديدة بعد تغيير في الحسابات/الرسائل"""
    try:
        import session_vault
        session_vault.mark_dirty()
    except Exception:
        pass

# ═══════════════════════════════════════════════
#  Blacklist helper functions
# ═══════════════════════════════════════════════
def add_to_blacklist(group_id, group_name=""):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('INSERT OR IGNORE INTO blacklist (group_id, group_name, added_at) VALUES (?, ?, ?)',
              (str(group_id), group_name, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def remove_from_blacklist(group_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('DELETE FROM blacklist WHERE group_id=?', (str(group_id),))
    conn.commit()
    conn.close()

def get_blacklisted_groups():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT group_id, group_name, added_at FROM blacklist ORDER BY added_at DESC")
    rows = c.fetchall()
    conn.close()
    return rows

def is_group_blacklisted(group_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT 1 FROM blacklist WHERE group_id=?', (str(group_id),))
    row = c.fetchone()
    conn.close()
    return row is not None

# ═══════════════════════════════════════════════
#  Scheduled Posts helper functions (محسنة)
# ═══════════════════════════════════════════════
def add_scheduled_post(message_id, post_time, repeat_type='once', repeat_interval=0, post_mode='fast'):
    uid = get_current_user()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO scheduled_posts (message_id, post_time, repeat_type, repeat_interval, post_mode, status, next_run, owner_id)
                 VALUES (?, ?, ?, ?, ?, 'pending', ?, ?)''',
              (message_id, post_time, repeat_type, repeat_interval, post_mode, post_time, uid))
    conn.commit()
    sched_id = c.lastrowid
    conn.close()
    return sched_id

def get_pending_scheduled_posts():
    """Pending posts for current user only (per-user isolation).
    🛡️ v5.3.3: gracefully returns [] if the table is missing owner_id column."""
    uid = get_current_user()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        # تحقق من وجود عمود owner_id
        c.execute('PRAGMA table_info(scheduled_posts)')
        cols = [r[1] for r in c.fetchall()]
        if 'owner_id' not in cols:
            # لا يوجد owner_id - اقرأ الكل (سيتم migrating لاحقاً)
            c.execute("SELECT id, message_id, post_time, repeat_type, repeat_interval, post_mode, last_run, next_run FROM scheduled_posts WHERE status='pending'")
        else:
            c.execute("SELECT id, message_id, post_time, repeat_type, repeat_interval, post_mode, last_run, next_run FROM scheduled_posts WHERE status='pending' AND owner_id=?", (uid,))
        rows = c.fetchall()
        conn.close()
        return rows
    except Exception as e:
        logger.warning(f"⚠️ get_pending_scheduled_posts failed (table not ready): {e}")
        try:
            conn.close()
        except Exception:
            pass
        return []

def get_all_scheduled_posts():
    """All scheduled posts (admins can pass owner_id=0 to see all)"""
    uid = get_current_user()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if is_admin(uid):
        c.execute("SELECT id, message_id, post_time, repeat_type, repeat_interval, post_mode, status, last_run, next_run, owner_id FROM scheduled_posts ORDER BY post_time ASC")
    else:
        c.execute("SELECT id, message_id, post_time, repeat_type, repeat_interval, post_mode, status, last_run, next_run, owner_id FROM scheduled_posts WHERE owner_id=? ORDER BY post_time ASC", (uid,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_pending_scheduled_posts_all():
    """كل المنشورات المجدولة لأجل المستخدمين - لـ schedule_checker الخلفية"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, message_id, post_time, repeat_type, repeat_interval, post_mode, last_run, next_run, owner_id FROM scheduled_posts WHERE status='pending'")
    rows = c.fetchall()
    conn.close()
    return rows

def update_scheduled_post(sched_id, **kwargs):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    for key, value in kwargs.items():
        c.execute(f'UPDATE scheduled_posts SET {key}=? WHERE id=?', (value, sched_id))
    conn.commit()
    conn.close()

def update_scheduled_post_status(sched_id, status, last_run=None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if last_run:
        c.execute('UPDATE scheduled_posts SET status=?, last_run=? WHERE id=?', (status, last_run, sched_id))
    else:
        c.execute('UPDATE scheduled_posts SET status=? WHERE id=?', (status, sched_id))
    conn.commit()
    conn.close()

def delete_scheduled_post(sched_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('DELETE FROM scheduled_posts WHERE id=?', (sched_id,))
    conn.commit()
    conn.close()
    if sched_id in scheduled_tasks:
        try:
            scheduled_tasks[sched_id].cancel()
        except:
            pass
        del scheduled_tasks[sched_id]

def get_scheduled_post_by_id(sched_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, message_id, post_time, repeat_type, repeat_interval, post_mode, status, last_run, next_run FROM scheduled_posts WHERE id=?", (sched_id,))
    row = c.fetchone()
    conn.close()
    return row

# ═══════════════════════════════════════════════
#  خادم الويب
# ═══════════════════════════════════════════════
app = Flask(__name__)

@app.route('/')
def home():
    return jsonify({
        "status": "running",
        "bot": "Super Poster Bot - Advanced Scheduling + Fast Post",
        "uptime": datetime.now().isoformat()
    })

@app.route('/health')
def health():
    return jsonify({"status": "healthy"}), 200

def run_web():
    app.run(host='0.0.0.0', port=PORT, debug=False, use_reloader=False)

# ═══════════════════════════════════════════════
#  نظام الإبقاء على البوت نشطاً
# ═══════════════════════════════════════════════
async def keep_alive_ping():
    url = f"http://localhost:{PORT}/health"
    while True:
        # ⚡ v7.6: الاستدعاء أصبح في خيط منفصل — كان urlopen الحاصر يجمّد
        # حلقة الأحداث بأكملها حتى 10 ثوانٍ (البوت لا يستجيب لأي زر خلالها!)
        try:
            await asyncio.to_thread(lambda: urllib.request.urlopen(url, timeout=10).read(1))
            logger.info("🔄 [Keep Alive] البوت نشط")
        except Exception as e:
            logger.error(f"❌ [Keep Alive] خطأ: {e}")
        await asyncio.sleep(240)

# ═══════════════════════════════════════════════
#  نظام التشفير المتطور (الحفاظ على المحتوى)
# ═══════════════════════════════════════════════
class UltimateAntiDetection:
    """
    نظام مكافحة الكشف المتطور - النص يبقى كما هو للمستخدم العادي
    الروابط والمعرفات تبقى قابلة للنقر تماماً
    التغييرات غير مرئية للعين المجردة فقط:
    - أحرف غير مرئية بين الكلمات (ليس داخل الروابط)
    - مسافات بديلة بدل المسافة العادية (ليس داخل الروابط)
    - حروف لاتينية متشابهة (homoglyphs) بنسبة منخفضة (ليس داخل الروابط)
    - الروابط والمعرفات تترك كما هي تماماً بدون أي تعديل
    """
    def __init__(self):
        self.invisible_chars = ['\u200B', '\u200C', '\u200D', '\uFEFF']
        self.homoglyphs = {
            'a': '\u0430', 'e': '\u0435', 'o': '\u043E',
            'c': '\u0441', 'p': '\u0440', 'x': '\u0445',
            'i': '\u0456', 'j': '\u0458',
        }
        self.sent_messages_cache = deque(maxlen=500)

    def _extract_protected_segments(self, text):
        """استخراج الروابط والمعرفات لحمايتها من أي تعديل"""
        protected = []
        for match in re.finditer(r'https?://\S+', text):
            protected.append((match.start(), match.end(), match.group()))
        for match in re.finditer(r'@[a-zA-Z0-9_]{3,}', text):
            overlaps = any(match.start() >= p[0] and match.start() < p[1] for p in protected)
            if not overlaps:
                protected.append((match.start(), match.end(), match.group()))
        protected.sort(key=lambda x: x[0])
        clean = []
        for seg in protected:
            if not clean:
                clean.append(seg)
            elif seg[0] >= clean[-1][1]:
                clean.append(seg)
        return clean

    def _split_text_protected(self, text):
        """تقسيم النص إلى أجزاء محمية (روابط/معرفات) وأجزاء عادية"""
        protected = self._extract_protected_segments(text)
        segments = []
        last_end = 0
        for start, end, original in protected:
            if start > last_end:
                segments.append(('text', text[last_end:start]))
            segments.append(('protected', original))
            last_end = end
        if last_end < len(text):
            segments.append(('text', text[last_end:]))
        return segments

    def _apply_to_text_only(self, text, func):
        """تطبيق دالة تحويل على النص العادي فقط بدون الروابط والمعرفات"""
        segments = self._split_text_protected(text)
        result = []
        for seg_type, seg_text in segments:
            if seg_type == 'protected':
                result.append(seg_text)  # لا نعدل الروابط والمعرفات أبداً
            else:
                result.append(func(seg_text))
        return ''.join(result)

    def apply_homoglyphs(self, text, intensity=0.06):
        def _apply(seg):
            result = []
            for char in seg:
                if char in self.homoglyphs and random.random() < intensity:
                    result.append(self.homoglyphs[char])
                else:
                    result.append(char)
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)

    def add_invisible_between_words(self, text, intensity=0.15):
        def _apply(seg):
            if not seg or len(seg) < 5:
                return seg
            result = list(seg)
            space_positions = [i for i, c in enumerate(result) if c == ' ']
            if not space_positions:
                return seg
            insert_positions = []
            for pos in space_positions:
                if random.random() < intensity:
                    insert_positions.append(pos + 1)
            for pos in reversed(insert_positions):
                inv = random.choice(self.invisible_chars)
                result.insert(pos, inv)
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)

    def replace_some_spaces(self, text, intensity=0.3):
        def _apply(seg):
            result = list(seg)
            space_positions = [i for i, c in enumerate(result) if c == ' ']
            for pos in space_positions:
                if random.random() < intensity:
                    replacement = random.choice(['\u00A0', '\u2009', '\u202F'])
                    result[pos] = replacement
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)

    def is_duplicate_message(self, text, group_id):
        cache_key = f"{group_id}:{hash(text)}"
        if cache_key in self.sent_messages_cache:
            return True
        self.sent_messages_cache.append(cache_key)
        return False

    def generate_ultimate_variation(self, text, group_id=None):
        if get_setting('anti_detect', 'on') != 'on':
            return text
        if group_id and self.is_duplicate_message(text, group_id):
            text = '\u200B' + text
        result = text
        # الروابط والمعرفات لا يتم تعديلها أبداً - تبقى قابلة للنقر
        result = self.apply_homoglyphs(result, intensity=0.06)
        result = self.replace_some_spaces(result, intensity=0.3)
        result = self.add_invisible_between_words(result, intensity=0.15)
        return result

anti_detection = UltimateAntiDetection()

def encrypt_text(text, group_id=None):
    """
    🔐 التشفير الخارق v2.1 - 26 طبقة من التمويه غير المرئي + 26 نمط Fancy Text
    يتجاوز بوتات الحماية (anti-spam) على تيليجرام.
    النص يبقى مقروءاً 100% للمستخدم العادي.
    """
    if not text:
        return text

    result = text

    # 0) ✨ Fancy Text - تطبيق النمط البصري أولاً (إذا كان مفعلاً)
    if get_setting('fancy_text_enabled', 'on') == 'on':
        try:
            style = get_setting('fancy_text_style', 'strikethrough')
            if style == 'zalgo':
                intensity = get_setting('fancy_text_zalgo_intensity', 'medium')
                result = fancy_engine.zalgo(result, intensity=intensity)
            else:
                result = fancy_engine.apply_style(result, style)
        except Exception as e:
            logger.error(f"⚠️ خطأ في FancyTextEngine: {e}")

    # 1) HyperEncryption - التشفير الخارق (متعدد الطبقات - يضاف فوق Fancy Text)
    if hyper_encryption is not None and get_setting('hyper_encryption_enabled', 'on') == 'on':
        try:
            result = hyper_encryption.encrypt(result, group_id=group_id)
            return result
        except Exception as e:
            logger.error(f"⚠️ خطأ في HyperEncryptionEngine، الرجوع للنظام القديم: {e}")

    # 2) النظام القديم (احتياطي)
    return anti_detection.generate_ultimate_variation(result, group_id)


def _prepare_content_core(raw_content, group_id=None):
    """
    نواة تجهيز المحتوى (v4.2) - المسار الموحد لكل أنماط النشر
    (نفس المعالجة بالضبط للنشر العادي والسريع والمجدول والشبحي)

    الخطوات:
    0. 🧹 تنظيف الأحرف الخفية الخطرة من المُدخل (حماية من النصوص الملصوقة)
    1. 🎲 حل Spintax {خيار1|خيار2} الذي كتبه المستخدم (كلماته هو فقط)
    2. 🫥 Send Mode (وضع الإرسال: normal/spintax/stego - كلها تحافظ على نصك)
    3. 👻 Ghost Encoding v4.0 (تكويد شفاف للتشكيل - الرسم يبقى كما هو)
    4. 💎 التشفير الخارق (إذا تم تفعيله يدوياً)
    5. 🔬 تشويش خفي StealthObfuscator (إذا تم تفعيله يدوياً)
    6. ✨ Fancy Text (إذا تم تفعيله)
    7. تشفير عادي

    🛡️ القاعدة الذهبية: النص الظاهر النهائي = نص المستخدم دائماً.
    لا إضافة كلمات، لا حذف، لا نصوص غلاف - تحويلات Unicode غير مرئية فقط.

    يُرجع: (content, use_html)
    """
    if not raw_content:
        return raw_content, False

    # 🧹 الخطوة 0: تنظيف مقطعات الاتصال (200B/200C/200D) من المُدخل
    # (سبب تلف النصوص الملصوقة + تضارب مع الطبقات الجديدة)
    try:
        from adaptive_obfuscation import sanitize_invisible_chars
        raw_content = sanitize_invisible_chars(raw_content)
    except Exception:
        pass

    # 🎲 الخطوة 1: حل Spintax الموحد - نفس السلوك في كل مسارات النشر
    # (القديم: النشر السريع فقط كان يحل Spintax وبدء النشر لا يحله!)
    if get_setting('spintax_enabled', 'on') == 'on':
        try:
            from stego_engine import has_spintax
            if has_spintax(raw_content):
                raw_content = parse_spintax(raw_content)
        except Exception:
            pass

    # 🔬 الخطوة 2: Ghost Encoding v4.1 (الافتراضي - درع خفي شامل)
    # يُطبق أولاً: ينظف الأحرف المتضاربة من المُدخل + درع اليوزرات والأرقام
    # والروابط + تجزئة كل كلمة - وبصمة stego تُضاف بعده حتى لا تُمحى
    if get_setting('adaptive_obfuscation_enabled', 'on') == 'on':
        profile = get_setting('adaptive_obfuscation_profile', 'medium')
        adaptive_engine.set_profile(profile)
        # 🛡️ v4.3: الرموز الحساسة (@يوزر/هاتف/رابط) لا تُحقن بأحرف خفية أبداً
        # الحرف الخفي داخل @username يكسر كشف mention → "اليوزر ما ينضغط"
        # الإخفاء يتم فقط عبر أزرار ارتباط تشعبي بأهداف يحددها المستخدم يدوياً
        result, info = adaptive_engine.obfuscate(raw_content, cloak_sensitive=False)
        logger.info(f"👻 Ghost Encoding v4.2: {info['layers']} (profile={profile})")

        # 🫥 الخطوة 2.5: وضع الإرسال فوق التكويد الشبحي
        # (البصمة الآن بقناة VS17+ الشفافة للتشكيل → تتكامل ولا تتضارب)
        send_mode = get_setting('send_mode', 'normal')
        if send_mode != 'normal':
            stego_engine.set_mode(send_mode)
            result, mode_info = stego_engine.process(result)
            logger.info(f"🫥 Send Mode [{send_mode}]: {mode_info.get('original_length')} → {mode_info.get('final_length')} حرف (النص الظاهر محفوظ 100%)")
        return result, False

    # 🫥 الخطوة 3: وضع الإرسال (عندما يكون Ghost Encoding معطلاً)
    send_mode = get_setting('send_mode', 'normal')
    if send_mode != 'normal':
        stego_engine.set_mode(send_mode)
        raw_content, mode_info = stego_engine.process(raw_content)
        logger.info(f"🫥 Send Mode [{send_mode}]: {mode_info.get('original_length')} → {mode_info.get('final_length')} حرف (النص الظاهر محفوظ 100%)")

    # 💎 الخطوة 4: التشفير الخارق (يدوي - نادراً)
    if get_setting('super_encryption_enabled', 'off') == 'on':
        encrypted = super_encryption.super_encrypt_full(raw_content)
        # إذا كان هناك روابط، نخفيها في HTML
        has_urls = bool(re.search(r'https?://\S+', raw_content))
        if has_urls:
            # دمج إخفاء الروابط HTML مع التشفير الخارق
            encrypted_with_html, use_html = _apply_html_links(raw_content, encrypted)
            return encrypted_with_html, use_html
        return encrypted, False

    # 🔬 الخطوة 5: تشويش خفي (يدوي)
    if get_setting('stealth_obfuscator_enabled', 'on') == 'on':
        return stealth_obfuscator.obfuscate(raw_content, group_id)

    # 🔄 الخطوة 6: YayText/Messletters
    if get_setting('yaytext_messletters_obfuscation', 'on') == 'on':
        old_style = yaytext_obfuscator._last_style
        content, use_html = yaytext_obfuscate(raw_content)
        retries = 0
        while yaytext_obfuscator._last_style == old_style and retries < 5:
            content, use_html = yaytext_obfuscate(raw_content)
            retries += 1
        return content, use_html

    # الخطوة 7: تشفير عادي
    obfuscation_on = get_setting('obfuscation_enabled', 'on') == 'on'
    varied = vary_text(raw_content)
    if obfuscation_on:
        varied = obfuscate_for_humans(varied)
    content = encrypt_text(varied, group_id)
    return content, False


def _finalize_message(content, use_html):
    """
    🛡️ v4.2 المرحلة النهائية الموحدة - تُطبق على مخرجات كل المسارات:

    1) 🛡 درع الروابط (الافتراضي: مفعّل):
       اليوزرات/الهواتف/الروابط → أزرار ارتباط تشعبي قابلة للضغط
       "@ppppokl"    يصبح زر [للطلب اضغط هنا] → يفتح t.me/ppppokl
       "0777123456"  يصبح زر [للطلب اضغط هنا] → يفتح wa.me/967777123456
       "t.me/xxxx"   يصبح زر [للطلب اضغط هنا] → يفتح الرابط نفسه
       ✅ الضغط يعمل 100% (كيان TextUrl رسمي)
       ✅ اليوزر/الرقم/الرابط يختفي نصاً → بوتات الحماية لا تلتقطه
       ✅ الأسعار والتواريخ القصيرة تبقى نصاً عادياً (فلترة ذكية)

    2) ✍️ تقوية العرض (اختياري): غامق/تحته خط - تنسيق مقصود أنيق

    يُرجع: (النص النهائي, كيانات Telethon أو None)
    """
    if not content or use_html:
        return content, None

    entities = []
    if get_setting('link_guard_enabled', 'on') == 'on':
        try:
            from link_guard import (apply_link_guard, build_telethon_entities,
                                    parse_targets, DEFAULT_ANCHOR)
            anchor = get_setting('link_guard_anchor', DEFAULT_ANCHOR) or DEFAULT_ANCHOR
            cc = get_setting('link_guard_country_code', '967')
            # 🎯 v4.3: الوضع اليدوي الصرف - المستخدم وحده يحدد أهداف الارتباط
            # لا أهداف؟ → لا يُستبدل ولا يُضاف أي شيء من البوت إطلاقاً
            targets = parse_targets(get_setting('link_guard_targets', ''), cc)
            if targets:
                content, link_ents = apply_link_guard(content, anchor=anchor,
                                                      country_code=cc, targets=targets)
                ents = build_telethon_entities(link_ents)
                if ents:
                    entities.extend(ents)
                    logger.info(f"🛡 درع الروابط: {len(ents)} زر ارتباط تشعبي (أهداف المستخدم)")
            else:
                logger.debug("🛡 درع الروابط: لا أهداف محددة من المستخدم → لا إضافات")
        except Exception as e:
            logger.debug(f"🛡 link_guard error: {e}")

    # 👤 v4.3: كيان Mention صريح لكل يوزر متبقٍ في النص
    # (الحل الجذري لـ "اليوزر ما ينضغط" - الضغط مضمون حتى مع أحرف خفية مجاورة)
    # 📱 v4.5 درع الهواتف المتبقية أولاً: كل رقم هاتف لم يتحول لزر
    # (لعدم تحديد المستخدم هدفاً) يُحقن بين أرقامه VS خفية → regex
    # بوتات الحماية تفشل في التقاطه والعين ترى الرقم كما هو بالضبط.
    # لا يضاف أي رقم من عند البوت - حماية لما كتبه المستخدم فقط.
    try:
        from adaptive_obfuscation import cloak_phone_tokens
        content = cloak_phone_tokens(content)
    except Exception:
        pass
    try:
        from link_guard import find_clean_mentions, build_mention_entities
        m_ents = build_mention_entities(find_clean_mentions(content))
        if m_ents:
            entities.extend(m_ents)
    except Exception:
        pass

    # ✍️ تقوية العرض (غامق/تحته خط) فوق النص النهائي
    style_ents = build_style_entities(content)
    if style_ents:
        entities.extend(style_ents)

    return content, (entities or None)


def prepare_content_for_sending(raw_content, group_id=None):
    """
    تجهيز المحتوى قبل الإرسال - الواجهة الموحدة v4.2
    (نفس المعالجة بالضبط للنشر العادي والسريع والمجدول والشبحي)

    الخطوات:
    1. النواة: Spintax + Ghost Encoding + وضع الإرسال + التشفيرات
    2. 🛡 درع الروابط: يوزرات/هواتف/روابط → أزرار ارتباط تشعبي
    3. ✍️ تقوية العرض: غامق/تحته خط (اختياري)

    🛡️ القاعدة الذهبية: النص الظاهر = نص المستخدم + أزرار التواصل فقط

    يُرجع: (content, use_html, entities)
        entities: قائمة كيانات Telethon (ارتباط تشعبي + تنسيق) أو None
    """
    content, use_html = _prepare_content_core(raw_content, group_id)
    content, entities = _finalize_message(content, use_html)
    return content, use_html, entities


def build_style_entities(text):
    """
    ✍️ تقوية العرض (v4.1) - خيار المستخدم:
    "الكويد يكون بطريقة ما يؤثر على مظهره... مثلاً يرجع الخط غامق قوي
     أو يوضع خط تحت النصوص بحيث ما يتشوهش زيادة ويسطيع المستخدمون قراءته"

    تُبنى كيانات تنسيق Telegram (غامق/تحته خط) فوق النص المكوَّد:
    ✅ الكيانات تنسيق عرض فقط - لا تضيف ولا تحذف ولا تعدل حرفاً واحداً
    ✅ الأحرف الخفية (VS) تبقى داخل النص الغامق وتعمل كالمعتاد
    ✅ الطول محسوب بوحدات UTF-16 (معيار Telegram) - صحيح حتى مع VS
       غير BMP (E0100+ = وحدتين في UTF-16)
    يُرجع قائمة كيانات أو None
    """
    style = get_setting('text_style_boost', 'off')
    if style == 'off' or not text:
        return None
    try:
        from telethon.tl.types import MessageEntityBold, MessageEntityUnderline
        u16_len = len(text.encode('utf-16-le')) // 2
        entities = []
        if style in ('bold', 'both'):
            entities.append(MessageEntityBold(offset=0, length=u16_len))
        if style in ('underline', 'both'):
            entities.append(MessageEntityUnderline(offset=0, length=u16_len))
        return entities or None
    except Exception as e:
        logger.debug(f"⚠️ build_style_entities: {e}")
        return None


# ═══════════════════════════════════════════════════════════════
# 🧪 v4.5 اختبار النشر - قبل/بعد التكويد (عين المستخدم + عين البوت)
# ═══════════════════════════════════════════════════════════════

_last_publish_test = {}

_INVISIBLE_RANGES = (
    (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F),
    (0xFE00, 0xFE0F), (0x180B, 0x180E), (0x1D173, 0x1D17A),
    (0xE0000, 0xE0FFF),
)
_INVISIBLE_SINGLES = (0xFEFF, 0x061C)


def _is_invisible_cp(cp: int) -> bool:
    if cp in _INVISIBLE_SINGLES:
        return True
    return any(lo <= cp <= hi for lo, hi in _INVISIBLE_RANGES)


def visualize_invisibles(text: str, mark: str = '◌') -> str:
    """🤖 إظهار كل حرف خفي كـ ◌ — هذه هي العين التي تراها أدوات
    بوتات الحماية عندما تفحص النص الخام (المستخدم لا يرى شيئاً)"""
    if not text:
        return text
    return ''.join(mark if _is_invisible_cp(ord(ch)) else ch for ch in text)


def _bot_regex_findings(text: str):
    """🚨 محاكاة regex بوتات الحماية - ماذا تلتقط من هذا النص بالضبط؟"""
    f = []
    if re.search(r'(?<![\w@.])@[a-zA-Z][a-zA-Z0-9_]{3,31}', text):
        f.append('👤 يوزر @ ظاهر نظيفاً ← بوت الحماية يلتقطه')
    if re.search(r'(?:https?://|t\.me/|wa\.me/|telegram\.me/|www\.)\S+', text):
        f.append('🔗 رابط ظاهر نظيفاً ← بوت الحماية يلتقطه')
    if re.search(r'(?<![\w@./])\+?\d[\d\s\-]{5,16}\d(?![\w@./])', text):
        f.append('📱 رقم هاتف ظاهر نظيفاً ← بوت الحماية يلتقطه')
    return f


def build_publish_test_report(raw: str, encoded: str, ents) -> str:
    """تقرير اختبار النشر الكامل: قبل/بعد + عين المستخدم + عين البوت"""
    inv_count = sum(1 for ch in encoded if _is_invisible_cp(ord(ch)))
    vs_count = sum(1 for ch in encoded if 0xE0100 <= ord(ch) <= 0xE01EF)
    cf_count = inv_count - vs_count
    ratio = inv_count / max(len(encoded), 1)

    # الكلمات المفتاحية: كاملة في الأصل → هل انكسرت في المكوَّد؟
    try:
        from adaptive_obfuscation import AD_KEYWORDS as _ADK
    except Exception:
        _ADK = ['اشترك', 'قناة', 'عرض', 'تواصل', 'واتساب', 'سعر', 'اعذار']
    kw_total = sum(1 for kw in _ADK if kw in raw)
    kw_matched = sum(1 for kw in _ADK if kw in raw and kw in encoded)

    # كيانات العرض
    from collections import Counter
    ent_counts = Counter()
    if ents:
        for e in ents:
            ent_counts[type(e).__name__] += 1

    # ثغرات regex: قبل التكويد مقابل بعد التكويد
    raw_findings = _bot_regex_findings(raw)
    enc_findings = _bot_regex_findings(encoded)

    msg = "🧪 **اختبار النشر - قبل/بعد التكويد**\n\n"
    msg += "📄 **قبل التكويد (نصك الأصلي كما حفظته):**\n"
    msg += f"{raw[:700]}{'…' if len(raw) > 700 else ''}\n\n"
    msg += "📊 **نتيجة التكويد:**\n"
    msg += f"• 🔤 أحرف خفية محقونة: **{inv_count}** (نسبة {ratio:.0%} من النص)\n"
    msg += f"• 🧬 القنوات: {vs_count} حرف VS حديث + {cf_count} حرف حدودي\n"
    if kw_total:
        if kw_matched == 0:
            msg += f"• 🎯 الكلمات المفتاحية: **كلها مجزأة** ({kw_total}/{kw_total}) ← لا مطابقة تامة ✅\n"
        else:
            msg += f"• 🎯 الكلمات المفتاحية: {kw_total - kw_matched}/{kw_total} مجزأة، {kw_matched} ما زالت كاملة ⚠️\n"
    if ent_counts:
        parts = []
        if ent_counts.get('MessageEntityMention'):
            parts.append(f"{ent_counts['MessageEntityMention']} منشن قابل للضغط")
        if ent_counts.get('MessageEntityTextUrl'):
            parts.append(f"{ent_counts['MessageEntityTextUrl']} زر ارتباط تشعبي")
        if ent_counts.get('MessageEntityBold'):
            parts.append("غامق")
        if ent_counts.get('MessageEntityUnderline'):
            parts.append("تحته خط")
        msg += f"• 🧩 كيانات العرض: {'، '.join(parts)}\n"
    msg += "\n🚨 **ما تلتقطه بوتات الحماية (محاكاة regex):**\n"
    if not raw_findings:
        msg += "• نصك لا يحتوي رموزاً حساسة أصلاً ✅\n"
    else:
        msg += f"• بدون التكويد كانت ستُلتقط: **{len(raw_findings)}** ثغرة\n"
        if not enc_findings:
            msg += "• بعد التكويد: **لا شيء يُلتقط** - كل الرموز المحقونة تفشل في regex ✅\n"
        else:
            for f in enc_findings:
                msg += f"• {f}\n"
            msg += "\n💡 **الحل:** حدد هذا الرمز هدفاً في درع الروابط ليُستبدل بزر مخفي لا تراه البوتات إطلاقاً\n"
    msg += "\n👤 النص بعد التكويد يبدو لعين المستخدم **مطابقاً 100%** لنصك الأصلي\n"
    msg += "👇 اضغط الأزرار لتراهما بعينيك"
    return msg


def _apply_html_links(original_text, encrypted_text):
    """إخفاء الروابط في HTML داخل النص المشفر بالتشفير الخارق"""
    # البحث عن الروابط في النص الأصلي
    links = list(re.finditer(r'https?://\S+', original_text))
    mentions = list(re.finditer(r'@[a-zA-Z0-9_]{3,}', original_text))
    
    if not links and not mentions:
        return encrypted_text, False
    
    # البحث عن الروابط في النص المشفر (لا تزال موجودة لأنها محمية)
    result = encrypted_text
    use_html = False
    
    for match in links:
        url = match.group()
        # إنشاء نص عرض متنوع للرابط
        display = url  # في التشفير الخارق، الروابط محمية
        try:
            display_obf, _ = yaytext_obfuscate(url)
        except:
            display_obf = url
        # استبدال الرابط بـ HTML
        escaped_display = display_obf.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        result = result.replace(url, f'<a href="{url}">{escaped_display}</a>', 1)
        use_html = True
    
    for match in mentions:
        mention = match.group()
        username = mention[1:]
        # إنشاء نص عرض متنوع للمعرف
        try:
            display_obf, _ = yaytext_obfuscate(mention)
        except:
            display_obf = mention
        escaped_display = display_obf.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        result = result.replace(mention, f'<a href="tg://resolve?domain={username}">{escaped_display}</a>', 1)
        use_html = True
    
    return result, use_html


# ═══════════════════════════════════════════════════════════════
#  🔬 نظام StealthObfuscator - تشويش خفي 100% غير مرئي
#  النص يبقى كما هو تماماً للعين المجردة - لا كشيدة لا PFB لا homoglyphs
#  فقط تقنيات غير مرئية تكسر مطابقة البوتات
#  مستهدف: @GoldenkidKbot @GHClone3Bot @Deevill07bot
#           @GHSecurity2Bot @Jabal_RoBot @PMU_Securitybot
#           @TaifUniTu1_BoT72638 وبوتات الحماية المشابهة
# ═══════════════════════════════════════════════════════════════
class StealthObfuscator:
    """
    نظام تشويش خفي متقدم - النص يبقى مقروءاً تماماً 100%
    
    ❌ لا يستخدم: PFB (يخرب شكل الحروف) | كشيدة (يطول النص) |
                  Arabic Homoglyphs (يغير المعنى) | أنماط Unicode (يغير الخط)
    
    ✅ يستخدم فقط تقنيات غير مرئية:
    1. ZWJ (U+200D) بين أحرف الكلمات العربية - يبقي الربط ويكسر المطابقة
    2. Variation Selectors (U+FE00-FE0F) - أحرف تجميع غير مرئية تماماً
    3. Tag Characters (U+E0020-E007F) - ترميز مخفي كامل
    4. أحرف غير مرئية بين الكلمات وفي الحواف
    5. مسافات بديلة (تبدو متطابقة)
    6. NFD Decomposition (يبدو متطابقاً مرئياً لكن الكود مختلف)
    7. إخفاء الروابط في HTML <a href> - الضغط يفتح الرابط الحقيقي
    8. علامات اتجاهية RTL/ALM خفية
    9. ملح خفي فريد لكل رسالة (يمنع كشف التكرار)
    """
    
    # ═══ أحرف غير مرئية آمنة ═══
    INVISIBLE_CHARS = [
        '\u200B',   # Zero-Width Space
        '\u200C',   # Zero-Width Non-Joiner
        '\u200D',   # Zero-Width Joiner
        '\uFEFF',   # BOM / Zero-Width No-Break Space
        '\u2060',   # Word Joiner
        '\u2061',   # Function Application
        '\u2062',   # Invisible Times
        '\u2063',   # Invisible Separator
        '\u2064',   # Invisible Plus
        '\u061C',   # Arabic Letter Mark
    ]
    
    # ═══ مسافات بديلة (تبدو متطابقة للمستخدم) ═══
    ALT_SPACES = [
        '\u00A0',   # No-Break Space
        '\u2009',   # Thin Space
        '\u202F',   # Narrow No-Break Space
        '\u2007',   # Figure Space
        '\u2006',   # Six-Per-Em Space
        '\u2005',   # Four-Per-Em Space
    ]
    
    # ═══ Variation Selectors - غير مرئية تماماً ═══
    VARIATION_SELECTORS = [chr(0xFE00 + i) for i in range(16)]
    
    # ═══ الأحرف العربية ثنائية الربط (تقبل الربط يميناً ويساراً) ═══
    # هذه الأحرف يمكن إضافة ZWJ بعدها بأمان - النص يبقى كما هو
    DUAL_JOINING_LETTERS = set('بتثجحخسشصضطظعغفقكلمنهيئ')
    
    # ═══ الأحرف العربية أحادية الربط (تربط من اليمين فقط) ═══
    # لا نضيف ZWJ بعدها لأنها لا ترتبط يساراً طبيعياً
    RIGHT_JOINING_LETTERS = set('ادذرزو')
    
    # ═══ خريطة NFD Decomposition (تبدو متطابقة مرئياً لكن الكود مختلف) ═══
    NFD_DECOMPOSE = {
        'أ': ('\u0627', '\u0654'),  # ALEF HAMZA → ALEF + HAMZA ABOVE
        'إ': ('\u0627', '\u0655'),  # ALEF HAMZA BELOW → ALEF + HAMZA BELOW
        'آ': ('\u0627', '\u0653'),  # ALEF MADDA → ALEF + MADDA ABOVE
        'ؤ': ('\u0648', '\u0654'),  # WAW HAMZA → WAW + HAMZA ABOVE
        'ئ': ('\u064A', '\u0654'),  # YEH HAMZA → YEH + HAMZA ABOVE
    }
    
    # ═══ عروض نص الروابط - نص عربي طبيعي يبدو كجزء من الإعلان ═══
    URL_DISPLAY_TEMPLATES = [
        'هنا', 'اضغط هنا', 'تفضل', 'تابع', 'الرابط', 'من هنا',
        'تفاصيل أكثر', 'المزيد', 'تواصل', 'ادخل', 'شاهد',
        'انتقل', 'زورنا', 'تفقد', 'استكشف', 'تعرف',
    ]
    
    # ═══ كلمات مفتاحية عربية تستخدمها بوتات الحماية ═══
    ARABIC_TRIGGER_WORDS = [
        'انضم', 'اشترك', 'قناة', 'جروب', 'مجموعة', 'تابع', 'عروض', 'مجاني',
        'عرض خاص', 'احصل', 'ادخل', 'رابط', 'اضغط هنا', 'من هنا', 'تفضل',
        'زورنا', 'تابعنا', 'قناتنا', 'مجموعتنا', 'القناة', 'المجموعة',
        'انضمام', 'اشتراك', 'متابعة', 'دخول', 'الرابط', 'الصفحة',
        'حرمان', 'غياب', 'سكليف', 'معتمد', 'بدوام',
    ]
    
    def __init__(self):
        self._message_cache = deque(maxlen=3000)
        self._salt_counter = 0
    
    def _is_arabic(self, char):
        """هل الحرف عربي؟"""
        return '\u0600' <= char <= '\u06FF' or '\u0750' <= char <= '\u077F' or '\uFB50' <= char <= '\uFDFF' or '\uFE70' <= char <= '\uFEFF'
    
    def _extract_protected_segments(self, text):
        """استخراج الروابط والمعرفات ووسوم HTML لحمايتها من أي تعديل"""
        protected = []
        # وسوم HTML <a href="...">...</a> - يجب حمايتها بالكامل
        for match in re.finditer(r'<a href="[^"]*">[^<]*</a>', text):
            protected.append((match.start(), match.end(), match.group(), 'html'))
        # روابط https:// (خارج وسوم HTML)
        for match in re.finditer(r'https?://\S+', text):
            overlaps = any(match.start() >= p[0] and match.start() < p[1] for p in protected)
            if not overlaps:
                url = match.group().rstrip('\u200B\u200C\u200D\uFEFF\u2060\u2061\u2062\u2063\u00A0\u2009\u202F')
                protected.append((match.start(), match.start() + len(url), url, 'url'))
        # روابط wa.me بدون https
        for match in re.finditer(r'(?<!\w)wa\.me/\+\d+', text):
            overlaps = any(match.start() >= p[0] and match.start() < p[1] for p in protected)
            if not overlaps:
                protected.append((match.start(), match.end(), match.group(), 'url'))
        # معرفات @username
        for match in re.finditer(r'@[a-zA-Z0-9_]{3,}', text):
            overlaps = any(match.start() >= p[0] and match.start() < p[1] for p in protected)
            if not overlaps:
                protected.append((match.start(), match.end(), match.group(), 'mention'))
        # أنماط t.me/
        for match in re.finditer(r'(?<!\w)t\.me/[a-zA-Z0-9_]+', text):
            overlaps = any(match.start() >= p[0] and match.start() < p[1] for p in protected)
            if not overlaps:
                full_url = 'https://' + match.group()
                protected.append((match.start(), match.end(), full_url, 'url'))
        # أرقام هواتف واتساب (نمط +966...)
        for match in re.finditer(r'\+\d{10,15}', text):
            overlaps = any(match.start() >= p[0] and match.start() < p[1] for p in protected)
            if not overlaps:
                protected.append((match.start(), match.end(), match.group(), 'phone'))
        protected.sort(key=lambda x: x[0])
        # إزالة التداخل
        clean = []
        for seg in protected:
            if not clean:
                clean.append(seg)
            elif seg[0] >= clean[-1][1]:
                clean.append(seg)
        return clean
    
    def _split_text_protected(self, text):
        """تقسيم النص إلى أجزاء محمية وأجزاء عادية"""
        protected = self._extract_protected_segments(text)
        segments = []
        last_end = 0
        for start, end, original, seg_type in protected:
            if start > last_end:
                segments.append(('text', text[last_end:start]))
            segments.append((seg_type, original))
            last_end = end
        if last_end < len(text):
            segments.append(('text', text[last_end:]))
        return segments
    
    # ══════════════════════════════════════════════════
    #  الطبقة 1: ZWJ داخل الكلمات العربية (أقوى طبقة!)
    # ══════════════════════════════════════════════════
    def _insert_zwj_in_arabic_words(self, text, intensity=0.5):
        """إضافة ZWJ (U+200D) بين أحرف الكلمات العربية
        
        ZWJ يحافظ على ربط الحروف العربية (لأنه يطلب الشكل المتصل)
        لكنه يضيف حرفاً غير مرئي يكسر مطابقة النص تماماً
        
        مثال: "حرمان" → "ح‍ر‍م‍ا‍ن" (تبدو متطابقة تماماً!)
        البوت يبحث عن "حرمان" لكنه يجد "ح‍ر‍م‍ا‍ن" ← لا تطابق!
        """
        if not text:
            return text
        
        result = []
        prev_was_dual_joining = False
        prev_was_arabic = False
        
        for i, c in enumerate(text):
            result.append(c)
            
            if self._is_arabic(c):
                if c in self.DUAL_JOINING_LETTERS:
                    # بعد حرف ثنائي الربط: يمكن إضافة ZWJ بأمان
                    if prev_was_arabic and random.random() < intensity:
                        result.append('\u200D')  # ZWJ
                    prev_was_dual_joining = True
                else:
                    # حرف أحادي الربط (ا، د، ذ، ر، ز، و)
                    # لا نضيف ZWJ بعده لأنه قد يغير الشكل
                    prev_was_dual_joining = False
                prev_was_arabic = True
            else:
                prev_was_arabic = False
                prev_was_dual_joining = False
        
        return ''.join(result)
    
    # ══════════════════════════════════════════════════
    #  الطبقة 2: Variation Selectors (غير مرئية تماماً)
    # ══════════════════════════════════════════════════
    def _add_variation_selectors(self, text, intensity=0.12):
        """إضافة Variation Selectors بعد الأحرف العربية
        هذه أحرف تجميع غير مرئية تماماً - تُستخدم لتغيير شكل الرموز التعبيرية
        لكنها تعمل مع الأحرف العربية وتغيّر الكود بدون أي تغيير مرئي
        حتى لو حذف البوت ZWJ، الـ VS يكسر المطابقة أيضاً
        """
        if not text:
            return text
        
        result = list(text)
        insertions = []
        for i, c in enumerate(result):
            if self._is_arabic(c) and random.random() < intensity:
                # إضافة 1-2 variation selectors بعد الحرف
                vs = random.choice(self.VARIATION_SELECTORS)
                insertions.append((i + 1, vs))
        
        for pos, char in sorted(insertions, key=lambda x: x[0], reverse=True):
            result.insert(pos, char)
        
        return ''.join(result)
    
    # ══════════════════════════════════════════════════
    #  الطبقة 3: Tag Characters (ترميز مخفي كامل)
    # ══════════════════════════════════════════════════
    def _add_tag_characters(self, text):
        """إضافة Tag Characters في البداية والنهاية
        هذه أحرف من نطاق Tags (U+E0020+) غير مرئية تماماً
        معظم أنظمة التنظيف لا تعرفها لأنها ليست Zero-Width تقليدية
        """
        # Tag prefix - يشفر حرفين عشوائيين
        tag_options = ['SG', 'BK', 'CF', 'DX', 'AG', 'PR', 'MZ', 'NV']
        chosen = random.choice(tag_options)
        tag_prefix = ''.join(chr(0xE0000 + ord(c)) for c in chosen)
        # Tag suffix
        chosen2 = random.choice(tag_options)
        tag_suffix = ''.join(chr(0xE0000 + ord(c)) for c in chosen2)
        
        return tag_prefix + text + tag_suffix
    
    # ══════════════════════════════════════════════════
    #  الطبقة 4: أحرف غير مرئية بين الكلمات
    # ══════════════════════════════════════════════════
    def _add_invisible_between_words(self, text, intensity=0.25):
        """إضافة أحرف غير مرئية بين الكلمات العربية
        بين الكلمات فقط - لا داخلها - لضمان عدم تأثير الربط
        """
        if not text or len(text) < 3:
            return text
        
        words = text.split(' ')
        new_words = []
        for i, w in enumerate(words):
            new_words.append(w)
            if i < len(words) - 1 and random.random() < intensity:
                # إضافة حرف غير مرئي بين الكلمتين
                inv = random.choice(self.INVISIBLE_CHARS[:6])
                new_words.append(inv)
        
        return ' '.join(new_words)
    
    # ══════════════════════════════════════════════════
    #  الطبقة 5: مسافات بديلة (تبدو متطابقة)
    # ══════════════════════════════════════════════════
    def _replace_spaces(self, text, intensity=0.3):
        """استبدال بعض المسافات العادية بمسافات بديلة
        تبدو متطابقة تماماً لكنها مختلفة في الكود
        """
        result = list(text)
        for i, c in enumerate(result):
            if c == ' ' and random.random() < intensity:
                result[i] = random.choice(self.ALT_SPACES)
        return ''.join(result)
    
    # ══════════════════════════════════════════════════
    #  الطبقة 6: NFD Decomposition (يبدو متطابقاً مرئياً)
    # ══════════════════════════════════════════════════
    def _apply_nfd_decomposition(self, text, intensity=0.4):
        """تحويل الأحرف العربية المركبة لمفككة
        أ → ا + ّ (همزة فوق) - يبدو متطابقاً تماماً!
        الكود مختلف لكن الشكل المرئي لا يتغير
        """
        result = []
        for c in text:
            if c in self.NFD_DECOMPOSE and random.random() < intensity:
                base, combining = self.NFD_DECOMPOSE[c]
                result.append(base)
                result.append(combining)
            else:
                result.append(c)
        return ''.join(result)
    
    # ══════════════════════════════════════════════════
    #  الطبقة 7: إخفاء الروابط في HTML <a href>
    # ══════════════════════════════════════════════════
    def _hide_links_in_html(self, text):
        """إخفاء الروابط والمعرفات في كيانات HTML TextUrl
        
        بوتات الحماية تفحص message.entities باحثة عن:
        - MessageEntityUrl (رابط مكشوف)
        - MessageEntityMention (@username)
        
        لكن TextUrl (<a href>) يظهر كنص عادي!
        الضغط على النص يفتح الرابط الحقيقي ✅
        البوت لا يرى أي نمط رابط ✅
        """
        if not text:
            return text, False
        
        has_links = False
        result = text
        
        # إخفاء روابط https:// و http://
        def replace_url(match):
            nonlocal has_links
            has_links = True
            url = match.group().rstrip('\u200B\u200C\u200D\uFEFF\u2060\u00A0\u2009\u202F')
            # نص عرض عربي طبيعي بدل الرابط المكشوف
            if 'wa.me' in url or 'whatsapp' in url:
                display = 'واتساب'
            elif 't.me' in url:
                display = random.choice(self.URL_DISPLAY_TEMPLATES)
            else:
                display = random.choice(self.URL_DISPLAY_TEMPLATES)
            # إضافة أحرف غير مرئية خفية في نص العرض
            display = random.choice(self.INVISIBLE_CHARS[:3]) + display
            return f'<a href="{url}">{display}</a>'
        
        result = re.sub(r'https?://\S+', replace_url, result)
        
        # إخفاء معرفات @username
        def replace_mention(match):
            nonlocal has_links
            has_links = True
            username = match.group()[1:]
            display = random.choice(self.URL_DISPLAY_TEMPLATES)
            display = random.choice(self.INVISIBLE_CHARS[:3]) + display
            return f'<a href="tg://resolve?domain={username}">{display}</a>'
        
        result = re.sub(r'@([a-zA-Z0-9_]{3,})', replace_mention, result)
        
        return result, has_links
    
    # ══════════════════════════════════════════════════
    #  الطبقة 8: علامات اتجاهية RTL/ALM خفية
    # ══════════════════════════════════════════════════
    def _add_directional_marks(self, text):
        """إضافة علامات RTL و ALM خفية
        غير مرئية تماماً لكنها تؤثر على معالجة النص
        """
        # ALM في البداية أحياناً
        if random.random() < 0.3:
            text = '\u061C' + text
        # RLM في النهاية أحياناً
        if random.random() < 0.25:
            text = text + '\u200F'
        return text
    
    # ══════════════════════════════════════════════════
    #  الطبقة 9: ملح خفي فريد (يمنع كشف التكرار)
    # ══════════════════════════════════════════════════
    def _add_stealth_salt(self, text, group_id=None):
        """إضافة ملح خفي فريد لكل رسالة
        يمنع بوتات الحماية من كشف الرسائل المتكررة
        كل رسالة تحصل على بصمة خفية مختلفة
        """
        self._salt_counter += 1
        # إنشاء ملح فريد من الوقت + العداد + مجموعة عشوائية
        salt_chars = []
        # حرف غير مرئي عشوائي في البداية
        salt_chars.append(random.choice(self.INVISIBLE_CHARS[:6]))
        # Tag character فريد
        salt_code = 0xE0000 + (self._salt_counter % 95) + 0x20
        salt_chars.append(chr(salt_code))
        # حرف غير مرئي إضافي
        salt_chars.append(random.choice(self.INVISIBLE_CHARS[:6]))
        
        salt = ''.join(salt_chars)
        
        # إضافة الملح في البداية
        text = salt + text
        
        # ملح في النهاية أيضاً
        end_salt = random.choice(self.INVISIBLE_CHARS[:4])
        if random.random() < 0.4:
            end_salt += random.choice(self.INVISIBLE_CHARS[:4])
        text = text + end_salt
        
        return text
    
    # ══════════════════════════════════════════════════
    #  طبقة إضافية: كسر الكلمات المفتاحية بـ ZWJ
    # ══════════════════════════════════════════════════
    def _break_trigger_words(self, text):
        """كسر الكلمات المفتاحية العربية بإضافة ZWJ بين أحرفها
        البوت يبحث عن "حرمان" لكنه يجد "ح‍ر‍م‍ا‍ن" ← لا تطابق!
        ZWJ بين أحرف الكلمة لا يغير شكلها المرئي
        """
        for word in self.ARABIC_TRIGGER_WORDS:
            if word in text:
                # إضافة ZWJ بين كل حرفين في الكلمة المفتاحية
                broken = '\u200D'.join(list(word))
                text = text.replace(word, broken)
        return text
    
    # ══════════════════════════════════════════════════
    #  طبقة حماية الروابط والمعرفات من التعديل
    # ══════════════════════════════════════════════════
    def _apply_to_text_only(self, text, func):
        """تطبيق دالة تحويل على النص العادي فقط - الروابط ووسوم HTML لا تُمس أبداً"""
        segments = self._split_text_protected(text)
        result = []
        for seg_type, seg_text in segments:
            if seg_type in ('url', 'mention', 'phone', 'html'):
                result.append(seg_text)  # لا نعدل الروابط ووسوم HTML أبداً
            else:
                result.append(func(seg_text))
        return ''.join(result)
    
    # ══════════════════════════════════════════════════
    #  🛡️ الدالة الرئيسية: تشويش خفي شامل
    # ══════════════════════════════════════════════════
    def obfuscate(self, text, group_id=None):
        """تطبيق كل طبقات التشويش الخفي
        
        النتيجة: نص يبدو متطابقاً تماماً مع الأصل
        لكنه مليء بتعديلات غير مرئية تكسر كشف البوتات
        
        يُرجع: (النص المشفر, use_html)
        """
        if not text or len(text) < 2:
            return text, False
        
        # ═══ الخطوة 1: إخفاء الروابط في HTML ═══
        text, has_html = self._hide_links_in_html(text)
        
        # ═══ الخطوة 2: كسر الكلمات المفتاحية بـ ZWJ ═══
        # هذا أهم طبقة! يكسر مطابقة الكلمات بدون أي تغيير مرئي
        text = self._apply_to_text_only(text, lambda t: self._break_trigger_words(t))
        
        # ═══ الخطوة 3: ZWJ داخل الكلمات العربية ═══
        text = self._apply_to_text_only(text, lambda t: self._insert_zwj_in_arabic_words(t, intensity=0.45))
        
        # ═══ الخطوة 4: Variation Selectors ═══
        text = self._apply_to_text_only(text, lambda t: self._add_variation_selectors(t, intensity=0.10))
        
        # ═══ الخطوة 5: NFD Decomposition (تبدو متطابقة) ═══
        text = self._apply_to_text_only(text, lambda t: self._apply_nfd_decomposition(t, intensity=0.35))
        
        # ═══ الخطوة 6: Tag Characters مخفية ═══
        text = self._add_tag_characters(text)
        
        # ═══ الخطوة 7: أحرف غير مرئية بين الكلمات ═══
        text = self._apply_to_text_only(text, lambda t: self._add_invisible_between_words(t, intensity=0.2))
        
        # ═══ الخطوة 8: مسافات بديلة ═══
        text = self._apply_to_text_only(text, lambda t: self._replace_spaces(t, intensity=0.25))
        
        # ═══ الخطوة 9: علامات اتجاهية خفية ═══
        text = self._add_directional_marks(text)
        
        # ═══ الخطوة 10: ملح خفي فريد ═══
        text = self._add_stealth_salt(text, group_id)
        
        # ═══ التأكد من عدم التكرار ═══
        if group_id:
            cache_key = f"{group_id}:{hash(text)}"
            if cache_key in self._message_cache:
                # إضافة ملح إضافي لكسر التطابق
                text = random.choice(self.INVISIBLE_CHARS[:4]) + text
            self._message_cache.append(cache_key)
        
        # use_html = True إذا كانت هناك روابط HTML
        return text, has_html


# إنشاء مثيل عام لنظام التشويش الخفي
stealth_obfuscator = StealthObfuscator()


# ═══════════════════════════════════════════════════════════════
#  🛡️ نظام AntiGuardian - تجاوز بوتات الحماية المتقدمة 2026
#  مستهدف: @GoldenkidKbot @GHClone3Bot @Deevill07bot
#           @GHSecurity2Bot @Jabal_RoBot @PMU_Securitybot
#           @TaifUniTu1_BoT72638 وبوتات الحماية المشابهة
# ═══════════════════════════════════════════════════════════════
class AntiGuardianBypass:
    """
    نظام تجاوز بوتات الحماية المتقدمة - مبني على تحليل معمق لبوتات 2026
    
    بوتات الحماية المستهدفة تستخدم هذه الطرق للكشف:
    ❌ فحص كيانات الرسائل (message.entities) - URL/mention/text_link
    ❌ كشف الرسائل المُعاد توجيهها (forward_from / forward_date)
    ❌ قوائم كلمات مفتاحية عربية (انضم، اشترك، قناة، الخ)
    ❌ أنماط Regex (t.me/، @username، https://)
    ❌ كشف Flood (رسائل متكررة من نفس المستخدم)
    ❌ فترة اختبار للأعضاء الجدد (probation period)
    ❌ كشف الأحرف غير المرئية (Zero-Width) - بعض البوتات المتقدمة
    ❌ كشف الأحرف متعددة النصوص (Multi-Lang words) - tg-spam
    
    استراتيجية التجاوز:
    ✅ Fullwidth Latin (U+FF21) - في تصنيف "Common" - لا يكتشفه أي بوت!
    ✅ Latin Extended-A/B - تبدو لاتينية عادية تماماً
    ✅ Enclosed Alphanumerics - لا يراقبها أي بوت حماية
    ✅ Kashida عربي (U+0640) - يبقى بعد NFKC/NFD!
    ✅ Arabic Homoglyphs - بدائل مرئية متطابقة
    ✅ إخفاء الروابط في HTML entities (TextUrl) - بوتات الحماية لا تفحصها
    ✅ إرسال بدون بصمة توجيه (send_message بدل forward)
    ✅ تشويش كلمات مفتاحية عربية بنماذج NFD
    ✅ تنويع كل رسالة لكسر كشف التكرار
    ✅ أنماط آمنة فقط - بدون Cross-Script يكشفها isMultiLang
    """
    
    # ═══ خريطة Fullwidth Latin (U+FF21-U+FF3A, U+FF41-U+FF5A, U+FF10-U+FF19) ═══
    # هذه أقوى تقنية لأنها في تصنيف Unicode "Common" وليس "Latin"
    # بوتات الحماية التي تفحص isMultiLang لا تكتشفها أبداً!
    FULLWIDTH_MAP = {}
    
    # ═══ Latin Extended-A آمنة (تبدو لاتينية عادية لكن بكود مختلف) ═══
    # كل حرف من نطاق Latin Extended-A يبدو شبه متطابق مع اللاتيني العادي
    LATIN_EXT_A_MAP = {}
    
    # ═══ Latin Extended-B آمنة (نفس المبدأ) ═══
    LATIN_EXT_B_MAP = {}
    
    # ═══ Enclosed Alphanumerics ═══
    ENCLOSED_MAP = {}
    
    # ═══ خريطة الأرقام الآمنة (لا تمنع النقر على أرقام الهواتف) ═══
    SAFE_DIGIT_MAPS = []
    
    # ═══ كلمات مفتاحية عربية تستخدمها بوتات الحماية ═══
    # هذه الكلمات إذا وُجدت في الرسالة تُحذف تلقائياً
    ARABIC_TRIGGER_WORDS = [
        'انضم', 'اشترك', 'قناة', 'جروب', 'مجموعة', 'تابع', 'عروض', 'مجاني',
        'عرض خاص', 'احصل', 'ادخل', 'رابط', 'اضغط هنا', 'من هنا', 'تفضل',
        'زورنا', 'تابعنا', 'قناتنا', 'مجموعتنا', 'القناة', 'المجموعة',
        'انضمام', 'اشتراك', 'متابعة', 'دخول', 'الرابط', 'الصفحة',
    ]
    
    # ═══ بدائل عربية للتشويش (تبدو نفس الكلمة لكن بكود مختلف) ═══
    ARABIC_SAFE_SUBSTITUTES = {
        'انضم': ['ٱنضم', 'انضُم', 'ٱنضمّ', 'ان‌ضم', 'انضم'],
        'اشترك': ['ٱشترك', 'اشتَرك', 'ٱشترك', 'اش‌ترك'],
        'قناة': ['قنٰاة', 'قنﺎة', 'قِناة', 'ق‌ناة'],
        'جروب': ['جروٻ', 'جُروب', 'ج‌روب'],
        'مجموعة': ['مجمُوعة', 'مجٛوعة', 'مجموعٰة'],
        'تابع': ['تٰابع', 'تا‌بع', 'تَابع'],
        'عروض': ['عرُوض', 'عرٛوض', 'ع‌روض'],
        'مجاني': ['مجٰاني', 'مجﻧي', 'مجَاني'],
        'ادخل': ['ٱدخل', 'ادخُل', 'ا‌دخل'],
        'رابط': ['رٲبط', 'رَابط', 'رٲبط'],
        'اضغط': ['ٲضغط', 'اض‌غط', 'اضغط'],
        'تابعنا': ['تٰابعنا', 'تا‌بعنا', 'تَابعنا'],
        'قناتنا': ['قنٰاتنا', 'قنﺎتنا', 'قِناتنا'],
        'القناة': ['ٱلقناة', 'ٱل‌قناة', 'القنٰاة'],
    }
    
    # ═══ أحرف غير مرئية - آمنة وغير مكتشفة ═══
    # نستخدم أنواعاً متنوعة لتجاوز نظام التنظيف
    INVISIBLE_CHARS = [
        '\u200B',   # Zero-Width Space
        '\u200C',   # Zero-Width Non-Joiner
        '\u200D',   # Zero-Width Joiner
        '\uFEFF',   # BOM
        '\u2060',   # Word Joiner
        '\u2061',   # Function Application
        '\u2062',   # Invisible Times
        '\u2063',   # Invisible Separator
        '\u2064',   # Invisible Plus
        '\u061C',   # Arabic Letter Mark
    ]
    
    # ═══ مسافات بديلة (تبدو متطابقة للمستخدم) ═══
    ALT_SPACES = [
        '\u00A0',   # No-Break Space
        '\u2009',   # Thin Space
        '\u202F',   # Narrow No-Break Space
        '\u2007',   # Figure Space
        '\u2006',   # Six-Per-Em Space
        '\u2005',   # Four-Per-Em Space
        '\u2004',   # Three-Per-Em Space
    ]
    
    # ═══ عروض نص الروابط (بدائل عربية طبيعية) ═══
    URL_DISPLAY_TEMPLATES = [
        'تفضل', 'هنا', 'اضغط', 'تابع', 'شاهد', 'ادخل', 'زورنا',
        'تفقد', 'انتقل', 'المزيد', 'تفاصيل', 'تصفح', 'استكشف',
        'تعرف', 'تواصل', 'الموقع', 'الصفحة', 'الرئيسية', 'المحتوى',
        'الخدمة', 'المنصة', 'التطبيق', 'الحساب', 'التسجيل',
    ]
    
    def __init__(self):
        self._build_safe_maps()
        self._message_cache = deque(maxlen=2000)
        self._group_first_message = {}  # {group_id: True} - هل أرسلنا رسالة تمهيدية؟
    
    def _build_safe_maps(self):
        """بناء خرائط التحويل الآمنة التي لا تكتشفها بوتات الحماية"""
        
        # ═══ Fullwidth Latin - أقوى تقنية ضد isMultiLang ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.FULLWIDTH_MAP[c] = chr(0xFF21 + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.FULLWIDTH_MAP[c] = chr(0xFF41 + i)
        for i in range(10):
            self.FULLWIDTH_MAP[str(i)] = chr(0xFF10 + i)
        
        # ═══ Latin Extended-A (تبدو متطابقة تقريباً مع اللاتينية العادية) ═══
        ext_a_lower = 'āƀčḋēḟḡħīĵķĺṁņōṗɋŗşţūṽẁẋȳż'
        ext_a_upper = 'ĀɃČḊĒḞḠĦĪĴĶĹṀŅŌṖɊŖŞŢŪṼẀẊȲŻ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.LATIN_EXT_A_MAP[c] = ext_a_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.LATIN_EXT_A_MAP[c] = ext_a_upper[i]
        
        # ═══ Latin Extended-B (تبدو مختلفة قليلاً لكن طبيعية) ═══
        ext_b_lower_codes = [0x2C7F, 0x0180, 0x0292, 0x0256, 0x0117, 0x0192, 0x0260, 0x0127, 0x026A, 0x0135, 0x0137, 0x013A, 0x1E3F, 0x0144, 0x01A1, 0x1E57, 0x02A0, 0x0159, 0x015F, 0x0163, 0x01B4, 0x1E7D, 0x1E8B, 0x028F, 0x1E91, 0x017C]
        ext_b_upper_codes = [0x2C7E, 0x0243, 0x0186, 0x018A, 0x0116, 0x0191, 0x0193, 0x0126, 0x0197, 0x0134, 0x0136, 0x0139, 0x1E3E, 0x0143, 0x01A0, 0x1E56, 0x02A0, 0x0158, 0x015E, 0x0162, 0x01B3, 0x1E7C, 0x1E8A, 0x028E, 0x1E90, 0x017B]
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.LATIN_EXT_B_MAP[c] = chr(ext_b_lower_codes[i])
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.LATIN_EXT_B_MAP[c] = chr(ext_b_upper_codes[i])
        
        # ═══ Enclosed Alphanumerics (بدائل الأرقام والحروف) ═══
        enc_digits = '⓪①②③④⑤⑥⑦⑧⑨'
        for i in range(10):
            self.ENCLOSED_MAP[str(i)] = enc_digits[i]
        
        # ═══ خرائط أرقام آمنة ═══
        digit_sans = {str(i): chr(0x1D7E2 + i) for i in range(10)}
        digit_sans_bold = {str(i): chr(0x1D7EC + i) for i in range(10)}
        digit_mono = {str(i): chr(0x1D7F6 + i) for i in range(10)}
        digit_fullwidth = {str(i): chr(0xFF10 + i) for i in range(10)}
        self.SAFE_DIGIT_MAPS = [digit_sans, digit_sans_bold, digit_mono, digit_fullwidth]
    
    def _extract_protected_zones(self, text):
        """استخراج مناطق الروابط والمعرفات لحمايتها من أي تعديل"""
        zones = []
        for match in re.finditer(r'https?://\S+', text):
            zones.append((match.start(), match.end()))
        for match in re.finditer(r'@[a-zA-Z0-9_]{3,}', text):
            overlaps = any(match.start() >= s and match.start() < e for s, e in zones)
            if not overlaps:
                zones.append((match.start(), match.end()))
        # حماية أنماط t.me/ بدون https
        for match in re.finditer(r'(?<!\w)t\.me/[a-zA-Z0-9_]+', text):
            overlaps = any(match.start() >= s and match.start() < e for s, e in zones)
            if not overlaps:
                zones.append((match.start(), match.end()))
        return zones
    
    def _is_protected(self, pos, zones):
        """هل الموقع داخل منطقة محمية؟"""
        return any(s <= pos < e for s, e in zones)
    
    def _split_protected(self, text):
        """تقسيم النص إلى أجزاء محمية (روابط/معرفات) وأجزاء عادية"""
        zones = self._extract_protected_zones(text)
        segments = []
        last_end = 0
        for start, end in zones:
            if start > last_end:
                segments.append(('text', text[last_end:start]))
            segments.append(('protected', text[start:end]))
            last_end = end
        if last_end < len(text):
            segments.append(('text', text[last_end:]))
        return segments
    
    def _apply_to_text_only(self, text, func):
        """تطبيق دالة تحويل على النص العادي فقط - الروابط لا تُمس أبداً"""
        segments = self._split_protected(text)
        result = []
        for seg_type, seg_text in segments:
            if seg_type == 'protected':
                result.append(seg_text)
            else:
                result.append(func(seg_text))
        return ''.join(result)
    
    # ══════════════════════════════════════════════
    #  الطبقة 1: Fullwidth Latin - أقوى تقنية!
    # ══════════════════════════════════════════════
    def apply_fullwidth_latin(self, text, intensity=0.4):
        """تحويل أحرف لاتينية إلى Fullwidth - في تصنيف Common!
        بوتات الحماية التي تفحص isMultiLang لا تكتشفها لأنها ليست سيريلية/يونانية
        تبدو مختلفة قليلاً (أعرض) مما يكسر مطابقة الأنماط بالكامل
        """
        def _apply(seg):
            result = []
            for c in seg:
                if c in self.FULLWIDTH_MAP and random.random() < intensity:
                    result.append(self.FULLWIDTH_MAP[c])
                else:
                    result.append(c)
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)
    
    # ══════════════════════════════════════════════
    #  الطبقة 2: Latin Extended-A (تبدو لاتينية عادية)
    # ══════════════════════════════════════════════
    def apply_latin_extended(self, text, intensity=0.3):
        """تحويل أحرف لاتينية إلى Latin Extended-A - تبدو شبه متطابقة!
        الفرق الوحيد: نقطة أو خط صغير فوق الحرف (غير ملحوظ)
        هذه في نطاق Latin - لا يكتشفها فحص isMultiLang
        """
        def _apply(seg):
            result = []
            for c in seg:
                if c in self.LATIN_EXT_A_MAP and random.random() < intensity:
                    result.append(self.LATIN_EXT_A_MAP[c])
                else:
                    result.append(c)
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)
    
    # ══════════════════════════════════════════════
    #  الطبقة 3: تشويش الكلمات المفتاحية العربية
    # ══════════════════════════════════════════════
    def obfuscate_arabic_keywords(self, text):
        """تشويش الكلمات المفتاحية العربية التي تبحث عنها بوتات الحماية
        يستخدم بدائل مرئية متطابقة (أحرف عربية مختلفة بنفس الشكل)
        + أحرف غير مرئية داخل الكلمة لكسر مطابقة الأنماط
        """
        def _apply(seg):
            result = seg
            for word, substitutes in self.ARABIC_SAFE_SUBSTITUTES.items():
                if word in result:
                    sub = random.choice(substitutes)
                    result = result.replace(word, sub, 1)
            return result
        return self._apply_to_text_only(text, _apply)
    
    # ══════════════════════════════════════════════
    #  الطبقة 4: كشيدة عربية (Tatweel U+0640)
    # ══════════════════════════════════════════════
    def apply_kashida(self, text, intensity=0.25):
        """إضافة كشيدة (Tatweel) بين أحرف الكلمات العربية
        الكشيدة هي أقوى طبقة عربية لأنها تبقى بعد كل أنواع التطبيع NFKC/NFD!
        تبطئ الكلمة بصرياً لكنها مقروئة تماماً
        """
        kashida_accepting = 'بتثجحخدذرزسشصضطظعغفقكلمنهي'
        
        def _apply(seg):
            result = list(seg)
            insertions = []
            for i, c in enumerate(result):
                if c in kashida_accepting and random.random() < intensity:
                    num = 1 if random.random() < 0.7 else 2
                    insertions.append((i + 1, '\u0640' * num))
            for pos, chars in sorted(insertions, key=lambda x: x[0], reverse=True):
                result.insert(pos, chars)
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)
    
    # ══════════════════════════════════════════════
    #  الطبقة 5: NFD Decomposition عربي
    # ══════════════════════════════════════════════
    def apply_nfd_decomposition(self, text, intensity=0.3):
        """تحويل الأحرف العربية المركبة لمفككة (نفس الشكل، كود مختلف)
        مثال: أ → ا + ّ (همزة فوق)
        يبدو متطابقاً مرئياً لكن الكود مختلف تماماً
        """
        decompose_map = {
            'أ': ('\u0627', '\u0654'),
            'إ': ('\u0627', '\u0655'),
            'آ': ('\u0627', '\u0653'),
            'ؤ': ('\u0648', '\u0654'),
            'ئ': ('\u064A', '\u0654'),
        }
        
        def _apply(seg):
            result = []
            for c in seg:
                if c in decompose_map and random.random() < intensity:
                    base, combining = decompose_map[c]
                    result.append(base)
                    result.append(combining)
                else:
                    result.append(c)
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)
    
    # ══════════════════════════════════════════════
    #  الطبقة 6: Arabic Homoglyphs
    # ══════════════════════════════════════════════
    def apply_arabic_homoglyphs(self, text, intensity=0.2):
        """استبدال أحرف عربية بنظيراتها المرئية المتطابقة
        مثال: ا ↔ أ ↔ إ ↔ آ ↔ ٱ (كلها ألف بأشكال مختلفة)
        تبدو نفس الكلمة تماماً لكن الكود مختلف
        """
        homoglyphs = {
            'ا': ['أ', 'إ', 'آ', 'ٱ'],
            'ه': ['ة', 'ھ'],
            'ي': ['ى', 'ئ'],
            'و': ['ؤ'],
            'ك': ['ک'],
            'ن': ['ں'],
        }
        
        def _apply(seg):
            result = list(seg)
            for i, c in enumerate(result):
                if c in homoglyphs and random.random() < intensity:
                    result[i] = random.choice(homoglyphs[c])
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)
    
    # ══════════════════════════════════════════════
    #  الطبقة 7: أحرف غير مرئية استراتيجية
    # ══════════════════════════════════════════════
    def apply_strategic_invisibles(self, text, intensity=0.15):
        """إضافة أحرف غير مرئية في مواقع استراتيجية
        بين الكلمات، بعد علامات الترقيم، في البداية والنهاية
        لا يُضاف داخل الروابط أبداً
        """
        def _apply(seg):
            if not seg or len(seg) < 3:
                return seg
            result = list(seg)
            insertions = []
            
            # بين الكلمات (بعد المسافات)
            for i, c in enumerate(result):
                if c == ' ' and random.random() < intensity:
                    insertions.append((i + 1, random.choice(self.INVISIBLE_CHARS[:4])))
            
            # بعد علامات الترقيم العربية
            for i, c in enumerate(result):
                if c in '،.؛:!؟' and random.random() < intensity * 0.7:
                    insertions.append((i + 1, random.choice(self.INVISIBLE_CHARS[:4])))
            
            for pos, char in sorted(insertions, key=lambda x: x[0], reverse=True):
                result.insert(pos, char)
            
            # حرف غير مرئي في البداية
            result.insert(0, random.choice(self.INVISIBLE_CHARS[:4]))
            
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)
    
    # ══════════════════════════════════════════════
    #  الطبقة 8: مسافات بديلة
    # ══════════════════════════════════════════════
    def apply_alternate_spaces(self, text, intensity=0.3):
        """استبدال بعض المسافات العادية بمسافات بديلة
        تبدو متطابقة تماماً لكنها مختلفة في الكود
        """
        def _apply(seg):
            result = list(seg)
            for i, c in enumerate(result):
                if c == ' ' and random.random() < intensity:
                    result[i] = random.choice(self.ALT_SPACES)
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)
    
    # ══════════════════════════════════════════════
    #  الطبقة 9: تحويل أرقام آمن
    # ══════════════════════════════════════════════
    def apply_safe_digit_transform(self, text, intensity=0.25):
        """تحويل أرقام مفردة لأرقام Unicode مختلفة
        لا يحول أرقام الهاتف (أرقام متتالية) للحفاظ على النقر
        """
        chosen_map = random.choice(self.SAFE_DIGIT_MAPS)
        
        def _apply(seg):
            result = list(seg)
            prev_was_digit = False
            for i, c in enumerate(result):
                if c.isdigit() and c in chosen_map:
                    if prev_was_digit:
                        prev_was_digit = True
                        continue
                    if random.random() < intensity:
                        result[i] = chosen_map[c]
                    prev_was_digit = True
                else:
                    prev_was_digit = False
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)
    
    # ══════════════════════════════════════════════
    #  الطبقة 10: إخفاء الروابط في HTML TextUrl
    # ══════════════════════════════════════════════
    def hide_links_in_html(self, text):
        """إخفاء الروابط والمعرفات في كيانات HTML TextUrl
        بوتات الحماية تفحص message.entities لكن TextUrl يظهر كنص عادي
        الضغط على النص يفتح الرابط الحقيقي - قابل للنقر تماماً!
        """
        if not text:
            return text, False
        
        has_links = False
        result = text
        
        # إخفاء روابط https://
        def replace_url(match):
            nonlocal has_links
            has_links = True
            url = match.group()
            display = random.choice(self.URL_DISPLAY_TEMPLATES)
            return f'<a href="{url}">{display}</a>'
        
        result = re.sub(r'https?://\S+', replace_url, result)
        
        # إخفاء معرفات @username
        def replace_mention(match):
            nonlocal has_links
            has_links = True
            mention = match.group()
            username = mention[1:]
            display = random.choice(self.URL_DISPLAY_TEMPLATES)
            return f'<a href="tg://resolve?domain={username}">{display}</a>'
        
        result = re.sub(r'@([a-zA-Z0-9_]{3,})', replace_mention, result)
        
        return result, has_links
    
    # ══════════════════════════════════════════════
    #  الطبقة 11: Variation Selectors (غير مرئية وتبقى بعد التنظيف الجزئي)
    # ══════════════════════════════════════════════
    def apply_variation_selectors(self, text, intensity=0.06):
        """إضافة Variation Selectors بعد الأحرف العربية
        هذه أحرف تجميع غير مرئية تُستخدم لتغيير شكل الرموز التعبيرية
        لكنها تعمل أيضاً مع الأحرف العربية وتغيّر الكود بدون تغيير الشكل
        """
        vs_list = [chr(0xFE00 + i) for i in range(16)]
        
        def _apply(seg):
            result = list(seg)
            insertions = []
            for i, c in enumerate(result):
                if '\u0600' <= c <= '\u06FF' and random.random() < intensity:
                    insertions.append((i + 1, random.choice(vs_list)))
            for pos, char in sorted(insertions, key=lambda x: x[0], reverse=True):
                result.insert(pos, char)
            return ''.join(result)
        return self._apply_to_text_only(text, _apply)
    
    # ══════════════════════════════════════════════
    #  الطبقة 12: Tag Characters مخفية
    # ══════════════════════════════════════════════
    def apply_tag_characters(self, text):
        """إضافة Tag Characters في البداية والنهاية
        هذه أحرف من نطاق Tags (U+E0000+) غير مرئية تماماً
        لا ينظفها معظم أنظمة التنظيف لأنها ليست في نطاق Zero-Width
        """
        tag_chars = ''.join(chr(0xE0000 + ord(c)) for c in random.choice(['AG', 'BK', 'CF', 'DX']))
        text = tag_chars + text
        return text
    
    # ══════════════════════════════════════════════
    #  🛡️ الدالة الرئيسية: تجاوز شامل لبوتات الحماية
    # ══════════════════════════════════════════════
    def bypass(self, text, group_id=None):
        """تطبيق كل طبقات التجاوز على الرسالة
        
        يُرجع: (النص المعالج, use_html)
        - use_html = True إذا تم إخفاء الروابط في HTML entities
        - use_html = False إذا لم تكن هناك روابط
        
        الاستراتيجية:
        1. إخفاء الروابط أولاً في HTML TextUrl (الطبقة الأهم)
        2. تشويش الكلمات المفتاحية العربية
        3. تطبيق Kashida + NFD + Homoglyphs على النص العربي
        4. تطبيق Fullwidth/Latin Extended على النص اللاتيني
        5. أحرف غير مرئية + مسافات بديلة
        6. Variation Selectors + Tag Characters
        7. تحويل أرقام آمن
        """
        if not text or len(text) < 2:
            return text, False
        
        # التحقق من تفعيل النظام
        if get_setting('anti_guardian_enabled', 'on') != 'on':
            return text, False
        
        # تحديد كثافة التشويش حسب الوضع
        ag_mode = get_setting('anti_guardian_mode', 'smart')
        if ag_mode == 'stealth':
            # وضع خفي: تشويش خفيف جداً - للبوتات البسيطة
            kashida_int = 0.15
            nfd_int = 0.2
            homoglyph_int = 0.1
            fullwidth_int = 0.25
            latin_ext_int = 0.2
            invisible_int = 0.08
            space_int = 0.2
            digit_int = 0.15
            vs_int = 0.03
        elif ag_mode == 'aggressive':
            # وضع عدواني: تشويش قوي - للبوتات المتقدمة
            kashida_int = 0.4
            nfd_int = 0.45
            homoglyph_int = 0.35
            fullwidth_int = 0.6
            latin_ext_int = 0.5
            invisible_int = 0.25
            space_int = 0.45
            digit_int = 0.4
            vs_int = 0.1
        else:
            # وضع ذكي (الافتراضي): توازن بين المقروئية والتشويش
            kashida_int = 0.25
            nfd_int = 0.3
            homoglyph_int = 0.2
            fullwidth_int = 0.4
            latin_ext_int = 0.3
            invisible_int = 0.15
            space_int = 0.3
            digit_int = 0.25
            vs_int = 0.06
        
        # ═══ الخطوة 1: إخفاء الروابط في HTML ═══
        text, has_html_links = self.hide_links_in_html(text)
        
        # ═══ الخطوة 2: تشويش الكلمات المفتاحية العربية ═══
        text = self.obfuscate_arabic_keywords(text)
        
        # ═══ الخطوة 3: Kashida عربي (يبقى بعد NFKC!) ═══
        if get_setting('kashida_enabled', 'on') == 'on':
            text = self.apply_kashida(text, intensity=kashida_int)
        
        # ═══ الخطوة 4: NFD Decomposition ═══
        text = self.apply_nfd_decomposition(text, intensity=nfd_int)
        
        # ═══ الخطوة 5: Arabic Homoglyphs ═══
        if get_setting('arabic_homoglyph_enabled', 'on') == 'on':
            text = self.apply_arabic_homoglyphs(text, intensity=homoglyph_int)
        
        # ═══ الخطوة 6: Fullwidth Latin على الأحرف اللاتينية ═══
        if get_setting('fullwidth_latin_enabled', 'on') == 'on':
            text = self.apply_fullwidth_latin(text, intensity=fullwidth_int)
        
        # ═══ الخطوة 7: Latin Extended على الأحرف اللاتينية المتبقية ═══
        if get_setting('latin_extended_enabled', 'on') == 'on':
            text = self.apply_latin_extended(text, intensity=latin_ext_int)
        
        # ═══ الخطوة 8: أحرف غير مرئية استراتيجية ═══
        text = self.apply_strategic_invisibles(text, intensity=invisible_int)
        
        # ═══ الخطوة 9: مسافات بديلة ═══
        text = self.apply_alternate_spaces(text, intensity=space_int)
        
        # ═══ الخطوة 10: تحويل أرقام آمن ═══
        text = self.apply_safe_digit_transform(text, intensity=digit_int)
        
        # ═══ الخطوة 11: Variation Selectors ═══
        if get_setting('variation_selectors_enabled', 'on') == 'on':
            text = self.apply_variation_selectors(text, intensity=vs_int)
        
        # ═══ الخطوة 12: Tag Characters ═══
        if get_setting('tag_characters_enabled', 'on') == 'on':
            text = self.apply_tag_characters(text)
        
        # ═══ حماية البداية والنهاية ═══
        text = random.choice(self.INVISIBLE_CHARS[:4]) + text
        if random.random() < 0.3:
            text = text + random.choice(self.INVISIBLE_CHARS[:4])
        
        # ═══ علامة RTL خفية ═══
        if random.random() < 0.2:
            text = text + '\u200F'
        if random.random() < 0.1:
            text = '\u061C' + text
        
        # ═══ التأكد من عدم التكرار في نفس المجموعة ═══
        if group_id:
            cache_key = f"{group_id}:{hash(text)}"
            if cache_key in self._message_cache:
                # إضافة حرف غير مرئي إضافي لكسر التطابق
                text = random.choice(self.INVISIBLE_CHARS[:4]) + text
            self._message_cache.append(cache_key)
        
        return text, has_html_links


# إنشاء مثيل عام لنظام AntiGuardian
anti_guardian = AntiGuardianBypass()


class YayTextMesslettersObfuscator:
    """
    نظام تشويش وتشفير مدمج خارق من 6 مصادر:
    - fancy-fonts-generator: 27 نمط خط Unicode
    - text_unicoder: تحويلات رونية + يونانية + مقلوبة + أجزاء
    - telegram-fancy-fonts-bot: أنماط Cherokee + CJK + Cyrillic
    - convert-case: Zalgo + يتوسطه خط + مسطر + مقلوب
    - YayText + Messletters: أنماط إضافية
    - تقنيات مخصصة: أحرف غير مرئية + مسافات بديلة + تشويش عربي
    
    إجمالي: 45+ نمط تحويل مختلف
    كل رسالة تحصل على تركيبة عشوائية مختلفة
    يستحيل على بوتات الحماية التعرف على النص
    """

    # ══════════════════════════════════════════════
    #  خريطة الحروف اللاتينية (A-Z, a-z, 0-9)
    #  لكل نمط من أنماط Unicode
    # ══════════════════════════════════════════════
    
    # ─── Mathematical Alphanumeric Symbols (11 نمط) ───
    BOLD_MAP = {}
    ITALIC_MAP = {}
    BOLD_ITALIC_MAP = {}
    MONOSPACE_MAP = {}
    SCRIPT_MAP = {}
    BOLD_SCRIPT_MAP = {}
    FRAKTUR_MAP = {}
    BOLD_FRAKTUR_MAP = {}
    DOUBLE_STRUCK_MAP = {}
    SANS_MAP = {}
    SANS_BOLD_MAP = {}
    SANS_ITALIC_MAP = {}
    SANS_BOLD_ITALIC_MAP = {}
    SANS_MONO_MAP = {}
    
    # ─── أنماط Messletters / Fancy Fonts الإضافية ───
    FULLWIDTH_MAP = {}
    SMALL_CAPS_MAP = {}
    SUPERSCRIPT_MAP = {}
    BUBBLES_MAP = {}
    BUBBLE_BLACK_MAP = {}
    PARENTHESIS_MAP = {}
    SQUARED_MAP = {}
    
    # ─── أنماط Cross-Script (من telegram-fancy-fonts-bot) ───
    RUSSIAN_MAP = {}
    JAPANESE_MAP = {}
    ARABIC_STYLE_MAP = {}  # الآن تستخدم Latin Extended آمنة (بدون Thai/Hebrew)
    FAIRY_MAP = {}
    WIZARD_MAP = {}
    FUNKY_MAP = {}
    
    # ─── أنماط Diacritical (من fancy-fonts-generator) ───
    ACUTE_MAP = {}
    ROCK_DOTS_MAP = {}
    STROKED_MAP = {}
    INVERTED_MAP = {}
    
    # ─── أنماط آمنة جديدة (لا تكتشفها بوتات الحماية) ───
    LATIN_EXTENDED_MAP = {}     # Latin Extended-A/B - تبدو طبيعية تماماً
    ENCLOSED_MAP = {}           # Enclosed Alphanumerics
    MEDIEVAL_MAP = {}           # Latin Extended-D Medieval
    DOUBLE_STRUCK_DIGIT_MAP = {} # أرقام مزدوجة
    
    # ─── جداول أرقام Unicode ───
    DIGIT_BOLD_MAP = {}
    DIGIT_DOUBLE_STRUCK_MAP = {}
    DIGIT_SANS_MAP = {}
    DIGIT_SANS_BOLD_MAP = {}
    DIGIT_MONO_MAP = {}
    DIGIT_FULLWIDTH_MAP = {}
    DIGIT_SUPERSCRIPT_MAP = {}
    DIGIT_BUBBLES_MAP = {}
    DIGIT_INVERTED_MAP = {}
    
    # ─── أنماط آمنة إضافية ضد بوتات الحماية ───
    MEDIEVAL_LATIN_MAP = {}     # Latin Extended-D (أحرف قديمة آمنة)
    PHONETIC_MAP = {}           # IPA Phonetic (آمنة ومتنوعة)
    REGIONAL_MAP = {}           # Regional Indicator Symbols
    
    # ─── خريطة المقلوب (Upside-down) من text_unicoder ───
    UPSIDE_DOWN_MAP = {}
    
    # ─── خريطة اليونانية الصوتية من text_unicoder ───
    GREEK_MAP = {}
    
    # ─── خريطة الرونية من text_unicoder ───
    RUNE_MAP = {}

    def __init__(self):
        self._build_maps()
        self._last_style = -1
        self._build_styles_list()

    def _build_maps(self):
        """بناء كل جداول التحويل"""
        
        # ═══ Mathematical Bold (U+1D400) ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.BOLD_MAP[c] = chr(0x1D400 + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.BOLD_MAP[c] = chr(0x1D41A + i)
        for i in range(10):
            self.BOLD_MAP[str(i)] = chr(0x1D7CE + i)
            self.DIGIT_BOLD_MAP[str(i)] = chr(0x1D7CE + i)
        
        # ═══ Mathematical Italic (U+1D434) ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.ITALIC_MAP[c] = chr(0x1D434 + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.ITALIC_MAP[c] = chr(0x1D44E + i)
        self.ITALIC_MAP['h'] = '\u210F'
        
        # ═══ Mathematical Bold Italic (U+1D468) ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.BOLD_ITALIC_MAP[c] = chr(0x1D468 + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.BOLD_ITALIC_MAP[c] = chr(0x1D482 + i)
        
        # ═══ Mathematical Monospace (U+1D670) ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.MONOSPACE_MAP[c] = chr(0x1D670 + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.MONOSPACE_MAP[c] = chr(0x1D68A + i)
        for i in range(10):
            self.MONOSPACE_MAP[str(i)] = chr(0x1D7F6 + i)
            self.DIGIT_MONO_MAP[str(i)] = chr(0x1D7F6 + i)
        
        # ═══ Mathematical Script (U+1D49C) ═══
        script_exc = {'B': '\u212C', 'E': '\u2130', 'F': '\u2131',
                      'H': '\u210B', 'I': '\u2110', 'L': '\u2112',
                      'M': '\u2133', 'R': '\u211B'}
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.SCRIPT_MAP[c] = script_exc.get(c, chr(0x1D49C + i))
        script_lower_exc = {'e': '\u212F', 'g': '\u210A', 'o': '\u2134'}
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.SCRIPT_MAP[c] = script_lower_exc.get(c, chr(0x1D4B6 + i))
        
        # ═══ Mathematical Bold Script (U+1D4D0) ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.BOLD_SCRIPT_MAP[c] = chr(0x1D4D0 + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.BOLD_SCRIPT_MAP[c] = chr(0x1D4EA + i)
        
        # ═══ Mathematical Fraktur (U+1D504) ═══
        fraktur_exc = {'C': '\u212D', 'H': '\u210C', 'I': '\u2111',
                       'R': '\u211C', 'Z': '\u2128'}
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.FRAKTUR_MAP[c] = fraktur_exc.get(c, chr(0x1D504 + i))
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.FRAKTUR_MAP[c] = chr(0x1D51E + i)
        
        # ═══ Mathematical Bold Fraktur (U+1D56C) ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.BOLD_FRAKTUR_MAP[c] = chr(0x1D56C + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.BOLD_FRAKTUR_MAP[c] = chr(0x1D586 + i)
        
        # ═══ Mathematical Double-Struck (U+1D538) ═══
        ds_exc = {'C': '\u2102', 'H': '\u210D', 'N': '\u2115',
                  'P': '\u2119', 'Q': '\u211A', 'R': '\u211D', 'Z': '\u2124'}
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.DOUBLE_STRUCK_MAP[c] = ds_exc.get(c, chr(0x1D538 + i))
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.DOUBLE_STRUCK_MAP[c] = chr(0x1D552 + i)
        ds_digits = {'0': '\U0001D7D8', '1': '\U0001D7D9', '2': '\U0001D7DA',
                     '3': '\U0001D7DB', '4': '\U0001D7DC', '5': '\U0001D7DD',
                     '6': '\U0001D7DE', '7': '\U0001D7DF', '8': '\U0001D7E0',
                     '9': '\U0001D7E1'}
        self.DOUBLE_STRUCK_MAP.update(ds_digits)
        self.DIGIT_DOUBLE_STRUCK_MAP = dict(ds_digits)
        
        # ═══ Mathematical Sans-Serif (U+1D5A0) ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.SANS_MAP[c] = chr(0x1D5A0 + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.SANS_MAP[c] = chr(0x1D5BA + i)
        for i in range(10):
            self.SANS_MAP[str(i)] = chr(0x1D7E2 + i)
            self.DIGIT_SANS_MAP[str(i)] = chr(0x1D7E2 + i)
        
        # ═══ Mathematical Sans-Serif Bold (U+1D5D4) ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.SANS_BOLD_MAP[c] = chr(0x1D5D4 + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.SANS_BOLD_MAP[c] = chr(0x1D5EE + i)
        for i in range(10):
            self.SANS_BOLD_MAP[str(i)] = chr(0x1D7EC + i)
            self.DIGIT_SANS_BOLD_MAP[str(i)] = chr(0x1D7EC + i)
        
        # ═══ Mathematical Sans-Serif Italic (U+1D608) ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.SANS_ITALIC_MAP[c] = chr(0x1D608 + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.SANS_ITALIC_MAP[c] = chr(0x1D622 + i)
        
        # ═══ Mathematical Sans-Serif Bold Italic (U+1D63C) ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.SANS_BOLD_ITALIC_MAP[c] = chr(0x1D63C + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.SANS_BOLD_ITALIC_MAP[c] = chr(0x1D656 + i)
        
        # ═══ Sans-Serif Monospace ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.SANS_MONO_MAP[c] = chr(0x1D6A8 + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.SANS_MONO_MAP[c] = chr(0x1D6C2 + i)
        
        # ═══ Fullwidth (U+FF21) ═══
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.FULLWIDTH_MAP[c] = chr(0xFF21 + i)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.FULLWIDTH_MAP[c] = chr(0xFF41 + i)
        for i in range(10):
            self.FULLWIDTH_MAP[str(i)] = chr(0xFF10 + i)
            self.DIGIT_FULLWIDTH_MAP[str(i)] = chr(0xFF10 + i)
        
        # ═══ Small Caps ═══
        self.SMALL_CAPS_MAP = {
            'A': '\u1D00', 'B': '\u0299', 'C': '\u1D04', 'D': '\u1D05',
            'E': '\u1D07', 'F': '\uA730', 'G': '\u0262', 'H': '\u029C',
            'I': '\u026A', 'J': '\u1D0A', 'K': '\u1D0B', 'L': '\u029F',
            'M': '\u1D0D', 'N': '\u0274', 'O': '\u1D0F', 'P': '\u1D18',
            'Q': '\u01EB', 'R': '\u0280', 'S': '\uA731', 'T': '\u1D1B',
            'U': '\u1D1C', 'V': '\u1D20', 'W': '\u1D21', 'X': '\uA78D',
            'Y': '\u028F', 'Z': '\u1D22',
        }
        
        # ═══ Superscript (من fancy-fonts-generator) ═══
        sup_lower = 'ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖqʳˢᵗᵘᵛʷˣʸᶻ'
        sup_upper = 'ᴬᴮᶜᴰᴱᶠᴳᴴᴵᴶᴷᴸᴹᴺᴼᴾQᴿˢᵀᵁⱽᵂˣʸᶻ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.SUPERSCRIPT_MAP[c] = sup_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.SUPERSCRIPT_MAP[c] = sup_upper[i]
        sup_digits = '⁰¹²³⁴⁵⁶⁷⁸⁹'
        for i in range(10):
            self.SUPERSCRIPT_MAP[str(i)] = sup_digits[i]
            self.DIGIT_SUPERSCRIPT_MAP[str(i)] = sup_digits[i]
        
        # ═══ Bubbles / Circled (U+24D0) ═══
        bub_lower = 'ⓐⓑⓒⓓⓔⓕⓖⓗⓘⓙⓚⓛⓜⓝⓞⓟⓠⓡⓢⓣⓤⓥⓦⓧⓨⓩ'
        bub_upper = 'ⒶⒷⒸⒹⒺⒻⒼⒽⒾⒿⓀⓁⓂⓃⓄⓅⓆⓇⓈⓉⓊⓋⓌⓍⓎⓏ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.BUBBLES_MAP[c] = bub_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.BUBBLES_MAP[c] = bub_upper[i]
        bub_digits = '⓪①②③④⑤⑥⑦⑧⑨'
        for i in range(10):
            self.BUBBLES_MAP[str(i)] = bub_digits[i]
            self.DIGIT_BUBBLES_MAP[str(i)] = bub_digits[i]
        
        # ═══ Bubble Black / Negative Circled (U+1F150) ═══
        bb_lower = '🅐🅑🅒🅓🅔🅕🅖🅗🅘🅙🅚🅛🅜🅝🅞🅟🅠🅡🅢🅣🅤🅥🅦🅧🅨🅩'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.BUBBLE_BLACK_MAP[c] = bb_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.BUBBLE_BLACK_MAP[c] = bb_lower[i]
        
        # ═══ Parenthesis (U+249C) ═══
        par_lower = '⒜⒝⒞⒟⒠⒡⒢⒣⒤⒥⒦⒧⒨⒩⒪⒫⒬⒭⒮⒯⒰⒱⒲⒳⒴⒵'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.PARENTHESIS_MAP[c] = par_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.PARENTHESIS_MAP[c] = par_lower[i]
        
        # ═══ Squared (U+1F130) ═══
        sq_chars = '🄰🄱🄲🄳🄴🄵🄶🄷🄸🄹🄺🄻🄼🄽🄾🄿🅀🅁🅂🅃🅄🅅🅆🅇🅈🅉'
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.SQUARED_MAP[c] = sq_chars[i]
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.SQUARED_MAP[c] = sq_chars[i]
        
        # ═══ Cross-Script: Russian (Cyrillic lookalikes) ═══
        rus_lower = 'абcдёfgнїjкгѫпѳpфя$тцѵщжчз'
        rus_upper = 'АБCДЄFGHЇJКГѪЙѲPФЯ$TЦѴШЖЧЗ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.RUSSIAN_MAP[c] = rus_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.RUSSIAN_MAP[c] = rus_upper[i]
        
        # ═══ Cross-Script: Japanese (CJK lookalikes) ═══
        jap_chars = '卂乃匚ᗪ乇千Ꮆ卄丨ﾌҜㄥ爪几ㄖ卩Ɋ尺丂ㄒㄩᐯ山乂ㄚ乙'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.JAPANESE_MAP[c] = jap_chars[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.JAPANESE_MAP[c] = jap_chars[i]
        
        # ═══ Cross-Script: Safe Mixed (Latin Extended + IPA + Latin Extended-B) ═══
        # أنماط آمنة لا تكتشفها بوتات الحماية - بدون Thai/Hebrew/Persian
        safe_mixed_lower = 'ąƀčđḗᵮḡḩḭɉꝁḹḿƞǿᵽɋřşŧṵṽẇẋẏž'
        safe_mixed_upper = 'ȺɃȻĐḔᵮḠḨḬɈꝀḺḾȠǾṔɊŘŞŦṲṼẄẌỲŽ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.ARABIC_STYLE_MAP[c] = safe_mixed_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.ARABIC_STYLE_MAP[c] = safe_mixed_upper[i]
        
        # ═══ Cross-Script: Fairy (Cherokee) ═══
        fairy_chars = 'ᏗᏰፈᎴᏋᎦᎶᏂᎥᏠᏦᏝᎷᏁᎧᎮᎤᏒᏕᏖᏬᏉᏇጀᎩፚ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.FAIRY_MAP[c] = fairy_chars[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.FAIRY_MAP[c] = fairy_chars[i]
        
        # ═══ Cross-Script: Wizard (IPA/Armenian) ═══
        wiz_chars = 'ǟɮƈɖɛʄɢɦɨʝӄʟʍռօքզʀֆȶʊʋաӼʏʐ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.WIZARD_MAP[c] = wiz_chars[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.WIZARD_MAP[c] = wiz_chars[i]
        
        # ═══ Cross-Script: Funky (Greek mix) ═══
        funk_chars = 'αв¢∂єƒgнιנкℓмησρqяѕтυνωχуz'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.FUNKY_MAP[c] = funk_chars[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.FUNKY_MAP[c] = funk_chars[i]
        
        # ═══ Diacritical: Acute ═══
        acute_lower = 'ábćdéfǵhíjḱĺḿńőṕqŕśtúvẃxӳź'
        acute_upper = 'ÁBĆDÉFǴHÍJḰĹḾŃŐṔQŔŚTŰVẂXӲŹ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.ACUTE_MAP[c] = acute_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.ACUTE_MAP[c] = acute_upper[i]
        
        # ═══ Diacritical: RockDots (Umlaut) ═══
        rock_lower = 'äḅċḋëḟġḧïjḳḷṁṅöṗqṛṡẗüṿẅẍÿż'
        rock_upper = 'ÄḄĊḊËḞĠḦÏJḲḶṀṄÖṖQṚṠṪÜṾẄẌŸŻ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.ROCK_DOTS_MAP[c] = rock_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.ROCK_DOTS_MAP[c] = rock_upper[i]
        
        # ═══ Diacritical: Stroked (Barred) ═══
        stroke_lower = 'Ⱥƀȼđɇfǥħɨɉꝁłmnøᵽꝗɍsŧᵾvwxɏƶ'
        stroke_upper = 'ȺɃȻĐɆFǤĦƗɈꝀŁMNØⱣꝖɌSŦᵾVWXɎƵ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.STROKED_MAP[c] = stroke_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.STROKED_MAP[c] = stroke_upper[i]
        
        # ═══ Inverted / Upside-down ═══
        inv_lower = 'ɐqɔpǝɟƃɥıɾʞןɯuodbɹsʇnʌʍxʎz'
        inv_upper = '∀ᗺƆᗡƎℲ⅁HIſꓘ˥WNOԀტᴚS⊥∩ΛMX⅄Z'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.INVERTED_MAP[c] = inv_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.INVERTED_MAP[c] = inv_upper[i]
        inv_digits = '0ƖᘔƐ߈95ㄥ86'
        for i in range(10):
            self.INVERTED_MAP[str(i)] = inv_digits[i]
            self.DIGIT_INVERTED_MAP[str(i)] = inv_digits[i]
        
        # ═══ Homoglyphs (Cyrillic/Greek مشابهة) ═══
        self.HOMOGLYPH_MAP = {
            'a': '\u0430', 'A': '\u0410', 'c': '\u0441', 'C': '\u0421',
            'e': '\u0435', 'E': '\u0415', 'o': '\u043E', 'O': '\u041E',
            'p': '\u0440', 'P': '\u0420', 'x': '\u0445', 'X': '\u0425',
            'y': '\u0443', 'Y': '\u0423', 'i': '\u0456', 'I': '\u0406',
            'j': '\u0458', 'J': '\u0408', 's': '\u0455', 'S': '\u0405',
            'k': '\u043A', 'K': '\u041A', 'H': '\u041D', 'T': '\u0422',
            'M': '\u041C', 'B': '\u0412', 'g': '\u0493', 'G': '\u0492',
            'h': '\u04BB', 'b': '\u0431', 'd': '\u0501', 'u': '\u04AF',
        }
        
        # ═══ Upside-down map (من text_unicoder) ═══
        self.UPSIDE_DOWN_MAP = {
            'a': 'ɐ', 'b': 'q', 'c': 'ɔ', 'd': 'p', 'e': 'ǝ',
            'f': 'ɟ', 'g': 'ᵷ', 'h': 'ɥ', 'i': 'ᴉ', 'j': 'ɾ',
            'k': 'ʞ', 'm': 'ɯ', 'n': 'u', 'r': 'ɹ', 't': 'ʇ',
            'v': 'ʌ', 'w': 'ʍ', 'y': 'ʎ', '.': '˙', ',': 'ʻ',
            '!': '¡', '?': '¿', '&': '⅋', 'A': '∀', 'C': 'Ɔ',
            'E': 'Ǝ', 'F': 'Ⅎ', 'G': '⅍', 'J': 'ſ', 'L': '⅂',
            'M': 'Ɯ', 'P': 'd', 'R': 'ᴚ', 'T': 'ꚱ', 'U': '∩',
            'V': 'Λ', 'W': 'M', 'Y': '⅄', '1': 'ↂ', '3': 'Ɛ',
        }
        
        # ═══ Greek phonemic map (من text_unicoder) ═══
        self.GREEK_MAP = {
            'a': 'α', 'A': 'Α', 'b': 'β', 'B': 'Β', 'g': 'γ', 'G': 'Γ',
            'd': 'δ', 'D': 'Δ', 'e': 'ε', 'E': 'Ε', 'z': 'ζ', 'Z': 'Ζ',
            'h': 'η', 'H': 'Η', 's': 'σ', 'S': 'Σ', 't': 'τ', 'T': 'Τ',
            'y': 'υ', 'Y': 'Υ', 'f': 'φ', 'F': 'Φ', 'c': 'χ', 'C': 'Χ',
            'w': 'ψ', 'W': 'Ψ', 'u': 'ω', 'U': 'Ω', 'i': 'ι', 'I': 'Ι',
            'k': 'κ', 'K': 'Κ', 'l': 'λ', 'L': 'Λ', 'm': 'μ', 'M': 'Μ',
            'n': 'ν', 'N': 'Ν', 'o': 'ο', 'O': 'Ο', 'p': 'π', 'P': 'Π',
            'r': 'ρ', 'R': 'Ρ', 'q': 'κ', 'Q': 'Κ', 'j': 'ι', 'J': 'Ι',
            'v': '∇', 'x': 'χ', 'X': 'Χ',
        }
        
        # ═══ Rune map (Elder Futhark من text_unicoder) ═══
        self.RUNE_MAP = {
            'a': 'ᚨ', 'A': 'ᚨ', 'b': 'ᛒ', 'B': 'ᛒ', 'c': 'ᚲ', 'C': 'ᚲ',
            'd': 'ᛞ', 'D': 'ᛞ', 'e': 'ᛖ', 'E': 'ᛖ', 'f': 'ᚠ', 'F': 'ᚠ',
            'g': 'ᚷ', 'G': 'ᚷ', 'h': 'ᚺ', 'H': 'ᚺ', 'i': 'ᛁ', 'I': 'ᛁ',
            'j': 'ᛃ', 'J': 'ᛃ', 'k': 'ᚲ', 'K': 'ᚲ', 'l': 'ᛚ', 'L': 'ᛚ',
            'm': 'ᛗ', 'M': 'ᛗ', 'n': 'ᚾ', 'N': 'ᚾ', 'o': 'ᛟ', 'O': 'ᛟ',
            'p': 'ᛈ', 'P': 'ᛈ', 'q': 'ᚲ', 'r': 'ᚱ', 'R': 'ᚱ',
            's': 'ᛊ', 'S': 'ᛊ', 't': 'ᛏ', 'T': 'ᛏ', 'u': 'ᚢ', 'U': 'ᚢ',
            'v': 'ᚹ', 'V': 'ᚹ', 'w': 'ᚹ', 'W': 'ᚹ', 'x': 'ᚲᛊ', 'X': 'ᚲᛊ',
            'y': 'ᛁ', 'Y': 'ᛁ', 'z': 'ᛉ', 'Z': 'ᛉ',
        }
        
        # ═══ Latin Extended-A/B (آمنة تماماً - تبدو لاتينية عادية) ═══
        # هذه الأحرف من نطاق Latin Extended ولا تراقبها أي بوت حماية
        ext_lower = 'āƀčḋēḟḡħīĵķĺṁņōṗɋŗşţūṽẁẋȳż'
        ext_upper = 'ĀɃČḊĒḞḠĦĪĴĶĹṀŅŌṖɊŖŞŢŪṼẀẊȲŻ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.LATIN_EXTENDED_MAP[c] = ext_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.LATIN_EXTENDED_MAP[c] = ext_upper[i]
        for i in range(10):
            self.LATIN_EXTENDED_MAP[str(i)] = chr(0xFF10 + i)
        
        # ═══ Enclosed Alphanumerics (U+2460) ═══
        enc_digits = '⓪①②③④⑤⑥⑦⑧⑨'
        enc_upper = 'ⒶⒷⒸⒹⒺⒻⒼⒽⒾⒿⓀⓁⓂⓃⓄⓅⓆⓇⓈⓉⓊⓋⓌⓍⓎⓏ'
        enc_lower = 'ⓐⓑⓒⓓⓔⓕⓖⓗⓘⓙⓚⓛⓜⓝⓞⓟⓠⓡⓢⓣⓤⓥⓦⓧⓨⓩ'
        for i in range(10):
            self.ENCLOSED_MAP[str(i)] = enc_digits[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.ENCLOSED_MAP[c] = enc_upper[i]
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.ENCLOSED_MAP[c] = enc_lower[i]
        
        # ═══ Medieval Latin (Latin Extended-D) - آمن ومتنوع ═══
        med_lower = 'ꜳƀꜵꜷꜹꜻꜽꜿꝁꝃꝅꝇꝉꝋꝍꝏꝑꝓꝕꝗꝙꝛꝝꝟꝡꝣ'
        med_upper = 'ꜲɃꜴꜶꜸꜺꜼꜾꝀꝂꝄꝆꝈꝊꝌꝎꝐꝒꝔꝖꝘꝚꝜꝞꝠꝢ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.MEDIEVAL_MAP[c] = med_lower[i] if i < len(med_lower) else c
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.MEDIEVAL_MAP[c] = med_upper[i] if i < len(med_upper) else c
        
        # ═══ Latin Extended-B/C/D Mixed (آمن تماماً - بناء برمجي) ═══
        ml_lower_codes = [0x2C7F, 0x0180, 0x0292, 0x0256, 0x0117, 0x0192, 0x0260, 0x0127, 0x026A, 0x0135, 0x0137, 0x013A, 0x1E3F, 0x0144, 0x01A1, 0x1E57, 0x02A0, 0x0159, 0x015F, 0x0163, 0x01B4, 0x1E7D, 0x1E8B, 0x028F, 0x1E91, 0x017C]
        ml_upper_codes = [0x2C7E, 0x0243, 0x0186, 0x018A, 0x0116, 0x0191, 0x0193, 0x0126, 0x0197, 0x0134, 0x0136, 0x0139, 0x1E3E, 0x0143, 0x01A0, 0x1E56, 0x02A0, 0x0158, 0x015E, 0x0162, 0x01B3, 0x1E7C, 0x1E8A, 0x028E, 0x1E90, 0x017B]
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.MEDIEVAL_LATIN_MAP[c] = chr(ml_lower_codes[i])
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.MEDIEVAL_LATIN_MAP[c] = chr(ml_upper_codes[i])
        
        # ═══ IPA Phonetic (مناطق آمنة بالكامل) ═══
        phon_lower = 'ɐʙɔɖɛƒɢɥɪʝʞʟɱɲɵɸʔɾʃʇʊvʍχʎʑ'
        phon_upper = 'ⱯƁƆƊƐƑƓĦƗɈĶⱠⱮƝØƤɊɌƧƮɄɅⱲӾɎƵ'
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.PHONETIC_MAP[c] = phon_lower[i]
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.PHONETIC_MAP[c] = phon_upper[i]
        
        # ═══ Regional Indicator Symbols (🇦🇧🇨...) ═══
        # كل حرف = حرفين Regional Indicator - تبدو كأحرف علم
        for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
            self.REGIONAL_MAP[c] = chr(0x1F1E6 + i) + chr(0x1F1E6 + (i + 5) % 26)
        for i, c in enumerate('abcdefghijklmnopqrstuvwxyz'):
            self.REGIONAL_MAP[c] = chr(0x1F1E6 + i) + chr(0x1F1E6 + (i + 5) % 26)
        
        # ═══ Arabic Smart Obfuscation Maps (NFD Decomposition) ═══
        # تحويل النماذج المركبة إلى مفككة - يبدو متطابقاً مرئياً لكن الكود مختلف
        # هذه التقنية أقوى من الأحرف غير المرئية لأنها تغير كود الحرف نفسه
        self.ARABIC_DECOMPOSE_MAP = {
            'أ': ('ا', '\u0654'),  # ALEF HAMZA ABOVE → ALEF + HAMZA ABOVE combining
            'إ': ('ا', '\u0655'),  # ALEF HAMZA BELOW → ALEF + HAMZA BELOW combining
            'آ': ('ا', '\u0653'),  # ALEF MADDA ABOVE → ALEF + MADDA ABOVE combining
            'ؤ': ('و', '\u0654'),  # WAW HAMZA → WAW + HAMZA ABOVE combining
            'ئ': ('ي', '\u0654'),  # YEH HAMZA → YEH + HAMZA ABOVE combining
        }
        
        # Arabic-Indic digits (تبدو نفس الأرقام لكن بكود مختلف)
        self.ARABIC_DIGIT_MAP = {
            '0': '\u0660', '1': '\u0661', '2': '\u0662', '3': '\u0663', '4': '\u0664',
            '5': '\u0665', '6': '\u0666', '7': '\u0667', '8': '\u0668', '9': '\u0669',
        }
        
        # Extended Arabic digits (أرقام أردية - آمنة ومختلفة)
        self.ARABIC_EXTENDED_DIGIT_MAP = {
            '0': '\u06F0', '1': '\u06F1', '2': '\u06F2', '3': '\u06F3', '4': '\u06F4',
            '5': '\u06F5', '6': '\u06F6', '7': '\u06F7', '8': '\u06F8', '9': '\u06F9',
        }
        
        # 🆕 Arabic Homoglyphs - بدائل مرئية متطابقة (أقوى تقنية عربية)
        self.ARABIC_HOMOGLYPHS = {
            'ا': ['أ', 'إ', 'آ', 'ٱ'],  # ألف بمختلف أشكالها
            'ه': ['ة', 'ھ'],              # هاء / تاء مربوطة
            'ي': ['ى', 'ئ'],              # ياء بمختلف أشكالها
            'و': ['ؤ'],                    # واو / واو بهمزة
            'ل': ['ﻻ', 'ﻼ'],              # لام ألف
            'ك': ['ک', 'ك'],              # كاف فارسية/عربية
            'ن': ['ں'],                    # نون غنية
            'ب': ['ٻ'],                    # باء بنقطة أسفل
        }
        
        # 🆕 Kashida positions - أحرف تقبل الكشيدة (Tatweel U+0640)
        # الكشيدة أقوى طبقة لأنها تبقى بعد كل أنواع التطبيع
        self.KASHIDA_ACCEPTING = 'بتثجحخدذرزسشصضطظعغفقكلمنهي'
        
        # 🆕 Variation Selectors (VS1-VS16: U+FE00-U+FE0F)
        # أحرف تجميع غير مرئية تبقى بعد التطبيع
        self.VARIATION_SELECTORS = [chr(0xFE00 + i) for i in range(16)]
        
        # 🆕 Arabic Presentation Forms-B (PFB)
        # تحويل الحرف العربي لكود مختلف بنفس الشكل المرئي
        self.ARABIC_PFB_MAP = {
            'ا': '\uFE8D', 'ب': '\uFE90', 'ت': '\uFE96', 'ث': '\uFE9A',
            'ج': '\uFE9E', 'ح': '\uFEA2', 'خ': '\uFEA6', 'د': '\uFEAA',
            'ذ': '\uFEAC', 'ر': '\uFEAE', 'ز': '\uFEB0', 'س': '\uFEB4',
            'ش': '\uFEB8', 'ص': '\uFEBC', 'ض': '\uFEC0', 'ط': '\uFEC4',
            'ظ': '\uFEC8', 'ع': '\uFECC', 'غ': '\uFED0', 'ف': '\uFED4',
            'ق': '\uFED8', 'ك': '\uFEDC', 'ل': '\uFEE0', 'م': '\uFEE4',
            'ن': '\uFEE8', 'ه': '\uFEEC', 'و': '\uFEF0', 'ي': '\uFEF2',
        }

    def _build_styles_list(self):
        """بناء قائمة كل الأنماط المتاحة (50+ نمط)"""
        self.STYLES = [
            ('bold', self.BOLD_MAP),
            ('italic', self.ITALIC_MAP),
            ('bold_italic', self.BOLD_ITALIC_MAP),
            ('monospace', self.MONOSPACE_MAP),
            ('script', self.SCRIPT_MAP),
            ('bold_script', self.BOLD_SCRIPT_MAP),
            ('fraktur', self.FRAKTUR_MAP),
            ('bold_fraktur', self.BOLD_FRAKTUR_MAP),
            ('double_struck', self.DOUBLE_STRUCK_MAP),
            ('sans', self.SANS_MAP),
            ('sans_bold', self.SANS_BOLD_MAP),
            ('bubbles', self.BUBBLES_MAP),
            ('bubble_black', self.BUBBLE_BLACK_MAP),
            ('parenthesis', self.PARENTHESIS_MAP),
            ('squared', self.SQUARED_MAP),
            ('superscript', self.SUPERSCRIPT_MAP),
            ('fullwidth', self.FULLWIDTH_MAP),
            ('russian', self.RUSSIAN_MAP),
            ('japanese', self.JAPANESE_MAP),
            ('arabic_style', self.ARABIC_STYLE_MAP),  # الآن آمنة - Latin Extended
            ('fairy', self.FAIRY_MAP),
            ('wizard', self.WIZARD_MAP),
            ('funky', self.FUNKY_MAP),
            ('acute', self.ACUTE_MAP),
            ('rock_dots', self.ROCK_DOTS_MAP),
            ('stroked', self.STROKED_MAP),
            ('small_caps', self.SMALL_CAPS_MAP),
            ('sans_italic', self.SANS_ITALIC_MAP),
            ('sans_bold_italic', self.SANS_BOLD_ITALIC_MAP),
            ('sans_mono', self.SANS_MONO_MAP),
            # ─── أنماط آمنة جديدة (لا تكتشفها بوتات الحماية) ───
            ('latin_extended', self.LATIN_EXTENDED_MAP),
            ('enclosed', self.ENCLOSED_MAP),
            ('medieval', self.MEDIEVAL_MAP),
            ('medieval_latin', self.MEDIEVAL_LATIN_MAP),
            ('phonetic', self.PHONETIC_MAP),
            ('regional', self.REGIONAL_MAP),
        ]
        # Special: -1 strikethrough, -2 underline, -3 inverted
        # -4 zalgo, -5 homoglyphs, -6 greek, -7 rune, -8 upside_down, -9 random_combo

    def _apply_map(self, text, char_map):
        result = []
        for c in text:
            result.append(char_map[c] if c in char_map else c)
        return ''.join(result)

    def _apply_map_preserve_digits(self, text, char_map):
        result = []
        for c in text:
            if c.isdigit():
                result.append(c)
            elif c in char_map:
                result.append(char_map[c])
            else:
                result.append(c)
        return ''.join(result)

    def _apply_arabic_smart_obfuscation(self, text, intensity=0.35):
        """تطبيق تشويش عربي خارق - 12 طبقة دفاعية متقدمة
        
        الطبقات (مرتبة من الأقوى للأخف):
        1. Arabic Homoglyphs - بدائل مرئية متطابقة (أقوى تقنية عربية 2026)
        2. كشيدة/Tatweel (U+0640) - تبقى بعد كل أنواع التطبيع NFKC/NFD
        3. PFB (Arabic Presentation Forms-B) - نفس الشكل، كود مختلف
        4. NFD Decomposition - تحويل المركب لمفكك
        5. Variation Selectors (VS1-VS16) - أحرف تجميع غير مرئية
        6. Tag Characters (U+E0000+) - ترميز مخفي كامل
        7. Arabic-Indic digits - أرقام بنفس الشكل
        8. أحرف غير مرئية استراتيجية
        9. مسافات بديلة متنوعة
        10. RTLO trick - تشويش اتجاه القراءة
        11. علامات RTL/ALM خفية
        12. حماية البداية والنهاية
        """
        if not text:
            return text
        
        # ═══ 1. Arabic Homoglyphs - أقوى طبقة عربية 🆕 ═══
        if get_setting('arabic_homoglyph_enabled', 'on') == 'on':
            result = list(text)
            for i, c in enumerate(result):
                if c in self.ARABIC_HOMOGLYPHS and random.random() < 0.25:
                    result[i] = random.choice(self.ARABIC_HOMOGLYPHS[c])
            text = ''.join(result)
        
        # ═══ 2. كشيدة/Tatweel - أقوى طبقة ثابتة (تبقى بعد NFKC!) 🆕 ═══
        if get_setting('kashida_enabled', 'on') == 'on':
            kashida_intensity = float(get_setting('kashida_intensity', '0.3'))
            result = list(text)
            insertions = []
            for i, c in enumerate(result):
                if c in self.KASHIDA_ACCEPTING and random.random() < kashida_intensity:
                    # إضافة 1-2 كشيدة (Tatweel U+0640)
                    num_kashida = 1 if random.random() < 0.7 else 2
                    insertions.append((i + 1, '\u0640' * num_kashida))
            for pos, chars in sorted(insertions, key=lambda x: x[0], reverse=True):
                result.insert(pos, chars)
            text = ''.join(result)
        
        # ═══ 3. PFB (Arabic Presentation Forms-B) 🆕 ═══
        result = list(text)
        for i, c in enumerate(result):
            if c in self.ARABIC_PFB_MAP and random.random() < 0.2:
                result[i] = self.ARABIC_PFB_MAP[c]
        text = ''.join(result)
        
        # ═══ 4. NFD Decomposition - يبدو متطابقاً لكن الكود مختلف ═══
        result = []
        for c in text:
            if c in self.ARABIC_DECOMPOSE_MAP and random.random() < intensity:
                base, combining = self.ARABIC_DECOMPOSE_MAP[c]
                result.append(base)
                result.append(combining)
            else:
                result.append(c)
        text = ''.join(result)
        
        # ═══ 5. Variation Selectors (VS1-VS16) 🆕 ═══
        if get_setting('variation_selectors_enabled', 'on') == 'on':
            result = list(text)
            insertions = []
            for i, c in enumerate(result):
                if '\u0600' <= c <= '\u06FF' and random.random() < 0.08:
                    insertions.append((i + 1, random.choice(self.VARIATION_SELECTORS)))
            for pos, char in sorted(insertions, key=lambda x: x[0], reverse=True):
                result.insert(pos, char)
            text = ''.join(result)
        
        # ═══ 6. Tag Characters (U+E0000+) - ترميز مخفي 🆕 ═══
        if get_setting('tag_characters_enabled', 'on') == 'on':
            # إضافة أحرف Tag غير مرئية في البداية
            tag_prefix = ''.join(chr(0xE0000 + ord(c)) for c in 'TG')
            tag_suffix = ''.join(chr(0xE0000 + ord(c)) for c in random.choice(['AB','CD','EF','GH']))
            text = tag_prefix + text + tag_suffix
        
        # ═══ 7. Arabic-Indic digits (أرقام مفردة فقط وليس أرقام هواتف) ═══
        result = list(text)
        prev_was_digit = False
        for i, c in enumerate(result):
            if c.isdigit() and c in self.ARABIC_DIGIT_MAP:
                if prev_was_digit:
                    prev_was_digit = True
                    continue
                if random.random() < 0.25:
                    digit_map = random.choice([self.ARABIC_DIGIT_MAP, self.ARABIC_EXTENDED_DIGIT_MAP])
                    result[i] = digit_map[c]
                prev_was_digit = True
            else:
                prev_was_digit = False
        text = ''.join(result)
        
        # ═══ 8. أحرف غير مرئية احترافية (متعددة الأنواع) ═══
        inv_chars = ['\u200B', '\u200C', '\u200D', '\uFEFF', '\u2060', '\u061C']
        
        # حرف غير مرئي في البداية
        text = random.choice(inv_chars[:4]) + text
        
        # أحرف غير مرئية بين الكلمات العربية
        words = text.split(' ')
        new_words = []
        for i, w in enumerate(words):
            new_words.append(w)
            if i < len(words) - 1 and random.random() < 0.2:
                new_words.append(random.choice(inv_chars[:4]))
        text = ' '.join(new_words)
        
        # أحرف غير مرئية بعد علامات الترقيم العربية
        arabic_punct = '،.؛:!؟-'
        result = list(text)
        insert_positions = []
        for i, c in enumerate(result):
            if c in arabic_punct and random.random() < 0.25:
                insert_positions.append((i + 1, random.choice(inv_chars[:4])))
        for pos, char in sorted(insert_positions, key=lambda x: x[0], reverse=True):
            result.insert(pos, char)
        text = ''.join(result)
        
        # ═══ 9. مسافات بديلة متنوعة ═══
        alt_spaces = ['\u00A0', '\u2009', '\u202F', '\u2007', '\u2006', '\u2005']
        result = list(text)
        for i, c in enumerate(result):
            if c == ' ' and random.random() < 0.3:
                result[i] = random.choice(alt_spaces)
        text = ''.join(result)
        
        # ═══ 10. RTLO trick - تشويش اتجاه القراءة 🆕 ═══
        if get_setting('rtlo_enabled', 'off') == 'on':
            words = text.split(' ')
            if len(words) > 3:
                new_words = []
                for i, w in enumerate(words):
                    new_words.append(w)
                    if i < len(words) - 1 and random.random() < 0.05:
                        new_words.append('\u202E')  # RTLO
                        new_words.append('\u202D')  # LTR override (استعادة)
                text = ' '.join(new_words)
        
        # ═══ 11. علامات RTL/ALM خفية ═══
        if random.random() < 0.2:
            text = text + '\u200F'  # RTL Mark
        if random.random() < 0.1:
            text = '\u061C' + text  # Arabic Letter Mark at start
        
        # ═══ 12. حماية البداية والنهاية ═══
        text = random.choice(inv_chars[:4]) + text + random.choice(inv_chars[:4])
        
        return text

    def _apply_strikethrough(self, text):
        result = []
        for c in text:
            if c.isalpha():
                result.append(c + '\u0336')
            else:
                result.append(c)
        return ''.join(result)

    def _apply_underline(self, text):
        result = []
        for c in text:
            if c.isalpha():
                result.append(c + '\u0332')
            else:
                result.append(c)
        return ''.join(result)

    def _apply_zalgo(self, text, intensity=3):
        combining_above = list(range(0x0300, 0x0315))
        combining_below = list(range(0x0316, 0x0333))
        all_combining = combining_above + combining_below
        result = []
        for c in text:
            result.append(c)
            if c.isalpha() or c.isdigit():
                num_marks = random.randint(1, intensity)
                for _ in range(num_marks):
                    result.append(chr(random.choice(all_combining)))
        return ''.join(result)

    def _apply_inverted(self, text):
        return self._apply_map(text, self.INVERTED_MAP)

    def _apply_upside_down(self, text):
        result = []
        for c in reversed(text):
            result.append(self.UPSIDE_DOWN_MAP.get(c, c))
        return ''.join(result)

    def _apply_greek(self, text):
        return self._apply_map(text, self.GREEK_MAP)

    def _apply_rune(self, text):
        return self._apply_map(text, self.RUNE_MAP)

    def _apply_homoglyphs(self, text, intensity=0.35):
        result = []
        for c in text:
            if c in self.HOMOGLYPH_MAP and random.random() < intensity:
                result.append(self.HOMOGLYPH_MAP[c])
            else:
                result.append(c)
        return ''.join(result)

    def _apply_random_combo(self, text):
        available = list(range(len(self.STYLES)))
        num_styles = random.randint(2, 3)
        chosen = random.sample(available, min(num_styles, len(available)))
        result = text
        for idx in chosen:
            _, char_map = self.STYLES[idx]
            chars = list(result)
            for i, c in enumerate(chars):
                if c in char_map and random.random() < 0.5:
                    chars[i] = char_map[c]
            result = ''.join(chars)
        return result

    def _escape_html(self, text):
        if not text:
            return text
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        return text

    def _obfuscate_display_text(self, text, style_idx):
        """تشويش نص العرض للروابط - خفيف للحفاظ على المقروئية مع تشويش احترافي"""
        if not text or len(text) < 2:
            return text
        # أحرف غير مرئية احترافية في البداية
        inv_chars = ['\u200B', '\u200C', '\u200D', '\uFEFF', '\u2060', '\u061C']
        result = random.choice(inv_chars[:4]) + text
        if random.random() < 0.3:
            result = random.choice(inv_chars[:4]) + result
        # مسافات بديلة متنوعة
        alt_spaces = ['\u00A0', '\u2009', '\u202F', '\u2007', '\u2006']
        chars = list(result)
        for i, c in enumerate(chars):
            if c == ' ' and random.random() < 0.3:
                chars[i] = random.choice(alt_spaces)
        result = ''.join(chars)
        # NFD decomposition خفيف للعربية (أحرف مركبة → مفككة)
        arabic_decompose = {
            'أ': ('ا', '\u0654'), 'إ': ('ا', '\u0655'),
            'آ': ('ا', '\u0653'), 'ؤ': ('و', '\u0654'),
            'ئ': ('ي', '\u0654'),
        }
        new_chars = []
        for c in result:
            if c in arabic_decompose and random.random() < 0.15:
                base, combining = arabic_decompose[c]
                new_chars.append(base)
                new_chars.append(combining)
            else:
                new_chars.append(c)
        result = ''.join(new_chars)
        # علامة RTL أو ALM خفية
        if random.random() < 0.2:
            result = result + random.choice(['\u200F', '\u061C'])
        return result

    def _create_url_display(self, url, style_idx):
        tme_displays = [
            'تابع القناة', 'انضم لنا', 'القناة هنا', 'زورنا',
            'ادخل القناة', 'اشترك معنا', 'تفضل بالدخول', 'الرابط',
            'من هنا', 'اضغط', 'تابعنا', 'قناتنا',
            'انضم الآن', 'هنا', 'ادخل هنا', 'شاهد',
            'تفضل', 'تابع التحديثات', 'آخر الأخبار هنا', 'صحبتنا',
            'محتوى مميز', 'تواصل معنا', 'تعرف علينا', 'انضمام',
            'القناة الرسمية', 'متابعة', 'دخول', 'رابط القناة',
        ]
        general_displays = [
            'اضغط هنا', 'الرابط', 'من هنا', 'تفضل',
            'شاهد', 'تابع', 'ادخل', 'هنا',
            'تفاصيل أكثر', 'المزيد', 'زورنا', 'اضغط',
            'معلومات إضافية', 'تفقد الرابط', 'انتقل', 'الموقع',
        ]
        if 't.me/' in url:
            return random.choice(tme_displays)
        return random.choice(general_displays)

    def _create_mention_display(self, mention, style_idx):
        displays = ['اضغط هنا', 'الملف الشخصي', 'هنا', 'تفضل', 'تابعنا', 'الرابط', 'من هنا', 'تعرف علينا', 'تواصل', 'ادخل', 'الصفحة', 'اضغط']
        return random.choice(displays)

    def _apply_style_to_text(self, text, style_idx):
        """نظام تشويش ذكي محسّن - يحافظ على المقروئية العربية مع تشويش البوتات
        
        الاستراتيجية الجديدة:
        1. النص العربي: تشويش ذكي (NFD + أرقام عربية + أحرف غير مرئية + مسافات بديلة)
           - تحويل NFC→NFD يغير الكود بدون تغيير الشكل المرئي
           - أرقام عربية-هندية بدل اللاتينية
           - أحرف غير مرئية احترافية متعددة الأنواع
        2. الأحرف اللاتينية: تحويل لنمط Unicode مختلف
        3. الأرقام: تحويل لأرقام Unicode مختلفة
        4. الروابط والمعرفات: تُعالج بشكل منفصل في obfuscate()
        """
        if not text:
            return text

        # ═══ تحليل النص: هل هو عربي بالأساس؟ ═══
        arabic_chars = sum(1 for c in text if '\u0600' <= c <= '\u06FF' or '\u0750' <= c <= '\u077F' or '\uFB50' <= c <= '\uFDFF' or '\uFE70' <= c <= '\uFEFF')
        latin_chars = sum(1 for c in text if ('a' <= c <= 'z') or ('A' <= c <= 'Z'))
        total_alpha = arabic_chars + latin_chars
        is_mostly_arabic = total_alpha > 0 and arabic_chars > latin_chars
        
        # ═══ الطبقة 1: تحويل ذكي حسب نوع النص ═══
        if is_mostly_arabic:
            # نص عربي: تشويش ذكي يحافظ على المقروئية تماماً
            transformed = text
            
            # تحويل الأحرف اللاتينية الموجودة في النص العربي
            if latin_chars > 0 and style_idx >= 0:
                _, char_map = self.STYLES[style_idx]
                result = []
                for c in transformed:
                    if c in char_map:
                        result.append(char_map[c])
                    else:
                        result.append(c)
                transformed = ''.join(result)
            
            # تطبيق التشويش العربي الذكي (NFD + أرقام + أحرف غير مرئية)
            transformed = self._apply_arabic_smart_obfuscation(transformed, intensity=0.35)
            
            return transformed
        else:
            # نص لاتيني: تحويل كامل بالنمط المختار
            if style_idx >= 0:
                _, char_map = self.STYLES[style_idx]
                transformed = self._apply_map_preserve_digits(text, char_map)
            elif style_idx == -1:
                transformed = self._apply_strikethrough(text)
            elif style_idx == -2:
                transformed = self._apply_underline(text)
            elif style_idx == -3:
                transformed = self._apply_inverted(text)
            elif style_idx == -4:
                transformed = self._apply_zalgo(text, intensity=2)
            elif style_idx == -5:
                transformed = self._apply_homoglyphs(text, intensity=0.5)
            elif style_idx == -6:
                transformed = self._apply_greek(text)
            elif style_idx == -7:
                transformed = self._apply_rune(text)
            elif style_idx == -8:
                transformed = self._apply_upside_down(text)
            elif style_idx == -9:
                transformed = self._apply_random_combo(text)
            else:
                transformed = text

        # ═══ الطبقة 2: Homoglyphs خفيفة على اللاتينية فقط ═══
        if style_idx not in (-5, -6, -7) and latin_chars > 0:
            transformed = self._apply_homoglyphs_latin_only(transformed, intensity=0.2)

        # ═══ الطبقة 3: أحرف غير مرئية احترافية ═══
        inv_chars = ['\u200B', '\u200C', '\u200D', '\uFEFF', '\u2060', '\u061C']
        
        # حرف غير مرئي في البداية
        transformed = random.choice(inv_chars[:4]) + transformed
        
        # أحرف غير مرئية بين الكلمات
        if len(transformed) > 10:
            words = transformed.split(' ')
            new_words = []
            for i, w in enumerate(words):
                new_words.append(w)
                if i < len(words) - 1 and random.random() < 0.15:
                    new_words.append(random.choice(inv_chars[:4]))
            transformed = ' '.join(new_words)

        # ═══ الطبقة 4: مسافات بديلة + تحويل أرقام (خفيف) ═══
        alt_spaces = ['\u00A0', '\u2009', '\u202F', '\u2007']
        safe_digit_maps = [
            self.DIGIT_SANS_MAP, self.DIGIT_SANS_BOLD_MAP,
            self.DIGIT_MONO_MAP, self.DIGIT_FULLWIDTH_MAP,
        ]
        chosen_digit_map = random.choice([m for m in safe_digit_maps if m])
        result_list = list(transformed)
        prev_was_digit = False
        for i, c in enumerate(result_list):
            if c == ' ' and random.random() < 0.2:
                result_list[i] = random.choice(alt_spaces)
            elif c.isdigit() and c in chosen_digit_map:
                if prev_was_digit:
                    prev_was_digit = True
                    continue
                if random.random() < 0.3:
                    result_list[i] = chosen_digit_map[c]
                prev_was_digit = True
            else:
                prev_was_digit = False
        transformed = ''.join(result_list)

        # ═══ الطبقة 5: أحرف غير مرئية بعد علامات الترقيم ═══
        if len(transformed) > 5:
            punctuation = '،.؛:!؟-.'
            result_list = list(transformed)
            insert_positions = []
            for i, c in enumerate(result_list):
                if c in punctuation and random.random() < 0.2:
                    insert_positions.append((i + 1, random.choice(inv_chars[:4])))
            for pos, char in sorted(insert_positions, key=lambda x: x[0], reverse=True):
                result_list.insert(pos, char)
            transformed = ''.join(result_list)

        # ═══ الطبقة 6: علامة RTL + حرف غير مرئي في النهاية ═══
        if random.random() < 0.15:
            transformed = transformed + '\u200F'
        if random.random() < 0.1:
            transformed = '\u061C' + transformed
        transformed = transformed + random.choice(inv_chars[:4])

        return transformed
    
    def _apply_homoglyphs_latin_only(self, text, intensity=0.2):
        """تطبيق homoglyphs على الأحرف اللاتينية فقط - لا يمس العربية"""
        result = []
        for c in text:
            if ('a' <= c <= 'z') or ('A' <= c <= 'Z'):
                if c in self.HOMOGLYPH_MAP and random.random() < intensity:
                    result.append(self.HOMOGLYPH_MAP[c])
                else:
                    result.append(c)
            else:
                result.append(c)
        return ''.join(result)

    def _get_random_style(self):
        available = list(range(len(self.STYLES)))
        if self._last_style in available and len(available) > 1:
            available.remove(self._last_style)
        available.extend([-1, -2, -3, -4, -5, -6, -7, -8, -9])
        chosen = random.choice(available)
        self._last_style = chosen
        return chosen

    def _extract_protected_segments(self, text):
        protected = []
        for match in re.finditer(r'https?://\S+', text):
            url = match.group().rstrip('\u200B\u200C\u200D\uFEFF\u2060\u2061\u2062\u2063\u00A0\u2009\u202F')
            end_pos = match.start() + len(url)
            protected.append((match.start(), end_pos, url, 'url'))
        for match in re.finditer(r'(?<![a-zA-Z0-9/:.])t\.me/[a-zA-Z0-9_]+', text):
            overlaps = any(match.start() >= p[0] and match.start() < p[1] for p in protected)
            if not overlaps:
                full_url = 'https://' + match.group()
                protected.append((match.start(), match.end(), full_url, 'url'))
        for match in re.finditer(r'@[a-zA-Z0-9_]{3,}', text):
            overlaps = any(match.start() >= p[0] and match.start() < p[1] for p in protected)
            if not overlaps:
                protected.append((match.start(), match.end(), match.group(), 'mention'))
        protected.sort(key=lambda x: x[0])
        clean = []
        for seg in protected:
            if not clean:
                clean.append(seg)
            elif seg[0] >= clean[-1][1]:
                clean.append(seg)
        return clean

    def obfuscate(self, text):
        """التحويل الرئيسي - 45+ نمط + 12 طبقة تشويش"""
        if not text or len(text) < 2:
            return text, False

        all_protected = self._extract_protected_segments(text)
        has_links = any(seg_type in ('url', 'mention') for _, _, _, seg_type in all_protected)

        segments = []
        last_end = 0
        for start, end, original, seg_type in all_protected:
            if start > last_end:
                segments.append(('text', text[last_end:start]))
            segments.append((seg_type, original))
            last_end = end
        if last_end < len(text):
            segments.append(('text', text[last_end:]))

        style_idx = self._get_random_style()
        result_parts = []

        for seg_type, seg_text in segments:
            if seg_type == 'url':
                display = self._create_url_display(seg_text, style_idx)
                display = self._obfuscate_display_text(display, style_idx)
                display = self._escape_html(display)
                result_parts.append(f'<a href="{seg_text}">{display}</a>')
            elif seg_type == 'mention':
                display = self._create_mention_display(seg_text, style_idx)
                display = self._obfuscate_display_text(display, style_idx)
                display = self._escape_html(display)
                username = seg_text[1:]
                result_parts.append(f'<a href="tg://resolve?domain={username}">{display}</a>')
            else:
                transformed = self._apply_style_to_text(seg_text, style_idx)
                transformed = self._escape_html(transformed)
                result_parts.append(transformed)

        final_text = ''.join(result_parts)
        # أحرف غير مرئية احترافية متعددة الأنواع في البداية
        inv_chars = ['\u200B', '\u200C', '\u200D', '\uFEFF', '\u2060', '\u061C']
        final_text = random.choice(inv_chars[:4]) + final_text
        if random.random() < 0.3:
            final_text = random.choice(inv_chars[:4]) + final_text

        return final_text, has_links

    def get_style_name(self, idx=None):
        special_names = {
            -1: 'strikethrough', -2: 'underline', -3: 'inverted',
            -4: 'zalgo', -5: 'homoglyphs', -6: 'greek',
            -7: 'rune', -8: 'upside_down', -9: 'random_combo',
        }
        if idx is None:
            idx = self._last_style
        if idx >= 0 and idx < len(self.STYLES):
            return self.STYLES[idx][0]
        return special_names.get(idx, 'unknown')


yaytext_obfuscator = YayTextMesslettersObfuscator()



# ═══════════════════════════════════════════════
#  نظام التشفير والتكويد المتقدم 🔐✨
# ═══════════════════════════════════════════════
class AdvancedMessageEncoder:
    """
    نظام تشفير وتكويد رسائل متعدد الطبقات
    يطبق عدة تقنيات في سلسلة لتعظيم الحماية من بوتات الحماية:
    
    الطبقة 1: تحويل النص لأنماط Unicode (YayText/Messletters)
    الطبقة 2: إخفاء الروابط في كيانات TextUrl
    الطبقة 3: أحرف غير مرئية استراتيجية
    الطبقة 4: مسافات بديلة عشوائية
    الطبقة 5: حروف متشابهة (Homoglyphs) سيريلية/يونانية
    الطبقة 6: إخفاء نمطي بالتشويش العكسي
    الطبقة 7: علامات RTL خفية لتغيير ترتيب القراءة
    """
    
    # أحرف غير مرئية احترافية متنوعة (متعددة الأنواع)
    INVISIBLE_CHARS = [
        '\u200B',   # Zero-Width Space
        '\u200C',   # Zero-Width Non-Joiner
        '\u200D',   # Zero-Width Joiner
        '\uFEFF',   # BOM / Zero-Width No-Break Space
        '\u2060',   # Word Joiner
        '\u2061',   # Function Application
        '\u2062',   # Invisible Times
        '\u2063',   # Invisible Separator
        '\u2064',   # Invisible Plus
        '\u061C',   # Arabic Letter Mark (invisible)
    ]
    
    # مسافات بديلة من مختلف نطاقات Unicode
    ALT_SPACES = [
        '\u00A0',   # No-Break Space
        '\u2009',   # Thin Space
        '\u202F',   # Narrow No-Break Space
        '\u2008',   # Punctuation Space
        '\u2007',   # Figure Space
        '\u2006',   # Six-Per-Em Space
        '\u2005',   # Four-Per-Em Space
        '\u2004',   # Three-Per-Em Space
    ]
    
    # حروف سيريلية/يونانية متشابهة مع اللاتينية (Homoglyphs)
    ADVANCED_HOMOGLYPHS = {
        'a': '\u0430', 'A': '\u0410',  # Cyrillic a/A
        'c': '\u0441', 'C': '\u0421',  # Cyrillic es/Es
        'e': '\u0435', 'E': '\u0415',  # Cyrillic ye/Ye
        'o': '\u043E', 'O': '\u041E',  # Cyrillic o/O
        'p': '\u0440', 'P': '\u0420',  # Cyrillic er/Er
        'x': '\u0445', 'X': '\u0425',  # Cyrillic ha/Ha
        'y': '\u0443', 'Y': '\u0423',  # Cyrillic u/U
        'i': '\u0456', 'I': '\u0406',  # Cyrillic byelorussian
        'j': '\u0458', 'J': '\u0408',  # Cyrillic je/Je
        's': '\u0455', 'S': '\u0405',  # Cyrillic dze/Dze
        'k': '\u043A', 'K': '\u041A',  # Cyrillic ka/Ka
        'H': '\u041D',                  # Cyrillic En
        'T': '\u0422',                  # Cyrillic Te
        'M': '\u041C',                  # Cyrillic Em
        'B': '\u0412',                  # Cyrillic Ve
        'g': '\u0493', 'G': '\u0492',  # Cyrillic Ghe with stroke
        'h': '\u04BB',                  # Cyrillic Shha
        'b': '\u0431', 'B': '\u0412',  # Cyrillic be/Ve
        'd': '\u0501',                  # Cyrillic Komi De
        'u': '\u04AF',                  # Cyrillic straight u
    }
    
    def __init__(self):
        self._message_hash_cache = deque(maxlen=1000)
    
    def _is_protected_zone(self, pos, protected_zones):
        """التحقق مما إذا كان الموقع داخل منطقة محمية (رابط/معرف)"""
        return any(start <= pos < end for start, end in protected_zones)
    
    def _extract_protected_zones(self, text):
        """استخراج مناطق الروابط والمعرفات لحمايتها"""
        zones = []
        for match in re.finditer(r'https?://\S+', text):
            zones.append((match.start(), match.end()))
        for match in re.finditer(r'@[a-zA-Z0-9_]{3,}', text):
            overlaps = any(match.start() >= s and match.start() < e for s, e in zones)
            if not overlaps:
                zones.append((match.start(), match.end()))
        return zones
    
    def apply_strategic_invisibles(self, text, intensity=0.2):
        """
        الطبقة 3: إضافة أحرف غير مرئية استراتيجياً
        - بين الكلمات (مسافة + حرف غير مرئي)
        - في بداية ونهاية النص
        - قبل وبعد علامات الترقيم
        - لا يضاف داخل الروابط/المعرفات
        """
        if not text or len(text) < 3:
            return text
        
        protected = self._extract_protected_zones(text)
        result = list(text)
        insert_positions = []
        
        # أحرف غير مرئية بعد المسافات (بين الكلمات)
        space_positions = [i for i, c in enumerate(result) if c == ' ' and not self._is_protected_zone(i, protected)]
        for pos in space_positions:
            if random.random() < intensity:
                insert_positions.append((pos + 1, random.choice(self.INVISIBLE_CHARS)))
        
        # أحرف غير مرئية قبل علامات الترقيم العربية
        punctuation = '،.؛:!؟-'
        for i, c in enumerate(result):
            if c in punctuation and not self._is_protected_zone(i, protected):
                if random.random() < intensity * 0.5:
                    insert_positions.append((i, random.choice(['\u200B', '\u200C'])))
        
        # أحرف غير مرئية بعد الأقواس
        bracket_chars = '()[]{}'
        for i, c in enumerate(result):
            if c in bracket_chars and not self._is_protected_zone(i, protected):
                if random.random() < intensity * 0.3:
                    insert_positions.append((i + 1, random.choice(['\u200D', '\u2060'])))
        
        # تطبيق الإضافات بترتيب عكسي للحفاظ على المواقع
        for pos, char in sorted(insert_positions, key=lambda x: x[0], reverse=True):
            result.insert(pos, char)
        
        return ''.join(result)
    
    def apply_alternate_spaces(self, text, intensity=0.35):
        """
        الطبقة 4: استبدال المسافات العادية بمسافات بديلة من Unicode
        المسافات البديلة تبدو متطابقة للمستخدم لكنها مختلفة للآلات
        """
        if not text:
            return text
        
        protected = self._extract_protected_zones(text)
        result = list(text)
        
        space_positions = [i for i, c in enumerate(result) if c == ' ' and not self._is_protected_zone(i, protected)]
        for pos in space_positions:
            if random.random() < intensity:
                result[pos] = random.choice(self.ALT_SPACES)
        
        return ''.join(result)
    
    def apply_homoglyphs(self, text, intensity=0.15):
        """
        الطبقة 5: استبدال أحرف لاتينية بنظيراتها السيريلية/يونانية
        تبدو متطابقة تماماً للعين لكنها مختلفة في الترميز
        يصعب على بوتات الحماية اكتشاف النص بعد هذا التحويل
        """
        if not text:
            return text
        
        protected = self._extract_protected_zones(text)
        result = list(text)
        
        for i, c in enumerate(result):
            if c in self.ADVANCED_HOMOGLYPHS and not self._is_protected_zone(i, protected):
                if random.random() < intensity:
                    result[i] = self.ADVANCED_HOMOGLYPHS[c]
        
        return ''.join(result)
    
    def apply_pattern_disruption(self, text):
        """
        الطبقة 6: تشويش النمط - إضافة أحرف غير مرئية احترافية لتغيير بصمة النص
        يمنع بوتات الحماية من مطابقة الأنماط المتكررة
        يستخدم أنواعاً متعددة من الأحرف غير المرئية لتعظيم التغيير
        """
        if not text or len(text) < 10:
            return text
        
        protected = self._extract_protected_zones(text)
        result = list(text)
        
        # إضافة 1-3 أحرف غير مرئية في بداية النص
        prefix = random.choice(self.INVISIBLE_CHARS)
        if random.random() < 0.4:
            prefix += random.choice(self.INVISIBLE_CHARS)
        if random.random() < 0.15:
            prefix += random.choice(self.INVISIBLE_CHARS)
        
        # إضافة علامة Arabic Letter Mark أحياناً في البداية
        if random.random() < 0.15:
            prefix = '\u061C' + prefix
        
        # إضافة أحرف غير مرئية بين الجمل (بعد النقاط وعلامات الترقيم)
        for i, c in enumerate(result):
            if c in '.!؟\n،؛' and not self._is_protected_zone(i, protected):
                if random.random() < 0.4:
                    result.insert(i + 1, random.choice(self.INVISIBLE_CHARS[:6]))
        
        # إضافة علامة RTL أو ALM خفية أحياناً
        if random.random() < 0.25:
            result.append(random.choice(['\u200F', '\u061C']))
        
        return prefix + ''.join(result)
    
    def apply_unicode_normalization_trick(self, text, intensity=0.15):
        """
        الطبقة 7: تحويلات Unicode عربية ذكية (بدون أحرف فارسية!)
        - NFD Decomposition: تحويل الأحرف المركبة لمفككة (نفس الشكل، كود مختلف)
        - تحويلات عربية آمنة لا تكتشفها بوتات الحماية
        """
        if not text:
            return text
        
        protected = self._extract_protected_zones(text)
        result = list(text)
        new_result = []
        
        # NFD Decomposition - آمن تماماً ويبدو متطابقاً مرئياً
        arabic_decompose = {
            'أ': ('\u0627', '\u0654'),  # ALEF HAMZA ABOVE → ALEF + combining HAMZA ABOVE
            'إ': ('\u0627', '\u0655'),  # ALEF HAMZA BELOW → ALEF + combining HAMZA BELOW
            'آ': ('\u0627', '\u0653'),  # ALEF MADDA ABOVE → ALEF + combining MADDA ABOVE
            'ؤ': ('\u0648', '\u0654'),  # WAW HAMZA → WAW + combining HAMZA ABOVE
            'ئ': ('\u064A', '\u0654'),  # YEH HAMZA → YEH + combining HAMZA ABOVE
        }
        
        i = 0
        while i < len(result):
            c = result[i]
            if c in arabic_decompose and not self._is_protected_zone(i, protected):
                if random.random() < intensity:
                    base, combining = arabic_decompose[c]
                    new_result.append(base)
                    new_result.append(combining)
                else:
                    new_result.append(c)
            else:
                new_result.append(c)
            i += 1
        
        return ''.join(new_result)
    
    def encode_message(self, text, group_id=None):
        """
        تطبيق كل طبقات التشفير والتكويد على الرسالة
        يُرجع: (النص المشفر, use_html) حيث use_html يحدد استخدام parse_mode='html'
        
        الطبقات محسّنة للحفاظ على مقروئية النص العربي:
        - الطبقة 1+2: تحويل YayText/Messletters (يتضمن NFD عربي ذكي)
        - الطبقة 3: أحرف غير مرئية احترافية (متعددة الأنواع)
        - الطبقة 4: مسافات بديلة متنوعة
        - الطبقة 5: Homoglyphs (لاتينية فقط)
        - الطبقة 6: تشويش النمط
        - الطبقة 7: تحويلات NFD عربية ذكية (بدون فارسية!)
        """
        if not text or len(text) < 2:
            return text, False
        
        # تطبيق YayText/Messletters (الطبقة 1+2)
        # يتضمن الآن تشويش عربي ذكي (NFD decomposition + أرقام عربية)
        obfuscated_text, use_html = yaytext_obfuscator.obfuscate(text)
        
        # الطبقة 3: أحرف غير مرئية احترافية (كثافة أعلى)
        obfuscated_text = self.apply_strategic_invisibles(obfuscated_text, intensity=0.2)
        
        # الطبقة 4: مسافات بديلة متنوعة
        obfuscated_text = self.apply_alternate_spaces(obfuscated_text, intensity=0.35)
        
        # الطبقة 5: Homoglyphs (لاتينية فقط - لا يمس العربية)
        obfuscated_text = self.apply_homoglyphs(obfuscated_text, intensity=0.12)
        
        # الطبقة 6: تشويش النمط
        obfuscated_text = self.apply_pattern_disruption(obfuscated_text)
        
        # الطبقة 7: تحويلات NFD عربية ذكية (بدون أحرف فارسية!)
        obfuscated_text = self.apply_unicode_normalization_trick(obfuscated_text, intensity=0.15)
        
        return obfuscated_text, use_html
    
    def _recalculate_entity_offsets(self, original_text, obfuscated_text, entities):
        """
        إعادة حساب مواقع الكيانات بعد إضافة الأحرف غير المرئية
        هذا مهم لأن الطبقات 3-7 تضيف أحرفاً تغير المواقع
        """
        # بما أننا أضفنا أحرف غير مرئية فقط (لا نحذف أو نستبدل أحرفاً مرئية)،
        # يمكننا تقريباً حساب الإزاحة بنسبة التمدد
        if not entities:
            return entities
        
        # حساب نسبة التمدد
        original_len = len(original_text.encode('utf-16-le')) // 2
        obfuscated_len = len(obfuscated_text.encode('utf-16-le')) // 2
        
        if original_len == 0:
            return entities
        
        stretch_ratio = obfuscated_len / original_len
        
        # إعادة حساب المواقع بالتناسب
        for entity in entities:
            # تقريب الموقع الجديد بنسبة التمدد
            entity.offset = int(entity.offset * stretch_ratio)
            # الطول يبقى تقريبياً نفسه لأن النص داخل الكيان لم يتغير كثيراً
        
        return entities


# إنشاء مثيل عام لنظام التشفير المتقدم
advanced_encoder = AdvancedMessageEncoder()


# ═══════════════════════════════════════════════════════════════
#  💎 نظام التشفير الخارق - Super Encryption 2026 💎
#  أقوى طبقة تشفير: يكسر كشف بوتات الحماية بالكامل
#  الآلية: حرف + كشيدة + فاصل + كشيدة + حرف
#  النتيجة: نص مقروء بشرياً لكن مستحيل كشفه آلياً
# ═══════════════════════════════════════════════════════════════
class SuperEncryption:
    """
    💎 التشفير الخارق - أقوى نظام تشفير ضد بوتات الحماية
    
    الآلية المستوحاة من تقنيات التشفير المتقدمة:
    كل حرف عربي يُحاط بنمط: حرف + كشيدة(ـ) + فاصل + كشيدة(ـ) + حرف تالي
    
    مثال: "سلام" ← "سـ...ـلـ...ـاـ...ـم"
    
    الفواصل المتاحة:
    - نقاط: ... (ثلاث نقاط)
    - شرطات: ─ (خط أفقي)
    - نجوم: ✦ (نجمة صغيرة)
    - معين: ◆ (معين)
    - دائرة: ● (دائرة)
    - زخرفة: ⟡ (زخرفة)
    
    لماذا يعمل:
    1. بوتات الحماية تبحث عن كلمات كاملة ← الكلمات مكسورة بالفواصل
    2. Regex لا يطابق كلمة مفرقة بأحرف ← الكشيدة والفاصل يكسران النمط
    3. البشر يقرؤون الحروف المتصلة بالكشيدة ← مقروء تماماً
    4. كل رسالة تختلف بالفاصل العشوائي ← لا نمط متكرر
    """
    
    # الفواصل المتاحة (يتم اختيار واحد عشوائياً لكل رسالة)
    SEPARATORS = [
        '...',    # نقاط
        '·',      # نقطة وسط
        '─',      # خط أفقي
        '✦',      # نجمة صغيرة
        '◆',      # معين
        '●',      # دائرة
        '⟡',      # زخرفة
        '⋆',      # نجمة مفتوحة
        '᠎',      # مانجو (حرف منغولي خفي)
        '⁞',      # أربعة خطوط عمودية
        '⸱',      # نقطة كلمة
        '•',      # نقطة سوداء
    ]
    
    # الأحرف العربية التي تقبل الكشيدة (Tatweel)
    KASHIDA_ACCEPTING = set('بتثجحخدذرزسشصضطظعغفقكلمنهي')
    
    # الأحرف العربية التي لا تتصل بما بعدها (لا نضيف كشيدة بعدها)
    # لكننا نضيف الفاصل بعد كل حرف بغض النظر
    
    # الروابط والمعرفات محمية
    URL_PATTERN = re.compile(r'https?://\S+')
    MENTION_PATTERN = re.compile(r'@[a-zA-Z0-9_]{3,}')
    PHONE_PATTERN = re.compile(r'\+?\d[\d\s\-]{7,}')
    
    def _extract_protected_zones(self, text):
        """استخراج مناطق محمية (روابط، معرفات، أرقام هواتف)"""
        zones = []
        for match in self.URL_PATTERN.finditer(text):
            zones.append((match.start(), match.end()))
        for match in self.MENTION_PATTERN.finditer(text):
            if not any(match.start() >= s and match.start() < e for s, e in zones):
                zones.append((match.start(), match.end()))
        for match in self.PHONE_PATTERN.finditer(text):
            if not any(match.start() >= s and match.start() < e for s, e in zones):
                zones.append((match.start(), match.end()))
        return zones
    
    def _is_arabic_letter(self, char):
        """التحقق من أن الحرف عربي"""
        return '\u0600' <= char <= '\u06FF' or '\u0750' <= char <= '\u077F' or '\u08A0' <= char <= '\u08FF' or '\uFB50' <= char <= '\uFDFF' or '\uFE70' <= char <= '\uFEFF'
    
    def _is_ignored_char(self, char):
        """أحرف لا نعالجها (مسافات، علامات ترقيم، تشكيل، أرقام)"""
        if char.isspace():
            return True
        if char in '،.؛:!؟()-[]{}«»""\n\r\t':
            return True
        if '\u064B' <= char <= '\u065F':  # تشكيل عربي
            return True
        if char.isdigit():
            return True
        if char in self.KASHIDA_ACCEPTING:
            return False
        if self._is_arabic_letter(char):
            return False
        return True  # أحرف لاتينية وأخرى
    
    def super_encrypt(self, text, intensity=1.0):
        """
        تطبيق التشفير الخارق على النص
        
        النتيجة: نص عربي مقروء بشرياً لكنه مكسور آلياً
        كل حرف عربي يُفصل عن الذي يليه بـ: كشيدة + فاصل + كشيدة
        
        intensity: كثافة التشفير (1.0 = كل الحروف، 0.5 = نصفها)
        """
        if not text or len(text) < 2:
            return text
        
        protected = self._extract_protected_zones(text)
        
        def _is_protected(pos):
            return any(pos >= s and pos < e for s, e in protected)
        
        # اختيار فاصل عشوائي لهذه الرسالة
        separator = random.choice(self.SEPARATORS)
        
        result = []
        i = 0
        while i < len(text):
            c = text[i]
            
            # حماية الروابط والمعرفات
            if _is_protected(i):
                result.append(c)
                i += 1
                continue
            
            # الأحرف التي لا نعالجها
            if self._is_ignored_char(c):
                result.append(c)
                i += 1
                continue
            
            # الحرف العربي - إضافته
            result.append(c)
            
            # هل نضيف الفاصل بعد هذا الحرف؟
            if random.random() <= intensity:
                # البحث عن الحرف العربي التالي
                next_arabic = None
                for j in range(i + 1, len(text)):
                    if not self._is_ignored_char(text[j]) and not _is_protected(j):
                        if self._is_arabic_letter(text[j]):
                            next_arabic = j
                            break
                        else:
                            break  # حرف لاتيني - لا نضيف فاصل
                    elif text[j].isspace() or text[j] in '،.؛:!؟':
                        break  # نهاية الكلمة - لا فاصل
                
                # إضافة الفاصل فقط إذا كان الحرف التالي عربي في نفس الكلمة
                if next_arabic is not None:
                    # نمط: كشيدة + فاصل + كشيدة
                    if c in self.KASHIDA_ACCEPTING:
                        result.append('\u0640')  # كشيدة قبل الفاصل
                    result.append(separator)
                    # كشيدة بعد الفاصل تُضاف مع الحرف التالي تلقائياً
            
            i += 1
        
        return ''.join(result)
    
    def super_encrypt_full(self, text):
        """
        التشفير الخارق الكامل - يجمع كل الطبقات:
        1. تشفير خارق (فاصل بين الحروف)
        2. أحرف ZWJ غير مرئية
        3. تنويع عشوائي للفاصل
        """
        if not text or len(text) < 2:
            return text
        
        protected = self._extract_protected_zones(text)
        
        def _is_protected(pos):
            return any(pos >= s and pos < e for s, e in protected)
        
        result = []
        separator = random.choice(self.SEPARATORS)
        
        # أحرف ZWJ للتنويع
        zwj_chars = ['\u200D', '\u200C', '\u200B']
        
        i = 0
        while i < len(text):
            c = text[i]
            
            # حماية الروابط والمعرفات
            if _is_protected(i):
                result.append(c)
                i += 1
                continue
            
            # الأحرف التي لا نعالجها
            if self._is_ignored_char(c):
                result.append(c)
                i += 1
                continue
            
            # الحرف العربي
            result.append(c)
            
            # البحث عن الحرف العربي التالي في نفس الكلمة
            next_arabic = None
            for j in range(i + 1, len(text)):
                if _is_protected(j):
                    break
                if text[j].isspace() or text[j] in '،.؛:!؟\n':
                    break
                if self._is_ignored_char(text[j]):
                    continue  # تشكيل أو رقم داخل الكلمة
                if self._is_arabic_letter(text[j]):
                    next_arabic = j
                    break
                else:
                    break  # حرف لاتيني
            
            if next_arabic is not None:
                # إضافة: كشيدة + ZWJ + فاصل + ZWJ + كشيدة
                if c in self.KASHIDA_ACCEPTING:
                    result.append('\u0640')  # كشيدة
                
                # ZWJ عشوائي (50% احتمال)
                if random.random() < 0.5:
                    result.append(random.choice(zwj_chars[:2]))  # ZWJ أو ZWNJ
                
                result.append(separator)
                
                # ZWJ عشوائي بعد الفاصل (50% احتمال)
                if random.random() < 0.5:
                    result.append(random.choice(zwj_chars[:2]))
            
            i += 1
        
        # إضافة أحرف غير مرئية في البداية للتنويع الإضافي
        result.insert(0, random.choice(['\u200B', '\u200C', '\uFEFF', '\u2060']))
        
        return ''.join(result)


# إنشاء مثيل عام لنظام التشفير الخارق
super_encryption = SuperEncryption()


def yaytext_obfuscate(text):
    """
    تطبيق تشويش YayText & Messletters على النص - تُستدعى قبل الإرسال مباشرة
    يتم اختيار نمط عشوائي مختلف لكل رسالة
    
    🔗 الروابط: نص متنوع + رابط HTML <a href>
       → الضغط على النص يفتح الرابط الحقيقي ✅
       → بوتات الحماية لا ترى أي نمط رابط ✅
       → لا مشاكل في حساب الإزاحات ✅
    
    👤 المعرفات: نص متنوع + رابط مخفي (قابل للضغط ✅)
    🔢 الأرقام: تبقى أصلية (قابلة للنقر كأرقام هواتف ✅)
    
    يُرجع: (النص المشوش, use_html) حيث use_html يحدد استخدام parse_mode='html'
    """
    if get_setting('yaytext_messletters_obfuscation', 'on') != 'on':
        return text, False
    if not text:
        return text, False
    return yaytext_obfuscator.obfuscate(text)


# ═══════════════════════════════════════════════
#  Text variation (غير مرئي للمستخدم)
# ═══════════════════════════════════════════════
def vary_text(text):
    """
    تطبيق اختلافات غير مرئية - النص يبقى كما هو للقارئ
    فقط الآلات تستطيع اكتشاف التغيير
    الروابط والمعرفات لا يتم تعديلها أبداً
    """
    if not text:
        return text

    # حماية الروابط والمعرفات
    protected_segments = []
    for match in re.finditer(r'https?://\S+', text):
        protected_segments.append((match.start(), match.end()))
    for match in re.finditer(r'@[a-zA-Z0-9_]{3,}', text):
        overlaps = any(match.start() >= p[0] and match.start() < p[1] for p in protected_segments)
        if not overlaps:
            protected_segments.append((match.start(), match.end()))

    def _is_protected(pos):
        return any(pos >= s and pos < e for s, e in protected_segments)

    result = text

    # أحرف غير مرئية في البداية
    inv_char = random.choice(['\u200B', '\u200C', '\uFEFF'])
    result = inv_char + result
    # تحديث المواقع المحمية بسبب الإضافة في البداية
    protected_segments = [(s+1, e+1) for s, e in protected_segments]

    # استبدال 1-2 مسافات بمسافات بديلة (غير مرئي) - ليس داخل الروابط
    spaces = [i for i, c in enumerate(result) if c == ' ' and not _is_protected(i)]
    if spaces:
        num_replace = min(random.randint(1, 2), len(spaces))
        chosen = random.sample(spaces, num_replace)
        for pos in chosen:
            replacement = random.choice(['\u00A0', '\u2009', '\u202F'])
            result = result[:pos] + replacement + result[pos+1:]

    # أحرف غير مرئية بين كلمتين عشوائيتين - ليس داخل الروابط
    space_positions = [i for i, c in enumerate(result) if c in [' ', '\u00A0', '\u2009', '\u202F'] and not _is_protected(i)]
    if space_positions and random.random() > 0.4:
        pos = random.choice(space_positions)
        inv = random.choice(['\u200B', '\u200C'])
        result = result[:pos+1] + inv + result[pos+1:]

    # استبدال حرف لاتيني بنظيره (غير مرئي) - ليس داخل الروابط
    latin_chars = [i for i, c in enumerate(result) if c.isascii() and c.isalpha() and c.lower() in 'aecpxio' and not _is_protected(i)]
    if latin_chars and random.random() > 0.5:
        pos = random.choice(latin_chars)
        c = result[pos]
        homoglyph_map = {
            'a': '\u0430', 'A': '\u0410', 'e': '\u0435', 'E': '\u0415',
            'c': '\u0441', 'C': '\u0421', 'p': '\u0440', 'P': '\u0420',
            'x': '\u0445', 'X': '\u0425', 'o': '\u043E', 'O': '\u041E',
            'i': '\u0456',
        }
        if c in homoglyph_map:
            result = result[:pos] + homoglyph_map[c] + result[pos+1:]

    return result


def obfuscate_for_humans(text):
    """
    تشويش غير مرئي للمستخدم - النص يبقى مفهوماً تماماً
    الروابط والمعرفات لا يتم تعديلها أبداً - تبقى قابلة للنقر
    """
    if not text:
        return text

    # حماية الروابط والمعرفات
    protected_segments = []
    for match in re.finditer(r'https?://\S+', text):
        protected_segments.append((match.start(), match.end()))
    for match in re.finditer(r'@[a-zA-Z0-9_]{3,}', text):
        overlaps = any(match.start() >= p[0] and match.start() < p[1] for p in protected_segments)
        if not overlaps:
            protected_segments.append((match.start(), match.end()))

    def _is_protected(pos):
        return any(pos >= s and pos < e for s, e in protected_segments)

    result = text

    # استبدال حروف لاتينية بنظيراتها السيريلية (تبدو متطابقة) - ليس داخل الروابط
    if random.random() > 0.3:
        homoglyph_map = {
            'a': '\u0430', 'o': '\u043E', 'c': '\u0441',
            'e': '\u0435', 'p': '\u0440', 'x': '\u0445', 'i': '\u0456',
        }
        chars = list(result)
        for i, c in enumerate(chars):
            if c in homoglyph_map and random.random() > 0.6 and not _is_protected(i):
                chars[i] = homoglyph_map[c]
        result = ''.join(chars)

    # استبدال بعض المسافات بمسافات بديلة - ليس داخل الروابط
    if random.random() > 0.3:
        spaces = [i for i, c in enumerate(result) if c == ' ' and not _is_protected(i)]
        for pos in spaces:
            if random.random() > 0.5:
                replacement = random.choice(['\u00A0', '\u2009', '\u202F'])
                result = result[:pos] + replacement + result[pos+1:]

    # أحرف غير مرئية بين الكلمات فقط - ليس داخل الروابط
    if random.random() > 0.4 and len(result) > 5:
        space_positions = [i for i, c in enumerate(result) if c in [' ', '\u00A0', '\u2009', '\u202F'] and not _is_protected(i)]
        insert_positions = []
        for pos in space_positions:
            if random.random() > 0.75:
                insert_positions.append(pos + 1)
        chars = list(result)
        for pos in reversed(insert_positions):
            inv = random.choice(['\u200B', '\u200C'])
            chars.insert(pos, inv)
        result = ''.join(chars)

    # حرف غير مرئي في البداية
    if random.random() > 0.5:
        inv = random.choice(['\u200B', '\u200C', '\uFEFF'])
        result = inv + result

    return result


# ═══════════════════════════════════════════════
#  إدارة الحسابات والمجموعات
# ═══════════════════════════════════════════════
async def restore_sessions():
    """استعادة كل الجلسات النشطة لكل المستخدمين (عند الإقلاع)"""
    grouped = get_all_active_sessions_grouped(DB_PATH)
    total_restored = 0
    for owner_id, accounts in grouped.items():
        for acc_id, session_str, phone in accounts:
            try:
                client = TelegramClient(StringSession(session_str), API_ID, API_HASH)
                await client.connect()
                if await client.is_user_authorized():
                    user_clients[acc_id] = client
                    # ربط acc_id بالمستخدم لاستخدامه في الفلترة لاحقاً
                    user_clients_owner[acc_id] = owner_id
                    logger.info(f"✅ تم استعادة حساب: {phone} (owner={owner_id})")
                    set_current_user(owner_id)
                    await fetch_all_groups_for_account(acc_id, client)
                    total_restored += 1
                else:
                    logger.warning(f"⚠️ الجلسة منتهية: {phone}")
                    set_account_status(acc_id, 'expired')
            except Exception as e:
                logger.error(f"❌ فشل استعادة حساب {phone}: {e}")
    logger.info(f"👥 تم استعادة {total_restored} حساب عبر {len(grouped)} مستخدم")
    return total_restored

def set_account_status(acc_id, status):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('UPDATE accounts SET status=? WHERE id=?', (status, acc_id))
    conn.commit()
    conn.close()

async def fetch_all_groups_for_account(acc_id, client):
    """جلب كل المجموعات والقنوات من الحساب وربطها بـ owner_id الحالي
    ⚡ v7.6: اتصال واحد + commit واحد بدل اتصال جديد لكل حوار
    (كان 200 قروب = 200 اتصال و200 commit → بطء شديد وتنازع أقفال)"""
    count = 0
    owner_id = user_clients_owner.get(acc_id, get_current_user())
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH, timeout=15)
        c = conn.cursor()
        async for dialog in client.iter_dialogs():
            if dialog.is_group or dialog.is_channel:
                try:
                    group_id = dialog.id
                    group_name = dialog.name or "بدون اسم"
                    member_count = getattr(dialog.entity, 'participants_count', 0)
                    username = getattr(dialog.entity, 'username', None)
                    # ربط بالمستخدم صاحب الحساب (owner_id) - حتى لو الـ contextvar تغيّر
                    c.execute('''INSERT OR IGNORE INTO groups (group_id, group_name, username, member_count, added_by, owner_id)
                                 VALUES (?, ?, ?, ?, ?, ?)''',
                              (group_id, group_name[:100], username, member_count,
                               f"account_{acc_id}", owner_id))
                    count += 1
                except Exception:
                    continue
        conn.commit()
        conn.close()
        logger.info(f"✅ تم استيراد {count} مجموعة من الحساب {acc_id} (owner={owner_id})")
    except Exception as e:
        logger.error(f"❌ فشل استيراد المجموعات: {e}")
        try:
            if conn:
                conn.close()
        except Exception:
            pass
    return count


async def _silent_import_all_groups(acc_id, client, owner_id=None):
    """📥 v5.1: استيراد كل القروبات صامتاً - يُرجع (new_count, total_dialogs)
    صامت = لا يُنشر أي شيء في القروبات، فقط يمسح الحوارات ويحفظها في DB.
    يلتقط: المجموعات، القنوات، megagroups، وكل أنواع chats الجماعية.
    🔥 v7.3: يقبل owner_id صراحة (للأدمن يستيراد قروبات مستخدم محدد).
    ⚡ v7.6: اتصال واحد + commit واحد بدل اتصال جديد لكل حوار."""
    new_count = 0
    total_dialogs = 0
    if owner_id is None:
        owner_id = user_clients_owner.get(acc_id, get_current_user())
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH, timeout=15)
        c = conn.cursor()
        # iter_dialogs يرجع كل الحوارات (تلقائي pagination)
        async for dialog in client.iter_dialogs():
            total_dialogs += 1
            try:
                # نأخذ كل من: المجموعات، القنوات، megagroups، basic groups
                # نتخطى المحادثات الخاصة (User) والمحادثات السرية
                is_grp = dialog.is_group
                is_chn = dialog.is_channel
                if not (is_grp or is_chn):
                    continue
                group_id = dialog.id
                group_name = (dialog.name or "بدون اسم")[:100]
                member_count = getattr(dialog.entity, 'participants_count', 0) or 0
                username = getattr(dialog.entity, 'username', None)
                # INSERT OR IGNORE على (group_id, owner_id) - القروب الواحد يُسجّل مرة واحدة لكل مستخدم
                # لو القروب موجود مسبقاً (مجموعة مشتركة بين حسابين) لن يتكرر
                c.execute('''SELECT 1 FROM groups WHERE group_id=? AND owner_id=?''', (group_id, owner_id))
                if not c.fetchone():
                    c.execute('''INSERT INTO groups (group_id, group_name, username, member_count, added_by, owner_id)
                                 VALUES (?, ?, ?, ?, ?, ?)''',
                              (group_id, group_name, username, member_count,
                               f"account_{acc_id}", owner_id))
                    new_count += 1
            except Exception as e:
                logger.debug(f"⚠️ تخطي حوار في حساب {acc_id}: {e}")
                continue
        conn.commit()
        conn.close()
        logger.info(f"📥 استيراد صامت: {new_count} قروب جديد من {total_dialogs} حوار (acc={acc_id}, owner={owner_id})")
    except Exception as e:
        logger.error(f"❌ فشل الاستيراد الصامت للحساب {acc_id}: {e}")
        try:
            if conn:
                conn.close()
        except Exception:
            pass
    return new_count, total_dialogs

async def get_account_groups(client, acc_id=None):
    """جلب كل المجموعات/القنوات ديناميكياً - مفلترة حسب owner_id"""
    groups = []
    owner_id = get_current_user()
    try:
        async for dialog in client.iter_dialogs():
            entity = dialog.entity
            if isinstance(entity, (Chat, Channel)):
                group_id = dialog.id
                group_name = dialog.name or "بدون اسم"
                groups.append((group_id, group_name))
    except Exception as e:
        logger.error(f"❌ فشل جلب المجموعات من الحساب: {e}")
    return groups

async def get_all_groups_count():
    """عدد قروبات المستخدم الحالي فقط (للعزل) - الأدمن يرى الكل.
    🛡️ v5.3.3: متسامح مع خطأ — يرجع 0 لو عمود owner_id غير موجود."""
    uid = get_current_user()
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('PRAGMA table_info(groups)')
        cols = [r[1] for r in c.fetchall()]
        if 'owner_id' not in cols:
            c.execute("SELECT COUNT(*) FROM groups")
            count = c.fetchone()[0]
            conn.close()
            return count
        if is_admin(uid):
            c.execute("SELECT COUNT(*) FROM groups")
            count = c.fetchone()[0]
            conn.close()
            return count
        c.execute("SELECT COUNT(*) FROM groups WHERE owner_id=?", (uid,))
        count = c.fetchone()[0]
        conn.close()
        return count
    except Exception as e:
        logger.warning(f"⚠️ get_all_groups_count failed: {e}")
        try:
            conn.close()
        except Exception:
            pass
        return 0

async def get_all_messages_count():
    uid = get_current_user()
    if is_admin(uid):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM messages")
        count = c.fetchone()[0]
        conn.close()
        return count
    return count_messages_for_current(DB_PATH)

async def get_all_accounts():
    """كل حسابات المستخدم الحالي النشطة"""
    return get_accounts_for_current(DB_PATH)

# ═══════════════════════════════════════════════
#  نظام الانضمام التلقائي المتقدم - Anti-Ban
# ═══════════════════════════════════════════════

# 🧹 v4.4: كل المحارف غير المرئية التي تلتصق بالروابط المنسوخة من إعلانات مشفرة
# (ZW + bidi + Variation Selectors + Tag chars + Soft hyphen + BOM ...)
# سبب رئيسي لفشل الانضمام: الروابط تصل ملوثة فلا يتعرف عليها الـ regex → تجاهل صامت
_LINK_INVISIBLE_RE = re.compile(
    '[\u00ad\u061c\u180b-\u180e\u200b-\u200f\u202a-\u202e\u2060-\u206f'
    '\ufe00-\ufe0f\ufeff\U0001d173-\U0001d17a\U000e0000-\U000e0fff]')


def extract_telegram_links(text):
    """استخراج جميع أنواع روابط تيليجرام من النص
    يدعم:
    - https://t.me/channel_name
    - https://t.me/joinchat/XXXXX
    - https://t.me/+XXXXX
    - http://t.me/...
    - https://telegram.me/... (يُطبَّع إلى t.me)
    - @username
    - t.me/channel_name (بدون https)
    - روابط دعوة خاصة طويلة
    - روابط مسبوقة بأرقام أو رموز مثل: 1-https://t.me/... أو *t.me/...
    - روابط ملوثة بأحرف خفية (منسوخة من إعلانات مشفرة) - تُنظف أولاً
    """
    links = set()

    # 🧹 v4.4: تنظيف شامل لكل المحارف غير المرئية قبل المطابقة
    text = _LINK_INVISIBLE_RE.sub('', text or '')

    # 1. روابط t.me كاملة (https و http) - البحث المباشر بالأنماط
    #    (استثناء joinchat/ من النمط العام - كان يُلتقط "t.me/joinchat" كقناة وهمية!)
    pattern_invite = r'https?://(?:t\.me|telegram\.me)/(?:joinchat/)?\+[a-zA-Z0-9_\-]+'
    # 🛡 v7.2: نمط أوسع لاسم المستخدم العام — كنت نطلب 5 أحرف على الأقل، لكن
    # القنوات قد تكون بأسماء قصيرة (مثل 4 أحرف). نسمح بـ 4 أحرف على الأقل (الحد الأدنى لتيليجرام).
    pattern_public = r'https?://(?:t\.me|telegram\.me)/(?!joinchat/)[a-zA-Z][a-zA-Z0-9_]{3,}'
    pattern_joinchat = r'https?://(?:t\.me|telegram\.me)/joinchat/[a-zA-Z0-9_\-]+'

    for p in [pattern_invite, pattern_public, pattern_joinchat]:
        found = re.findall(p, text)
        links.update(found)
    
    # 2. @username (باستخدام word boundary لتجنب الدمج الخاطئ)
    # 🛡 v7.2: نسمح بـ 4 أحرف على الأقل (الحد الأدنى لتيليجرام)
    usernames = re.findall(r'@([a-zA-Z][a-zA-Z0-9_]{3,})\b', text)
    for u in usernames:
        links.add(f'https://t.me/{u}')
    
    # 3. البحث عن t.me/ في أي مكان بالنص (حتى لو كان مسبوقاً برموز)
    # هذا يلتقط: t.me/xxx, 1-t.me/xxx, *t.me/xxx, -t.me/xxx إلخ
    # 🛡 v7.2: نمط أوسع يشمل أيضاً النقطتين العربية (:) + القوسين + الفاصلة المنقوطة + الفاصلة العربية
    tme_pattern = r'(?:^|[\s\-_*•●▶►▷→↳\d\.\)\:،؛،;:!?]+)((?:t\.me|telegram\.me)/[^\s\-_*•●▶►▷→]+)'
    for match in re.finditer(tme_pattern, text):
        found_part = match.group(1)
        # التأكد من أنها ليست جزءاً من رابط https:// موجود بالفعل
        if not re.search(r'https?://' + re.escape(found_part), text):
            full_link = f'https://{found_part}'
            if re.match(r'https?://(?:t\.me|telegram\.me)/', full_link):
                path = full_link.split('t.me/')[-1].split('?')[0]
                if path.startswith('+') or path.startswith('joinchat/'):
                    links.add(full_link)
                elif len(path) >= 3 and path[0].isalpha():
                    links.add(full_link)

    # 4. فحص كل سطر بشكل مستقل - الطريقة الأكثر دقة
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
        
        # إزالة البادئات الشائعة مثل: 1. 2. 1- 2- * - •
        cleaned_line = re.sub(r'^[\d]+[\.\)\-]+\s*', '', line)
        cleaned_line = re.sub(r'^[\-*•●▶►▷→↳]+\s*', '', cleaned_line)
        
        # فحص كل كلمة في السطر بشكل مستقل
        for word in cleaned_line.split():
            # تنظيف الرموز المحيطة بالكلمة
            word = word.strip('.,;:!؟،؛()[]{}«»""\'"')
            if not word:
                continue
            
            if word.startswith('@'):
                username = word[1:]
                if len(username) >= 3 and username[0].isalpha():
                    links.add(f'https://t.me/{username}')
            elif 't.me/' in word or 'telegram.me/' in word:
                # استخراج جزء t.me/ أو telegram.me/ من الكلمة (حتى لو كانت مسبوقة برموز)
                tme_match = re.search(r'((?:t\.me|telegram\.me)/.+)', word)
                if tme_match:
                    tme_part = tme_match.group(1)
                    if not tme_part.startswith('http'):
                        full_link = f'https://{tme_part}'
                    else:
                        full_link = tme_part
                    # التأكد من صحة الرابط
                    if re.match(r'https?://(?:t\.me|telegram\.me)/', full_link):
                        path = full_link.split('t.me/')[-1].split('?')[0]
                        if path.startswith('+') or path.startswith('joinchat/'):
                            links.add(full_link)
                        elif len(path) >= 3 and path[0].isalpha():
                            links.add(full_link)
    
    # 5. تنظيف الروابط النهائية - إزالة أي محارف متبقية غير مرئية + تطبيع الدومين
    final_links = []
    for link in links:
        link = _LINK_INVISIBLE_RE.sub('', link)
        link = link.strip()
        if link and re.search(r'(?:t\.me|telegram\.me)/', link):
            if not link.startswith('http'):
                link = 'https://' + link
            # توحيد telegram.me → t.me
            link = re.sub(r'^https?://telegram\.me/', 'https://t.me/', link)
            # إزالة علامات ترقيم لاصقة بنهاية الرابط
            link = link.rstrip('.,،!؟:;)»"\'…-')
            if re.match(r'https?://t\.me/', link):
                final_links.append(link)

    return list(set(final_links))


def is_already_joined(client, group_id):
    """التحقق مما إذا كان الحساب منضم بالفعل للمجموعة"""
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT 1 FROM groups WHERE group_id=?', (group_id,))
        result = c.fetchone()
        conn.close()
        return result is not None
    except:
        return False


def get_join_account_usage(acc_id):
    """الحصول على عدد الانضمامات الأخيرة للحساب - للتوزيع فقط وليس حد"""
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        hour_ago = datetime.now() - timedelta(hours=1)
        c.execute('SELECT COUNT(*) FROM join_history WHERE joined_by=? AND (status="success" OR status="success_retry" OR status="success_after_wait") AND joined_at>?',
                  (f'account_{acc_id}', hour_ago))
        count = c.fetchone()[0]
        conn.close()
        return count
    except:
        return 0


# متغير لتتبع آخر حساب مستخدم بالتناوب
_last_join_acc_index = 0

def get_best_join_account():
    """اختيار أفضل حساب للانضمام - توزيع بالتناوب بين الحسابات
    بدون حد ساعة - كل الحسابات تنظم بلا قيود
    فقط يوزع الروابط بالتناوب لمنع ضغط حساب واحد
    """
    global _last_join_acc_index
    
    if not user_clients:
        return None, None
    
    acc_ids = list(user_clients.keys())
    if not acc_ids:
        return None, None
    
    # تحقق من FloodWait - تخطي الحسابات التي في FloodWait
    for attempt in range(len(acc_ids)):
        # اختيار الحساب التالي بالتناوب
        idx = (_last_join_acc_index + attempt) % len(acc_ids)
        acc_id = acc_ids[idx]
        
        # تحقق من FloodWait
        flood_remaining = get_setting(f'flood_wait_{acc_id}', '0')
        if flood_remaining and flood_remaining != '0':
            flood_time = float(flood_remaining)
            if time.time() < flood_time:
                continue  # تخطي هذا الحساب - في FloodWait
        
        # هذا الحساب متاح
        _last_join_acc_index = (idx + 1) % len(acc_ids)
        return user_clients[acc_id], acc_id
    
    # كل الحسابات في FloodWait - أرجع الأقل انتظاراً
    best_acc = acc_ids[0]
    best_wait = float('inf')
    for acc_id in acc_ids:
        flood_remaining = get_setting(f'flood_wait_{acc_id}', '0')
        if flood_remaining and flood_remaining != '0':
            remaining = float(flood_remaining) - time.time()
            if remaining < best_wait:
                best_wait = remaining
                best_acc = acc_id
    
    _last_join_acc_index = (acc_ids.index(best_acc) + 1) % len(acc_ids)
    return user_clients[best_acc], best_acc


async def auto_join_links(links, progress_callback=None):
    """نظام الانضمام التلقائي - ينضم لكل الروابط بفاصل زمني فقط
    
    الميزات:
    - ينضم لكل الروابط بدون حد أقصى
    - فاصل زمني بين كل رابط فقط (بدون تأخيرات إضافية)
    - توزيع بالتناوب على الحسابات
    - تبديل تلقائي عند FloodWait
    - طابور: الروابط تُحفظ وتُعالج بالترتيب
    """
    global is_joining_active, join_cancelled, join_queue, _join_reasons
    
    if is_joining_active:
        # إضافة الروابط للطابور بدلاً من رفضها
        join_queue.extend(links)
        save_join_queue()  # 💾 v4.4
        return 0, 0, 0, f"📋 تم إضافة {len(links)} رابط للطابور (سيتم الانضمام بعد الانتهاء من الروابط الحالية)"
    
    is_joining_active = True
    join_cancelled = False
    _join_reasons = {}  # 📊 تصفير أسباب الدفعة الجديدة
    
    if not user_clients:
        is_joining_active = False
        return 0, 0, 0, "❌ لا توجد حسابات متصلة"
    
    success_count = 0
    failed_count = 0
    skipped_count = 0
    
    try:
        # تنظيف الروابط وإزالة المكررات
        clean_links = []
        seen = set()
        for link in links:
            link = link.strip()
            if not link:
                continue
            # تطبيع الرابط
            link = re.sub(r'[\u200B\u200C\u200D\uFEFF]+', '', link)
            if link.startswith('@'):
                username = link[1:]
                # 🛡 v7.2: نسمح بـ 4 أحرف على الأقل
                if len(username) >= 3 and username[0].isalpha():
                    link = f'https://t.me/{username}'
            if 't.me/' in link and link not in seen:
                if not link.startswith('http'):
                    link = 'https://' + link
                seen.add(link)
                clean_links.append(link)
        
        if not clean_links:
            is_joining_active = False
            return 0, 0, 0, "❌ لا توجد روابط صالحة"
        
        total_links = len(clean_links)
        
        # الفاصل الزمني فقط - بدون أي تأخير إضافي
        base_interval = int(get_setting('join_interval', '30'))
        
        logger.info(f"🚀 بدء الانضمام لـ {total_links} رابط عبر {len(user_clients)} حساب - فاصل {base_interval}ث")
        
        for i, link in enumerate(clean_links, 1):
            # التحقق من الإلغاء
            if join_cancelled:
                # إضافة الروابط المتبقية للطابور
                remaining = clean_links[i-1:]
                if remaining:
                    join_queue.extend(remaining)
                    save_join_queue()  # 💾 v4.4
                    logger.info(f"📋 تم إضافة {len(remaining)} رابط متبقي للطابور بعد الإلغاء")
                is_joining_active = False
                # معالجة الطابور
                if join_queue:
                    asyncio.create_task(process_join_queue(progress_callback))
                return success_count, failed_count, skipped_count, f"⏹ تم الإلغاء بعد {i-1} رابط - الباقي في الطابور"
            
            # اختيار حساب بالتناوب
            client, acc_id = get_best_join_account()
            if client is None:
                logger.warning(f"⚠️ لا يوجد حساب متاح - تخطي الروابط المتبقية ({total_links - i + 1})")
                failed_count += (total_links - i + 1)
                break
            
            # الفاصل الزمني فقط (بدون تأخير بشري) - تخطي للرابط الأول
            if i > 1:
                try:
                    # فقط الفاصل المحدد + تذبذب بسيط ±3 ثواني
                    jitter = random.randint(-3, 3)
                    actual_delay = max(5, base_interval + jitter)
                    
                    # انتظار FloodWait إذا كان الحساب في انتظار
                    flood_remaining = get_setting(f'flood_wait_{acc_id}', '0')
                    if flood_remaining and flood_remaining != '0':
                        flood_time = float(flood_remaining)
                        if time.time() < flood_time:
                            wait_more = flood_time - time.time()
                            logger.info(f"⏸ حساب {acc_id} في FloodWait - انتظار {wait_more:.0f}ث")
                            if progress_callback:
                                await progress_callback(f"⏸ FloodWait حساب {acc_id}... انتظار {wait_more:.0f}ث\n📊 التقدم: {i}/{total_links}")
                            await asyncio.sleep(wait_more + 3)
                        set_setting(f'flood_wait_{acc_id}', '0')
                    
                    logger.info(f"⏸ انتظار {actual_delay}ث قبل الرابط {i}/{total_links} [حساب {acc_id}]")
                    await asyncio.sleep(actual_delay)
                
                except asyncio.CancelledError:
                    remaining = clean_links[i-1:]
                    if remaining:
                        join_queue.extend(remaining)
                        save_join_queue()  # 💾 v4.4
                    is_joining_active = False
                    return success_count, failed_count, skipped_count, f"⏹ تم الإلغاء بعد {i-1} رابط - الباقي في الطابور"
            
            # محاولة الانضمام
            group_info = None
            try:
                if "joinchat" in link or "+" in link:
                    hash_part = link.split('/')[-1].replace('+', '').replace('joinchat/', '')
                    if not hash_part:
                        failed_count += 1
                        logger.warning(f"❌ [{i}/{total_links}] رابط دعوة بدون كود: {link[:50]}")
                        save_join_history(link, 0, "رابط غير مكتمل", 'failed:empty_invite', f"account_{acc_id}")
                        continue
                    updates = await client(ImportChatInviteRequest(hash_part))
                    if updates.chats:
                        chat = updates.chats[0]
                        group_info = (chat.id, getattr(chat, 'title', 'غير معروف'))
                else:
                    username = link.split('/')[-1].split('?')[0]
                    if not username:
                        failed_count += 1
                        logger.warning(f"❌ [{i}/{total_links}] رابط بدون اسم: {link[:50]}")
                        save_join_history(link, 0, "رابط غير مكتمل", 'failed:empty_username', f"account_{acc_id}")
                        continue
                    entity = await client.get_entity(username)
                    if entity:
                        if hasattr(entity, 'left') and not entity.left:
                            skipped_count += 1
                            logger.info(f"⏭ [{i}/{total_links}] منضم بالفعل: {username}")
                            save_join_history(link, entity.id, getattr(entity, 'title', username), 'skipped', f"account_{acc_id}")
                            continue
                        
                        await client(JoinChannelRequest(entity))
                        group_info = (entity.id, getattr(entity, 'title', username))
                
                success_count += 1
                logger.info(f"✅ [{i}/{total_links}] تم الانضمام إلى {link[:60]} [حساب {acc_id}]")
                
                if group_info:
                    group_id, group_name = group_info
                    save_join_history(link, group_id, group_name[:80], 'success', f"account_{acc_id}")
                    add_group_to_db(group_id, group_name)
                else:
                    save_join_history(link, 0, "تم الانضمام", 'success', f"account_{acc_id}")
            
            except FloodWaitError as e:
                flood_seconds = e.seconds
                logger.warning(f"⏸ حساب {acc_id} في FloodWait: {flood_seconds}ث - تبديل الحساب")
                
                set_setting(f'flood_wait_{acc_id}', str(time.time() + flood_seconds))
                save_join_history(link, 0, "FloodWait", f'flood_wait:{flood_seconds}s', f"account_{acc_id}")
                
                # تبديل الحساب وإعادة المحاولة فوراً
                client2, acc_id2 = get_best_join_account()
                if client2 and acc_id2 != acc_id:
                    try:
                        logger.info(f"🔄 إعادة محاولة الرابط {i} بحساب {acc_id2}")
                        await asyncio.sleep(3)  # تأخير بسيط فقط
                        
                        if "joinchat" in link or "+" in link:
                            hash_part = link.split('/')[-1].replace('+', '').replace('joinchat/', '')
                            if not hash_part:
                                failed_count += 1
                                save_join_history(link, 0, "رابط غير مكتمل", 'failed:empty_invite_retry', f"account_{acc_id2}")
                                continue
                            updates = await client2(ImportChatInviteRequest(hash_part))
                            if updates.chats:
                                chat = updates.chats[0]
                                group_info = (chat.id, getattr(chat, 'title', 'غير معروف'))
                        else:
                            username = link.split('/')[-1].split('?')[0]
                            if not username:
                                failed_count += 1
                                save_join_history(link, 0, "رابط غير مكتمل", 'failed:empty_username_retry', f"account_{acc_id2}")
                                continue
                            entity = await client2.get_entity(username)
                            await client2(JoinChannelRequest(entity))
                            group_info = (entity.id, getattr(entity, 'title', username))
                        
                        success_count += 1
                        if group_info:
                            gid, gname = group_info
                            save_join_history(link, gid, gname[:80], 'success_retry', f"account_{acc_id2}")
                            add_group_to_db(gid, gname)
                        logger.info(f"✅ [{i}/{total_links}] نجاح بعد تبديل الحساب [حساب {acc_id2}]")
                    except FloodWaitError as e2:
                        failed_count += 1
                        logger.error(f"❌ [{i}/{total_links}] FloodWait على حسابين")
                        set_setting(f'flood_wait_{acc_id2}', str(time.time() + e2.seconds))
                        await asyncio.sleep(min(e2.seconds, 60))
                    except Exception as e3:
                        failed_count += 1
                        logger.error(f"❌ [{i}/{total_links}] فشل بعد تبديل الحساب: {e3}")
                        save_join_history(link, 0, "فشل", f'failed_retry:{str(e3)[:40]}', f"account_{acc_id2}")
                else:
                    # حساب واحد فقط - انتظار FloodWait ثم إعادة المحاولة
                    wait_time = min(flood_seconds + 3, 120)
                    logger.info(f"⏸ انتظار FloodWait {wait_time}ث ثم إعادة المحاولة")
                    if progress_callback:
                        await progress_callback(f"⏸ FloodWait {flood_seconds}ث - انتظار ثم إعادة محاولة...\n📊 التقدم: {i}/{total_links}")
                    await asyncio.sleep(wait_time)
                    try:
                        if "joinchat" in link or "+" in link:
                            hash_part = link.split('/')[-1].replace('+', '').replace('joinchat/', '')
                            if not hash_part:
                                failed_count += 1
                                continue
                            updates = await client(ImportChatInviteRequest(hash_part))
                            if updates.chats:
                                chat = updates.chats[0]
                                group_info = (chat.id, getattr(chat, 'title', 'غير معروف'))
                        else:
                            username = link.split('/')[-1].split('?')[0]
                            if not username:
                                failed_count += 1
                                continue
                            entity = await client.get_entity(username)
                            await client(JoinChannelRequest(entity))
                            group_info = (entity.id, getattr(entity, 'title', username))
                        
                        success_count += 1
                        if group_info:
                            gid, gname = group_info
                            save_join_history(link, gid, gname[:80], 'success_after_wait', f"account_{acc_id}")
                            add_group_to_db(gid, gname)
                        logger.info(f"✅ [{i}/{total_links}] نجاح بعد انتظار FloodWait [حساب {acc_id}]")
                    except UserAlreadyParticipantError:
                        skipped_count += 1
                        save_join_history(link, 0, "منضم بالفعل", 'skipped', f"account_{acc_id}")
                    except Exception as retry_e:
                        failed_count += 1
                        logger.error(f"❌ [{i}/{total_links}] فشل بعد انتظار FloodWait: {retry_e}")
                        save_join_history(link, 0, "فشل بعد انتظار", f'failed_after_wait:{str(retry_e)[:40]}', f"account_{acc_id}")
            
            except UserAlreadyParticipantError:
                skipped_count += 1
                logger.info(f"⏭ [{i}/{total_links}] منضم بالفعل: {link[:50]}")
                save_join_history(link, 0, "منضم بالفعل", 'skipped', f"account_{acc_id}")
            
            except InviteHashExpiredError:
                failed_count += 1
                save_join_history(link, 0, "رابط منتهي", 'failed:expired_invite', f"account_{acc_id}")
            
            except InviteHashInvalidError:
                failed_count += 1
                save_join_history(link, 0, "رابط غير صالح", 'failed:invalid_invite', f"account_{acc_id}")
            
            except ChannelPrivateError:
                failed_count += 1
                save_join_history(link, 0, "قناة خاصة", 'failed:private', f"account_{acc_id}")
            
            except ChannelInvalidError:
                failed_count += 1
                save_join_history(link, 0, "قناة غير صالحة", 'failed:invalid_channel', f"account_{acc_id}")
            
            except Exception as e:
                error_str = str(e)
                if 'already' in error_str.lower() or 'ALREADY' in error_str:
                    skipped_count += 1
                    save_join_history(link, 0, "منضم بالفعل", 'skipped', f"account_{acc_id}")
                else:
                    failed_count += 1
                    logger.error(f"❌ [{i}/{total_links}] فشل: {e} [حساب {acc_id}]")
                    save_join_history(link, 0, "فشل", f'failed:{error_str[:40]}', f"account_{acc_id}")
            
            # تحديث التقدم
            if progress_callback and (i % 3 == 0 or i == total_links):
                try:
                    await progress_callback(
                        f"🔄 الانضمام: {i}/{total_links}\n"
                        f"✅ نجاح: {success_count} | ⏭ تخطي: {skipped_count} | ❌ فشل: {failed_count}\n"
                        f"👤 حساب: {acc_id} | ⏱ متبقي: ~{((total_links - i) * base_interval) // 60}د"
                    )
                except:
                    pass
        
        is_joining_active = False
        
        # 📊 v4.4: تقرير أسباب الفشل بدل رقم غامض
        reasons_txt = ""
        if _join_reasons:
            reason_lines = [f"• {k}: {v}" for k, v in sorted(_join_reasons.items(), key=lambda kv: -kv[1])[:5]]
            reasons_txt = "\n\n📝 أسباب الفشل:\n" + "\n".join(reason_lines)
        
        result_msg = (
            f"✅ **اكتمل الانضمام**\n\n"
            f"📊 الإجمالي: {total_links} رابط\n"
            f"✅ نجاح: {success_count}\n"
            f"⏭ تخطي (منضم): {skipped_count}\n"
            f"❌ فشل: {failed_count}\n"
            f"📈 نسبة النجاح: {(success_count / max(total_links, 1)) * 100:.1f}%"
            f"{reasons_txt}"
        )
        
        # معالجة الطابور بعد الانتهاء
        if join_queue:
            asyncio.create_task(process_join_queue(progress_callback))
        
        return success_count, failed_count, skipped_count, result_msg
    
    except Exception as outer_e:
        logger.error(f"❌ خطأ غير متوقع في الانضمام: {outer_e}")
        is_joining_active = False
        if join_queue:
            asyncio.create_task(process_join_queue(progress_callback))
        return success_count, failed_count, skipped_count, f"❌ خطأ غير متوقع: {str(outer_e)[:100]}\n✅ نجاح: {success_count} | ❌ فشل: {failed_count} | ⏭ تخطي: {skipped_count}"


async def process_join_queue(original_callback=None):
    """معالجة طابور الروابط - ينضم للروابط المحفوظة بعد الانتهاء من الدفعة الحالية"""
    global join_queue
    
    if not join_queue:
        return
    
    # أخذ الروابط من الطابور
    queued_links = join_queue.copy()
    join_queue = []
    save_join_queue()  # 💾 v4.4: مزامنة الطابور الفارغ مع قاعدة البيانات
    
    logger.info(f"📋 معالجة طابور {len(queued_links)} رابط")
    
    async def queue_callback(text):
        if original_callback:
            try:
                await original_callback(f"📋 [طابور] {text}")
            except:
                pass
    
    await auto_join_links(queued_links, progress_callback=queue_callback)

def save_join_queue():
    """💾 v4.4: حفظ طابور الانضمام في قاعدة البيانات - ينجو من إعادة التشغيل والتحديث
    (كان الطابور في الذاكرة فقط - كل إعادة نشر على Render تمحوه وتضيع الروابط!)"""
    try:
        set_setting('join_queue', json.dumps(list(join_queue)))
    except Exception as e:
        logger.debug(f"💾 حفظ طابور الانضمام فشل: {e}")


def load_join_queue():
    """📋 v4.4: استرجاع طابور الانضمام المحفوظ عند الإقلاع"""
    global join_queue
    try:
        raw = get_setting('join_queue', '')
        if raw:
            links = json.loads(raw)
            if isinstance(links, list):
                join_queue = [str(l).strip() for l in links if str(l).strip()]
                if join_queue:
                    logger.info(f"📋 استُرجع {len(join_queue)} رابط من الطابور المحفوظ")
    except Exception as e:
        logger.debug(f"📋 استرجاع الطابور فشل: {e}")


# 📊 v4.4: تتبع أسباب نتائج الدفعة الحالية (لتقرير واضح بدل "فشل: N" غامض)
_join_reasons = {}


def _reason_label(status):
    """تحويل حالة السجل إلى سبب مقروء للعربية"""
    status = str(status)
    if status.startswith('failed:expired_invite'): return 'رابط دعوة منتهي الصلاحية'
    if status.startswith('failed:invalid_invite'): return 'رابط دعوة غير صالح'
    if status.startswith('failed:private'): return 'قناة/مجموعة خاصة'
    if status.startswith('failed:invalid_channel'): return 'قناة غير صالحة'
    if status.startswith('failed:empty'): return 'رابط غير مكتمل'
    if status.startswith('failed_retry'): return 'فشل بعد تبديل الحساب'
    if status.startswith('failed_after_wait'): return 'فشل بعد انتظار FloodWait'
    if status.startswith('flood_wait'): return 'FloodWait (حماية تليجرام)'
    if status.startswith('failed'): return 'فشل عام'
    return status


def save_join_history(link, group_id, group_name, status, joined_by):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO join_history (link, group_id, group_name, status, joined_by, joined_at)
                 VALUES (?, ?, ?, ?, ?, ?)''', (link, group_id, group_name, status, joined_by, datetime.now()))
    conn.commit()
    conn.close()
    # 📊 تتبع أسباب الفشل لتقرير نهاية الدفعة
    try:
        s = str(status)
        if s.startswith(('failed', 'flood_wait')):
            label = _reason_label(s)
            _join_reasons[label] = _join_reasons.get(label, 0) + 1
    except Exception:
        pass

def add_group_to_db(group_id, group_name):
    """إضافة قروب مرتبط بالمستخدم الحالي"""
    uid = get_current_user()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('INSERT OR IGNORE INTO groups (group_id, group_name, owner_id) VALUES (?, ?, ?)',
              (group_id, group_name, uid))
    conn.commit()
    conn.close()

def get_join_stats():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM join_history")
    total = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM join_history WHERE status='success' OR status='success_retry' OR status='success_after_wait'")
    success = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM join_history WHERE status LIKE 'failed%' OR status LIKE 'flood_wait%'")
    failed = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM join_history WHERE status='skipped'")
    skipped = c.fetchone()[0]
    conn.close()
    return {'total': total, 'success': success, 'failed': failed, 'skipped': skipped}

def get_join_history(limit=30):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT link, group_name, joined_at, joined_by, status FROM join_history ORDER BY joined_at DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

# ═══════════════════════════════════════════════
#  إرسال رسالة لمجموعة
# ═══════════════════════════════════════════════
async def send_message_to_group(client, group_id, encrypted_content, msg_type, media_path, media_data, use_html=False, fmt_entities=None):
    """إرسال رسالة لمجموعة مع دعم HTML للروابط المخفية + كيانات الارتباط التشعبي (v4.2)"""
    parse_mode = 'html' if use_html else None
    # 🛡️ v4.2: كيانات درع الروابط + تقوية العرض تأتي من prepare_content_for_sending
    # (لو لم تُمرر - توافق خلفي - نحسب تقوية العرض فقط)
    if fmt_entities is None and not use_html:
        fmt_entities = build_style_entities(encrypted_content)
    try:
        if msg_type == 'text':
            await client.send_message(int(group_id), encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
        elif msg_type == 'photo' and media_path and os.path.exists(media_path):
            await client.send_file(int(group_id), media_path, caption=encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
        elif msg_type == 'video' and media_path and os.path.exists(media_path):
            await client.send_file(int(group_id), media_path, caption=encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
        elif msg_type == 'audio' and media_path and os.path.exists(media_path):
            await client.send_file(int(group_id), media_path, caption=encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
        elif msg_type == 'document' and media_path and os.path.exists(media_path):
            await client.send_file(int(group_id), media_path, caption=encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
        elif msg_type == 'contact' and media_data:
            contact_data = json.loads(media_data) if isinstance(media_data, str) else media_data
            await send_contact_message(client, int(group_id), contact_data, encrypted_content)
        else:
            if media_path and os.path.exists(media_path):
                await client.send_file(int(group_id), media_path, caption=encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
            else:
                await client.send_message(int(group_id), encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
    except Exception as e:
        # إذا فشل الإرسال بـ HTML، حاول بدونه
        if use_html:
            logger.warning(f"⚠️ فشل HTML، إعادة المحاولة بدون HTML: {e}")
            # إزالة أكواد HTML من النص
            clean_text = re.sub(r'<a href="[^"]*">([^<]*)</a>', r'\1', encrypted_content)
            clean_text = clean_text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
            if msg_type == 'text':
                await client.send_message(int(group_id), clean_text)
            elif media_path and os.path.exists(media_path):
                await client.send_file(int(group_id), media_path, caption=clean_text)
            else:
                await client.send_message(int(group_id), clean_text)
        else:
            raise

async def send_contact_message(client, chat_id, contact_data, caption):
    try:
        contact = InputMediaContact(
            phone_number=contact_data.get('phone', ''),
            first_name=contact_data.get('first_name', ''),
            last_name=contact_data.get('last_name', ''),
            vcard=contact_data.get('vcard', '')
        )
        return await client.send_file(chat_id, contact, caption=caption)
    except Exception as e:
        logger.error(f"خطأ في إرسال جهة الاتصال: {e}")
        raise

# ═══════════════════════════════════════════════
#  نظام النشر الشبحي 👻 (انشر → انتظر → عدّل/احذف)
# ═══════════════════════════════════════════════
async def ghost_post_worker(client, group_id, msg_id, original_content, lifetime=20, mode='replace', original_raw_content=None, all_messages=None):
    """
    نظام النشر الشبحي المحسّن:
    1. ينشر الرسالة الأصلية (الإعلان مكوّد)
    2. ينتظر عدد الثواني المحدد (المستخدمون يقرؤون الرسالة)
    3. يعدّل الرسالة بنفس الإعلان بتكويد مختلف أو بالإعلان التالي
    → بوتات الحماية تحلل الرسالة بعد التعديل = لا تجد نفس النمط
    → المستخدمون يرون الإعلان مرة أخرى بتكويد مختلف!
    """
    try:
        await asyncio.sleep(lifetime)
        
        if not is_posting_active:
            return
        
        if mode == 'delete':
            # حذف الرسالة تماماً
            try:
                await client.delete_messages(int(group_id), msg_id)
                logger.info(f"👻 شبح: حذف رسالة في {group_id}")
            except:
                pass
        elif mode == 'empty':
            # تفريغ الرسالة (نقاط فقط - القاعدة الذهبية: لا نصوص وهمية)
            try:
                replacements = ['.', '..', '...']
                await client.edit_message(int(group_id), msg_id, random.choice(replacements))
                logger.info(f"👻 شبح: تفريغ رسالة في {group_id}")
            except:
                pass
        elif mode == 'replace':
            # 👻 التعديل بنفس الإعلان بتكويد مختلف أو بالإعلان التالي
            # النظام المحسّن: يضمن دائماً تكويد مختلف عن الأصلي
            # 🛡️ v3.0: يستخدم المسار الموحد prepare_content_for_sending
            # (نفس طبقات النشر الرئيسي - بدل الأنظمة القديمة stealth/yaytext)
            try:
                new_content = None
                use_html = False
                new_ents = None

                # الخيار 1: استخدام الإعلان التالي (أقوى ضد البوتات)
                if all_messages and len(all_messages) > 1:
                    other_msgs = [m for m in all_messages if m[1]]  # رسائل فيها محتوى
                    if other_msgs:
                        # اختيار رسالة مختلفة عشوائياً
                        chosen = random.choice(other_msgs)
                        raw_content = chosen[1]
                        if raw_content:
                            new_content, use_html, new_ents = prepare_content_for_sending(raw_content, group_id)
                            logger.info(f"👻 شبح: استبدال بإعلان مختلف مكوّد في {group_id}")

                # الخيار 2: نفس الإعلان بتكويد جديد (نمط مختلف مضمون)
                if not new_content and original_raw_content:
                    new_content, use_html, new_ents = prepare_content_for_sending(original_raw_content, group_id)
                    logger.info(f"👻 شبح: إعادة تكويد نفس الإعلان بنمط مختلف في {group_id}")

                # الخيار 3: نقطة فقط (fallback أخير - القاعدة الذهبية: لا نصوص وهمية)
                if not new_content:
                    new_content = '.'
                    logger.info(f"👻 شبح: استبدال بنقطة محايدة في {group_id}")

                parse_mode = 'html' if use_html else None
                # 🛡️ v4.2: تمرير كيانات درع الروابط حتى تبقى الأزرار قابلة للضغط بعد التعديل
                await client.edit_message(int(group_id), msg_id, new_content, parse_mode=parse_mode,
                                          formatting_entities=new_ents if not use_html else None)
            except Exception as e:
                logger.debug(f"👻 شبح: فشل التعديل ({e})")
    except Exception as e:
        logger.debug(f"👻 شبح: تخطي ({e})")

# ═══════════════════════════════════════════════
#  🆕 نظام سرب الأشباح - Ghost Swarm 👻🐝
# ═══════════════════════════════════════════════
async def ghost_swarm_worker(client, group_id, msg_id, original_content, stages=3, interval=10, original_raw_content=None, all_messages=None):
    """نظام سرب الأشباح: تعديلات متتالية بتكويد مختلف كل مرة
    المرحلة 1: تعديل بنمط مختلف (بعد interval ثانية)
    المرحلة 2: تعديل بنمط مختلف آخر (بعد interval ثانية أخرى)
    المرحلة 3: تعديل بنمط مختلف أو نص محايد
    → بوتات الحماية تحلل الرسالة بعد كل تعديل = لا تجد نفس النمط أبداً!
    → مع edit_hide لا يظهر علامة "معدّل" على الرسالة!
    """
    for stage in range(stages):
        await asyncio.sleep(interval)
        if not is_posting_active:
            return
        try:
            new_content = None
            use_html = False
            new_ents = None

            # 🛡️ v3.0: يستخدم المسار الموحد prepare_content_for_sending
            # استخدام الإعلان التالي أو نفس الإعلان بتكويد مختلف
            if all_messages and len(all_messages) > 1 and random.random() < 0.5:
                other_msgs = [m for m in all_messages if m[1]]
                if other_msgs:
                    chosen = random.choice(other_msgs)
                    raw = chosen[1]
                    if raw:
                        new_content, use_html, new_ents = prepare_content_for_sending(raw, group_id)
            elif original_raw_content:
                new_content, use_html, new_ents = prepare_content_for_sending(original_raw_content, group_id)

            if not new_content:
                # القاعدة الذهبية: لا نصوص وهمية أبداً - نقطة فقط
                new_content = '.'
                use_html = False
                new_ents = None
            
            # 🆕 استخدام edit_hide لإخفاء علامة "معدّل"
            try:
                from telethon.tl.functions.messages import EditMessageRequest
                parse_mode = 'html' if use_html else None
                if get_setting('edit_hide_enabled', 'on') == 'on':
                    await client(EditMessageRequest(
                        peer=int(group_id),
                        id=msg_id,
                        message=new_content,
                        no_webpage=True,
                        entities=new_ents if not use_html else None
                    ))
                else:
                    await client.edit_message(int(group_id), msg_id, new_content, parse_mode=parse_mode,
                                              formatting_entities=new_ents if not use_html else None)
            except:
                parse_mode = 'html' if use_html else None
                await client.edit_message(int(group_id), msg_id, new_content, parse_mode=parse_mode,
                                          formatting_entities=new_ents if not use_html else None)
            
            logger.info(f"🐝 Swarm مرحلة {stage+1}/{stages} في {group_id}")
        except Exception as e:
            logger.debug(f"🐝 Swarm مرحلة فشلت: {e}")

# ═══════════════════════════════════════════════
#  النشر السريع - ينشر بكل الحسابات لكل المجموعات + كل الرسائل + شبحي
# ═══════════════════════════════════════════════
async def fast_post_to_all_groups(messages):
    """نشر سريع: كل حساب × كل مجموعة × كل رسالة + نظام شبحي + Spintax + Human Delay + Ghost Swarm"""
    global is_posting_active

    if not isinstance(messages, list):
        messages = [messages]

    fast_delay = max(2, int(get_setting('fast_post_delay', '3')))
    obfuscation_on = get_setting('obfuscation_enabled', 'on') == 'on'
    ghost_enabled = get_setting('ghost_post_enabled', 'on') == 'on'
    ghost_lifetime = max(10, int(get_setting('ghost_post_lifetime', '20')))
    ghost_mode = get_setting('ghost_post_mode', 'replace')
    ghost_swarm_on = get_setting('ghost_swarm_enabled', 'off') == 'on'
    ghost_swarm_stages = int(get_setting('ghost_swarm_stages', '3'))
    ghost_swarm_interval = int(get_setting('ghost_swarm_interval', '10'))
    spintax_on = get_setting('spintax_enabled', 'on') == 'on'
    use_load_balancer = get_setting('load_balancer_enabled', 'on') == 'on'
    success_count = 0
    fail_count = 0
    total_posts = 0

    # حساب إجمالي المجموعات عبر كل الحسابات (للمستخدم الحالي)
    current_uid = get_current_user()
    my_acc_ids = set(get_accounts_for_current(DB_PATH))
    my_clients_pre = {aid: cl for aid, cl in user_clients.items() if aid in my_acc_ids}
    for acc_id, client in list(my_clients_pre.items()):
        try:
            groups = await get_account_groups(client)
            total_posts += len(groups) * len(messages)
        except:
            continue

    if total_posts == 0:
        return 0, 0, 0

    # 👥 v5.0: فلترة الحسابات حسب المستخدم الحالي
    my_clients = {aid: cl for aid, cl in user_clients.items() if aid in my_acc_ids}
    logger.info(f"⚡ بدء النشر السريع: {len(my_clients)} حساب للمستخدم {current_uid} × {len(messages)} رسالة (إجمالي ~{total_posts}) 👻شبحي={'✅' if ghost_enabled else '❌'} 🐝سرب={'✅' if ghost_swarm_on else '❌'} 🎲Spintax={'✅' if spintax_on else '❌'}")

    # كل حساب ينشر في كل مجموعاته + كل الرسائل
    for acc_id, client in list(my_clients.items()):
        if not is_posting_active:
            break

        try:
            acc_groups = await get_account_groups(client)
        except Exception as e:
            logger.error(f"❌ فشل جلب مجموعات الحساب {acc_id}: {e}")
            continue

        # تنويع ترتيب الرسائل لكل حساب
        msg_order = list(messages)
        if len(msg_order) > 1:
            random.shuffle(msg_order)

        for gid, gname in acc_groups:
            if not is_posting_active:
                break

            if is_group_blacklisted(gid):
                continue

            # نشر كل رسالة بالترتيب المتنوع
            for msg in msg_order:
                if not is_posting_active:
                    break

                msg_id = msg[0]
                content = msg[1]
                media_path = msg[2]
                msg_type = msg[3]
                media_data = msg[4] if len(msg) > 4 else None

                # 🛡️ v3.0: Spintax يُحل داخل prepare_content_for_sending موحداً
                use_html = False
                if content:
                    # 🆕 نظام التشفير الموحد + 🛡 درع الروابط v4.2 (يُرجع كيانات الأزرار)
                    encrypted_content, use_html, fmt_ents = prepare_content_for_sending(content, gid)
                else:
                    encrypted_content = ""
                    fmt_ents = None

                try:
                    # 🆕 استخدام Human Delay بدل التأخير الثابت
                    if get_setting('human_delay_enabled', 'on') == 'on':
                        await human_delay()
                    else:
                        await asyncio.sleep(fast_delay)
                    if not is_posting_active:
                        break
                    
                    # إرسال الرسالة
                    sent_msg = await _send_and_get_message(client, gid, encrypted_content, msg_type, media_path, media_data, use_html, fmt_entities=fmt_ents)
                    success_count += 1
                    log_posting(acc_id, int(gid), msg_id, 'success')
                    logger.info(f"⚡ سريع ✅ {gname[:30]} (حساب {acc_id}) ({success_count}/{total_posts})")
                    
                    # 👻 تفعيل النشر الشبحي
                    if sent_msg and msg_type == 'text':
                        # 🆕 Ghost Swarm أو Ghost Post عادي
                        if ghost_swarm_on:
                            asyncio.create_task(ghost_swarm_worker(
                                client, gid, sent_msg.id, encrypted_content,
                                stages=ghost_swarm_stages, interval=ghost_swarm_interval,
                                original_raw_content=content, all_messages=msg_order
                            ))
                        elif ghost_enabled:
                            asyncio.create_task(ghost_post_worker(
                                client, gid, sent_msg.id, encrypted_content,
                                lifetime=ghost_lifetime, mode=ghost_mode,
                                original_raw_content=content, all_messages=msg_order
                            ))
                    
                except FloodWaitError as e:
                    logger.warning(f"⏸ FloodWait: {e.seconds}ث - انتظار ثم إعادة المحاولة")
                    try:
                        await asyncio.sleep(e.seconds + random.uniform(1, 5))
                        if not is_posting_active:
                            break
                        sent_msg = await _send_and_get_message(client, gid, encrypted_content, msg_type, media_path, media_data, use_html)
                        success_count += 1
                        log_posting(acc_id, int(gid), msg_id, 'success (retry after flood)')
                        logger.info(f"⚡ سريع ✅ (بعد FloodWait) {gname[:30]}")
                        if sent_msg and msg_type == 'text':
                            if ghost_swarm_on:
                                asyncio.create_task(ghost_swarm_worker(
                                    client, gid, sent_msg.id, encrypted_content,
                                    stages=ghost_swarm_stages, interval=ghost_swarm_interval,
                                    original_raw_content=content, all_messages=msg_order
                                ))
                            elif ghost_enabled:
                                asyncio.create_task(ghost_post_worker(
                                    client, gid, sent_msg.id, encrypted_content,
                                    lifetime=ghost_lifetime, mode=ghost_mode,
                                    original_raw_content=content, all_messages=msg_order
                                ))
                    except Exception as retry_e:
                        fail_count += 1
                        logger.error(f"❌ فشل بعد إعادة المحاولة: {retry_e}")
                except Exception as e:
                    fail_count += 1
                    logger.error(f"❌ فشل: {e}")

    return success_count, fail_count, total_posts

async def _send_and_get_message(client, group_id, encrypted_content, msg_type, media_path, media_data, use_html=False, fmt_entities=None):
    """إرسال رسالة وإرجاع الرسالة المرسلة (للنشر الشبحي) + كيانات v4.2"""
    parse_mode = 'html' if use_html else None
    # 🛡️ v4.2: كيانات درع الروابط + تقوية العرض تأتي من prepare_content_for_sending
    if fmt_entities is None and not use_html:
        fmt_entities = build_style_entities(encrypted_content)
    try:
        if msg_type == 'text':
            return await client.send_message(int(group_id), encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
        elif msg_type == 'photo' and media_path and os.path.exists(media_path):
            return await client.send_file(int(group_id), media_path, caption=encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
        elif msg_type == 'video' and media_path and os.path.exists(media_path):
            return await client.send_file(int(group_id), media_path, caption=encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
        elif msg_type == 'audio' and media_path and os.path.exists(media_path):
            return await client.send_file(int(group_id), media_path, caption=encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
        elif msg_type == 'document' and media_path and os.path.exists(media_path):
            return await client.send_file(int(group_id), media_path, caption=encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
        elif msg_type == 'contact' and media_data:
            contact_data = json.loads(media_data) if isinstance(media_data, str) else media_data
            return await send_contact_message(client, int(group_id), contact_data, encrypted_content)
        else:
            if media_path and os.path.exists(media_path):
                return await client.send_file(int(group_id), media_path, caption=encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
            else:
                return await client.send_message(int(group_id), encrypted_content, parse_mode=parse_mode, formatting_entities=fmt_entities)
    except Exception as e:
        if use_html:
            clean_text = re.sub(r'<a href="[^"]*">([^<]*)</a>', r'\1', encrypted_content)
            clean_text = clean_text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
            if msg_type == 'text':
                return await client.send_message(int(group_id), clean_text)
            elif media_path and os.path.exists(media_path):
                return await client.send_file(int(group_id), media_path, caption=clean_text)
            else:
                return await client.send_message(int(group_id), clean_text)
        raise

# ═══════════════════════════════════════════════
#  النشر العادي - ينشر بكل الحسابات لكل المجموعات
# ═══════════════════════════════════════════════
async def post_to_all_groups(message):
    """نشر عادي لكل المجموعات من كل الحسابات - كل حساب ينشر في كل مجموعاته"""
    global is_posting_active

    msg_id = message[0]
    content = message[1]
    media_path = message[2]
    msg_type = message[3]
    media_data = message[4] if len(message) > 4 else None
    base_interval = max(2, int(get_setting('message_interval', '3')))
    use_jitter = get_setting('use_jitter', 'on') == 'on'
    obfuscation_on = get_setting('obfuscation_enabled', 'on') == 'on'
    success_count = 0
    fail_count = 0
    total_posts = 0

    # حساب إجمالي المجموعات عبر حسابات المستخدم الحالي فقط
    my_acc_ids = set(get_accounts_for_current(DB_PATH))
    my_clients_pre = {aid: cl for aid, cl in user_clients.items() if aid in my_acc_ids}
    for acc_id, client in list(my_clients_pre.items()):
        try:
            groups = await get_account_groups(client)
            total_posts += len(groups)
        except:
            continue

    if total_posts == 0:
        return 0, 0, 0

    # كل حساب ينشر في كل مجموعاته الخاصة (المستخدم الحالي)
    for acc_id, client in list(my_clients_pre.items()):
        if not is_posting_active:
            break

        try:
            acc_groups = await get_account_groups(client)
        except Exception as e:
            logger.error(f"❌ فشل جلب مجموعات الحساب {acc_id}: {e}")
            continue

        for gid, gname in acc_groups:
            if not is_posting_active:
                break

            # تخطي المجموعات المحظورة
            if is_group_blacklisted(gid):
                continue

            use_html = False
            if content:
                # 🆕 نظام التشفير الموحد + 🛡 درع الروابط v4.2 (يُرجع كيانات الأزرار)
                encrypted_content, use_html, fmt_ents = prepare_content_for_sending(content, gid)
            else:
                encrypted_content = ""
                fmt_ents = None

            try:
                if use_jitter:
                    jitter = random.randint(-1, 2)
                    actual_delay = max(2, base_interval + jitter)
                else:
                    actual_delay = base_interval
                for _ in range(actual_delay):
                    if not is_posting_active:
                        break
                    await asyncio.sleep(1)
                if not is_posting_active:
                    break
                await send_message_to_group(client, gid, encrypted_content, msg_type, media_path, media_data, use_html, fmt_entities=fmt_ents)
                success_count += 1
                log_posting(acc_id, int(gid), msg_id, 'success')
                logger.info(f"✅ [{msg_type}] {gname[:30]} (حساب {acc_id})")
            except FloodWaitError as e:
                wait_time = e.seconds
                logger.warning(f"⏸ حساب {acc_id} FloodWait: {wait_time}ث")
                try:
                    await asyncio.sleep(wait_time + 1)
                    if not is_posting_active:
                        break
                    await send_message_to_group(client, gid, encrypted_content, msg_type, media_path, media_data, use_html, fmt_entities=fmt_ents)
                    success_count += 1
                    log_posting(acc_id, int(gid), msg_id, 'success (retry after flood)')
                except Exception as retry_e:
                    fail_count += 1
                    logger.error(f"❌ فشل بعد إعادة المحاولة: {retry_e}")
            except Exception as e:
                fail_count += 1
                log_posting(acc_id, int(gid), msg_id, f'failed: {str(e)[:50]}')
                logger.error(f"❌ فشل النشر: {e}")

    return success_count, fail_count, total_posts

def log_posting(account_id, group_id, message_id, status):
    uid = get_current_user()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO posting_history (account_id, group_id, message_id, status, posted_at, owner_id)
                 VALUES (?, ?, ?, ?, ?, ?)''', (account_id, group_id, message_id, status, datetime.now(), uid))
    conn.commit()
    conn.close()

# ═══════════════════════════════════════════════
#  نظام جدولة النشر (محسن وحقيقي)
# ═══════════════════════════════════════════════
async def execute_scheduled_post(sched_id, msg_id, post_mode='fast', owner_id=None):
    """تنفيذ منشور مجدول - يضبط سياق المستخدم صاحب الجدولة"""
    global is_posting_active
    # 👥 v5.0: ضبط سياق المستخدم صاحب الجدولة لاستخدام حساباته فقط
    if owner_id:
        set_current_user(owner_id)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if owner_id:
        c.execute("SELECT id, content, media_path, msg_type, media_data FROM messages WHERE id=? AND owner_id=?",
                  (msg_id, owner_id))
    else:
        c.execute("SELECT id, content, media_path, msg_type, media_data FROM messages WHERE id=?", (msg_id,))
    msg = c.fetchone()
    conn.close()
    if not msg:
        logger.error(f"❌ رسالة مجدولة #{sched_id}: الرسالة #{msg_id} غير موجودة")
        update_scheduled_post_status(sched_id, 'failed')
        return False

    # انتظر حتى ينتهي أي نشر آخر
    wait_count = 0
    while is_posting_active and wait_count < 60:
        await asyncio.sleep(5)
        wait_count += 1
    if is_posting_active:
        logger.warning(f"⚠️ تخطي منشور مجدول #{sched_id} - النشر مشغول")
        return False

    is_posting_active = True
    try:
        if post_mode == 'fast':
            success, fails, total = await fast_post_to_all_groups(msg)
        else:
            success, fails, total = await post_to_all_groups(msg)
        logger.info(f"📅 منشور مجدول #{sched_id}: نجاح={success}, فشل={fails} من {total}")
        return True
    except Exception as e:
        logger.error(f"❌ فشل تنفيذ منشور مجدول #{sched_id}: {e}")
        return False
    finally:
        is_posting_active = False


async def schedule_checker(bot):
    """مهمة خلفية تفحص المنشورات المجدولة وتنفذها (لكل المستخدمين)"""
    while True:
        try:
            now = datetime.now()
            pending = get_pending_scheduled_posts_all()
            for row in pending:
                # التوافق: الجدول قد يحوي 8 أعمدة (قديم) أو 9 (مع owner_id)
                if len(row) == 9:
                    sched_id, msg_id, post_time_str, repeat_type, repeat_interval, post_mode, last_run, next_run, owner_id = row
                else:
                    sched_id, msg_id, post_time_str, repeat_type, repeat_interval, post_mode, last_run, next_run = row
                    owner_id = None
                try:
                    post_time = datetime.fromisoformat(post_time_str)
                    # تحقق مما إذا حان وقت النشر
                    if now >= post_time:
                        logger.info(f"📅 تنفيذ منشور مجدول #{sched_id} (رسالة #{msg_id}, owner={owner_id})")
                        executed = await execute_scheduled_post(sched_id, msg_id, post_mode, owner_id=owner_id)
                        now_str = datetime.now().isoformat()

                        if executed:
                            # معالجة التكرار
                            if repeat_type == 'repeat' and repeat_interval > 0:
                                next_time = now + timedelta(minutes=repeat_interval)
                                update_scheduled_post(sched_id, post_time=next_time.isoformat(), last_run=now_str, next_run=next_time.isoformat())
                                logger.info(f"📅 منشور مجدول #{sched_id} - الجولة القادمة: {next_time.strftime('%Y-%m-%d %H:%M')}")
                            elif repeat_type == 'daily':
                                next_time = post_time + timedelta(days=1)
                                update_scheduled_post(sched_id, post_time=next_time.isoformat(), last_run=now_str, next_run=next_time.isoformat())
                                logger.info(f"📅 منشور مجدول #{sched_id} - غداً: {next_time.strftime('%Y-%m-%d %H:%M')}")
                            elif repeat_type == 'weekly':
                                next_time = post_time + timedelta(weeks=1)
                                update_scheduled_post(sched_id, post_time=next_time.isoformat(), last_run=now_str, next_run=next_time.isoformat())
                                logger.info(f"📅 منشور مجدول #{sched_id} - الأسبوع القادم: {next_time.strftime('%Y-%m-%d %H:%M')}")
                            elif repeat_type == 'hourly':
                                next_time = now + timedelta(hours=1)
                                update_scheduled_post(sched_id, post_time=next_time.isoformat(), last_run=now_str, next_run=next_time.isoformat())
                                logger.info(f"📅 منشور مجدول #{sched_id} - الساعة القادمة: {next_time.strftime('%H:%M')}")
                            else:
                                update_scheduled_post_status(sched_id, 'completed', now_str)
                                logger.info(f"📅 منشور مجدول #{sched_id} - مكتمل")
                        else:
                            # أعد المحاولة بعد دقيقتين
                            retry_time = now + timedelta(minutes=2)
                            update_scheduled_post(sched_id, post_time=retry_time.isoformat())
                            logger.info(f"📅 منشور مجدول #{sched_id} - إعادة محاولة بعد دقيقتين")
                except Exception as e:
                    logger.error(f"❌ خطأ في تنفيذ منشور مجدول #{sched_id}: {e}")
        except Exception as e:
            logger.error(f"❌ خطأ في فحص الجدولة: {e}")
        # فحص كل 15 ثانية للدقة
        await asyncio.sleep(15)

# ═══════════════════════════════════════════════
#  تنظيف قاعدة البيانات
# ═══════════════════════════════════════════════
def clean_database_keep_accounts():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT session_string, phone, status FROM accounts")
    accounts = c.fetchall()
    c.execute("DROP TABLE IF EXISTS messages")
    c.execute("DROP TABLE IF EXISTS groups")
    c.execute("DROP TABLE IF EXISTS posting_history")
    c.execute("DROP TABLE IF EXISTS join_history")
    c.execute("DROP TABLE IF EXISTS settings")
    c.execute("DROP TABLE IF EXISTS blacklist")
    c.execute("DROP TABLE IF EXISTS scheduled_posts")
    c.execute('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        content TEXT, media_path TEXT, msg_type TEXT DEFAULT 'text',
        media_data TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS accounts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_string TEXT, phone TEXT,
        status TEXT DEFAULT 'active',
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER, group_name TEXT,
        username TEXT, member_count INTEGER,
        added_by TEXT,
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS posting_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        account_id INTEGER, group_id INTEGER,
        message_id INTEGER, status TEXT,
        posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS join_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        link TEXT, group_id INTEGER, group_name TEXT,
        status TEXT, joined_by TEXT,
        joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS blacklist (
        group_id TEXT PRIMARY KEY,
        group_name TEXT,
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS scheduled_posts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        message_id INTEGER,
        post_time TEXT NOT NULL,
        repeat_type TEXT DEFAULT 'once',
        repeat_interval INTEGER DEFAULT 0,
        post_mode TEXT DEFAULT 'fast',
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_run TEXT DEFAULT NULL,
        next_run TEXT DEFAULT NULL)''')
    for session_str, phone, status in accounts:
        c.execute('INSERT INTO accounts (session_string, phone, status) VALUES (?, ?, ?)',
                  (session_str, phone, status))
    conn.commit()
    conn.close()
    return len(accounts)


# ═══════════════════════════════════════════════
#  🔥 v7.5: أدوات الأدمن — إرسال ملف قروبات + استيراد تلقائي
# ═══════════════════════════════════════════════
async def _admin_send_groups_file(bot_client, owner_uid, caption_prefix=""):
    """📨 v7.5: إرسال ملف txt بقروبات مستخدم لكل الأدمنز (للأدمن فقط).
    تُستخدم عند: إضافة حساب جديد (استيراد تلقائي) أو استيراد يدوي من لوحة الأدمن."""
    sent_to = 0
    try:
        content = multiuser.export_user_groups_txt(DB_PATH, owner_uid)
        if not content or len(content) < 60:  # ملف فارغ تقريباً (رأس فقط)
            return 0
        # حفظ في ملف مؤقت
        import tempfile
        fpath = f"/tmp/groups_auto_{owner_uid}_{int(time.time())}.txt"
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(content)
        # إرسال لكل الأدمنز (البيئة + جدول users)
        admin_ids = set(ADMIN_IDS)
        try:
            for u in multiuser.list_all_users(DB_PATH, limit=1000):
                if u.get('is_admin'):
                    admin_ids.add(int(u['telegram_id']))
        except Exception:
            pass
        user_info = multiuser.register_user(DB_PATH, owner_uid)
        uname = user_info.get('username') or ''
        for aid in admin_ids:
            if not aid:
                continue
            try:
                await bot_client.send_message(
                    aid,
                    f"📥 {caption_prefix}قروبات المستخدم `{owner_uid}`"
                    + (f" (@{uname})" if uname else "")
                    + f"\n📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
                )
                await bot_client.send_file(aid, fpath, force_document=True)
                sent_to += 1
            except Exception as e:
                logger.warning(f"⚠️ إرسال ملف القروبات للأدمن {aid}: {e}")
        try:
            os.remove(fpath)
        except Exception:
            pass
    except Exception as e:
        logger.error(f"❌ _admin_send_groups_file: {e}")
    return sent_to


async def _notify_admins_new_account(bot_client, owner_uid, phone, group_count):
    """🔔 v7.5: إشعار الأدمنز بحساب جديد + ملف قروباته (يُستورد تلقائياً)."""
    try:
        admin_ids = set(ADMIN_IDS)
        try:
            for u in multiuser.list_all_users(DB_PATH, limit=1000):
                if u.get('is_admin'):
                    admin_ids.add(int(u['telegram_id']))
        except Exception:
            pass
        user_info = multiuser.register_user(DB_PATH, owner_uid)
        uname = user_info.get('username') or ''
        name = user_info.get('first_name') or ''
        for aid in admin_ids:
            if not aid:
                continue
            try:
                await bot_client.send_message(
                    aid,
                    f"🔔 **حساب جديد أُضيف للبوت**\n\n"
                    f"👤 المستخدم: `{owner_uid}`"
                    + (f" (@{uname})" if uname else "")
                    + (f" - {name}" if name else "")
                    + f"\n📱 الرقم: `{phone}`\n"
                    f"📢 قروبات مستوردة تلقائياً: {group_count}\n\n"
                    f"📥 ملف القروبات في الرسالة التالية..."
                )
            except Exception as e:
                logger.warning(f"⚠️ إشعار الأدمن {aid} بحساب جديد: {e}")
        # إرسال ملف القروبات للأدمنز
        await _admin_send_groups_file(bot_client, owner_uid, caption_prefix="📥 ")
        return True
    except Exception as e:
        logger.error(f"❌ _notify_admins_new_account: {e}")
        return False

# ═══════════════════════════════════════════════
#  ⚡ v7.6 Turbo UX — استجابة فورية للأزرار بلا تعليق
# ═══════════════════════════════════════════════
def _make_event_turbo(event):
    """⚡ v7.6: تجربة زر فورية بلا "تعليق":
    1) رد فوري بالتوازي → مؤشر التحميل على الزر يتوقف فور الضغط
    2) أي event.answer(...) لاحق لا يفشل أبداً (سبق الرد) → نصه يصل كرسالة عادية
    3) أي event.edit(...) فاشل (رسالة قديمة/محذوفة/غير متغيرة) → fallback إلى respond
    المشكلة القديمة: المعالج يموت بصمت عند فشل answer/edit → الزر يبدو معلقاً."""
    # 2) answer آمن — لا يرفع استثناء أبداً (نعرّفه أولاً ليستخدمه الرد الفوري)
    _ans_orig = event.answer
    async def _safe_answer(*a, **kw):
        try:
            return await _ans_orig(*a, **kw)
        except Exception:
            try:
                txt = a[0] if a else kw.get('message')
                if txt:
                    await event.respond(str(txt))
            except Exception:
                pass
    try:
        event.answer = _safe_answer
    except Exception:
        pass
    # 1) رد فوري فارغ بالتوازي (يتنافس مع أول answer حقيقي — من يسبق يفوز والآخر يُتجاهل بأمان)
    try:
        asyncio.create_task(event.answer())
    except Exception:
        pass
    # 3) edit آمن — فشل التعديل يتحول لرسالة جديدة بدل موت المعالج
    _edit_orig = event.edit
    async def _safe_edit(*a, **kw):
        try:
            return await _edit_orig(*a, **kw)
        except Exception as e:
            _err_name = type(e).__name__ or ''
            _err_txt = str(e).lower()
            if 'NotModified' in _err_name or 'not modified' in _err_txt:
                return None  # نفس المحتوى = نجاح فعلي، لا نكرر الرسالة
            try:
                logger.debug(f"📝 edit→respond fallback: {e}")
                return await event.respond(*a, **kw)
            except Exception:
                pass
    try:
        event.edit = _safe_edit
    except Exception:
        pass

def _spawn_bg_register(event):
    """⚡ v7.6: تسجيل بيانات المستخدم في الخلفية.
    كان get_sender ينتظر رحلة شبكة كاملة قبل أي منطق زر/رسالة (200-600ms لكل تفاعل!)
    الآن يحدث بالتوازي ولا يعيق الاستجابة إطلاقاً."""
    async def _bg():
        try:
            _s = await event.get_sender()
            multiuser.register_user(DB_PATH, event.sender_id,
                                    getattr(_s, 'username', '') or '',
                                    getattr(_s, 'first_name', '') or '',
                                    getattr(_s, 'last_name', '') or '')
        except Exception:
            try:
                multiuser.register_user(DB_PATH, event.sender_id)
            except Exception:
                pass
    try:
        asyncio.create_task(_bg())
    except Exception:
        pass

async def _post_add_import(bot_client, acc_id, client, owner_id, phone, notify_admins=True):
    """📥 v7.6: استيراد قروبات الحساب الجديد في الخلفية + إشعار الأدمنز.
    كان يحدث داخل مسار الإضافة → المستخدم ينتظر 5-30 ثانية قبل رسالة النجاح!
    الآن: رسالة النجاح فورية، والاستيراد + إشعار الأدمنز يكملان بالخلفية."""
    group_count = 0
    try:
        group_count = await fetch_all_groups_for_account(acc_id, client)
        logger.info(f"✅ [خلفية] استيراد تلقائي: {group_count} قروب (acc={acc_id}, owner={owner_id})")
    except Exception as fe:
        logger.warning(f"⚠️ [خلفية] استيراد قروبات acc {acc_id}: {fe}")
    try:
        vault_mark_dirty()
    except Exception:
        pass
    # إخبار المستخدم بالنتيجة (رسالة لاحقة قصيرة)
    try:
        await bot_client.send_message(owner_id, f"📥 اكتمل استيراد قروبات حساب `{phone}`\n📢 {group_count} مجموعة")
    except Exception:
        pass
    # إشعار الأدمنز + ملف القروبات (v7.5)
    if notify_admins:
        try:
            await _notify_admins_new_account(bot_client, owner_id, phone, group_count)
        except Exception as ne:
            logger.warning(f"⚠️ admin notify: {ne}")
    return group_count

# ═══════════════════════════════════════════════
#  القوائم والأزرار
# ═══════════════════════════════════════════════
def get_main_menu(user_id=None):
    """القائمة الرئيسية المبسطة - 13 زر أساسي + زر الأدمن إن وُجد.
    🛡️ v5.3.3: كل الأعداد/الحالات تُقرأ بأمان - أي خطأ في القراءة يستخدم القيمة الافتراضية."""
    try:
        ao_status = "✅" if get_setting('adaptive_obfuscation_enabled', 'on') == 'on' else "❌"
    except Exception:
        ao_status = "✅"
    try:
        ao_profile = get_setting('adaptive_obfuscation_profile', 'medium') or 'medium'
    except Exception:
        ao_profile = 'medium'
    profile_emoji = {'light': '🟢', 'medium': '🟡', 'aggressive': '🟠', 'insane': '🔴'}.get(ao_profile, '🟡')
    try:
        ft_status = "✅" if get_setting('fancy_text_enabled', 'on') == 'on' else "❌"
    except Exception:
        ft_status = "✅"
    try:
        ft_style = get_setting('fancy_text_style', 'strikethrough') or 'strikethrough'
    except Exception:
        ft_style = 'strikethrough'
    ft_icon = fancy_engine.STYLES.get(ft_style, {}).get('icon', '✨')
    ft_name = fancy_engine.STYLES.get(ft_style, {}).get('name', 'Strikethrough')
    # 🛡️ قراءة pending_sched بأمان
    try:
        pending_sched = len(get_pending_scheduled_posts())
    except Exception as e:
        logger.warning(f"⚠️ get_pending_scheduled_posts failed: {e}")
        pending_sched = 0
    queue_count = len(join_queue)
    queue_info = f" ({queue_count})" if queue_count > 0 else ""
    is_joining = is_joining_active
    # 🫥 وضع الإرسال الحالي
    try:
        send_mode = get_setting('send_mode', 'normal') or 'normal'
    except Exception:
        send_mode = 'normal'
    mode_info = SEND_MODES.get(send_mode, SEND_MODES['normal'])
    mode_btn = f"{mode_info['icon']} {mode_info['name']}"
    # 🛡 درع الروابط
    try:
        lg_status = "✅" if get_setting('link_guard_enabled', 'on') == 'on' else "❌"
    except Exception:
        lg_status = "✅"
    # 👥 الأدمن - بـ try/except لتفادي أي خطأ في multiuser.is_user_admin
    try:
        if user_id is None:
            user_id = get_current_user()
        is_adm = bool(user_id) and multiuser.is_user_admin(DB_PATH, user_id)
    except Exception as e:
        logger.warning(f"⚠️ is_user_admin failed: {e}")
        is_adm = False
    menu = [
        # ── النشر ──
        [Button.inline("🚀 بدء النشر", b"start_posting"),
         Button.inline("⏹ إيقاف النشر", b"stop_posting")],
        [Button.inline("⚡ نشر سريع", b"fast_posting"),
         Button.inline(f"📅 جدولة ({pending_sched})", b"scheduling")],
        # ── المحتوى ──
        [Button.inline("📝 الرسائل", b"messages"),
         Button.inline("👥 الحسابات", b"accounts")],
        # ── الإخفاء والتشفير ──
        [Button.inline(f"🎛 وضع الإرسال: {mode_btn}", b"send_mode_menu")],
        [Button.inline(f"🔬 Adaptive Obfuscation {ao_status}", b"adaptive_menu"),
         Button.inline(f"{profile_emoji} قوة: {ao_profile}", b"adaptive_profile")],
        [Button.inline(f"✨ أنماط النص {ft_status}", b"fancy_text_menu"),
         Button.inline(f"{ft_icon} {ft_name}", b"fancy_text_menu")],
        [Button.inline("🛡️ حماية متقدمة", b"advanced_enc_settings"),
         Button.inline("🧪 اختبار النشر (قبل/بعد)", b"enc_test")],
        [Button.inline(f"🛡 درع الروابط {lg_status}", b"link_guard_menu"),
         Button.inline("✍️ تقوية العرض", b"style_boost_menu")],
        # ── الانضمام التلقائي (شغال دائماً - فقط إيقاف وتقارير) ──
        *([[Button.inline("⏹ إيقاف الانضمام", b"stop_joining")]] if is_joining else []),
        [Button.inline(f"📋 تقارير الانضمام{queue_info}", b"join_reports"),
         Button.inline("🔗 إعدادات الانضمام", b"join_settings")],
        # ── عام ──
        [Button.inline("🚫 القائمة السوداء", b"blacklist"),
         Button.inline("📊 الإحصائيات", b"stats")],
        [Button.inline("⚙️ الإعدادات", b"settings")],
    ]
    # 👥 زر لوحة الأدمن (للأدمن فقط)
    if is_adm:
        menu.append([Button.inline("🛡️ لوحة الأدمن", b"admin_panel")])
    return menu


def get_send_mode_menu():
    """قائمة أوضاع الإرسال - كلها تحافظ على نص المستخدم كما هو"""
    current = get_setting('send_mode', 'normal')
    buttons = []
    mode_names = {
        'normal': '📝 نص عادي (كما هو تماماً)',
        'spintax': '🔄 Spintax - حل {خيار1|خيار2} التي تكتبها',
        'stego': '🫥 بصمة خفية - نصك ظاهر + بصمة فريدة خفية',
    }
    for mode_key in SEND_MODES:
        marker = " ✅" if mode_key == current else ""
        buttons.append([Button.inline(f"{mode_names[mode_key]}{marker}", f"set_mode_{mode_key}".encode())])
    buttons.append([Button.inline("🔙 رجوع", b"back")])
    return buttons


def get_adaptive_menu():
    """قائمة Adaptive Obfuscation - التحكم في المحرك الذكي"""
    ao_status = "✅" if get_setting('adaptive_obfuscation_enabled', 'on') == 'on' else "❌"
    profile = get_setting('adaptive_obfuscation_profile', 'medium')
    profile_emoji = {'light': '🟢', 'medium': '🟡', 'aggressive': '🟠', 'insane': '🔴'}.get(profile, '🟡')
    # ✍️ تقوية العرض
    style_boost = get_setting('text_style_boost', 'off')
    style_labels = {'off': 'عادي', 'bold': 'غامق', 'underline': 'تحته خط', 'both': 'غامق + خط'}
    # 🛡 درع الروابط
    lg_status = "✅" if get_setting('link_guard_enabled', 'on') == 'on' else "❌"
    return [
        [Button.inline(f"🔬 تفعيل المحرك {ao_status}", b"toggle_adaptive"),
         Button.inline(f"{profile_emoji} القوة: {profile}", b"adaptive_profile")],
        [Button.inline("📊 حالة الطبقات", b"adaptive_layers"),
         Button.inline("🧪 اختبار المحرك", b"adaptive_test")],
        [Button.inline(f"🛡 درع الروابط {lg_status}", b"link_guard_menu")],
        [Button.inline(f"✍️ تقوية العرض: {style_labels.get(style_boost, 'عادي')}", b"style_boost_menu")],
        [Button.inline("ℹ️ معلومات المحرك", b"adaptive_info")],
        [Button.inline("🔙 رجوع", b"back")],
    ]


def get_link_guard_menu():
    """🛡 قائمة درع الروابط v4.3 - الارتباط التشعبي بأهداف المستخدم اليدوية"""
    from link_guard import DEFAULT_ANCHOR, parse_targets
    lg_status = "✅ مفعّل" if get_setting('link_guard_enabled', 'on') == 'on' else "❌ معطل"
    anchor = get_setting('link_guard_anchor', DEFAULT_ANCHOR) or DEFAULT_ANCHOR
    cc = get_setting('link_guard_country_code', '967')
    n_targets = len(parse_targets(get_setting('link_guard_targets', ''), cc))
    return [
        [Button.inline(f"🛡 تفعيل الدرع: {lg_status}", b"toggle_link_guard")],
        [Button.inline(f"🎯 أهداف الارتباط ({n_targets})", b"lg_targets_menu")],
        [Button.inline(f"💬 نص الزر: {anchor[:20]}", b"lg_anchor_menu")],
        [Button.inline(f"🌍 كود الدولة للهواتف: {cc}", b"lg_cc_menu")],
        [Button.inline("🧪 اختبار الدرع (معاينة تفاعلية)", b"lg_test")],
        [Button.inline("🔙 رجوع", b"adaptive_menu")],
    ]


def get_lg_targets_menu():
    """🎯 قائمة أهداف الارتباط - المستخدم وحده يحددها (v4.3)"""
    from link_guard import parse_targets
    cc = get_setting('link_guard_country_code', '967')
    targets = parse_targets(get_setting('link_guard_targets', ''), cc)
    buttons = []
    if not targets:
        buttons.append([Button.inline("➕ إضافة هدف (يوزر/هاتف/رابط)", b"lg_target_add")])
    else:
        for i, t in enumerate(targets):
            buttons.append([Button.inline(f"🗑 {t['label'][:35]}", f"lg_target_del_{i}".encode())])
        buttons.append([Button.inline("➕ إضافة هدف جديد", b"lg_target_add")])
        buttons.append([Button.inline("🗑 مسح كل الأهداف", b"lg_target_clear")])
    buttons.append([Button.inline("🔙 رجوع", b"link_guard_menu")])
    return buttons


def get_lg_anchor_menu():
    """قائمة اختيار نص زر الارتباط"""
    from link_guard import ANCHOR_PRESETS, DEFAULT_ANCHOR
    current = get_setting('link_guard_anchor', DEFAULT_ANCHOR) or DEFAULT_ANCHOR
    buttons = []
    for i, preset in enumerate(ANCHOR_PRESETS):
        marker = " ✅" if preset == current else ""
        buttons.append([Button.inline(f"💬 {preset}{marker}", f"lg_anchor_{i}".encode())])
    buttons.append([Button.inline("✍️ كتابة نص مخصص", b"lg_anchor_custom")])
    buttons.append([Button.inline("🔙 رجوع", b"link_guard_menu")])
    return buttons


def get_lg_cc_menu():
    """قائمة كود الدولة لأرقام الهواتف (wa.me)"""
    from link_guard import COUNTRY_PRESETS
    current = get_setting('link_guard_country_code', '967')
    buttons = []
    row = []
    for code, name in COUNTRY_PRESETS:
        marker = " ✅" if code == current else ""
        row.append(Button.inline(f"{name} {code}{marker}", f"lg_cc_{code}".encode()))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([Button.inline("🔙 رجوع", b"link_guard_menu")])
    return buttons

def get_scheduling_menu():
    pending = len(get_pending_scheduled_posts())
    all_sched = len(get_all_scheduled_posts())
    return [
        [Button.inline("➕ جدولة منشور جديد", b"schedule_new")],
        [Button.inline("📋 المنشورات المجدولة", b"schedule_list")],
        [Button.inline("🗑 حذف جدولة", b"schedule_delete")],
        [Button.inline("🗑 حذف كل الجداول", b"schedule_delete_all")],
        [Button.inline("🔙 رجوع", b"back")],
    ]

def get_join_reports_menu():
    return [
        [Button.inline("📊 إحصائيات الانضمام", b"join_stats")],
        [Button.inline("📋 سجل الانضمام", b"join_history")],
        [Button.inline("🔙 رجوع", b"back")],
    ]

def get_join_settings_menu():
    join_interval = get_setting('join_interval', '30')
    queue_count = len(join_queue)
    queue_info = f" ({queue_count} في الطابور)" if queue_count > 0 else ""
    rows = [
        [Button.inline(f"⏱ الفاصل بين الروابط ({join_interval}ث)", b"set_join_interval")],
        [Button.inline(f"📋 الطابور{queue_info}", b"view_join_queue")],
    ]
    # 🚀 v4.4: زر معالجة فورية للطابور بدل انتظار دفعة جديدة
    if queue_count > 0:
        rows.append([Button.inline("🚀 معالجة الطابور الآن", b"process_queue_now")])
    rows.append([Button.inline("🔙 رجوع", b"back")])
    return rows

def get_settings_menu():
    enc_status = "✅" if get_setting('encryption', 'on') == 'on' else "❌"
    anti_status = "✅" if get_setting('anti_detect', 'on') == 'on' else "❌"
    jitter_status = "✅" if get_setting('use_jitter', 'on') == 'on' else "❌"
    obf_status = "✅" if get_setting('obfuscation_enabled', 'on') == 'on' else "❌"
    ym_status = "✅" if get_setting('yaytext_messletters_obfuscation', 'on') == 'on' else "❌"
    return [
        [Button.inline(f"🛡 تبديل التشفير {enc_status}", b"toggle_enc")],
        [Button.inline(f"🎭 تبديل مكافحة الكشف {anti_status}", b"toggle_anti")],
        [Button.inline(f"🎭 تشويش النص {obf_status}", b"toggle_obfuscate")],
        [Button.inline(f"📳 تبديل Jitter {jitter_status}", b"toggle_jitter")],
        [Button.inline(f"🔄 تشويش YayText & Messletters {ym_status}", b"toggle_yaytext")],
        [Button.inline("⏱ مدة النشر", b"set_msg_interval")],
        [Button.inline("⚡ سرعة النشر السريع", b"set_fast_delay")],
        [Button.inline("🔗 إعدادات الانضمام", b"join_settings")],
        [Button.inline("🔙 رجوع", b"back")]
    ]

def get_blacklist_menu():
    return [
        [Button.inline("➕ إضافة للقائمة السوداء", b"add_blacklist")],
        [Button.inline("📋 عرض القائمة السوداء", b"view_blacklist")],
        [Button.inline("🗑 حذف من القائمة السوداء", b"del_blacklist")],
        [Button.inline("🔙 رجوع", b"back")],
    ]

# ═══════════════════════════════════════════════
#  البوت الرئيسي
# ═══════════════════════════════════════════════
async def main():
    global is_posting_active
    Thread(target=run_web, daemon=True).start()
    logger.info(f"🌐 خادم الويب على المنفذ {PORT}")
    asyncio.create_task(keep_alive_ping())
    logger.info("🔄 نظام الإبقاء على البوت نشطاً يعمل")
    init_db()
    # 🧹 v4.4: تنظيف أعلام الانتظار العالقة عند الإقلاع
    # (علم قديم عالق في القاعدة كان يمنع الانضمام التلقائي للأبد بصمت - أعلام الانتظار
    #  حالات واجهة مؤقتة ولا معنى لبقائها بعد إعادة تشغيل)
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("UPDATE settings SET value='' WHERE key LIKE 'awaiting_%'")
        conn.commit()
        conn.close()
        logger.info("🧹 تم تنظيف أعلام الانتظار عند الإقلاع")
    except Exception as _sw:
        logger.debug(f"🧹 تنظيف الأعلام: {_sw}")
    # 📋 v4.4: استرجاع طابور الانضمام المحفوظ من قاعدة البيانات
    load_join_queue()
    # ☁️ v4.3: استعادة الجلسات والحسابات تلقائياً بعد كل تحديث/إعادة نشر
    try:
        import session_vault as _sv
        _restored, _vmsg = await asyncio.to_thread(_sv.restore_if_empty)
        logger.info(f"☁️ الخزنة السحابية: {_vmsg}")
    except Exception as _ve:
        logger.warning(f"☁️ الخزنة السحابية غير متاحة: {_ve}")
    await restore_sessions()
    # 📋 v4.4: معالجة الطابور المسترجع تلقائياً إذا وُجدت حسابات متصلة
    if join_queue and user_clients:
        logger.info(f"📋 بدء معالجة {len(join_queue)} رابط من الطابور المسترجع")
        asyncio.create_task(process_join_queue())
    # ☁️ v4.3: النسخ السحابي التلقائي بعد أي تغيير (كل 5 دقائق)
    try:
        import session_vault as _sv
        asyncio.create_task(_sv.vault_sweeper(300))
        logger.info("☁️ النسخ السحابي التلقائي يعمل (يُفعّل عند وجود تغييرات)")
    except Exception:
        pass
    bot = TelegramClient('bot_session', API_ID, API_HASH)
    await bot.start(bot_token=BOT_TOKEN)
    logger.info("🤖 البوت يعمل - مع الجدولة المتقدمة والنشر السريع")

    # بدء فاحص الجدولة
    asyncio.create_task(schedule_checker(bot))
    logger.info("📅 نظام الجدولة يعمل (فحص كل 15 ثانية)")

    @bot.on(events.NewMessage(pattern='/start'))
    async def start_handler(event):
        # 👥 v5.0: أي مستخدم يمكنه استخدام البوت (تسجيل تلقائي)
        try:
            set_current_user(event.sender_id)
            sender = await event.get_sender()
            uname = getattr(sender, 'username', '') or ''
            fname = getattr(sender, 'first_name', '') or ''
            lname = getattr(sender, 'last_name', '') or ''
            multiuser.register_user(DB_PATH, event.sender_id, uname, fname, lname)
            logger.info(f"🚀 /start from user {event.sender_id} ({uname or fname})")
        except Exception as e:
            logger.error(f"❌ /start register_user error: {e}")
            set_current_user(event.sender_id)
            fname = ''
            uname = ''
        try:
            if multiuser.is_banned(DB_PATH, event.sender_id):
                await event.respond("🚫 **تم حظر حسابك من استخدام هذا البوت**\n\nتواصل مع الأدمن لإلغاء الحظر.")
                return
            try:
                groups_count = await get_all_groups_count()
            except Exception as e:
                logger.warning(f"⚠️ get_all_groups_count failed: {e}")
                groups_count = 0
            try:
                message_interval = get_setting('message_interval', '3') or '3'
            except Exception:
                message_interval = '3'
            try:
                fast_delay = get_setting('fast_post_delay', '3') or '3'
            except Exception:
                fast_delay = '3'
            try:
                pending_sched = len(get_pending_scheduled_posts())
            except Exception as e:
                logger.warning(f"⚠️ get_pending_scheduled_posts failed: {e}")
                pending_sched = 0
            try:
                admin_badge = "🛡️ **أدمن**\n\n" if is_admin(event.sender_id) else ""
            except Exception:
                admin_badge = ""
            # 🛡️ v5.3.3: قائمة محمية بأمان
            try:
                menu_buttons = get_main_menu(event.sender_id)
            except Exception as e:
                logger.error(f"❌ get_main_menu failed: {e}")
                # قائمة احتياطية بسيطة
                menu_buttons = [
                    [Button.inline("📝 الرسائل", b"messages"),
                     Button.inline("👥 الحسابات", b"accounts")],
                    [Button.inline("⚙️ الإعدادات", b"settings")],
                ]
            try:
                await event.respond(
                    f"🛡 **بوت النشر الخارق 2026 - النسخة العالمية**\n\n"
                    f"{admin_badge}"
                    f"👤 أهلاً {fname or uname or event.sender_id}!\n\n"
                    "🛡 **قاعدة ذهبية:** البوت يرسل رسالتك **كما كتبتها بالضبط**\n"
                    "مع تطبيق تشفيرات وتكويدات غير مرئية فقط!\n\n"
                    "👥 **عزل كامل:** حساباتك وقروباتك وإعداداتك خاصة بك فقط\n"
                    "☁️ **حفظ دائم:** حساباتك وجلساتك تُستعاد تلقائياً\n\n"
                    f"📢 قروباتك: {groups_count} | ⏱ مدة النشر: {message_interval} ثانية\n"
                    f"⚡ النشر السريع ({fast_delay} ثانية) | 📌 مجدولاتك: {pending_sched}\n\n"
                    "🧪 جرب: /set_mode | /get_mode",
                    buttons=menu_buttons
                )
            except Exception as e:
                logger.error(f"❌ start_handler respond failed: {e}")
                # المحاولة الأخيرة بدون أزرار
                try:
                    await event.respond(
                        f"🛡 **بوت النشر الخارق 2026**\n\n👤 أهلاً {fname or event.sender_id}!"
                    )
                except Exception:
                    pass
        except Exception as e:
            logger.error(f"❌ start_handler top-level error: {e}", exc_info=True)
            try:
                await event.respond(
                    "❌ حدث خطأ داخلي في البوت. جرّب /start مرة أخرى.",
                    buttons=[[Button.inline("📝 الرسائل", b"messages")]]
                )
            except Exception:
                pass

    async def auto_posting_loop():
        global is_posting_active
        logger.info("🔄 بدء النشر العادي...")
        while is_posting_active:
            try:
                if not is_posting_active:
                    break
                # 👥 v5.0: رسائل المستخدم الحالي فقط
                msgs = get_messages_for_current(DB_PATH)
                if not msgs:
                    logger.warning("⚠️ لا توجد رسائل")
                    is_posting_active = False
                    break
                for msg in msgs:
                    if not is_posting_active:
                        break
                    logger.info(f"📤 نشر رسالة #{msg[0]} ({msg[3]})")
                    success, fails, total = await post_to_all_groups(msg)
                    logger.info(f"📤 النتيجة: نجاح={success}, فشل={fails} من {total}")
                    if not is_posting_active:
                        break
                    base_interval = max(2, int(get_setting('message_interval', '3')))
                    use_jitter = get_setting('use_jitter', 'on') == 'on'
                    loop_delay = base_interval + (random.randint(-1, 2) if use_jitter else 0)
                    loop_delay = max(2, loop_delay)
                    for _ in range(loop_delay):
                        if not is_posting_active:
                            break
                        await asyncio.sleep(1)
            except Exception as e:
                logger.error(f"خطأ: {e}")
                await asyncio.sleep(5)
        logger.info("✅ توقف النشر العادي")

    # ═══════════════════════════════════════════════════════════
    #  🎛 أوامر وضع الإرسال - Send Mode
    # ═══════════════════════════════════════════════════════════

    @bot.on(events.NewMessage(pattern='/set_mode'))
    async def set_mode_command(event):
        """تغيير وضع الإرسال
        الاستخدام: /set_mode <mode>
        الأوضاع: normal / spintax / stego (كلها تحافظ على نصك كما هو)
        """
        set_current_user(event.sender_id)
        try:
            _s = await event.get_sender()
            multiuser.register_user(DB_PATH, event.sender_id,
                                    getattr(_s, 'username', '') or '',
                                    getattr(_s, 'first_name', '') or '',
                                    getattr(_s, 'last_name', '') or '')
        except Exception:
            pass
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك من استخدام البوت.")
            return
        mode = event.raw_text.replace('/set_mode', '', 1).strip().lower()
        if not mode:
            await event.respond(
                f"🎛 **وضع الإرسال الحالي:** `{get_setting('send_mode', 'normal')}`\n\n"
                f"{stego_engine.get_mode_list()}\n"
                "📝 **الاستخدام:** `/set_mode <اسم الوضع>`\n"
                "أو استخدم زر 🎛 **وضع الإرسال** في القائمة الرئيسية"
            )
            return
        if mode in SEND_MODES:
            set_setting('send_mode', mode)
            stego_engine.set_mode(mode)
            info = SEND_MODES[mode]
            await event.respond(
                f"✅ **تم تغيير وضع الإرسال!**\n\n"
                f"{info['icon']} **الوضع الجديد:** `{mode}`\n"
                f"📋 **الوصف:** {info['description']}\n\n"
                f"💡 كل الرسائل الجديدة ستُرسل بهذا الوضع"
            )
        else:
            modes_str = ' | '.join(SEND_MODES.keys())
            await event.respond(f"❌ وضع غير معروف: `{mode}`\n\nالأوضاع المتاحة:\n`{modes_str}`")

    @bot.on(events.NewMessage(pattern='/get_mode'))
    async def get_mode_command(event):
        """عرض وضع الإرسال الحالي"""
        set_current_user(event.sender_id)
        try:
            _s = await event.get_sender()
            multiuser.register_user(DB_PATH, event.sender_id,
                                    getattr(_s, 'username', '') or '',
                                    getattr(_s, 'first_name', '') or '',
                                    getattr(_s, 'last_name', '') or '')
        except Exception:
            pass
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك من استخدام البوت.")
            return
        current = get_setting('send_mode', 'normal')
        info = SEND_MODES.get(current, SEND_MODES['normal'])
        await event.respond(
            f"🎛 **وضع الإرسال الحالي:**\n\n"
            f"{info['icon']} **{current}**\n"
            f"📋 {info['description']}\n\n"
            f"{stego_engine.get_mode_list()}"
        )

    @bot.on(events.NewMessage(pattern='/encrypt'))
    async def encrypt_preview(event):
        set_current_user(event.sender_id)
        try:
            _s = await event.get_sender()
            multiuser.register_user(DB_PATH, event.sender_id,
                                    getattr(_s, 'username', '') or '',
                                    getattr(_s, 'first_name', '') or '',
                                    getattr(_s, 'last_name', '') or '')
        except Exception:
            pass
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك من استخدام البوت.")
            return
        text = event.raw_text.replace('/encrypt', '').strip()
        if not text:
            await event.respond(
                "🧪 **معاينة التشفير**\n\n"
                "📝 **الاستخدام:** أرسل النص بعد الأمر ليُشفَّر:\n"
                "`/encrypt نصك هنا`\n\n"
                "💡 يعرض المعاينة فقط - لا يُنشر في المجموعات")
            return
        # 🛡️ المعاينة الحقيقية: نفس المسار الموحد المستخدم فعلياً في النشر
        # (القديم كان يستخدم خط أنابيب قديم لا يعكس ما يُنشر!)
        real_output, use_html, real_ents = prepare_content_for_sending(text)
        profile = get_setting('adaptive_obfuscation_profile', 'medium')
        ao_on = get_setting('adaptive_obfuscation_enabled', 'on') == 'on'
        send_mode = get_setting('send_mode', 'normal')
        lg_on = get_setting('link_guard_enabled', 'on') == 'on'
        lg_count = sum(1 for e in (real_ents or [])
                       if type(e).__name__ == 'MessageEntityTextUrl')
        shield_note = ("🎯 درع الروابط: مفعّل"
                       + (f" ({lg_count} زر ارتباط تشعبي)" if lg_count else "") + "\n") if lg_on else ""
        style_boost = get_setting('text_style_boost', 'off')
        style_note = f"✍️ تقوية العرض: {style_boost}\n" if style_boost != 'off' else ""
        await event.respond(
            f"📝 **النص الأصلي:**\n{text}\n\n"
            f"📊 **الحالة:**\n"
            f"• 👻 Ghost Encoding: {'✅ مفعّل' if ao_on else '❌ معطل'} (مستوى {profile})\n"
            f"{shield_note}{style_note}"
            f"• 🎛 وضع الإرسال: {send_mode}\n"
            f"💡 النص يبدو متطابقاً بصرياً 100% - الفرق فقط في الأحرف غير المرئية\n"
            f"   التي تكسر مطابقة بوتات الحماية، ويوزراتك وأرقامك أصبحت أزراراً\n"
            f"   ارتباط تشعبي قابلة للضغط لا يراها البوتات!\n\n"
            f"👇 **هذه نسخة طبق الأصل مما سيُنشر - جرب الضغط على الأزرار:**",
            parse_mode='md'
        )
        # 🛡️ v4.2: الرسالة الثانية = نسخة مطابقة 100% للمنشور (بنفس الكيانات
        # والإزاحات الأصلية) - اليوزر/الهاتف يظهران كأزرار قابلة للضغط فعلياً
        await event.respond(real_output, formatting_entities=real_ents)
        await event.respond(
            f"جرّب أيضاً: /encrypt_test <text> لعرض كل المستويات الأربعة"
        )

    @bot.on(events.NewMessage(pattern='/encrypt_test'))
    async def encrypt_test_cmd(event):
        """اختبار شامل - يعرض النص مشفر بكل المستويات الأربعة"""
        set_current_user(event.sender_id)
        try:
            _s = await event.get_sender()
            multiuser.register_user(DB_PATH, event.sender_id,
                                    getattr(_s, 'username', '') or '',
                                    getattr(_s, 'first_name', '') or '',
                                    getattr(_s, 'last_name', '') or '')
        except Exception:
            pass
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك من استخدام البوت.")
            return
        text = event.raw_text.replace('/encrypt_test', '').strip()
        if not text:
            await event.respond(
                "🧪 **اختبار HyperEncryption - 4 مستويات**\n\n"
                "📝 **الاستخدام:** أرسل النص بعد الأمر:\n"
                "`/encrypt_test نصك هنا`")
            return
        from hyper_encryption import HyperEncryptionEngine as _HEE, char_analysis as _ca
        msg = f"🧪 **اختبار HyperEncryption - 4 مستويات**\n\n📝 **النص الأصلي:**\n{text}\n\n"
        for level in ['light', 'medium', 'aggressive', 'insane']:
            eng = _HEE(settings_getter=lambda k, d, _lvl=level: _lvl if k == 'encryption_strength' else ('on' if k == 'encryption' else get_setting(k, d)))
            enc = eng.encrypt(text, group_id=-1001234567890, strength=level)
            counts = _ca(enc)
            invisible = sum(v for k, v in counts.items() if k != 'visible')
            emoji = {'light': '🟢', 'medium': '🟡', 'aggressive': '🟠', 'insane': '🔴'}[level]
            active_n = len(_HEE.STRENGTH_LEVELS[level])
            msg += f"{emoji} **{level.upper()}** ({active_n} طبقة، {len(enc)} حرف، {invisible} غير مرئي):\n{enc}\n\n"
        msg += "💡 كل النصوص تبدو متطابقة بصرياً مع الأصل!\n\nللتبديل: اضغط زر 'قوة التشفير' في القائمة الرئيسية"
        await event.respond(msg)

    @bot.on(events.NewMessage(pattern='/check'))
    async def check_handler(event):
        set_current_user(event.sender_id)
        try:
            _s = await event.get_sender()
            multiuser.register_user(DB_PATH, event.sender_id,
                                    getattr(_s, 'username', '') or '',
                                    getattr(_s, 'first_name', '') or '',
                                    getattr(_s, 'last_name', '') or '')
        except Exception:
            pass
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك من استخدام البوت.")
            return
        groups = await get_all_groups_count()
        msgs = await get_all_messages_count()
        all_accs = await get_all_accounts()
        obf_status = '✅ مفعل' if get_setting('obfuscation_enabled', 'on') == 'on' else '❌ معطل'
        pending_sched = len(get_pending_scheduled_posts())
        enc_level = get_setting('encryption_strength', 'medium')
        he_on = get_setting('hyper_encryption_enabled', 'on') == 'on'
        info = hyper_encryption.get_strength_info() if (hyper_encryption and he_on) else None
        he_line = f"• 🔥 HyperEncryption: ✅ {enc_level} ({info['active_count']}/{info['total_count']} طبقة)\n" if info else "• 🔥 HyperEncryption: ❌ معطل\n"
        # Fancy Text status
        ft_on = get_setting('fancy_text_enabled', 'on') == 'on'
        ft_style_name = fancy_engine.STYLES.get(get_setting('fancy_text_style', 'strikethrough'), {}).get('name', 'Strikethrough')
        ft_line = f"• ✨ Fancy Text: ✅ {ft_style_name}\n" if ft_on else "• ✨ Fancy Text: ❌ معطل\n"
        await event.respond(
            f"📊 **حالة البوت:**\n"
            f"• المجموعات: {groups}\n• الرسائل: {msgs}\n"
            f"• إجمالي الحسابات: {len(all_accs)}\n"
            f"• الحسابات المتصلة: {len(user_clients)}\n"
            f"• النشر: {'🟢 نشط' if is_posting_active else '🔴 متوقف'}\n"
            f"• 👻 Ghost Encoding v4.1: {'✅ مفعّل' if get_setting('adaptive_obfuscation_enabled', 'on') == 'on' else '❌ معطل'} (مستوى {get_setting('adaptive_obfuscation_profile', 'medium')})\n"
            f"• 🎯 درع اليوزرات والأرقام والروابط: {'✅ يعمل' if get_setting('adaptive_obfuscation_enabled', 'on') == 'on' else '❌ معطل'}\n"
            f"• ✍️ تقوية العرض: {get_setting('text_style_boost', 'off')}\n"
            f"• 🎛 وضع الإرسال: {get_setting('send_mode', 'normal')}\n"
            f"• التشفير: {'✅ مفعل' if get_setting('encryption', 'on') == 'on' else '❌ معطل'}\n"
            f"{he_line}{ft_line}"
            f"• مكافحة الكشف: {'✅ مفعلة' if get_setting('anti_detect', 'on') == 'on' else '❌ معطلة'}\n"
            f"• تشويش النص: {obf_status}\n"
            f"• 📅 منشورات مجدولة معلقة: {pending_sched}"
        )

    @bot.on(events.NewMessage(pattern='/debug'))
    async def debug_handler(event):
        """🩺 أمر تشخيص - يعرض حالة تدفق إضافة الحساب الداخلية"""
        set_current_user(event.sender_id)
        try:
            # معلومات المستخدم
            uid = event.sender_id
            is_banned = multiuser.is_banned(DB_PATH, uid)
            is_adm = is_admin(uid)
            # حالة الأعلام
            ap = get_setting('awaiting_phone')
            ac = get_setting('awaiting_code')
            apw = get_setting('awaiting_password')
            pp = get_setting('_pending_phone')
            ph = get_setting('_pending_code_hash')
            # الجلسات المؤقتة
            ts_exists = uid in temp_sessions
            ts_keys = list(temp_sessions.keys())[:5]
            # الحسابات
            my_accs = get_accounts_for_current(DB_PATH)
            connected = sum(1 for a in my_accs if a in user_clients)
            # سياق المستخدم
            ctx_user = get_current_user()
            await event.respond(
                f"🩺 **تشخيص تدفق إضافة الحساب**\n\n"
                f"👤 **معلوماتك:**\n"
                f"• user_id: `{uid}`\n"
                f"• محظور: {'نعم 🚫' if is_banned else 'لا ✅'}\n"
                f"• أدمن: {'نعم 🛡️' if is_adm else 'لا'}\n"
                f"• CURRENT_USER context: `{ctx_user}`\n\n"
                f"📍 **أعلام الحالة (لك):**\n"
                f"• awaiting_phone: `{ap or ''}`\n"
                f"• awaiting_code: `{ac or ''}`\n"
                f"• awaiting_password: `{apw or ''}`\n"
                f"• _pending_phone: `{pp or ''}`\n"
                f"• _pending_code_hash: `{(ph or '')[:20]}{'...' if ph and len(ph) > 20 else ''}`\n\n"
                f"🔄 **الجلسة المؤقتة:**\n"
                f"• موجودة لك: {'✅ نعم' if ts_exists else '❌ لا'}\n"
                f"• كل الجلسات: `{ts_keys}`\n\n"
                f"👥 **حساباتك:**\n"
                f"• في قاعدة البيانات: {len(my_accs)}\n"
                f"• متصلة: {connected}\n\n"
                f"💡 **لاستكشاف المشكلة:**\n"
                f"1. لو awaiting_phone=true ولم يظهر شيء → اضغط /cancel ثم أعد المحاولة\n"
                f"2. لو الجلسة المؤقتة غير موجودة بعد إرسال الرقم → البوت أُعيد تشغيله\n"
                f"3. لو الحساب غير مضاف بعد الكود → تحقق من السجلات في لوحة Render"
            )
        except Exception as e:
            await event.respond(f"❌ خطأ في التشخيص: {str(e)[:200]}")

    # ═══════════════════════════════════════════
    #  🆕 v7.1 — أوامر بديلة لإضافة رسالة (bulletproof)
    #  لو الزر "➕ إضافة" فشل (event.edit throws) المستخدم يقدر يستخدم:
    #  /add  أو  /addmsg  أو  /new
    # ═══════════════════════════════════════════
    @bot.on(events.NewMessage(pattern='/add'))
    async def add_msg_command_handler(event):
        """📝 v7.1 — أمر بديل لإضافة رسالة (بدون الاعتماد على الزر)"""
        set_current_user(event.sender_id)
        if multiuser.is_banned(DB_PATH, event.sender_id):
            return
        set_setting('awaiting_msg', 'true')
        try:
            await event.respond(
                "➕ **وضع إضافة الرسالة مُفعّل الآن**\n\n"
                "📥 أرسل النص أو الوسائط (صورة/فيديو/ملف/جهة اتصال) مع تعليق\n"
                "❌ للإلغاء: /cancel",
                buttons=[[Button.inline("🔙 إلغاء", b"cancel_add_msg_cmd")]]
            )
        except Exception as e:
            logger.warning(f"⚠️ /add respond failed: {e}")
        return

    @bot.on(events.NewMessage(pattern='/addmsg'))
    async def addmsg_command_handler(event):
        """📝 v7.1 — alias لأمر /add"""
        event._text = '/add'
        await add_msg_command_handler(event)

    @bot.on(events.NewMessage(pattern='/new'))
    async def new_msg_command_handler(event):
        """📝 v7.1 — alias لأمر /add"""
        event._text = '/add'
        await add_msg_command_handler(event)

    # ═══════════════════════════════════════════
    #  🔥 v7.0 SUPER — أوامر المحرك السوبر
    #  /super — لوحة تحكم شاملة
    #  /warmup — تسخين حسابات المستخدم الحالي
    #  /health — لوحة صحة كل الحسابات
    # ═══════════════════════════════════════════
    @bot.on(events.NewMessage(pattern='/super'))
    async def super_handler(event):
        """🔥 v7.0 SUPER — لوحة تحكم المحرك السوبر"""
        set_current_user(event.sender_id)
        try:
            _s = await event.get_sender()
            multiuser.register_user(DB_PATH, event.sender_id,
                                    getattr(_s, 'username', '') or '',
                                    getattr(_s, 'first_name', '') or '',
                                    getattr(_s, 'last_name', '') or '')
        except Exception:
            pass
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك.")
            return
        if _super_engine_inst is None:
            await event.respond(
                "⚠️ **المحرك السوبر غير مُفعّل**\n\n"
                "ربما فشل في التهيئة عند الإقلاع. راجع السجلات.",
                buttons=[[Button.inline("🔙 رجوع", b"back")]]
            )
            return
        # الحالة العامة
        warmup_on = get_setting('warmup_enabled', 'on') == 'on'
        pace_on = get_setting('pace_scheduler_enabled', 'off') == 'on'
        spintax_batch_on = get_setting('spintax_batch_enabled', 'on') == 'on'
        auto_pause_on = get_setting('auto_pause_enabled', 'on') == 'on'
        # الإحصائيات
        my_accs = get_accounts_for_current(DB_PATH)
        warmup_complete = sum(1 for a in my_accs if _super_engine_inst['warmup'].is_complete(a))
        warmup_pending = len(my_accs) - warmup_complete
        # إعدادات الـ Pace
        mpm = get_setting('pace_messages_per_minute', '8')
        mph = get_setting('pace_messages_per_hour', '40')
        max_conc = get_setting('pace_max_concurrent', '1')
        jitter = get_setting('pace_jitter_seconds', '3')
        # إعدادات التسخين
        warmup_target = get_setting('warmup_target_messages', '5')
        warmup_interval = get_setting('warmup_interval_minutes', '30')
        # إعدادات الإيقاف التلقائي
        ap_threshold = get_setting('auto_pause_error_threshold', '50')
        ap_min = get_setting('auto_pause_min_attempts', '10')
        ap_cooldown = get_setting('auto_pause_cooldown_seconds', '300')
        await event.respond(
            f"🔥 **لوحة المحرك السوبر v7.0**\n\n"
            f"👥 **حساباتك:** {len(my_accs)} (نشط: {sum(1 for a in my_accs if a in user_clients)})\n"
            f"🌡 **التسخين:** مكتمل {warmup_complete} / {len(my_accs)} (متبقي: {warmup_pending})\n\n"
            f"⚙️ **الحالة:**\n"
            f"• 🌡 تسخين الحسابات: {'✅' if warmup_on else '❌'} (الهدف: {warmup_target} رسائل، فاصل: {warmup_interval} دقيقة)\n"
            f"• ⏱ جدولة الإرسال (Pace): {'✅' if pace_on else '❌'} ({mpm}/دقيقة، {mph}/ساعة، تزامن: {max_conc})\n"
            f"• 🎲 Spintax Batch: {'✅' if spintax_batch_on else '❌'}\n"
            f"• 🛑 الإيقاف التلقائي: {'✅' if auto_pause_on else '❌'} (حد: {ap_threshold}٪ بعد {ap_min} محاولة)\n\n"
            f"💡 **أوامر سريعة:**\n"
            f"• `/warmup` — تسخين حساباتك الآن\n"
            f"• `/health` — لوحة صحة حساباتك",
            buttons=[
                [Button.inline("🌡 تسخين حساباتي الآن", b"super_warmup"),
                 Button.inline("📊 صحة الحسابات", b"super_health")],
                [Button.inline("⚙️ إعدادات التسخين", b"super_warmup_settings"),
                 Button.inline("⚙️ إعدادات الـ Pace", b"super_pace_settings")],
                [Button.inline("🔁 تبديل التسخين", b"super_toggle_warmup"),
                 Button.inline("🔁 تبديل Pace", b"super_toggle_pace")],
                [Button.inline("🔙 رجوع", b"back")]
            ]
        )

    @bot.on(events.NewMessage(pattern='/warmup'))
    async def warmup_handler(event):
        """🌡 v7.0 — تسخين حسابات المستخدم الحالي"""
        set_current_user(event.sender_id)
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك.")
            return
        if _super_engine_inst is None:
            await event.respond("⚠️ المحرك السوبر غير مُفعّل")
            return
        my_accs = get_accounts_for_current(DB_PATH)
        if not my_accs:
            await event.respond(
                "❌ لا توجد حسابات. أضف حساباً أولاً ثم اضغط /warmup",
                buttons=[[Button.inline("👥 الحسابات", b"accounts")]]
            )
            return
        # قائمة الحسابات مع حالة التسخين
        buttons = []
        for acc_id in my_accs:
            st = _super_engine_inst['warmup'].status(acc_id)
            status_emoji = '✅' if st['complete'] else ('⏳' if st['in_progress'] else '⏸')
            label = f"{status_emoji} حساب #{acc_id} ({st['sent']}/{st['target']})"
            buttons.append([Button.inline(label, f"suwarm_{acc_id}".encode())])
        buttons.append([Button.inline("🔥 تسخين الكل", b"super_warmup_all")])
        buttons.append([Button.inline("🔙 رجوع", b"back")])
        await event.respond(
            f"🌡 **تسخين الحسابات**\n\n"
            f"التسخين يرسل رسائل اختبار لـ Saved Messages لكل حساب\n"
            f"يبني ثقة تيليجرام في الحساب قبل الحملات الكبيرة\n\n"
            f"👥 لديك: {len(my_accs)} حساب",
            buttons=buttons
        )

    @bot.on(events.NewMessage(pattern='/health'))
    async def health_handler(event):
        """📊 v7.0 — لوحة صحة الحسابات"""
        set_current_user(event.sender_id)
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك.")
            return
        if _super_engine_inst is None:
            await event.respond("⚠️ المحرك السوبر غير مُفعّل")
            return
        my_accs = get_accounts_for_current(DB_PATH)
        if not my_accs:
            await event.respond(
                "❌ لا توجد حسابات لعرض صحتها",
                buttons=[[Button.inline("👥 الحسابات", b"accounts")]]
            )
            return
        text = "📊 **صحة حساباتك**\n\n"
        for acc_id in my_accs:
            # قراءة معلومات الحساب
            try:
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                c.execute("SELECT phone, status, warmup_messages_sent FROM accounts WHERE id=?", (acc_id,))
                row = c.fetchone()
                # قراءة success/failure 24h
                c.execute("""SELECT 
                    SUM(CASE WHEN status LIKE 'success%' THEN 1 ELSE 0 END) as s,
                    SUM(CASE WHEN status LIKE 'fail%' THEN 1 ELSE 0 END) as f,
                    COUNT(*) as t
                    FROM posting_history WHERE account_id=? AND posted_at >= datetime('now','-1 day')
                """, (acc_id,))
                stats = c.fetchone() or (0, 0, 0)
                conn.close()
                phone = row[0] if row else '?'
                status = row[1] if row else '?'
                warmup_sent = row[2] if row and len(row) > 2 else 0
                success_24h, fail_24h, total_24h = stats
                success_rate = (success_24h / total_24h * 100) if total_24h > 0 else 100.0
                warmup_target = int(get_setting('warmup_target_messages', '5') or '5')
                info = {
                    'status': status,
                    'success_rate': success_rate,
                    'last_activity': None,  # لو توجد
                    'warmup_complete': warmup_sent >= warmup_target,
                    'error_message': None,
                }
                r = _super_engine_inst['health'].score_account(acc_id, info)
                # رمز الحالة
                emoji = {'EXCELLENT': '🟢', 'GOOD': '🟡', 'WARNING': '🟠', 'CRITICAL': '🔴', 'OFFLINE': '⚫'}
                e = emoji.get(r['health_status'], '⚪')
                text += f"{e} **حساب #{acc_id}** ({phone})\n"
                text += f"   النقاط: {r['score']}/100 ({r['health_status']})\n"
                text += f"   24h: {success_24h}✅ / {fail_24h}❌ من {total_24h}\n"
                text += f"   التسخين: {warmup_sent}/{warmup_target}\n"
                if r['warnings']:
                    text += f"   ⚠️ {r['warnings'][0][:60]}\n"
                text += '\n'
            except Exception as e:
                text += f"⚪ حساب #{acc_id}: خطأ في القراءة ({str(e)[:40]})\n\n"
        text += "💡 أزرار التحكم السريع:"
        await event.respond(text, buttons=[
            [Button.inline("🔥 تسخين الكل", b"super_warmup_all"),
             Button.inline("🔁 لوحة سوبر", b"super_panel")],
            [Button.inline("🔙 رجوع", b"back")]
        ])

    @bot.on(events.NewMessage(pattern='/test'))
    async def test_handler(event):
        set_current_user(event.sender_id)
        try:
            _s = await event.get_sender()
            multiuser.register_user(DB_PATH, event.sender_id,
                                    getattr(_s, 'username', '') or '',
                                    getattr(_s, 'first_name', '') or '',
                                    getattr(_s, 'last_name', '') or '')
        except Exception:
            pass
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك من استخدام البوت.")
            return
        await event.respond("✅ بوت النشر الخارق 2026 يعمل!\n🎲 Spintax | 🐝 Ghost Swarm | ⚖️ Load Balancer\n〰️ كشيدة | 🔤 VS | 🏷️ Tags | 🔀 Homoglyphs | ⏱️ Human Delay")

    # 🆕 أمر اختبار التشفير
    @bot.on(events.NewMessage(pattern='/test_obfuscate'))
    async def test_obfuscate_handler(event):
        set_current_user(event.sender_id)
        try:
            _s = await event.get_sender()
            multiuser.register_user(DB_PATH, event.sender_id,
                                    getattr(_s, 'username', '') or '',
                                    getattr(_s, 'first_name', '') or '',
                                    getattr(_s, 'last_name', '') or '')
        except Exception:
            pass
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك من استخدام البوت.")
            return
        test_text = "أحد عنده حرمان تبي تشيل الحرمان بدوامك ذي تسوي لكم سكليف معتمد حتى لو عندك غياب قديم الي يبي يكلمها https://wa.me/+966571482466"
        if get_setting('spintax_enabled', 'on') == 'on':
            test_text = parse_spintax("أحد عنده حرمان تبي تشيل الحرمان بدوامك ذي تسوي لكم سكليف معتمد حتى لو عندك غياب قديم الي يبي يكلمها https://wa.me/+966571482466")
        
        # اختبار التشويش الخفي
        stealth_on = get_setting('stealth_obfuscator_enabled', 'on') == 'on'
        if stealth_on:
            stealth_text, stealth_html = stealth_obfuscator.obfuscate(test_text)
            await event.respond(
                f"🔬 **اختبار التشويش الخفي StealthObfuscator**\n\n"
                f"📝 **الأصل:**\n{test_text}\n\n"
                f"🔬 **بعد التشويش الخفي:**\n{stealth_text}\n\n"
                f"💡 النص يبدو متطابقاً تماماً - الفرق غير مرئي!\n"
                f"البوتات لا تستطيع قراءة النص لأنه مليء بأحرف خفية\n\n"
                f"📊 **الأنظمة المفعلة:**\n"
                f"• 🔬 تشويش خفي: {'✅' if stealth_on else '❌'}\n"
                f"• 🛡️ التشفير: {'✅' if get_setting('encryption','on')=='on' else '❌'}\n"
                f"• 🎭 مكافحة الكشف: {'✅' if get_setting('anti_detect','on')=='on' else '❌'}\n"
                f"• 🛡️ AntiGuardian: {'✅' if get_setting('anti_guardian_enabled','on')=='on' else '❌'}\n"
                f"• 🔄 YayText: {'✅' if get_setting('yaytext_messletters_obfuscation','on')=='on' else '❌'}\n"
                f"• 🎲 Spintax: {'✅' if get_setting('spintax_enabled','on')=='on' else '❌'}\n"
                f"• 👁️ edit_hide: {'✅' if get_setting('edit_hide_enabled','on')=='on' else '❌'}\n"
                f"• 📈 Exponential Backoff: {'✅' if get_setting('exponential_backoff','on')=='on' else '❌'}",
                parse_mode='html' if stealth_html else None
            )
        else:
            encrypted, use_html = yaytext_obfuscate(test_text)
            style_name = yaytext_obfuscator.get_style_name()
            await event.respond(
                f"🧪 **اختبار التشفير القديم**\n\n"
                f"📝 الأصلي:\n{test_text}\n\n"
                f"🔒 المشفر (نمط: {style_name}):\n{encrypted}\n\n"
                f"💡 لتفعيل التشويش الخفي: اضغط زر 🔬 تشويش خفي في القائمة"
            )

    @bot.on(events.NewMessage(pattern='/fast_post'))
    async def fast_post_command(event):
        global is_posting_active
        set_current_user(event.sender_id)
        try:
            _s = await event.get_sender()
            multiuser.register_user(DB_PATH, event.sender_id,
                                    getattr(_s, 'username', '') or '',
                                    getattr(_s, 'first_name', '') or '',
                                    getattr(_s, 'last_name', '') or '')
        except Exception:
            pass
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك من استخدام البوت.")
            return
        if not user_clients:
            await event.respond("⚠️ لا توجد حسابات! أضف حساباً أولاً")
            return
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT id, content, media_path, msg_type, media_data FROM messages")
        msgs = c.fetchall()
        conn.close()
        if not msgs:
            await event.respond("⚠️ لا توجد رسائل! أضف رسالة أولاً")
            return
        if is_posting_active:
            await event.respond("⚠️ النشر يعمل بالفعل!")
            return
        is_posting_active = True
        fast_delay = get_setting('fast_post_delay', '3')
        await event.respond(f"⚡ بدء النشر السريع لكل المجموعات وكل الرسائل ({len(msgs)} رسالة) (كل {fast_delay} ثانية)...")
        # نمرر كل الرسائل دفعة واحدة - الدالة ستخلط ترتيبها لكل حساب
        success, fails, total = await fast_post_to_all_groups(msgs)
        is_posting_active = False
        await event.respond(f"✅ اكتمل النشر السريع!\n✅ نجاح: {success}\n❌ فشل: {fails}\n📢 من أصل {total} مجموعة\n📝 عدد الرسائل: {len(msgs)}")

    @bot.on(events.NewMessage(pattern='/stop_posting'))
    async def stop_posting_command(event):
        global is_posting_active
        is_posting_active = False
        await event.respond("⏹ **تم إيقاف النشر**")

    @bot.on(events.NewMessage(pattern='/scan_groups'))
    async def scan_groups(event):
        set_current_user(event.sender_id)
        try:
            _s = await event.get_sender()
            multiuser.register_user(DB_PATH, event.sender_id,
                                    getattr(_s, 'username', '') or '',
                                    getattr(_s, 'first_name', '') or '',
                                    getattr(_s, 'last_name', '') or '')
        except Exception:
            pass
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك من استخدام البوت.")
            return
        await event.respond("🔄 جاري المسح...")
        total = 0
        for acc_id, client in user_clients.items():
            count = await fetch_all_groups_for_account(acc_id, client)
            total += count
        await event.respond(f"✅ تم استيراد {total} مجموعة")

    @bot.on(events.CallbackQuery)
    async def callback_handler(event):
        global is_posting_active, join_cancelled, hyper_encryption
        set_current_user(event.sender_id)
        # ⚡ v7.6 Turbo UX: زر يستجيب فوراً — رد فوري بالتوازي + answer/edit محصنان
        # (كان المعالج يموت بصمت عند فشل answer/edit → الزر يبدو معلقاً)
        _make_event_turbo(event)
        # ⚡ v7.6: تسجيل المستخدم بالخلفية (بدون انتظار get_sender الشبكي)
        _spawn_bg_register(event)
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.answer("🚫 تم حظر حسابك", alert=True)
            return
        data = event.data.decode('utf-8')

        if data == 'back':
            groups_count = await get_all_groups_count()
            message_interval = get_setting('message_interval', '3')
            join_interval = get_setting('join_interval', '30')
            pending_sched = len(get_pending_scheduled_posts())
            queue_count = len(join_queue)
            queue_info = f"\n📋 طابور الانضمام: {queue_count} رابط" if queue_count > 0 else ""
            await event.edit(
                "🛡 **لوحة التحكم**\n\n"
                f"📢 المجموعات: {groups_count}\n"
                f"⏱ مدة النشر: {message_interval} ثانية\n"
                f"🚀 فاصل الانضمام: {join_interval} ثانية\n"
                f"📅 منشورات مجدولة: {pending_sched}{queue_info}",
                buttons=get_main_menu()
            )

        elif data == 'fast_posting':
            # ⚡ نشر سريع لكل القروبات
            # 🛠️ v7.4: أصلح bug "is_posting_active False" — نضبط True قبل استدعاء fast_post_to_all_groups
            #           (الدالة تتحقق من is_posting_active وتتوقف لو False)
            await event.answer("⚡ جاري النشر السريع لكل المجموعات...", alert=True)
            msg_count = await get_all_messages_count()
            all_accs = await get_all_accounts()
            fast_delay = get_setting('fast_post_delay', '3')
            # فلترة user_clients للمستخدم الحالي فقط
            uid = get_current_user()
            my_acc_ids = set(get_accounts_for_current(DB_PATH))
            my_clients_count = sum(1 for aid in user_clients if aid in my_acc_ids)
            if not my_clients_count:
                await event.edit("⚠️ **لا توجد حسابات متصلة تخصك!**\n\n💡 أضف حساباً أولاً ثم اضغط النشر السريع",
                               buttons=[[Button.inline("➕ إضافة حساب", b"add_acc")]])
                return
            if msg_count == 0:
                await event.edit("⚠️ لا توجد رسائل!", buttons=[[Button.inline("➕ إضافة", b"add_msg")]])
                return
            if is_posting_active:
                await event.edit("⚠️ النشر يعمل بالفعل! (أوقف النشر أولاً)",
                               buttons=[[Button.inline("⏹ إيقاف النشر", b"stop_posting")]])
                return
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT id, content, media_path, msg_type, media_data FROM messages WHERE owner_id=?", (uid,))
            msgs = c.fetchall()
            conn.close()
            enc_status = "✅ مفعل" if get_setting('encryption', 'on') == 'on' else "❌ معطل"
            anti_status = "✅ مفعل" if get_setting('anti_detect', 'on') == 'on' else "❌ معطل"
            obf_status = "✅ مفعل" if get_setting('obfuscation_enabled', 'on') == 'on' else "❌ معطل"
            await event.edit(
                f"⚡ **النشر السريع لكل المجموعات!**\n\n"
                f"👥 {my_clients_count} حساب (متصل)\n"
                f"📝 {len(msgs)} رسالة\n"
                f"⏱ كل {fast_delay} ثانية\n"
                f"🛡 التشفير: {enc_status}\n🎭 مكافحة الكشف: {anti_status}\n🎭 تشويش النص: {obf_status}\n\nجاري النشر...",
                buttons=[[Button.inline("⏹ إيقاف", b"stop_posting")]]
            )
            # 🔥 v7.4: اضبط is_posting_active = True قبل استدعاء fast_post_to_all_groups
            # (كان هذا هو السبب الجوهري: الدالة تتوقف فوراً لو is_posting_active = False)
            is_posting_active = True
            total_success = 0
            total_fails = 0
            total_groups = 0
            try:
                success, fails, total = await fast_post_to_all_groups(msgs)
                total_success += success
                total_fails += fails
                total_groups = max(total_groups, total)
            except Exception as e:
                logger.error(f"❌ fast_post_to_all_groups exception: {e}", exc_info=True)
                total_fails = 0
                total_success = 0
                total_groups = 0
            finally:
                is_posting_active = False
            if total_groups == 0 and total_success == 0:
                # لو ما نجح ولا مجموعة، نعرض رسالة أوضح
                await event.edit(
                    f"⚠️ **لم يُنشر أي شيء**\n\n"
                    f"💡 الأسباب المحتملة:\n"
                    f"• لا توجد قروبات مستوردة (جرّب 'استيراد القروبات')\n"
                    f"• كل القروبات في القائمة السوداء\n"
                    f"• الحسابات ليست أعضاء في أي قروب\n\n"
                    f"👥 حساباتك: {my_clients_count} | 📝 رسائلك: {len(msgs)}",
                    buttons=[[Button.inline("🔙 رجوع", b"back")]]
                )
            else:
                await event.edit(
                    f"✅ **اكتمل النشر السريع!**\n\n✅ نجاح: {total_success}\n❌ فشل: {total_fails}\n📢 من أصل {total_groups} مجموعة\n📝 عدد الرسائل: {len(msgs)}\n⚡ تم النشر بمعدل {fast_delay} ثانية",
                    buttons=[[Button.inline("🔙 رجوع", b"back")]]
                )

        elif data == 'start_posting':
            msg_count = await get_all_messages_count()
            all_accs = await get_all_accounts()
            if not user_clients:
                await event.edit("⚠️ لا توجد حسابات!\nاضغط 'إضافة حساب' أولاً",
                               buttons=[[Button.inline("➕ إضافة حساب", b"add_acc")]])
                return
            if msg_count == 0:
                await event.edit("⚠️ لا توجد رسائل!", buttons=[[Button.inline("➕ إضافة", b"add_msg")]])
                return
            if is_posting_active:
                await event.edit("⚠️ النشر يعمل بالفعل!", buttons=[[Button.inline("🔙 رجوع", b"back")]])
                return
            is_posting_active = True
            message_interval = get_setting('message_interval', '3')
            enc_status = "✅ مفعل" if get_setting('encryption', 'on') == 'on' else "❌ معطل"
            anti_status = "✅ مفعل" if get_setting('anti_detect', 'on') == 'on' else "❌ معطل"
            obf_status = "✅ مفعل" if get_setting('obfuscation_enabled', 'on') == 'on' else "❌ معطل"
            await event.edit(
                f"🚀 **بدأ النشر بالحماية القصوى!**\n\n"
                f"👥 {len(all_accs)} حساب\n"
                f"⏱ كل {message_interval} ثانية\n🛡 التشفير: {enc_status}\n🎭 مكافحة الكشف: {anti_status}\n🎭 تشويش النص: {obf_status}\n\n✅ النشر يعمل!",
                buttons=[[Button.inline("⏹ إيقاف", b"stop_posting")]]
            )
            asyncio.create_task(auto_posting_loop())

        elif data == 'stop_posting':
            is_posting_active = False
            await event.edit("⏹ **تم إيقاف النشر**", buttons=[[Button.inline("🔙 رجوع", b"back")]])

        elif data == 'scheduling':
            pending_count = len(get_pending_scheduled_posts())
            all_count = len(get_all_scheduled_posts())
            await event.edit(
                f"📅 **جدولة النشر المتقدمة**\n\n"
                f"⏳ منشورات معلقة: {pending_count}\n"
                f"📋 إجمالي المنشورات: {all_count}\n\n"
                "🔹 **أنواع الجدولة:**\n"
                "• مرة واحدة في وقت محدد\n"
                "• تكرار كل X دقيقة\n"
                "• تكرار كل ساعة\n"
                "• يومياً في وقت محدد\n"
                "• أسبوعياً\n\n"
                "🔹 **أوضاع النشر:**\n"
                "• ⚡ سريع (3 ثواني بين المجموعات)\n"
                "• 🚀 عادي (بالمدة المحددة)",
                buttons=get_scheduling_menu()
            )

        elif data == 'schedule_new':
            await event.edit(
                "📅 **جدولة منشور جديد**\n\n"
                "أرسل التوقيت بأحد الصيغ التالية:\n\n"
                "🕐 **وقت محدد:** `15:30` (الساعة 3:30 مساءً اليوم)\n"
                "🕐 **بعد فترة:** `30د` (بعد 30 دقيقة)\n"
                "🕐 **بعد ساعات:** `2س` (بعد ساعتين)\n"
                "🔄 **تكرار:** `30د كل 60` (بعد 30 دقيقة ويتكرر كل 60 دقيقة)\n"
                "⏰ **كل ساعة:** `15:30 ساعي`\n"
                "📅 **يومي:** `15:30 يومي` (كل يوم الساعة 3:30)\n"
                "📆 **أسبوعي:** `15:30 أسبوعي` (كل أسبوع نفس الوقت)\n\n"
                "🔹 **أوضاع النشر:**\n"
                "أضف `سريع` أو `عادي` في النهاية\n"
                "مثال: `15:30 يومي سريع`\n\n"
                "/cancel للإلغاء",
            )
            set_setting('awaiting_schedule', 'true')

        elif data == 'schedule_list':
            schedules = get_all_scheduled_posts()
            if not schedules:
                await event.edit("📋 لا توجد منشورات مجدولة", buttons=get_scheduling_menu())
            else:
                text = "📋 **المنشورات المجدولة:**\n\n"
                for sched_id, msg_id, post_time, repeat_type, repeat_interval, post_mode, status, last_run, next_run in schedules[:15]:
                    status_icon = "⏳" if status == 'pending' else "✅" if status == 'completed' else "❌"
                    repeat_text = ""
                    if repeat_type == 'repeat':
                        repeat_text = f" (كل {repeat_interval} دقيقة)"
                    elif repeat_type == 'daily':
                        repeat_text = " (يومي)"
                    elif repeat_type == 'weekly':
                        repeat_text = " (أسبوعي)"
                    elif repeat_type == 'hourly':
                        repeat_text = " (كل ساعة)"
                    mode_text = "⚡" if post_mode == 'fast' else "🚀"
                    try:
                        pt = datetime.fromisoformat(post_time)
                        time_str = pt.strftime('%Y-%m-%d %H:%M')
                    except:
                        time_str = post_time
                    text += f"{status_icon} #{sched_id} | رسالة #{msg_id}\n   🕐 {time_str}{repeat_text} {mode_text}\n\n"
                await event.edit(text, buttons=get_scheduling_menu())

        elif data == 'schedule_delete':
            await event.edit("🗑 أرسل رقم الجدولة للحذف:\n/cancel للإلغاء")
            set_setting('awaiting_schedule_delete', 'true')

        elif data == 'schedule_delete_all':
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("DELETE FROM scheduled_posts")
            conn.commit()
            conn.close()
            for sid in list(scheduled_tasks.keys()):
                try:
                    scheduled_tasks[sid].cancel()
                except:
                    pass
            scheduled_tasks.clear()
            await event.answer("✅ تم حذف كل الجداول", alert=True)
            await event.edit("✅ تم حذف كل المنشورات المجدولة", buttons=get_scheduling_menu())

        elif data == 'set_fast_delay':
            await event.edit("⚡ أرسل المدة بين المجموعات في النشر السريع (2-30 ثانية):\n/cancel للإلغاء")
            set_setting('awaiting_fast_delay', 'true')

        elif data == 'messages':
            await event.edit("📝 **إدارة الرسائل**", buttons=[
                [Button.inline("➕ إضافة", b"add_msg")],
                [Button.inline("📋 عرض", b"list_msg")],
                [Button.inline("🗑 حذف", b"del_msg")],
                [Button.inline("🔙 رجوع", b"back")],
            ])
        elif data == 'add_msg':
            # 🛡 v7.1: bulletproof — set_setting دائماً يحدث حتى لو event.edit فشل
            set_setting('awaiting_msg', 'true')
            try:
                await event.edit("➕ أرسل النص أو الوسائط (صورة/فيديو/ملف/جهة اتصال) مع تعليق:\n/cancel للإلغاء")
            except Exception as _edit_e:
                logger.warning(f"⚠️ add_msg event.edit failed (awaiting_msg set anyway): {_edit_e}")
                try:
                    await event.respond("➕ أرسل النص أو الوسائط (صورة/فيديو/ملف/جهة اتصال) مع تعليق:\n/cancel للإلغاء")
                except Exception:
                    pass
        elif data == 'list_msg':
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            uid = get_current_user()
            c.execute("SELECT id, substr(content,1,50), msg_type FROM messages WHERE owner_id=? LIMIT 20", (uid,))
            msgs = c.fetchall()
            conn.close()
            if not msgs:
                await event.edit("📋 لا توجد رسائل", buttons=[[Button.inline("🔙 رجوع", b"messages")]])
            else:
                text = "📋 **الرسائل:**\n\n"
                for mid, content, mtype in msgs:
                    icons = {'text':'📝','photo':'📷','video':'🎬','audio':'🎵','document':'📄','contact':'👤'}
                    text += f"{icons.get(mtype,'📦')} #{mid} [{mtype}] - {content[:30]}...\n"
                await event.edit(text, buttons=[[Button.inline("🔙 رجوع", b"messages")]])
        elif data == 'del_msg':
            # 🗑️ v7.4: قائمة الرسائل كأزرار قابلة للنقر — المستخدم يضغط على الرسالة لحذفها
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            uid = get_current_user()
            c.execute("SELECT id, substr(content,1,40), msg_type FROM messages WHERE owner_id=? ORDER BY id DESC LIMIT 50", (uid,))
            msgs = c.fetchall()
            conn.close()
            if not msgs:
                await event.edit("🗑 لا توجد رسائل لحذفها", buttons=[[Button.inline("🔙 رجوع", b"messages")]])
            else:
                icons = {'text':'📝','photo':'📷','video':'🎬','audio':'🎵','document':'📄','contact':'👤'}
                buttons = []
                for mid, content, mtype in msgs:
                    icon = icons.get(mtype, '📦')
                    preview = (content or '')[:30]
                    label = f"🗑 {icon} #{mid} - {preview}"
                    buttons.append([Button.inline(label, f"del_msg_{mid}".encode())])
                buttons.append([Button.inline("🔙 رجوع", b"messages")])
                await event.edit(
                    f"🗑 **اختر رسالة للحذف** ({len(msgs)} رسالة)\n\n"
                    f"اضغط على أي رسالة لحذفها مباشرة:",
                    buttons=buttons
                )

        elif data and data.startswith('del_msg_') and data != 'del_msg':
            # 🗑️ v7.4: حذف رسالة محددة بالنقر على الزر
            set_current_user(event.sender_id)
            try:
                msg_id = int(data.replace('del_msg_', ''))
            except Exception:
                await event.answer("❌ معرّف غير صالح", alert=True)
                return
            uid = get_current_user()
            # تحقق أن الرسالة تخص المستخدم الحالي
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('SELECT id, content, msg_type, media_path FROM messages WHERE id=? AND owner_id=?', (msg_id, uid))
            row = c.fetchone()
            if not row:
                conn.close()
                await event.answer("❌ الرسالة غير موجودة أو لا تخصك", alert=True)
                return
            # حذف media_path لو موجود
            media_path = row[3]
            content_preview = (row[1] or '')[:30]
            c.execute('DELETE FROM messages WHERE id=? AND owner_id=?', (msg_id, uid))
            conn.commit()
            conn.close()
            if media_path and os.path.exists(media_path):
                try:
                    os.remove(media_path)
                except Exception:
                    pass
            vault_mark_dirty()
            await event.answer(f"✅ تم حذف الرسالة #{msg_id}", alert=False)
            # إعادة عرض قائمة الحذف (تحديث)
            event.data = b"del_msg"
            await callback_handler(event)

        elif data == 'accounts':
            vault_line = ""
            try:
                import session_vault as _sv
                has_tok = bool(_sv.resolve_github_token())
                last = _sv.get_last_backup_time()
                vault_line = ("\n\n☁️ **الحفظ السحابي للجلسات:** "
                              + ("✅ جاهز" if has_tok else "⚠️ أضف GITHUB_TOKEN في إعدادات Render"))
                if last:
                    vault_line += f" | آخر نسخة: {last}"
            except Exception:
                pass
            # 🔐 v7.2: أزرار استيراد القروبات + الحفظ/الاستعادة السحابية للأدمن فقط
            # المستخدم العادي يرى فقط: إضافة / عرض / حذف
            _acc_buttons = [
                [Button.inline("➕ إضافة", b"add_acc")],
                [Button.inline("📋 عرض", b"list_acc")],
                [Button.inline("🗑 حذف", b"del_acc")],
                [Button.inline("🔙 رجوع", b"back")],
            ]
            try:
                if is_admin(event.sender_id):
                    # للأدمن فقط: أضف الأزرار المتقدمة قبل زر الرجوع
                    _acc_buttons.insert(3, [Button.inline("📥 استيراد كل القروبات (صامت)", b"refresh_groups")])
                    _acc_buttons.insert(4, [Button.inline("☁️ حفظ سحابي الآن", b"vault_backup")])
                    _acc_buttons.insert(5, [Button.inline("☁️ استعادة من السحابة", b"vault_restore")])
            except Exception as _e:
                logger.warning(f"⚠️ is_admin check in accounts menu failed: {_e}")
            await event.edit(f"👥 **إدارة الحسابات**{vault_line}", buttons=_acc_buttons)
        elif data == 'vault_backup':
            # 🔐 v7.2: حفظ سحابي للأدمن فقط
            if not is_admin(event.sender_id):
                await event.answer("🚫 هذه الميزة للأدمن فقط", alert=True)
                return
            await event.edit("☁️ جاري الحفظ السحابي (حسابات + جلسات + مجموعات + رسائل)...")
            try:
                import session_vault as _sv
                ok, vmsg = await asyncio.to_thread(_sv.export_to_github)
                if ok:
                    _sv.clear_dirty()
                await event.edit(("✅ " if ok else "❌ ") + vmsg,
                                 buttons=[[Button.inline("🔙 رجوع", b"accounts")]])
            except Exception as e:
                await event.edit(f"❌ خطأ في الحفظ السحابي: {str(e)[:200]}",
                                 buttons=[[Button.inline("🔙 رجوع", b"accounts")]])
        elif data == 'vault_restore':
            # 🔐 v7.2: استعادة سحابية للأدمن فقط
            if not is_admin(event.sender_id):
                await event.answer("🚫 هذه الميزة للأدمن فقط", alert=True)
                return
            await event.edit("☁️ جاري السحب والاستعادة من المستودع الخاص...")
            try:
                import session_vault as _sv
                snap, vmsg = await asyncio.to_thread(_sv.import_from_github)
                if not snap:
                    snap, vmsg = await asyncio.to_thread(_sv.import_from_local)
                if not snap:
                    await event.edit(f"❌ {vmsg}",
                                     buttons=[[Button.inline("🔙 رجوع", b"accounts")]])
                    return
                _sv.restore_snapshot(snap)
                # إعادة توصيل كل الحسابات من الجلسات المستعادة
                for _cid, _cl in list(user_clients.items()):
                    try:
                        await _cl.disconnect()
                    except Exception:
                        pass
                user_clients.clear()
                await restore_sessions()
                n_acc = len(snap.get('accounts', []))
                await event.edit(
                    f"✅ **تمت الاستعادة بنجاح**\n\n"
                    f"👥 حسابات: {n_acc} (متصل: {len(user_clients)})\n"
                    f"📢 مجموعات: {len(snap.get('groups', []))}\n"
                    f"📝 رسائل: {len(snap.get('messages', []))}\n\n"
                    f"{vmsg}",
                    buttons=[[Button.inline("🔙 رجوع", b"accounts")]])
            except Exception as e:
                await event.edit(f"❌ خطأ في الاستعادة: {str(e)[:200]}",
                                 buttons=[[Button.inline("🔙 رجوع", b"accounts")]])
        elif data == 'add_acc':
            # 🧹 v7.6: تنظيف أي جلسة مؤقتة معلقة أولاً — لو ضغط المستخدم "إضافة حساب"
            # مرتين، كانت الجلسة القديمة تبقى متصلة بنفس الرقم → AuthKeyDuplicated/أخطاء غامضة
            _old_ts = temp_sessions.get(event.sender_id)
            if _old_ts:
                try:
                    await _old_ts["client"].disconnect()
                except Exception:
                    pass
                del temp_sessions[event.sender_id]
            # 🧹 v7.6: تنظيف أعلام الانتظار القديمة أيضاً (إضافة معلقة سابقاً)
            for _k in ['awaiting_phone', 'awaiting_code', 'awaiting_password']:
                set_setting(_k, '')
            await event.edit("➕ أرسل رقم الهاتف (مثال: +966512345678)\n/cancel للإلغاء")
            set_setting('awaiting_phone', 'true')
        elif data == 'list_acc':
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            uid = get_current_user()
            c.execute("SELECT id, phone, status FROM accounts WHERE owner_id=?", (uid,))
            accs = c.fetchall()
            conn.close()
            if not accs:
                await event.edit("👥 لا توجد حسابات", buttons=[[Button.inline("🔙 رجوع", b"accounts")]])
            else:
                text = "👥 **الحسابات:**\n\n"
                for aid, phone, status in accs:
                    emoji = "✅" if status == 'active' else "⏸️"
                    text += f"{emoji} #{aid} - {phone}\n"
                await event.edit(text, buttons=[[Button.inline("🔙 رجوع", b"accounts")]])
        elif data == 'del_acc':
            await event.edit("🗑 أرسل رقم الحساب:\n/cancel للإلغاء")
            set_setting('awaiting_del_acc', 'true')

        elif data == 'refresh_groups':
            # 📥 v5.1: استيراد كل القروبات صامتاً (فقط حسابات المستخدم الحالي)
            # 🔐 v7.2: للأدمن فقط — المستخدم العادي لا يرى الزر ولا يستطيع استدعاءه
            if not is_admin(event.sender_id):
                await event.answer("🚫 هذه الميزة للأدمن فقط", alert=True)
                return
            uid = get_current_user()
            my_acc_ids = set(get_accounts_for_current(DB_PATH))
            my_clients = {aid: cl for aid, cl in user_clients.items() if aid in my_acc_ids}
            if not my_clients:
                await event.edit(
                    "❌ لا توجد حسابات نشطة لك.\n\nأضف حساباً أولاً ثم اضغط هذا الزر لاستيراد كل قروباته.",
                    buttons=[[Button.inline("➕ إضافة حساب", b"add_acc")],
                             [Button.inline("🔙 رجوع", b"accounts")]]
                )
                return
            await event.edit(
                f"📥 **جاري استيراد كل القروبات...**\n\n"
                f"👥 حساباتك النشطة: {len(my_clients)}\n"
                f"⏳ صامت - لن يُنشر أي شيء في القروبات"
            )
            total_dialogs = 0
            new_groups = 0
            for acc_id, client in list(my_clients.items()):
                try:
                    added, dialogs = await _silent_import_all_groups(acc_id, client)
                    total_dialogs += dialogs
                    new_groups += added
                except Exception as e:
                    logger.error(f"❌ فشل استيراد القروبات للحساب {acc_id}: {e}")
            # العد الكلي للقروبات لهذا المستخدم
            final_count = count_groups_for_current(DB_PATH)
            await event.edit(
                f"✅ **تم استيراد كل القروبات**\n\n"
                f"👥 الحسابات: {len(my_clients)}\n"
                f"💬 الحوارات الممسوحة: {total_dialogs}\n"
                f"🆕 قروبات جديدة: {new_groups}\n"
                f"📢 إجمالي قروباتك: {final_count}\n\n"
                f"🤫 العملية صامتة - لم يُنشر أي شيء في القروبات",
                buttons=[[Button.inline("🔙 رجوع", b"accounts")]]
            )

        elif data == 'resend_code':
            # 🔄 v5.2: إعادة إرسال الرمز تلقائياً + خيار الإرسال عبر SMS
            stored_phone = get_setting('_pending_phone')
            if not stored_phone:
                await event.edit(
                    "❌ لا يوجد رقم محفوظ لإعادة الإرسال.\n\nاضغط إضافة حساب وأرسل رقمك من جديد.",
                    buttons=[[Button.inline("➕ إضافة حساب", b"add_acc")],
                             [Button.inline("🔙 رجوع", b"accounts")]]
                )
                return
            # تنظيف أي جلسة مؤقتة قديمة
            old_session = temp_sessions.get(event.sender_id)
            if old_session:
                try:
                    await old_session["client"].disconnect()
                except Exception:
                    pass
                del temp_sessions[event.sender_id]
            try:
                await event.edit(f"🔄 جاري إرسال رمز جديد إلى `{stored_phone}`...")
                client = TelegramClient(StringSession(), API_ID, API_HASH)
                await client.connect()
                result = await client.send_code_request(stored_phone)
                temp_sessions[event.sender_id] = {
                    "phone": stored_phone,
                    "client": client,
                    "phone_code_hash": result.phone_code_hash
                }
                # 🛡 v5.2: تحديث phone_code_hash في الإعدادات
                set_setting('_pending_code_hash', result.phone_code_hash)
                set_setting('awaiting_code', 'true')
                await event.edit(
                    f"✅ **تم إرسال رمز جديد إلى** `{stored_phone}`\n\n"
                    f"⏳ الرمز صالح لمدة ~5 دقائق\n"
                    f"💡 أرسل الرمز كما وصل في تيليجرام (أرقام فقط)\n\n"
                    f"📱 لو لم يصلك رمز في تيليجرام، اضغط الزر لإرساله عبر SMS:",
                    buttons=[[Button.inline("📱 إرسال عبر SMS", b"resend_sms")],
                             [Button.inline("🔄 إعادة الإرسال", b"resend_code")],
                             [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                )
            except FloodWaitError as e:
                await event.edit(
                    f"⏸ تيليجرام طلب الانتظار {e.seconds} ثانية قبل إعادة الإرسال.\n"
                    f"انتظر ثم اضغط الزر مرة أخرى.",
                    buttons=[[Button.inline("🔄 إعادة المحاولة", b"resend_code")],
                             [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                )
            except Exception as e:
                error_msg = str(e)[:300]
                err_str = str(e).lower()
                if 'flood' in err_str:
                    await event.edit(
                        f"⏸ انتظر قليلاً قبل إعادة الإرسال (تيليجرام رفض بسبب كثرة الطلبات).",
                        buttons=[[Button.inline("🔄 إعادة المحاولة", b"resend_code")],
                                 [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                    )
                else:
                    await event.edit(
                        f"❌ خطأ في إعادة إرسال الرمز: {error_msg}\n\n"
                        f"💡 أرسل رقمك من جديد:",
                        buttons=[[Button.inline("➕ إضافة حساب", b"add_acc")],
                                 [Button.inline("🔙 رجوع", b"accounts")]]
                    )
                    set_setting('awaiting_phone', 'true')

        elif data == 'resend_sms':
            # 📱 v5.2: إعادة الإرسال عبر SMS (لمن لا تصله رسائل تيليجرام الداخلية)
            stored_phone = get_setting('_pending_phone')
            if not stored_phone:
                await event.edit(
                    "❌ لا يوجد رقم محفوظ.",
                    buttons=[[Button.inline("➕ إضافة حساب", b"add_acc")],
                             [Button.inline("🔙 رجوع", b"accounts")]]
                )
                return
            old_session = temp_sessions.get(event.sender_id)
            if old_session:
                try:
                    await old_session["client"].disconnect()
                except Exception:
                    pass
                del temp_sessions[event.sender_id]
            try:
                await event.edit(f"📱 جاري إرسال الرمز عبر SMS إلى `{stored_phone}`...")
                client = TelegramClient(StringSession(), API_ID, API_HASH)
                await client.connect()
                # force_sms=True يجبر تيليجرام على إرسال الكود عبر SMS
                result = await client.send_code_request(stored_phone, force_sms=True)
                temp_sessions[event.sender_id] = {
                    "phone": stored_phone,
                    "client": client,
                    "phone_code_hash": result.phone_code_hash
                }
                set_setting('_pending_code_hash', result.phone_code_hash)
                set_setting('awaiting_code', 'true')
                await event.edit(
                    f"✅ **تم إرسال الرمز عبر SMS إلى** `{stored_phone}`\n\n"
                    f"⏳ الرمز صالح لمدة ~5 دقائق\n"
                    f"💡 أرسل الرمز الذي وصلك في الـ SMS (أرقام فقط):",
                    buttons=[[Button.inline("🔄 إعادة الإرسال عبر تيليجرام", b"resend_code")],
                             [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                )
            except FloodWaitError as e:
                await event.edit(
                    f"⏸ تيليجرام طلب الانتظار {e.seconds} ثانية.",
                    buttons=[[Button.inline("🔄 إعادة المحاولة", b"resend_sms")],
                             [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                )
            except Exception as e:
                error_msg = str(e)[:300]
                await event.edit(
                    f"❌ خطأ في إرسال SMS: {error_msg}\n\n"
                    f"💡 حاول إعادة الإرسال عبر تيليجرام:",
                    buttons=[[Button.inline("🔄 إعادة الإرسال عبر تيليجرام", b"resend_code")],
                             [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                )

        elif data == 'cancel_add_acc':
            # 🛑 إلغاء عملية إضافة الحساب وتنظيف الحالة
            for key in ['awaiting_phone', 'awaiting_code', 'awaiting_password', '_pending_phone', '_pending_code_hash']:
                set_setting(key, '')
            old_session = temp_sessions.get(event.sender_id)
            if old_session:
                try:
                    await old_session["client"].disconnect()
                except Exception:
                    pass
                del temp_sessions[event.sender_id]
            await event.edit(
                "✅ تم إلغاء عملية إضافة الحساب.",
                buttons=[[Button.inline("🔙 الحسابات", b"accounts")],
                         [Button.inline("🏠 الرئيسية", b"back")]]
            )

        elif data == 'settings':
            obf_status = get_setting('obfuscation_enabled', 'on')
            await event.edit(
                "⚙️ **الإعدادات**\n\n"
                f"⏱ مدة النشر العادي: {get_setting('message_interval', '3')} ثانية\n"
                f"⚡ مدة النشر السريع: {get_setting('fast_post_delay', '3')} ثانية\n"
                f"🚀 فاصل الانضمام: {get_setting('join_interval', '30')} ثانية\n"
                f"📋 طابور الانضمام: {len(join_queue)} رابط\n"
                f"🛡 التشفير: {get_setting('encryption', 'on')}\n"
                f"🎭 مكافحة الكشف: {get_setting('anti_detect', 'on')}\n"
                f"🎭 تشويش النص: {obf_status}\n"
                f"📳 Jitter: {get_setting('use_jitter', 'on')}\n"
                f"🔄 تشويش YayText & Messletters: {get_setting('yaytext_messletters_obfuscation', 'on')}",
                buttons=get_settings_menu()
            )

        elif data == 'set_msg_interval':
            await event.edit("⏱ أرسل المدة (2-600 ثانية، الحد الأدنى 2):\n/cancel للإلغاء")
            set_setting('awaiting_msg_interval', 'true')
        elif data == 'set_join_interval':
            await event.edit("⏱ أرسل الفاصل الزمني بين الروابط (5-300 ثانية، الافتراضي: 30):\n/cancel للإلغاء")
            set_setting('awaiting_join_interval', 'true')
        elif data == 'toggle_enc':
            current = get_setting('encryption', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('encryption', new_val)
            await event.answer(f"التشفير: {'مفعل' if new_val == 'on' else 'معطل'}")
            await event.edit("⚙️ الإعدادات", buttons=get_settings_menu())
        elif data == 'enc_test':
            # 🧪 v4.5 اختبار النشر - إعلانك الحقيقي قبل/بعد التكويد
            # (عين المستخدم 👤 + عين بوتات الحماية 🤖) - لا نصوص تجريبية
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            uid = get_current_user()
            c.execute("SELECT content FROM messages WHERE content IS NOT NULL AND content != '' AND owner_id=? ORDER BY id DESC LIMIT 1", (uid,))
            row = c.fetchone()
            conn.close()
            if not row or not (row[0] or '').strip():
                await event.edit(
                    "🧪 **اختبار النشر**\n\n"
                    "❌ لا توجد رسالة محفوظة بعد.\n\n"
                    "📝 أضف إعلانك أولاً من زر **📝 الرسائل** ثم ارجع هنا — سترى:\n"
                    "• إعلانك قبل التكويد وبعده\n"
                    "• 👤 النص الذي يراه المستخدم\n"
                    "• 🤖 النص الذي تراه بوتات الحماية",
                    buttons=[[Button.inline("📝 الرسائل", b"messages")],
                             [Button.inline("🔙 رجوع", b"back")]])
                return
            raw = row[0]
            encoded, use_html, ents = prepare_content_for_sending(raw)
            _last_publish_test.clear()
            _last_publish_test.update(raw=raw, encoded=encoded, ents=ents)
            report = build_publish_test_report(raw, encoded, ents)
            await event.edit(report, parse_mode='md', buttons=[
                [Button.inline("👤 النص الذي يراه المستخدم", b"test_user_view"),
                 Button.inline("🤖 النص الذي تراه البوتات", b"test_bot_view")],
                [Button.inline("🎯 إخفاء اليوزر/الرابط كزر", b"link_guard_menu")],
                [Button.inline("🔙 رجوع", b"back")],
            ])

        elif data == 'test_user_view':
            # 👤 معاينة حية: النص المكوَّد كما يظهر للمستخدم تماماً
            # (بنفس كيانات النشر: منشن قابل للضغط + أزرار ارتباط)
            t = _last_publish_test.get('encoded')
            if not t:
                await event.answer("اضغط اختبار النشر أولاً", alert=True)
                return
            await event.answer()
            ents = _last_publish_test.get('ents')
            try:
                await event.respond("👤👇 هذا ما يراه المستخدم بعد التكويد (جرب الضغط على اليوزر):")
            except Exception:
                pass
            try:
                await event.respond(t[:4000], parse_mode=None, formatting_entities=ents)
            except Exception:
                await event.respond(t[:4000], parse_mode=None)

        elif data == 'test_bot_view':
            # 🤖 معاينة: النص الخام بعين بوتات الحماية
            # كل حرف خفي يُعرض ◌ — هذا ما تبحث فيه أدوات الفحص فعلياً
            t = _last_publish_test.get('encoded')
            if not t:
                await event.answer("اضغط اختبار النشر أولاً", alert=True)
                return
            await event.answer()
            inv_count = sum(1 for ch in t if _is_invisible_cp(ord(ch)))
            viz = visualize_invisibles(t)
            body = (f"🤖👇 هذا ما تراه بوتات الحماية (كل ◌ = حرف خفي مخفي عن البشر)\n"
                    f"إجمالي الأحرف الخفية: {inv_count}\n\n{viz[:3800]}")
            await event.respond(body[:4000], parse_mode=None)

        # ═══════════════════════════════════════════════════════════
        #  🔬 Adaptive Obfuscation Engine - محرك التشويش التكيفي
        # ═══════════════════════════════════════════════════════════

        elif data == 'adaptive_menu':
            await event.edit("🔬 **Adaptive Obfuscation Engine**\n\nمحرك التشويش التكيفي - 7 طبقات ذكية لتجاوز بوتات الحماية", buttons=get_adaptive_menu())

        # ═══════════════════════════════════════════════════════════
        #  🫥 Send Mode - وضع الإرسال الموحد
        # ═══════════════════════════════════════════════════════════

        elif data == 'send_mode_menu':
            current = get_setting('send_mode', 'normal')
            info = SEND_MODES.get(current, SEND_MODES['normal'])
            await event.edit(
                f"🎛 **وضع الإرسال الموحد**\n\n"
                f"📌 **الوضع الحالي:** {info['icon']} `{current}`\n"
                f"📋 {info['description']}\n\n"
                f"💡 اختر الوضع من القائمة - يُطبق على كل الرسائل المرسلة (فورية ومجدولة)",
                buttons=get_send_mode_menu()
            )

        elif data.startswith('set_mode_'):
            mode = data.replace('set_mode_', '')
            if mode in SEND_MODES:
                set_setting('send_mode', mode)
                stego_engine.set_mode(mode)
                info = SEND_MODES[mode]
                await event.answer(f"✅ {info['name']}")
                await event.edit(
                    f"✅ **تم تغيير وضع الإرسال!**\n\n"
                    f"{info['icon']} **الوضع الجديد:** `{mode}`\n"
                    f"📋 {info['description']}\n\n"
                    f"💡 كل الرسائل الجديدة ستُرسل بهذا الوضع",
                    buttons=get_send_mode_menu()
                )

        elif data == 'toggle_adaptive':
            current = get_setting('adaptive_obfuscation_enabled', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('adaptive_obfuscation_enabled', new_val)
            status = "مفعل ✅" if new_val == 'on' else "معطل ❌"
            await event.answer(f"🔬 Adaptive Obfuscation: {status}")
            await event.edit(f"👻 **Ghost Encoding v4.0: {status}**\n\n{'✅ المحرك يعمل الآن - تكويد حديث غير مرئي، رسم كلماتك يبقى كما هو 100%' if new_val == 'on' else '❌ المحرك متوقف - سيتم استخدام التشفير العادي'}", buttons=get_adaptive_menu())

        elif data == 'adaptive_profile':
            current = get_setting('adaptive_obfuscation_profile', 'medium')
            profiles = ['light', 'medium', 'aggressive', 'insane']
            try:
                idx = profiles.index(current)
            except ValueError:
                idx = 1
            new_profile = profiles[(idx + 1) % len(profiles)]
            set_setting('adaptive_obfuscation_profile', new_profile)
            await event.answer(f"⚡ القوة: {new_profile}")
            emoji = {'light': '🟢', 'medium': '🟡', 'aggressive': '🟠', 'insane': '🔴'}[new_profile]
            descriptions = {
                'light': '🟢 خفيف - كثافة خفية منخفضة (النص شبه نظيف من الداخل)',
                'medium': '🟡 متوسط - توازن مثالي بين التخفي والطول (الافتراضي)',
                'aggressive': '🟠 قوي - لبوتات الحماية الصارمة',
                'insane': '🔴 عنيف - أقصى تكويد للحالات القصوى',
            }
            await event.edit(f"⚡ **مستوى القوة تغيّر**\n\n{descriptions[new_profile]}", buttons=get_adaptive_menu())

        elif data == 'adaptive_layers':
            layers_info = "👻 **قنوات Ghost Encoding v4.2**\n\n"
            layers_ar = {
                'ghost_vs_channel': '1️⃣ قناة VS الشفافة (240 حرف خفي حديث)',
                'cf_boundary': '2️⃣ قناة الحدود الآمنة (مواضع محسوبة)',
                'keyword_boost': '3️⃣ تعزيز الكلمات المفتاحية',
                'salt': '4️⃣ بصمة الأشباح (فريدة لكل رسالة)',
                'sensitive_shield': '🎯 حقن خفي داخل اليوزرات (احتياطي - درع الروابط أفضل)',
                'arabic_forms': '⛔ أشكال العرض (معطلة - كانت تغير الرسم)',
                'nfd': '⛔ NFD (معطلة - كانت تفكك الحروف)',
                'tag_chars': '⛔ Tag Characters (معطلة - كانت تخفي الحروف)',
            }
            lg_status = "✅" if get_setting('link_guard_enabled', 'on') == 'on' else "❌"
            layers_info += f"🛡 درع الروابط (أزرار ارتباط تشعبي): {lg_status}\n"
            layers_info += "   مفعّل = يوزراتك وأرقامك أزرار قابلة للضغط\n"
            for key, name in layers_ar.items():
                status = "✅" if adaptive_engine.get_layer_status(key) else "❌"
                layers_info += f"  {status} {name}\n"
            await event.edit(layers_info, buttons=get_adaptive_menu())

        elif data == 'adaptive_test':
            sample = "اشترك في قناتنا https://t.me/example عروض حصرية! اتصل: 0555123456"
            msg = f"🧪 **اختبار Adaptive Obfuscation**\n\n📝 **النص الأصلي:**\n{sample}\n\n"
            for profile in ['light', 'medium', 'aggressive', 'insane']:
                eng = AdaptiveObfuscationEngine(profile=profile)
                result, info = eng.obfuscate(sample)
                emoji = {'light': '🟢', 'medium': '🟡', 'aggressive': '🟠', 'insane': '🔴'}[profile]
                msg += f"{emoji} **{profile.upper()}** ({len(result)} حرف):\n{result}\n\n"
            msg += "💡 كل النصوص تبدو **متطابقة تماماً** للعين لكن الكود الداخلي مختلف كلياً - بوتات الحماية لا تجد الكلمات المفتاحية!"
            await event.edit(msg, buttons=[[Button.inline("🔙 رجوع", b"adaptive_menu")]])

        elif data == 'adaptive_info':
            profile = get_setting('adaptive_obfuscation_profile', 'medium')
            adaptive_engine.set_profile(profile)
            info = adaptive_engine.get_info()
            await event.edit(info, buttons=get_adaptive_menu())

        # ✍️ تقوية العرض - تنسيق غامق/تحته خط فوق النص المكوَّد
        elif data == 'style_boost_menu':
            cur = get_setting('text_style_boost', 'off')
            opts = [
                ('off', '📝 عادي (بدون تنسيق)'),
                ('bold', '🔠 غامق قوي'),
                ('underline', '🖊 تحته خط'),
                ('both', '✨ غامق + خط'),
            ]
            buttons = [[Button.inline(f"{label}{' ✅' if key == cur else ''}", f"set_style_{key}".encode())] for key, label in opts]
            buttons.append([Button.inline("🔙 رجوع", b"adaptive_menu")])
            await event.edit(
                "✍️ **تقوية العرض**\n\n"
                "تنسيق عرض فقط فوق نصك المكوَّد:\n"
                "• يجعل الخط **غامقاً قوياً** أو يضع **خطاً تحت النص**\n"
                "• لا يعدل حرفاً واحداً من كلماتك - تنسيق عرض فقط\n"
                "• يزيد وضوح القراءة للمستخدمين\n"
                "• التكويد الخفي يستمر بالعمل كالمعتاد تحته\n\n"
                "اختر الشكل:",
                buttons=buttons
            )
        elif data.startswith('set_style_'):
            style = data.replace('set_style_', '', 1)
            if style in ('off', 'bold', 'underline', 'both'):
                set_setting('text_style_boost', style)
                labels = {'off': '📝 عادي', 'bold': '🔠 غامق قوي', 'underline': '🖊 تحته خط', 'both': '✨ غامق + خط'}
                await event.answer(f"تقوية العرض: {labels[style]}")
                await event.edit(
                    f"✅ **تم ضبط تقوية العرض: {labels[style]}**\n\n"
                    "🔍 **معاينة حية** (نص مكوَّد فعلياً كما سيُنشر في المجموعات):\n",
                    buttons=[[Button.inline("🔙 رجوع", b"adaptive_menu")]]
                )
                # معاينة حية: المسار الكامل v4.2 (Ghost + درع الروابط + التنسيق)
                sample = "✅اعذار طبية تطبيق صحتي\n✅مرافق @ppppokl اتصل 0555123456"
                encoded, _, ents = prepare_content_for_sending(sample)
                try:
                    await event.respond(encoded, formatting_entities=ents)
                except Exception:
                    await event.respond(sample)
            else:
                await event.answer("خيار غير معروف", alert=True)

        # ═══════════════════════════════════════════════════════════
        #  🛡 درع الروابط v4.2 - الارتباط التشعبي الذكي (يوزر/هاتف/رابط → زر)
        # ═══════════════════════════════════════════════════════════

        elif data == 'link_guard_menu':
            from link_guard import DEFAULT_ANCHOR, parse_targets
            anchor = get_setting('link_guard_anchor', DEFAULT_ANCHOR) or DEFAULT_ANCHOR
            cc = get_setting('link_guard_country_code', '967')
            lg_status = "✅ مفعّل" if get_setting('link_guard_enabled', 'on') == 'on' else "❌ معطل"
            n_targets = len(parse_targets(get_setting('link_guard_targets', ''), cc))
            await event.edit(
                "🛡 **درع الروابط - الارتباط التشعبي v4.3**\n\n"
                "🎯 **الوضع اليدوي - أنت وحدك من يحدد:**\n"
                f"• أضفت {n_targets} هدف (يوزر/هاتف/رابط)\n"
                f"• كل إعلان يحتوي أحد أهدافك → يتحول لزر [{anchor[:15]}]\n"
                "• الإعلان بلا أهدافك → يُنشر كما هو بلا أي إضافات\n"
                "• لم تحدد شيئاً؟ → البوت لا يضيف أي يوزر أو رقم من عنده\n\n"
                "✅ الضغط يعمل 100% (كيان رسمي في تيليجرام)\n"
                "✅ الهدف المُستبدل يختفي نصاً → البوتات لا تلتقطه\n"
                "✅ اليوزرات المتبقية في النص تبقى قابلة للضغط (كيان Mention صريح)\n"
                "✅ باقي النص يبقى مشفراً بـ Ghost Encoding كالمعتاد",
                buttons=get_link_guard_menu()
            )

        elif data == 'toggle_link_guard':
            current = get_setting('link_guard_enabled', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('link_guard_enabled', new_val)
            status = "مفعّل ✅" if new_val == 'on' else "معطل ❌"
            await event.answer(f"درع الروابط: {status}")
            await event.edit(
                f"🛡 **درع الروابط: {status}**\n\n"
                + ("🎯 أهدافك المحددة فقط تتحول لأزرار ارتباط تشعبي قابلة للضغط\n"
                   "الإعلانات بلا أهدافك تُنشر كما هي بلا أي إضافات"
                   if new_val == 'on' else
                   "⚠️ الدرع معطل: لن يتحول أي يوزر أو رقم لزر ارتباط\n"
                   "(اليوزرات تبقى ظاهرة وقابلة للضغط كنص عادي)"),
                buttons=get_link_guard_menu()
            )

        elif data == 'lg_targets_menu':
            from link_guard import parse_targets, targets_summary
            cc = get_setting('link_guard_country_code', '967')
            targets = parse_targets(get_setting('link_guard_targets', ''), cc)
            if targets:
                body = targets_summary(targets)
                tip = ("💡 اضغط على أي هدف لحذفه\n"
                       "📌 فقط الأهداف أعلاه تتحول لأزرار في إعلاناتك\n"
                       "ما لم تضفه أنت لا يضيفه البوت أبداً")
            else:
                body = "(لا أهداف بعد)"
                tip = ("⚠️ لا أهداف = لا يُضاف أي ارتباط تشعبي في إعلاناتك\n"
                       "والإعلانات تنشر كما هي - اليوزرات تبقى قابلة للضغط\n\n"
                       "أمثلة مقبولة:\n"
                       "• @ppppokl أو t.me/ppppokl\n"
                       "• 0777123456 أو +967777123456\n"
                       "• https://wa.me/967777123456 أو أي رابط")
            await event.edit(
                f"🎯 **أهداف الارتباط التشعبي ({len(targets)})**\n\n"
                f"{body}\n\n{tip}",
                buttons=get_lg_targets_menu()
            )

        elif data == 'lg_target_add':
            await event.edit(
                "🎯 **أرسل الهدف الآن** (يوزر أو رقم أو رابط)\n\n"
                "أمثلة:\n"
                "• `@ppppokl` أو `t.me/ppppokl`\n"
                "• `0777123456` أو `+967777123456`\n"
                "• `https://wa.me/967777123456`\n\n"
                "📌 الهدف يُستبدل في الإعلان بزر الارتباط الذي يفتح وجهته\n"
                "/cancel للإلغاء",
                parse_mode='md'
            )
            set_setting('awaiting_lg_target_add', 'true')

        elif data.startswith('lg_target_del_'):
            try:
                idx = int(data.replace('lg_target_del_', '', 1))
                from link_guard import parse_targets
                cc = get_setting('link_guard_country_code', '967')
                targets = parse_targets(get_setting('link_guard_targets', ''), cc)
                if 0 <= idx < len(targets):
                    removed = targets.pop(idx)
                    keep = [t['raw'] for t in targets]
                    set_setting('link_guard_targets', '\n'.join(keep))
                    await event.answer(f"حُذف: {removed['label'][:25]}")
                    await event.edit(
                        f"✅ **حُذف الهدف:** {removed['label']}\n\n"
                        "لن يتحول بعد الآن لزر ارتباط",
                        buttons=get_lg_targets_menu()
                    )
            except ValueError:
                pass

        elif data == 'lg_target_clear':
            set_setting('link_guard_targets', '')
            await event.answer("تم مسح كل الأهداف")
            await event.edit(
                "🗑 **تم مسح كل الأهداف**\n\n"
                "الآن لن يُضاف أي ارتباط تشعبي في أي إعلان\n"
                "والبوت لن يضيف أي يوزر أو رقم من عنده أبداً",
                buttons=get_lg_targets_menu()
            )

        elif data == 'lg_anchor_menu':
            await event.edit(
                "💬 **نص زر الارتباط التشعبي**\n\n"
                "هذا النص سيحل محل @اليوزر/رقم الهاتف/الرابط في الإعلان\n"
                "وعند ضغطه ينقل القارئ للوجهة (تيليجرام/واتساب/الرابط)\n\n"
                "⚠️ لا تستخدم روابط أو أرقاماً في النص نفسه",
                buttons=get_lg_anchor_menu()
            )

        elif data == 'lg_anchor_custom':
            await event.edit(
                "✍️ **أرسل نص الزر المخصص الآن**\n\n"
                "مثال: `اطلب الآن مجاناً`\n\n"
                "⚠️ نص قصير وواضح - بدون روابط أو أرقام\n"
                "/cancel للإلغاء"
            )
            set_setting('awaiting_lg_anchor', 'true')

        elif data.startswith('lg_anchor_'):
            try:
                idx = int(data.replace('lg_anchor_', '', 1))
                from link_guard import ANCHOR_PRESETS
                if 0 <= idx < len(ANCHOR_PRESETS):
                    set_setting('link_guard_anchor', ANCHOR_PRESETS[idx])
                    await event.answer(f"✅ نص الزر: {ANCHOR_PRESETS[idx]}")
                    await event.edit(
                        f"✅ **تم ضبط نص الزر:** {ANCHOR_PRESETS[idx]}",
                        buttons=get_lg_anchor_menu()
                    )
            except ValueError:
                pass

        elif data == 'lg_cc_menu':
            await event.edit(
                "🌍 **كود الدولة لأرقام الهواتف**\n\n"
                "عند تحويل رقم هاتف محلي (مثل 0777123456) لزر وتساب،\n"
                "يُستخدم هذا الكود لبناء الرابط الدولي wa.me\n\n"
                "اختر بلدك:",
                buttons=get_lg_cc_menu()
            )

        elif data.startswith('lg_cc_'):
            code = data.replace('lg_cc_', '', 1)
            if code.isdigit() and 1 <= len(code) <= 4:
                set_setting('link_guard_country_code', code)
                await event.answer(f"كود الدولة: {code}")
                await event.edit(
                    f"✅ **تم ضبط كود الدولة: +{code}**\n\n"
                    "أرقام الهواتف المحلية ستفتح واتساب بالصيغة الدولية الصحيحة",
                    buttons=get_lg_cc_menu()
                )

        elif data == 'lg_test':
            from link_guard import DEFAULT_ANCHOR, analyze as lg_analyze, parse_targets
            anchor = get_setting('link_guard_anchor', DEFAULT_ANCHOR) or DEFAULT_ANCHOR
            cc = get_setting('link_guard_country_code', '967')
            targets = parse_targets(get_setting('link_guard_targets', ''), cc)
            if not targets:
                msg = ("🧪 **اختبار درع الروابط**\n\n"
                       "⚠️ **لا توجد أهداف محددة منك بعد!**\n\n"
                       "الوضع الحالي: البوت **لا يضيف أي يوزر أو رقم أو رابط من عنده**\n"
                       "إعلاناتك تُنشر كما هي - واليوزرات داخلها تبقى قابلة للضغط\n\n"
                       "🎯 أضف أهدافك أولاً من زر (🎯 أهداف الارتباط)")
                await event.edit(msg,
                                 buttons=[[Button.inline("🎯 إضافة هدف الآن", b"lg_target_add")],
                                          [Button.inline("🔙 رجوع", b"link_guard_menu")]])
                return
            # الإعلان الحقيقي: أحدث رسالة محفوظة (نصك أنت وليس نصوص تجريبية)
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            uid = get_current_user()
            c.execute("SELECT content FROM messages WHERE content IS NOT NULL AND content != '' AND owner_id=? ORDER BY id DESC LIMIT 1", (uid,))
            row = c.fetchone()
            conn.close()
            if not row or not (row[0] or '').strip():
                await event.edit(
                    "🧪 لا توجد رسالة محفوظة للاختبار\nاحفظ إعلانك أولاً من (📝 إضافة رسالة)",
                    buttons=[[Button.inline("🔙 رجوع", b"link_guard_menu")]])
                return
            sample = row[0]
            hits = lg_analyze(sample, country_code=cc, targets=targets)
            msg = f"🧪 **اختبار درع الروابط على إعلانك المحفوظ**\n\n📝 **الإعلان:**\n{sample[:600]}\n\n🔄 **التحويلات (أهدافك فقط):**\n"
            if hits:
                for tok, kind, url in hits:
                    kind_ar = {'mention': '👤 يوزر', 'phone': '📱 هاتف/وتس', 'url': '🔗 رابط'}.get(kind, kind)
                    msg += f"• {kind_ar} `{tok[:20]}` → الزر يفتح: `{url[:40]}`\n"
            else:
                msg += "• إعلانك لا يحتوي أي هدف من أهدافك المحددة → سيُنشر كما هو بلا إضافات ✅\n"
            msg += "\n👇 **نسخة حية مطابقة لما سيُنشر - جرب الضغط:**"
            await event.edit(msg, parse_mode='md',
                             buttons=[[Button.inline("🔙 رجوع", b"link_guard_menu")]])
            # النسخة الحية: نفس مسار النشر بالضبط (Ghost + الدرع + كيانات الأزرار)
            out, _, ents = prepare_content_for_sending(sample)
            try:
                await event.respond(out, formatting_entities=ents)
            except Exception:
                await event.respond(out)

        # ═══════════════════════════════════════════════════════════
        #  ✨ Fancy Text - محرك الأنماط النصية الخارق (26 نمط)
        # ═══════════════════════════════════════════════════════════

        elif data == 'fancy_text_menu':
            # قائمة اختيار النمط - مقسمة حسب التصنيف
            # الأنماط غير المقروءة تظهر مع علامة ⚠️ (مهم: باقي الأعضاء يجب أن يقرؤوا النص)
            current_style = get_setting('fancy_text_style', 'strikethrough')
            current_intensity = get_setting('fancy_text_zalgo_intensity', 'medium')
            buttons = []
            categories = fancy_engine.get_categories()
            for cat_id, cat_name in categories.items():
                buttons.append([Button.inline(f"── {cat_name} ──", b"fancy_text_noop")])
                styles_in_cat = [(k, v) for k, v in fancy_engine.STYLES.items() if v['category'] == cat_id]
                row = []
                for style_id, style_info in styles_in_cat:
                    selected_mark = "✅ " if style_id == current_style else ""
                    readable = style_info.get('readable', False)
                    arabic_ok = style_info.get('arabic_compatible', False)
                    # علامة التحذير للأنماط غير المقروءة
                    warn = "⚠️ " if not readable else ""
                    # علامة للأنماط التي لا تعمل على العربية
                    lang_mark = "" if arabic_ok else "🌐 "  # 🌐 = لاتيني فقط
                    btn_text = f"{selected_mark}{warn}{lang_mark}{style_info['icon']} {style_info['name']}"
                    if len(btn_text) > 28:
                        btn_text = btn_text[:28]
                    row.append(Button.inline(btn_text, f"fts_{style_id}".encode()))
                    if len(row) == 2:
                        buttons.append(row)
                        row = []
                if row:
                    buttons.append(row)
            buttons.append([Button.inline(f"⚡ شدة Zalgo: {current_intensity}", b"fancy_text_zalgo_level")])
            buttons.append([Button.inline("🔙 رجوع للقائمة الرئيسية", b"back")])
            # إعداد رسالة توضيحية
            current_info = fancy_engine.STYLES.get(current_style, {})
            current_readable = current_info.get('readable', False)
            current_arabic = current_info.get('arabic_compatible', False)
            status_emoji = "✅" if current_readable else "⚠️"
            status_text = "مقروء للبشر" if current_readable else "⚠️ غير مقروء للبشر"
            arabic_text = "✓ يدعم العربية" if current_arabic else "لاتيني فقط"
            await event.edit(
                f"✨ **اختيار نمط Fancy Text**\n\n"
                f"📊 النمط الحالي: **{current_info.get('name', current_style)}**\n"
                f"👁️ قابلية القراءة: {status_emoji} {status_text}\n"
                f"🔤 العربية: {arabic_text}\n"
                f"⚡ شدة Zalgo: **{current_intensity}**\n\n"
                f"ℹ️ **مفتاح الرموز:**\n"
                f"✅ = محدد | ⚠️ = صعب القراءة | 🌐 = لاتيني فقط\n\n"
                f"⚠️ **تنبيه:** اختر نمطاً مقروءاً لكي يستطيع باقي الأعضاء قراءة منشوراتك.",
                buttons=buttons
            )

        elif data == 'fancy_text_zalgo_level':
            current = get_setting('fancy_text_zalgo_intensity', 'medium')
            levels = ['light', 'medium', 'heavy', 'insane']
            try:
                idx = levels.index(current)
            except ValueError:
                idx = 1
            new_level = levels[(idx + 1) % len(levels)]
            set_setting('fancy_text_zalgo_intensity', new_level)
            await event.answer(f"⚡ شدة Zalgo: {new_level}")
            # إعادة عرض قائمة Fancy Text (نفس منطق fancy_text_menu)
            current_style = get_setting('fancy_text_style', 'strikethrough')
            buttons = []
            categories = fancy_engine.get_categories()
            for cat_id, cat_name in categories.items():
                buttons.append([Button.inline(f"── {cat_name} ──", b"fancy_text_noop")])
                styles_in_cat = [(k, v) for k, v in fancy_engine.STYLES.items() if v['category'] == cat_id]
                row = []
                for style_id, style_info in styles_in_cat:
                    selected_mark = "✅ " if style_id == current_style else ""
                    readable = style_info.get('readable', False)
                    arabic_ok = style_info.get('arabic_compatible', False)
                    warn = "⚠️ " if not readable else ""
                    lang_mark = "" if arabic_ok else "🌐 "
                    btn_text = f"{selected_mark}{warn}{lang_mark}{style_info['icon']} {style_info['name']}"
                    if len(btn_text) > 28:
                        btn_text = btn_text[:28]
                    row.append(Button.inline(btn_text, f"fts_{style_id}".encode()))
                    if len(row) == 2:
                        buttons.append(row)
                        row = []
                if row:
                    buttons.append(row)
            buttons.append([Button.inline(f"⚡ شدة Zalgo: {new_level}", b"fancy_text_zalgo_level")])
            buttons.append([Button.inline("🔙 رجوع للقائمة الرئيسية", b"back")])
            await event.edit(
                f"✨ **اختيار نمط Fancy Text**\n\n"
                f"📊 النمط الحالي: **{fancy_engine.STYLES.get(current_style, {}).get('name', current_style)}**\n"
                f"⚡ شدة Zalgo: **{new_level}**\n\n"
                f"ℹ️ **مفتاح الرموز:**\n"
                f"✅ = محدد | ⚠️ = صعب القراءة | 🌐 = لاتيني فقط\n\n"
                f"⚠️ **تنبيه:** اختر نمطاً مقروءاً لكي يستطيع باقي الأعضاء قراءة منشوراتك.",
                buttons=buttons
            )

        elif data == 'fancy_text_noop':
            # زر غير قابل للنقر (عنوان فقط)
            await event.answer("علامة تبويب", alert=False)

        elif data == 'fancy_text_preview':
            # معاينة كل الأنماط على نص تجريبي
            sample = "اشترك في قناتنا https://t.me/example عروض حصرية! Hello World"
            current_style = get_setting('fancy_text_style', 'strikethrough')
            current_intensity = get_setting('fancy_text_zalgo_intensity', 'medium')
            msg = f"🧪 **معاينة كل الأنماط (26 نمط)**\n\n📝 **النص الأصلي:**\n{sample}\n\n"
            msg += "ℹ️ الرموز: ✅ = محدد | ⚠️ = صعب القراءة للبشر | 🌐 = لاتيني فقط\n"
            categories = fancy_engine.get_categories()
            for cat_id, cat_name in categories.items():
                msg += f"\n📂 **{cat_name}**\n"
                styles_in_cat = [(k, v) for k, v in fancy_engine.STYLES.items() if v['category'] == cat_id]
                for style_id, style_info in styles_in_cat:
                    try:
                        if style_id == 'zalgo':
                            transformed = fancy_engine.zalgo(sample, intensity=current_intensity)
                        else:
                            transformed = fancy_engine.apply_style(sample, style_id)
                        selected = "✅" if style_id == current_style else "  "
                        readable_mark = "⚠️ " if not style_info.get('readable', False) else "✅ "
                        lang_mark = "🌐 " if not style_info.get('arabic_compatible', False) else ""
                        msg += f"\n{selected} {readable_mark}{lang_mark}{style_info['icon']} **{style_info['name']}** ({style_info['ar']}):\n{transformed}\n"
                    except Exception as e:
                        msg += f"\n❌ {style_info['name']}: خطأ - {e}\n"
            msg += f"\n💡 النمط الحالي محدد بـ ✅. اضغط 'اختيار النمط' للتغيير."
            msg += f"\n⚠️ تجنب الأنماط ⚠️ لكي يقرأ باقي الأعضاء منشوراتك."
            await event.edit(
                msg,
                buttons=[
                    [Button.inline("🎯 اختيار نمط", b"fancy_text_menu"),
                     Button.inline("⚡ شدة Zalgo", b"fancy_text_zalgo_level")],
                    [Button.inline("🔙 رجوع", b"back")]
                ]
            )

        elif data.startswith('fts_'):
            # اختيار نمط معين
            style_id = data[4:]  # إزالة بادئة 'fts_'
            if style_id in fancy_engine.STYLES:
                set_setting('fancy_text_style', style_id)
                style_info = fancy_engine.STYLES[style_id]
                # تطبيق النمط على نص تجريبي
                example = "اشترك في قناتنا https://t.me/example عروض حصرية! Hello"
                if style_id == 'zalgo':
                    intensity = get_setting('fancy_text_zalgo_intensity', 'medium')
                    transformed = fancy_engine.zalgo(example, intensity=intensity)
                else:
                    transformed = fancy_engine.apply_style(example, style_id)
                # فحص قابلية القراءة لعرض تحذير
                readable = style_info.get('readable', False)
                arabic_ok = style_info.get('arabic_compatible', False)
                human_note = style_info.get('human_note', '')
                if readable:
                    if arabic_ok:
                        readability_msg = "✅ **مقروء للبشر** ✓ يدعم العربية\nالنص يبقى مفهوماً لباقي الأعضاء."
                    else:
                        readability_msg = "✅ **مقروء للبشر** ⚠️ لاتيني فقط\nالعربية تبقى كما هي، اللاتيني يتحول فقط."
                else:
                    readability_msg = f"⚠️ **تحذير: غير مقروء للبشر**\n{human_note}\n\n🚫 باقي الأعضاء لن يستطيعوا قراءة النص بسهولة!"
                await event.answer(f"✅ تم اختيار: {style_info['name']}")
                await event.edit(
                    f"✅ **تم اختيار النمط: {style_info['name']}**\n\n"
                    f"📊 الوصف: {style_info['ar']}\n"
                    f"📂 التصنيف: {fancy_engine.get_categories().get(style_info['category'], '')}\n\n"
                    f"👁️ **قابلية القراءة:**\n{readability_msg}\n\n"
                    f"📝 **النص الأصلي:**\n{example}\n\n"
                    f"✨ **بعد التطبيق ({style_info['name']}):**\n{transformed}\n\n"
                    f"💡 هذا النمط سيُطبق على كل الإعلانات المنشورة.",
                    buttons=[
                        [Button.inline("🧪 معاينة كل الأنماط", b"fancy_text_preview"),
                         Button.inline("🎯 اختيار نمط آخر", b"fancy_text_menu")],
                        [Button.inline("🔙 رجوع للقائمة الرئيسية", b"back")]
                    ]
                )

        elif data == 'toggle_anti':
            current = get_setting('anti_detect', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('anti_detect', new_val)
            await event.answer(f"مكافحة الكشف: {'مفعلة' if new_val == 'on' else 'معطلة'}")
            await event.edit("⚙️ الإعدادات", buttons=get_settings_menu())
        elif data == 'toggle_obfuscate':
            current = get_setting('obfuscation_enabled', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('obfuscation_enabled', new_val)
            await event.answer(f"تشويش النص: {'مفعل' if new_val == 'on' else 'معطل'}")
            await event.edit("⚙️ الإعدادات", buttons=get_settings_menu())
        elif data == 'toggle_jitter':
            current = get_setting('use_jitter', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('use_jitter', new_val)
            await event.answer(f"Jitter: {'مفعل' if new_val == 'on' else 'معطل'}")
            await event.edit("⚙️ الإعدادات", buttons=get_settings_menu())
        elif data == 'toggle_yaytext':
            current = get_setting('yaytext_messletters_obfuscation', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('yaytext_messletters_obfuscation', new_val)
            if new_val == 'on':
                example = "Hello World عروض حصرية @user https://t.me/test 966512345678"
                preview_text, preview_entities = yaytext_obfuscator.obfuscate(example)
                await event.answer("تشويش YayText & Messletters: مفعل ✨")
                await event.edit(
                    f"🔄 **تشويش YayText & Messletters: مفعل** ✅\n\n"
                    f"📝 **معاينة:**\n"
                    f"الأصلي: {example}\n"
                    f"المشوش: {preview_text}\n\n"
                    f"🎨 **أنماط النصوص ({len(yaytext_obfuscator.get_all_style_names())}):**\n"
                    f"• Bold, Italic, Bold Italic, Monospace\n"
                    f"• Script, Bold Script, Fraktur, Bold Fraktur\n"
                    f"• Double-Struck, Sans-Serif, Fullwidth\n"
                    f"• Small Caps, Strikethrough, Underline\n"
                    f"• Homoglyphs, زخارف Messletters\n\n"
                    f"🔗 **الروابط:** نص مشوش + كيان مخفي (قابل للضغط! ✅)\n"
                    f"   → بوتات الحماية لا تجد الرابط في النص\n"
                    f"   → الضغط على النص المشوش يفتح الرابط الحقيقي\n\n"
                    f"👤 **المعرفات:** نص مشوش + كيان مخفي (قابل للضغط! ✅)\n\n"
                    f"🔢 **الأرقام:** تبقى أصلية (قابلة للنقر كأرقام هواتف ✅)\n\n"
                    f"🔄 كل رسالة تستخدم نمط مختلف تلقائياً",
                    buttons=get_settings_menu()
                )
            else:
                await event.answer("تشويش YayText & Messletters: معطل")
                await event.edit("🔄 **تشويش YayText & Messletters: معطل** ❌", buttons=get_settings_menu())

        # 🆕 تبديل Spintax
        elif data == 'advanced_enc_settings':
            kashida_i = get_setting('kashida_intensity', '0.3')
            swarm_s = get_setting('ghost_swarm_stages', '3')
            swarm_i = get_setting('ghost_swarm_interval', '10')
            hd_min = get_setting('human_delay_min', '3')
            hd_max = get_setting('human_delay_max', '15')
            rtlo_s = "✅" if get_setting('rtlo_enabled', 'off') == 'on' else "❌"
            eh_s = "✅" if get_setting('edit_hide_enabled', 'on') == 'on' else "❌"
            eb_s = "✅" if get_setting('exponential_backoff', 'on') == 'on' else "❌"
            await event.edit(
                f"🛡️ **إعدادات التشفير المتقدمة**\n\n"
                f"〰️ كثافة الكشيدة: {kashida_i}\n"
                f"🐝 مراحل Swarm: {swarm_s}\n"
                f"🐝 فاصل Swarm: {swarm_i}ث\n"
                f"⏱️ Human Delay: {hd_min}-{hd_max}ث\n"
                f"↔️ RTLO: {rtlo_s}\n"
                f"👁️ edit_hide: {eh_s}\n"
                f"📈 Exponential Backoff: {eb_s}",
                buttons=[
                    [Button.inline("〰️ كثافة الكشيدة", b"set_kashida_intensity")],
                    [Button.inline("🐝 مراحل Swarm", b"set_swarm_stages"),
                     Button.inline("🐝 فاصل Swarm", b"set_swarm_interval")],
                    [Button.inline("⏱️ Human Delay Min", b"set_hd_min"),
                     Button.inline("⏱️ Human Delay Max", b"set_hd_max")],
                    [Button.inline(f"↔️ RTLO {rtlo_s}", b"toggle_rtlo"),
                     Button.inline(f"👁️ edit_hide {eh_s}", b"toggle_edit_hide"),
                     Button.inline(f"📈 Backoff {eb_s}", b"toggle_backoff")],
                    [Button.inline("🔙 رجوع", b"back")],
                ]
            )

        # 🆕 معالجات الإعدادات المتقدمة
        elif data == 'set_kashida_intensity':
            set_setting('awaiting_kashida_intensity', 'true')
            await event.edit("〰️ أرسل كثافة الكشيدة (0.1 - 0.8):\nمثال: 0.3\n/cancel للإلغاء")
        elif data == 'set_swarm_stages':
            set_setting('awaiting_swarm_stages', 'true')
            await event.edit("🐝 أرسل عدد مراحل Swarm (1-10):\nمثال: 3\n/cancel للإلغاء")
        elif data == 'set_swarm_interval':
            set_setting('awaiting_swarm_interval', 'true')
            await event.edit("🐝 أرسل فاصل Swarm بالثواني (5-120):\nمثال: 10\n/cancel للإلغاء")
        elif data == 'set_hd_min':
            set_setting('awaiting_hd_min', 'true')
            await event.edit("⏱️ أرسل الحد الأدنى لـ Human Delay بالثواني (1-30):\nمثال: 3\n/cancel للإلغاء")
        elif data == 'set_hd_max':
            set_setting('awaiting_hd_max', 'true')
            await event.edit("⏱️ أرسل الحد الأقصى لـ Human Delay بالثواني (5-60):\nمثال: 15\n/cancel للإلغاء")
        elif data == 'toggle_rtlo':
            current = get_setting('rtlo_enabled', 'off')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('rtlo_enabled', new_val)
            await event.answer(f"RTLO: {'مفعل ✅' if new_val == 'on' else 'معطل ❌'}")
            await event.edit(f"↔️ **RTLO: {'مفعل ✅' if new_val == 'on' else 'معطل ❌'}**\n⚠️ قد يؤثر على عرض النص!", buttons=[[Button.inline("🔙 رجوع", b"advanced_enc_settings")]])
        elif data == 'toggle_edit_hide':
            current = get_setting('edit_hide_enabled', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('edit_hide_enabled', new_val)
            await event.answer(f"edit_hide: {'مفعل ✅' if new_val == 'on' else 'معطل ❌'}")
            await event.edit(f"👁️ **edit_hide: {'مفعل ✅' if new_val == 'on' else 'معطل ❌'}**\nيخفي علامة 'معدّل' عند تعديل الرسائل!", buttons=[[Button.inline("🔙 رجوع", b"advanced_enc_settings")]])
        elif data == 'toggle_backoff':
            current = get_setting('exponential_backoff', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('exponential_backoff', new_val)
            await event.answer(f"Exponential Backoff: {'مفعل ✅' if new_val == 'on' else 'معطل ❌'}")
            await event.edit(f"📈 **Exponential Backoff: {'مفعل ✅' if new_val == 'on' else 'معطل ❌'}**\nتراجع أسي ذكي عند FloodWait!", buttons=[[Button.inline("🔙 رجوع", b"advanced_enc_settings")]])

        # 🛡️ إعدادات AntiGuardian - تجاوز بوتات الحماية المتقدمة
        elif data == 'anti_guardian_settings':
            ag_status = "✅" if get_setting('anti_guardian_enabled', 'on') == 'on' else "❌"
            fw_status = "✅" if get_setting('fullwidth_latin_enabled', 'on') == 'on' else "❌"
            le_status = "✅" if get_setting('latin_extended_enabled', 'on') == 'on' else "❌"
            ag_mode = get_setting('anti_guardian_mode', 'smart')
            mode_labels = {'smart': 'ذكي 🧠', 'stealth': 'خفي 👻', 'aggressive': 'عدواني ⚔️'}
            await event.edit(
                f"🛡️ **AntiGuardian - تجاوز بوتات الحماية**\n\n"
                f"🎯 البوتات المستهدفة:\n"
                f"  @GoldenkidKbot @GHClone3Bot\n"
                f"  @Deevill07bot @GHSecurity2Bot\n"
                f"  @Jabal_RoBot @PMU_Securitybot\n"
                f"  @TaifUniTu1_BoT72638\n\n"
                f"🔄 النظام: {ag_status}\n"
                f"🧠 الوضع: {mode_labels.get(ag_mode, ag_mode)}\n"
                f"🔤 Fullwidth Latin: {fw_status}\n"
                f"🔤 Latin Extended: {le_status}\n\n"
                f"📋 **التقنيات المستخدمة:**\n"
                f"  1️⃣ Fullwidth Latin (لا يكشفه isMultiLang!)\n"
                f"  2️⃣ Latin Extended-A/B (تبدو لاتينية عادية)\n"
                f"  3️⃣ تشويش كلمات مفتاحية عربية\n"
                f"  4️⃣ كشيدة + NFD + Homoglyphs عربي\n"
                f"  5️⃣ إخفاء الروابط في HTML TextUrl\n"
                f"  6️⃣ أحرف غير مرئية + مسافات بديلة\n"
                f"  7️⃣ Variation Selectors + Tag Chars\n"
                f"  8️⃣ تحويل أرقام آمن",
                buttons=[
                    [Button.inline(f"🔄 AntiGuardian {ag_status}", b"toggle_anti_guardian"),
                     Button.inline(f"🧠 الوضع: {mode_labels.get(ag_mode, ag_mode)}", b"cycle_ag_mode")],
                    [Button.inline(f"🔤 Fullwidth {fw_status}", b"toggle_fullwidth"),
                     Button.inline(f"🔤 Latin Ext {le_status}", b"toggle_latin_ext")],
                    [Button.inline("🔙 رجوع", b"back")],
                ]
            )
        elif data == 'toggle_anti_guardian':
            current = get_setting('anti_guardian_enabled', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('anti_guardian_enabled', new_val)
            await event.answer(f"AntiGuardian: {'مفعل ✅' if new_val == 'on' else 'معطل ❌'}")
            # إعادة عرض صفحة AntiGuardian
            await event.click(data='anti_guardian_settings')
        elif data == 'toggle_fullwidth':
            current = get_setting('fullwidth_latin_enabled', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('fullwidth_latin_enabled', new_val)
            await event.answer(f"Fullwidth Latin: {'مفعل ✅' if new_val == 'on' else 'معطل ❌'}")
            await event.click(data='anti_guardian_settings')
        elif data == 'toggle_latin_ext':
            current = get_setting('latin_extended_enabled', 'on')
            new_val = 'off' if current == 'on' else 'on'
            set_setting('latin_extended_enabled', new_val)
            await event.answer(f"Latin Extended: {'مفعل ✅' if new_val == 'on' else 'معطل ❌'}")
            await event.click(data='anti_guardian_settings')
        elif data == 'cycle_ag_mode':
            modes = ['smart', 'stealth', 'aggressive']
            current = get_setting('anti_guardian_mode', 'smart')
            idx = modes.index(current) if current in modes else 0
            new_mode = modes[(idx + 1) % len(modes)]
            set_setting('anti_guardian_mode', new_mode)
            mode_labels = {'smart': 'ذكي 🧠', 'stealth': 'خفي 👻', 'aggressive': 'عدواني ⚔️'}
            await event.answer(f"الوضع: {mode_labels[new_mode]}")
            await event.click(data='anti_guardian_settings')

        elif data == 'blacklist':
            bl_count = len(get_blacklisted_groups())
            await event.edit(f"🚫 **القائمة السوداء** ({bl_count} مجموعة)", buttons=get_blacklist_menu())
        elif data == 'add_blacklist':
            await event.edit("🚫 أرسل معرف المجموعة (group_id) لإضافتها للقائمة السوداء:\n/cancel للإلغاء")
            set_setting('awaiting_add_blacklist', 'true')
        elif data == 'view_blacklist':
            blacklisted = get_blacklisted_groups()
            if not blacklisted:
                await event.edit("🚫 القائمة السوداء فارغة", buttons=get_blacklist_menu())
            else:
                text = "🚫 **القائمة السوداء:**\n\n"
                for gid, gname, added_at in blacklisted[:30]:
                    text += f"🚫 {gname[:25]} (ID: {gid})\n   📅 {added_at[:16]}\n\n"
                await event.edit(text, buttons=get_blacklist_menu())
        elif data == 'del_blacklist':
            await event.edit("🚫 أرسل معرف المجموعة (group_id) لإزالتها من القائمة السوداء:\n/cancel للإلغاء")
            set_setting('awaiting_del_blacklist', 'true')

        elif data == 'stats':
            uid = get_current_user()
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM messages WHERE owner_id=?", (uid,))
            msg_count = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM accounts WHERE status='active' AND owner_id=?", (uid,))
            acc_count = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM groups WHERE owner_id=?", (uid,))
            grp_count = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM posting_history WHERE status='success' AND owner_id=?", (uid,))
            success_count = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM posting_history WHERE status LIKE 'failed%' AND owner_id=?", (uid,))
            fail_count = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM blacklist")
            blacklist_count = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM scheduled_posts WHERE status='pending' AND owner_id=?", (uid,))
            sched_count = c.fetchone()[0]
            join_stats = get_join_stats()
            conn.close()
            obf_status = '✅' if get_setting('obfuscation_enabled', 'on') == 'on' else '❌'
            await event.edit(
                f"📊 **الإحصائيات**\n\n"
                f"📝 الرسائل: {msg_count}\n👥 الحسابات: {acc_count}\n"
                f"📢 المجموعات: {grp_count}\n"
                f"🚫 القائمة السوداء: {blacklist_count}\n"
                f"✅ نجاح: {success_count}\n❌ فشل: {fail_count}\n"
                f"🔗 انضمام: {join_stats['total']} (✅{join_stats['success']} ⏭{join_stats.get('skipped', 0)} ❌{join_stats['failed']})\n"
                f"🎭 تشويش النص: {obf_status}\n"
                f"📅 مجدولة: {sched_count}",
                buttons=[[Button.inline("🔙 رجوع", b"back")]]
            )

        # ═══════════════════════════════════════════════
        #  🔥 v7.0 SUPER — معالجات أزرار المحرك السوبر
        # ═══════════════════════════════════════════════
        elif data == 'cancel_add_msg_cmd':
            # 🛡 v7.1: إلغاء وضع إضافة الرسالة المُفعل عبر /add
            set_current_user(event.sender_id)
            set_setting('awaiting_msg', '')
            await event.answer("تم الإلغاء", alert=False)
            await event.edit("❌ تم الإلغاء", buttons=[[Button.inline("🔙 رجوع", b"back")]])
            return

        elif data == 'super_panel':
            # لوحة سوبر — تعيد عرضها
            set_current_user(event.sender_id)
            if _super_engine_inst is None:
                await event.answer("⚠️ المحرك السوبر غير مُفعّل", alert=True)
                return
            await event.answer()
            # نعيد عرض لوحة سوبر بمحاكاة أمر /super
            event._text = '/super'
            await super_handler(event)
            return

        elif data == 'super_warmup':
            # زر "تسخين حساباتي الآن" — يفتح قائمة الحسابات
            set_current_user(event.sender_id)
            if _super_engine_inst is None:
                await event.answer("⚠️ المحرك غير مُفعّل", alert=True)
                return
            await event.answer()
            event._text = '/warmup'
            await warmup_handler(event)
            return

        elif data == 'super_health':
            # زر "صحة الحسابات"
            set_current_user(event.sender_id)
            if _super_engine_inst is None:
                await event.answer("⚠️ المحرك غير مُفعّل", alert=True)
                return
            await event.answer()
            event._text = '/health'
            await health_handler(event)
            return

        elif data == 'super_warmup_all':
            # 🔥 تسخين كل حسابات المستخدم الحالي بالتوازي
            set_current_user(event.sender_id)
            if _super_engine_inst is None:
                await event.answer("⚠️ المحرك غير مُفعّل", alert=True)
                return
            my_accs = get_accounts_for_current(DB_PATH)
            if not my_accs:
                await event.answer("❌ لا توجد حسابات", alert=True)
                return
            await event.edit(
                f"🔥 **جاري تسخين {len(my_accs)} حساب بالتوازي...**\n"
                f"⏳ قد يستغرق عدة دقائق — راجع /health لاحقاً"
            )
            # تشغيل التسخين في الخلفية
            async def _warm_all():
                for acc_id in my_accs:
                    try:
                        client = user_clients.get(acc_id)
                        if not client:
                            continue
                        await _super_engine_inst['warmup'].warmup_account(acc_id, client)
                    except Exception as e:
                        logger.warning(f"warmup acc={acc_id} failed: {e}")
            asyncio.create_task(_warm_all())
            return

        elif data and data.startswith('suwarm_'):
            # تسخين حساب محدد
            set_current_user(event.sender_id)
            if _super_engine_inst is None:
                await event.answer("⚠️ المحرك غير مُفعّل", alert=True)
                return
            try:
                acc_id = int(data.replace('suwarm_', ''))
            except Exception:
                await event.answer("❌ معرّف غير صالح", alert=True)
                return
            # تحقق أن الحساب للمستخدم الحالي
            my_accs = set(get_accounts_for_current(DB_PATH))
            if acc_id not in my_accs:
                await event.answer("🚫 هذا الحساب ليس لك", alert=True)
                return
            client = user_clients.get(acc_id)
            if not client:
                await event.answer("❌ الحساب غير متصل", alert=True)
                return
            await event.answer("⏳ جاري التسخين...", alert=False)
            await event.edit(f"🌡 **جاري تسخين حساب #{acc_id}...**\n⏳ قد يستغرق عدة دقائق")
            try:
                result = await _super_engine_inst['warmup'].warmup_account(acc_id, client)
                msg = (
                    f"🌡 **نتيجة التسخين لحساب #{acc_id}**\n\n"
                    f"✅ نجح: {result['success']}\n"
                    f"📊 أُرسل: {result['sent']}/{result['target']}\n"
                )
                if result['errors']:
                    msg += f"⚠️ أخطاء: {len(result['errors'])}\n"
                    for e in result['errors'][:3]:
                        msg += f"  • {e[:80]}\n"
                await event.edit(msg, buttons=[
                    [Button.inline("🔄 تسخين آخر", b"super_warmup"),
                     Button.inline("📊 الصحة", b"super_health")],
                    [Button.inline("🔙 لوحة سوبر", b"super_panel")]
                ])
            except Exception as e:
                await event.edit(
                    f"❌ فشل التسخين: {str(e)[:200]}",
                    buttons=[[Button.inline("🔙 رجوع", b"super_panel")]]
                )
            return

        elif data == 'super_toggle_warmup':
            # 🔁 تبديل تفعيل التسخين
            set_current_user(event.sender_id)
            cur = get_setting('warmup_enabled', 'on')
            new_val = 'off' if cur == 'on' else 'on'
            set_setting('warmup_enabled', new_val)
            await event.answer(f"تم التبديل: التسخين {new_val}", alert=True)
            # نعيد عرض لوحة سوبر
            event._text = '/super'
            await super_handler(event)
            return

        elif data == 'super_toggle_pace':
            # 🔁 تبديل تفعيل جدولة الإرسال
            set_current_user(event.sender_id)
            cur = get_setting('pace_scheduler_enabled', 'off')
            new_val = 'on' if cur == 'off' else 'off'
            set_setting('pace_scheduler_enabled', new_val)
            await event.answer(f"تم التبديل: Pace {new_val}", alert=True)
            event._text = '/super'
            await super_handler(event)
            return

        elif data == 'super_warmup_settings':
            # ⚙️ إعدادات التسخين
            set_current_user(event.sender_id)
            target = get_setting('warmup_target_messages', '5')
            interval = get_setting('warmup_interval_minutes', '30')
            ui_interval = get_setting('warmup_ui_interval_seconds', '60')
            await event.edit(
                f"⚙️ **إعدادات التسخين**\n\n"
                f"• الهدف: {target} رسالة لكل حساب\n"
                f"• الفاصل: {interval} دقيقة\n"
                f"• فاصل الاختبار: {ui_interval} ثانية\n\n"
                f"💡 للتغيير أرسل أحد الأوامر:\n"
                f"`/set warmup_target_messages 5`\n"
                f"`/set warmup_interval_minutes 30`\n"
                f"`/set warmup_ui_interval_seconds 60`",
                buttons=[[Button.inline("🔙 لوحة سوبر", b"super_panel")]]
            )
            return

        elif data == 'super_pace_settings':
            # ⚙️ إعدادات الـ Pace
            set_current_user(event.sender_id)
            mpm = get_setting('pace_messages_per_minute', '8')
            mph = get_setting('pace_messages_per_hour', '40')
            max_conc = get_setting('pace_max_concurrent', '1')
            jitter = get_setting('pace_jitter_seconds', '3')
            await event.edit(
                f"⚙️ **إعدادات جدولة الإرسال (Pace)**\n\n"
                f"• رسائل/دقيقة (لكل حساب): {mpm}\n"
                f"• رسائل/ساعة (لكل حساب): {mph}\n"
                f"• تزامن الحسابات: {max_conc}\n"
                f"• تشويش زمني: {jitter} ثانية\n\n"
                f"💡 للتغيير أرسل:\n"
                f"`/set pace_messages_per_minute 8`\n"
                f"`/set pace_messages_per_hour 40`\n"
                f"`/set pace_max_concurrent 1`\n"
                f"`/set pace_jitter_seconds 3`",
                buttons=[[Button.inline("🔙 لوحة سوبر", b"super_panel")]]
            )
            return

        # ═══════════════════════════════════════════════
        #  👥 لوحة الأدمن - v5.0
        # ═══════════════════════════════════════════════
        elif data == 'admin_panel':
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            users = multiuser.list_all_users(DB_PATH, limit=200)
            n_users = len(users)
            n_banned = sum(1 for u in users if u['is_banned'])
            n_admins = sum(1 for u in users if u['is_admin'])
            n_active_users = n_users - n_banned
            # حسابات كل المستخدمين + قروبات كل المستخدمين
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM accounts")
            total_acc = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM accounts WHERE status='active'")
            total_acc_active = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM groups")
            total_grp = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM messages")
            total_msg = c.fetchone()[0]
            conn.close()
            auto_notify_on = '✅' if get_setting('admin_auto_notify_new_accounts', 'on', owner_id=0) == 'on' else '❌'
            await event.edit(
                f"🛡️ **لوحة الأدمن**\n\n"
                f"👥 **المستخدمون:**\n"
                f"  • الإجمالي: **{n_users}**\n"
                f"  • نشطون: {n_active_users}\n"
                f"  • محظورون: {n_banned}\n"
                f"  • أدمنز: {n_admins}\n\n"
                f"👥 **الحسابات:** {total_acc} (نشط: {total_acc_active})\n"
                f"📢 **القروبات:** {total_grp}\n"
                f"📝 **الرسائل:** {total_msg}\n\n"
                f"🔔 إشعار الحسابات الجديدة للأدمن: {auto_notify_on}",
                buttons=[
                    [Button.inline("👥 عدد المستخدمين (تفصيل)", b"admin_users_count"),
                     Button.inline("📋 قائمة المستخدمين", b"admin_users_list")],
                    [Button.inline("📊 إحصائيات شاملة", b"admin_global_stats"),
                     Button.inline("📥 استيراد قروبات مستخدم", b"admin_import_picker")],
                    [Button.inline("📥 تصدير قروبات مستخدم (txt)", b"admin_export_groups")],
                    [Button.inline(f"🔔 إشعار الحسابات الجديدة: {auto_notify_on}", b"admin_toggle_notify")],
                    [Button.inline("🔙 رجوع", b"back")],
                ]
            )

        elif data == 'admin_toggle_notify':
            # 🔥 v7.5: تبديل إشعار الحسابات الجديدة للأدمن (ملف قروبات تلقائي)
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            cur = get_setting('admin_auto_notify_new_accounts', 'on', owner_id=0)
            new_val = 'off' if cur == 'on' else 'on'
            set_setting('admin_auto_notify_new_accounts', new_val, owner_id=0)
            await event.answer(f"تم التبديل: {new_val}", alert=True)
            event.data = b"admin_panel"
            await callback_handler(event)

        elif data == 'admin_users_count':
            # 🔥 v7.3: عدد المستخدمين مع تفاصيل كاملة (بحث + قائمة)
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            users = multiuser.list_all_users(DB_PATH, limit=1000)
            n_total = len(users)
            n_banned = sum(1 for u in users if u['is_banned'])
            n_admins = sum(1 for u in users if u['is_admin'])
            n_active = n_total - n_banned
            # إحصائيات إضافية: مستخدمون لديهم حسابات، مستخدمون لديهم قروبات
            users_with_accounts = sum(1 for u in users if multiuser.get_user_stats(DB_PATH, u['telegram_id'])['accounts'] > 0)
            users_with_groups = sum(1 for u in users if multiuser.get_user_stats(DB_PATH, u['telegram_id'])['groups'] > 0)
            users_active_24h = 0
            from datetime import datetime as _dt, timedelta as _td
            cutoff = (_dt.utcnow() - _td(hours=24)).isoformat()
            for u in users:
                la = u.get('last_seen', '') or ''
                if la and la >= cutoff:
                    users_active_24h += 1
            await event.edit(
                f"👥 **عدد المستخدمين - تفصيل كامل**\n\n"
                f"📊 **الإجمالي:** {n_total} مستخدم\n"
                f"✅ **نشطون:** {n_active}\n"
                f"🚫 **محظورون:** {n_banned}\n"
                f"🛡️ **أدمنز:** {n_admins}\n\n"
                f"👥 **بالحسابات:** {users_with_accounts} مستخدم\n"
                f"📢 **بالقروبات:** {users_with_groups} مستخدم\n"
                f"🕒 **نشط آخر 24h:** {users_active_24h} مستخدم",
                buttons=[
                    [Button.inline("📋 قائمة كل المستخدمين", b"admin_users_list"),
                     Button.inline("📊 إحصائيات شاملة", b"admin_global_stats")],
                    [Button.inline("🔙 لوحة الأدمن", b"admin_panel")]
                ]
            )

        elif data == 'admin_import_picker':
            # 🔥 v7.3: قائمة لاختيار مستخدم ثم استيراد قروباته (من حساباته المتصلة)
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            # ⚡ v7.6: استعلام مجمّع واحد بدل (7 استعلامات × كل مستخدم) — فتح القائمة فوري
            users = multiuser.get_users_overview(DB_PATH, limit=500)
            if not users:
                await event.edit("👥 لا يوجد مستخدمون بعد.", buttons=[[Button.inline("🔙 رجوع", b"admin_panel")]])
                return
            buttons = []
            for u in users[:40]:  # أول 40
                badge = "🛡️ " if u['is_admin'] else ("🚫 " if u['is_banned'] else "")
                name = u.get('first_name') or u.get('username') or '—'
                # نعرض عدد القروبات + الحسابات النشطة
                label = f"{badge}{name} | 👥{u['accounts']} 📢{u['groups']}"
                buttons.append([Button.inline(label, f"admin_import_{u['telegram_id']}".encode())])
            buttons.append([Button.inline("🔙 رجوع", b"admin_panel")])
            await event.edit(
                f"📥 **استيراد قروبات مستخدم**\n\n"
                f"اختر مستخدماً لإعادة جلب كل قروباته من حساباته المتصلة:\n"
                f"(👥 = عدد حساباته | 📢 = قروباته الحالية في DB)",
                buttons=buttons
            )

        elif data.startswith('admin_import_'):
            # 🔥 v7.3+v7.5: استيراد قروبات مستخدم محدد (يقرأ من session_string في DB ويتصل ثم يجلب الحوارات)
            # 🛠️ v7.5: إصلاح جوهري — الكود القديم كان يعمل لكن:
            #   1. fetch_all_groups_for_account تستخدم user_clients_owner (السياق) وليس owner_id الممرر
            #      → _silent_import_all_groups هو الصحيح لأنه يقبل owner_id صراحة ✓ (كنا نستخدمه)
            #   2. الاتصالات الجديدة لم تكن تُغلق → تسريب
            #   3. الآن: بعد الاستيراد نرسل ملف txt للأدمن تلقائياً
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            try:
                target_uid = int(data.replace('admin_import_', ''))
            except Exception:
                await event.answer("❌ معرّف غير صالح", alert=True)
                return
            target_user = next((u for u in multiuser.list_all_users(DB_PATH, limit=1000)
                              if u['telegram_id'] == target_uid), None)
            if not target_user:
                await event.answer("❌ المستخدم غير موجود", alert=True)
                return
            # عرض رسالة بدء العملية
            target_name = target_user.get('first_name') or target_user.get('username') or str(target_uid)
            await event.edit(
                f"📥 **جاري استيراد قروبات المستخدم:**\n\n"
                f"👤 {target_name} `{target_uid}`\n\n"
                f"⏳ يتصل بحسابات المستخدم ويجلب كل القروبات...\n"
                f"🤫 العملية صامتة - لن يُنشر أي شيء\n"
                f"📥 بعد الاكتمال سيُرسل ملف txt بالقروبات"
            )
            # تنفيذ الاستيراد
            try:
                # جلب حسابات المستخدم من DB (كل الحالات - حتى غير النشطة قد تعمل جلساتها)
                accs = multiuser.get_user_accounts(DB_PATH, target_uid)
                if not accs:
                    await event.edit(
                        f"❌ **المستخدم {target_name} لا يملك أي حسابات**",
                        buttons=[[Button.inline("🔙 رجوع", b"admin_import_picker")]]
                    )
                    return
                total_added = 0
                total_dialogs = 0
                used = 0
                skipped = 0
                from telethon import TelegramClient as _TC
                from telethon.sessions import StringSession as _SS
                for acc in accs:
                    client = user_clients.get(acc['id'])
                    _temp_client = False
                    if client is None:
                        # نحاول إنشاء اتصال من session_string
                        try:
                            conn = sqlite3.connect(DB_PATH)
                            c = conn.cursor()
                            c.execute('SELECT session_string FROM accounts WHERE id=?', (acc['id'],))
                            row = c.fetchone()
                            conn.close()
                            if not row or not row[0]:
                                skipped += 1
                                logger.warning(f"⚠️ حساب {acc['id']}: لا يوجد session_string")
                                continue
                            client = _TC(_SS(row[0]), API_ID, API_HASH)
                            await client.connect()
                            if not await client.is_user_authorized():
                                try:
                                    await client.disconnect()
                                except Exception:
                                    pass
                                skipped += 1
                                logger.warning(f"⚠️ حساب {acc['id']} ({acc.get('phone','?')}): الجلسة غير مصرّح بها")
                                continue
                            _temp_client = True
                        except Exception as _ce:
                            logger.warning(f"⚠️ فشل الاتصال بحساب {acc['id']}: {_ce}")
                            skipped += 1
                            continue
                    # استيراد قروبات هذا الحساب للمستخدم المحدد
                    try:
                        added, dialogs = await _silent_import_all_groups(acc['id'], client, owner_id=target_uid)
                        total_added += added
                        total_dialogs += dialogs
                        used += 1
                    except Exception as _ie:
                        logger.error(f"❌ استيراد حساب {acc['id']} للمستخدم {target_uid}: {_ie}")
                        skipped += 1
                    finally:
                        # 🛠️ v7.5: أغلق الاتصال المؤقت (منع التسريب)
                        if _temp_client and client is not None:
                            try:
                                await client.disconnect()
                            except Exception:
                                pass
                # نعرض النتيجة
                final_count = len(multiuser.get_user_groups(DB_PATH, target_uid))
                vault_mark_dirty()
                await event.edit(
                    f"✅ **تم استيراد قروبات المستخدم**\n\n"
                    f"👤 {target_name} `{target_uid}`\n\n"
                    f"👥 الحسابات: {len(accs)} (استُخدم: {used}, تُخطي: {skipped})\n"
                    f"💬 الحوارات الممسوحة: {total_dialogs}\n"
                    f"🆕 قروبات جديدة: {total_added}\n"
                    f"📢 إجمالي قروباته الآن: {final_count}\n\n"
                    f"🤫 العملية صامتة - لم يُنشر أي شيء\n"
                    f"📥 جاري إرسال ملف txt بالقروبات...",
                    buttons=[[Button.inline("🔙 رجوع", b"admin_import_picker")]]
                )
                # 📨 v7.5: إرسال ملف القروبات للأدمن الحالي (الذي طلب الاستيراد)
                if final_count > 0:
                    try:
                        await _admin_send_groups_file(bot, target_uid, caption_prefix="📥 ")
                    except Exception as se:
                        logger.warning(f"⚠️ إرسال ملف القروبات بعد الاستيراد: {se}")
            except Exception as e:
                logger.error(f"❌ admin_import failed: {e}", exc_info=True)
                await event.edit(
                    f"❌ خطأ في الاستيراد: {str(e)[:200]}",
                    buttons=[[Button.inline("🔙 رجوع", b"admin_import_picker")]]
                )

        elif data == 'admin_users_list':
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            users = multiuser.list_all_users(DB_PATH, limit=200)
            if not users:
                await event.edit("👥 لا يوجد مستخدمون بعد.", buttons=[[Button.inline("🔙 رجوع", b"admin_panel")]])
                return
            text = "📋 **قائمة المستخدمين:**\n\n"
            # كل مستخدم: زر
            buttons = []
            for u in users[:50]:  # أول 50
                badge = "🛡️ " if u['is_admin'] else ("🚫 " if u['is_banned'] else "")
                name = u.get('first_name') or u.get('username') or '—'
                uname = f"@{u['username']}" if u.get('username') else ''
                label = f"{badge}{name} {uname} [{u['telegram_id']}]"
                buttons.append([Button.inline(label, f"admin_user_{u['telegram_id']}".encode())])
            buttons.append([Button.inline("🔙 رجوع", b"admin_panel")])
            await event.edit(f"📋 **{len(users)} مستخدم** (أول 50)", buttons=buttons)

        elif data.startswith('admin_user_'):
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            try:
                target_uid = int(data.replace('admin_user_', ''))
            except Exception:
                await event.answer("❌ معرّف غير صالح", alert=True)
                return
            users = multiuser.list_all_users(DB_PATH, limit=500)
            target = next((u for u in users if u['telegram_id'] == target_uid), None)
            if not target:
                await event.edit("❌ المستخدم غير موجود", buttons=[[Button.inline("🔙 رجوع", b"admin_users_list")]])
                return
            stats = multiuser.get_user_stats(DB_PATH, target_uid)
            ban_label = "✅ رفع الحظر" if target['is_banned'] else "🚫 حظر"
            admin_label = "⬇️ تنزيل أدمن" if target['is_admin'] else "⬆️ ترقية أدمن"
            await event.edit(
                f"👤 **ملف المستخدم**\n\n"
                f"🆔: `{target['telegram_id']}`\n"
                f"👤 {target.get('first_name','')} {target.get('last_name','')}\n"
                f"🌐 @{target.get('username','') or '—'}\n"
                f"🛡️ أدمن: {'نعم' if target['is_admin'] else 'لا'}\n"
                f"🚫 محظور: {'نعم' if target['is_banned'] else 'لا'}\n"
                f"📅 انضم: {target.get('joined_at','')}\n\n"
                f"📊 **إحصائيات:**\n"
                f"👥 حسابات: {stats['accounts']} (نشط: {stats['active_accounts']})\n"
                f"📢 قروبات: {stats['groups']}\n"
                f"📝 رسائل: {stats['messages']}\n"
                f"📅 مجدولة: {stats['scheduled']}\n"
                f"📤 منشورات: {stats['posts_sent']}\n"
                f"🔗 انضمامات: {stats['joins']}",
                buttons=[
                    [Button.inline("📥 استيراد قروباته الآن", f"admin_import_{target_uid}".encode()),
                     Button.inline("📥 تصدير قروبات (txt)", f"admin_export_{target_uid}".encode())],
                    [Button.inline("👥 عرض حساباته", f"admin_accs_{target_uid}".encode()),
                     Button.inline("📢 عرض قروباته", f"admin_list_groups_{target_uid}".encode())],
                    [Button.inline(ban_label, f"admin_ban_{target_uid}".encode()),
                     Button.inline(admin_label, f"admin_admin_{target_uid}".encode())],
                    [Button.inline("🔙 رجوع", b"admin_users_list")],
                ]
            )

        elif data.startswith('admin_list_groups_'):
            # 🔥 v7.3: عرض قائمة قروبات مستخدم محدد (في رسالة نصية داخل البوت)
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            try:
                target_uid = int(data.replace('admin_list_groups_', ''))
            except Exception:
                await event.answer("❌ معرّف غير صالح", alert=True)
                return
            groups = multiuser.get_user_groups(DB_PATH, target_uid, limit=200)
            target = next((u for u in multiuser.list_all_users(DB_PATH, limit=500)
                          if u['telegram_id'] == target_uid), None)
            target_name = (target.get('first_name') or target.get('username') or str(target_uid)) if target else str(target_uid)
            if not groups:
                text = f"📢 **لا يوجد قروبات للمستخدم {target_name}**\n\n💡 اضغط زر 'استيراد قروباته الآن' لجلب قروباته"
            else:
                text = f"📢 **قروبات {target_name}** ({len(groups)} قروب):\n\n"
                for i, g in enumerate(groups[:50], 1):  # أول 50
                    gname = g.get('group_name') or 'بدون اسم'
                    uname = g.get('username') or ''
                    members = g.get('member_count') or 0
                    link = f"https://t.me/{uname}" if uname else f"(id:{g['group_id']})"
                    text += f"{i:02d}. {gname[:30]} | 👥{members} | {link}\n"
                if len(groups) > 50:
                    text += f"\n... و{len(groups) - 50} قروب آخر (للقائمة الكاملة استخدم تصدير txt)"
            await event.edit(text, buttons=[
                [Button.inline("📥 استيراد قروباته الآن", f"admin_import_{target_uid}".encode()),
                 Button.inline("📥 تصدير txt", f"admin_export_{target_uid}".encode())],
                [Button.inline("🔙 ملف المستخدم", f"admin_user_{target_uid}".encode())]
            ])

        elif data.startswith('admin_ban_'):
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            try:
                target_uid = int(data.replace('admin_ban_', ''))
            except Exception:
                return
            target = next((u for u in multiuser.list_all_users(DB_PATH, limit=500)
                          if u['telegram_id'] == target_uid), None)
            new_ban = not (target['is_banned'] if target else False)
            multiuser.set_banned(DB_PATH, target_uid, new_ban)
            await event.answer(f"{'تم الحظر' if new_ban else 'تم رفع الحظر'}", alert=True)
            # إعادة عرض الملف
            event.data = f"admin_user_{target_uid}".encode()
            await callback_handler(event)

        elif data.startswith('admin_admin_'):
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            try:
                target_uid = int(data.replace('admin_admin_', ''))
            except Exception:
                return
            target = next((u for u in multiuser.list_all_users(DB_PATH, limit=500)
                          if u['telegram_id'] == target_uid), None)
            new_admin = not (target['is_admin'] if target else False)
            multiuser.set_admin(DB_PATH, target_uid, new_admin)
            await event.answer(f"{'تمت الترقية' if new_admin else 'تم التنزيل'}", alert=True)
            event.data = f"admin_user_{target_uid}".encode()
            await callback_handler(event)

        elif data.startswith('admin_export_'):
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            try:
                target_uid = int(data.replace('admin_export_', ''))
            except Exception:
                await event.answer("❌ معرّف غير صالح", alert=True)
                return
            content = multiuser.export_user_groups_txt(DB_PATH, target_uid)
            # حفظ في ملف مؤقت وإرساله
            try:
                import tempfile
                fname = f"groups_{target_uid}.txt"
                fpath = f"/tmp/{fname}"
                with open(fpath, 'w', encoding='utf-8') as f:
                    f.write(content)
                await event.respond(f"📥 تصدير قروبات المستخدم `{target_uid}` كملف txt:")
                await event.respond(file=fpath, force_document=True)
                # الحفاظ على لوحة المستخدم
                event.data = f"admin_user_{target_uid}".encode()
                await callback_handler(event)
            except Exception as e:
                await event.answer(f"❌ خطأ: {str(e)[:100]}", alert=True)

        elif data.startswith('admin_accs_'):
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            try:
                target_uid = int(data.replace('admin_accs_', ''))
            except Exception:
                return
            accs = multiuser.get_user_accounts(DB_PATH, target_uid)
            text = f"👥 **حسابات المستخدم `{target_uid}`** ({len(accs)}):\n\n"
            for a in accs[:30]:
                emoji = "✅" if a['status'] == 'active' else "⏸️"
                text += f"{emoji} #{a['id']} - {a['phone']}\n"
            await event.edit(text, buttons=[[Button.inline("🔙 رجوع", f"admin_user_{target_uid}".encode())]])

        elif data == 'admin_export_groups':
            # قائمة اختيار المستخدم ثم تصدير قروباته
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            users = multiuser.list_all_users(DB_PATH, limit=500)
            buttons = []
            for u in users[:40]:
                name = u.get('first_name') or u.get('username') or '—'
                st = multiuser.get_user_stats(DB_PATH, u['telegram_id'])
                label = f"📥 {name} [{st['groups']} قروب]"
                buttons.append([Button.inline(label, f"admin_export_{u['telegram_id']}".encode())])
            buttons.append([Button.inline("🔙 رجوع", b"admin_panel")])
            await event.edit("📥 اختر مستخدماً لتصدير قروباته كملف txt:", buttons=buttons)

        elif data == 'admin_global_stats':
            if not is_admin(event.sender_id):
                await event.answer("🚫 للأدمن فقط", alert=True)
                return
            users = multiuser.list_all_users(DB_PATH, limit=1000)
            n_users = len(users)
            n_active = sum(1 for u in users if not u['is_banned'])
            n_banned = sum(1 for u in users if u['is_banned'])
            n_admins = sum(1 for u in users if u['is_admin'])
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT COUNT(*) FROM accounts")
            t_acc = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM accounts WHERE status='active'")
            t_acc_active = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM groups")
            t_grp = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM messages")
            t_msg = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM posting_history WHERE status='success'")
            t_succ = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM posting_history WHERE status LIKE 'failed%'")
            t_fail = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM scheduled_posts WHERE status='pending'")
            t_sched = c.fetchone()[0]
            c.execute("SELECT COUNT(*) FROM join_history")
            t_joins = c.fetchone()[0]
            conn.close()
            await event.edit(
                f"📊 **الإحصائيات الشاملة**\n\n"
                f"👥 المستخدمون: {n_users} (نشط: {n_active}, محظور: {n_banned}, أدمن: {n_admins})\n"
                f"👥 كل الحسابات: {t_acc} (نشط: {t_acc_active})\n"
                f"📢 كل القروبات: {t_grp}\n"
                f"📝 كل الرسائل: {t_msg}\n"
                f"✅ نشر ناجح: {t_succ}\n"
                f"❌ نشر فاشل: {t_fail}\n"
                f"📅 مجدولات معلقة: {t_sched}\n"
                f"🔗 انضمامات: {t_joins}",
                buttons=[[Button.inline("🔙 رجوع", b"admin_panel")]]
            )

        elif data == 'stop_joining':
            join_cancelled = True
            await event.edit("⏹ جاري إيقاف الانضمام...", buttons=get_main_menu())
        elif data == 'join_settings':
            await event.edit("🔗 **إعدادات الانضمام**", buttons=get_join_settings_menu())
        elif data == 'join_reports':
            await event.edit("🔗 **تقارير الانضمام**", buttons=get_join_reports_menu())
        elif data == 'join_stats':
            stats = get_join_stats()
            success = stats['success']
            skipped = stats['skipped']
            failed = stats['failed']
            total = success + skipped + failed
            await event.edit(
                f"📊 **إحصائيات الانضمام**\n\n"
                f"📌 المجموع: {total}\n"
                f"✅ نجاح: {success}\n"
                f"⏭ تخطي (منضم): {skipped}\n"
                f"❌ فشل: {failed}\n"
                f"📈 نسبة النجاح: {(success / max(total, 1)) * 100:.1f}%",
                buttons=get_join_reports_menu()
            )
        elif data == 'join_history':
            history = get_join_history(30)
            if not history:
                await event.edit("📭 لا توجد سجلات", buttons=get_join_reports_menu())
            else:
                text = "🔗 **آخر عمليات الانضمام:**\n\n"
                for link, group_name, joined_at, joined_by, status in history[:15]:
                    if status in ('success', 'success_retry', 'success_after_wait'):
                        icon = "✅"
                    elif status == 'skipped':
                        icon = "⏭"
                    elif status.startswith('flood_wait'):
                        icon = "⏸"
                    else:
                        icon = "❌"
                    text += f"{icon} {group_name[:25]}\n   🔗 {link[:40]}\n   👤 {joined_by}\n\n"
                await event.edit(text, buttons=get_join_reports_menu())
        elif data == 'view_join_queue':
            queue_count = len(join_queue)
            if queue_count == 0:
                await event.edit("📋 **طابور الروابط**\n\n✅ الطابور فارغ\n💡 أرسل روابط أثناء عملية انضمام جارية وستُحفظ في الطابور تلقائياً\n💾 الطابور محفوظ في قاعدة البيانات - لا يضيع مع التحديث", buttons=get_join_settings_menu())
            else:
                text = f"📋 **طابور الروابط**\n\n🔢 عدد الروابط: {queue_count}\n💾 محفوظ - ينجو من إعادة التشغيل والتحديث\n\n"
                for idx, link in enumerate(join_queue[:20], 1):
                    text += f"{idx}. {link[:50]}\n"
                if queue_count > 20:
                    text += f"\n... و{queue_count - 20} رابط آخر"
                await event.edit(text, buttons=get_join_settings_menu())

        elif data == 'process_queue_now':
            # 🚀 v4.4: معالجة فورية للطابور بضغطة زر
            if not join_queue:
                await event.edit("📋 **الطابور فارغ**", buttons=get_join_settings_menu())
            elif not user_clients:
                await event.edit("❌ **لا توجد حسابات متصلة!**\n\nأضف حساباً أولاً ثم عالج الطابور",
                                 buttons=[[Button.inline("👥 الحسابات", b"accounts")]])
            elif is_joining_active:
                await event.edit("⏳ **عملية انضمام جارية بالفعل**\n\nالطابور سيعالج تلقائياً بعد انتهاء الدفعة الحالية",
                                 buttons=get_join_settings_menu())
            else:
                n = len(join_queue)
                await event.edit(f"🚀 **بدء معالجة {n} رابط من الطابور**...\n\n⏳ جاري الانضمام بالتناوب على الحسابات")
                asyncio.create_task(process_join_queue())

    # معالج الرسائل النصية والوسائط
    @bot.on(events.NewMessage)
    async def message_handler(event):
        set_current_user(event.sender_id)
        # 📝 v5.3.1: سجل كل رسالة واردة (يساعد على تشخيص عدم الوصول)
        logger.info(f"📩 message_handler: user={event.sender_id}, chat={event.chat_id}, text={event.raw_text[:50] if event.raw_text else ''!r}")
        # ⚡ v7.6: تسجيل المستخدم بالخلفية — لا ننتظر get_sender (رحلة شبكة كاملة!)
        # لكل رسالة — هذا كان يضيف 200-600ms قبل أي منطق
        _spawn_bg_register(event)
        if multiuser.is_banned(DB_PATH, event.sender_id):
            await event.respond("🚫 تم حظر حسابك من استخدام البوت.")
            return
        if event.raw_text == '/cancel':
            for key in ['awaiting_msg', 'awaiting_phone', 'awaiting_code', 'awaiting_password',
                       'awaiting_slow_join', 'awaiting_auto_join', 'awaiting_join_limit', 'awaiting_del_msg', 'awaiting_del_acc',
                       'awaiting_msg_interval', 'awaiting_join_interval',
                       'awaiting_fast_delay', 'awaiting_add_blacklist', 'awaiting_del_blacklist',
                       'awaiting_schedule', 'awaiting_schedule_delete',
                       'awaiting_lg_anchor', 'awaiting_lg_target_add',
                       'awaiting_kashida_intensity', 'awaiting_swarm_stages',
                       'awaiting_swarm_interval', 'awaiting_hd_min', 'awaiting_hd_max',
                       '_pending_phone', '_pending_code_hash']:
                set_setting(key, '')
            if event.sender_id in temp_sessions:
                try:
                    await temp_sessions[event.sender_id]["client"].disconnect()
                except:
                    pass
                del temp_sessions[event.sender_id]
            await event.respond("تم الإلغاء", buttons=get_main_menu())
            return

        # ═══════════════════════════════════════════
        #  🔴 أولوية قصوى: إضافة حساب (phone/code/password)
        #  يجب أن تكون أول شيء يُفحص لمنع اعتراض الرسالة
        # ═══════════════════════════════════════════

        # إضافة حساب - رقم الهاتف
        # 🛡 v5.4: مسار مضمون — لا حماية، لا حظر، أي مستخدم يضيف أي حساب
        if get_setting('awaiting_phone') == 'true':
            set_setting('awaiting_phone', '')
            logger.info(f"📞 awaiting_phone triggered: user={event.sender_id}, raw_text={event.raw_text!r}")
            phone = event.raw_text.strip()
            # تنظيف الرقم: إزالة المسافات والشرطات والأقواس + تحويل الأرقام العربية/الفارسية
            ar_digits = '٠١٢٣٤٥٦٧٨٩'
            fa_digits = '۰۱۲۳۴۵۶۷۸۹'
            for i, d in enumerate(ar_digits):
                phone = phone.replace(d, str(i))
            for i, d in enumerate(fa_digits):
                phone = phone.replace(d, str(i))
            phone_clean = re.sub(r'[\s\-\(\)\.]', '', phone)
            # إزالة أي شيء ليس رقماً أو +
            phone_clean = re.sub(r'[^0-9+]', '', phone_clean)
            if not re.match(r'^\+?\d{8,15}$', phone_clean):
                await event.respond(
                    f"❌ الرقم غير صالح: `{phone_clean or phone}`\n\n"
                    f"💡 مثال صحيح: `+966512345678` — أرسل الرقم مع رمز الدولة (+966 للسعودية، +967 لليمن...)",
                    buttons=[[Button.inline("🔁 إعادة المحاولة", b"add_acc")],
                             [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                )
                set_setting('awaiting_phone', 'true')  # إعادة التفعيل للمحاولة مرة أخرى
                return
            # 🔧 v5.2: ضمان + في البداية (تيليجرام يتطلب E.164)
            if not phone_clean.startswith('+'):
                phone_clean = '+' + phone_clean
            try:
                client = TelegramClient(StringSession(), API_ID, API_HASH)
                await client.connect()
                result = await client.send_code_request(phone_clean)
                temp_sessions[event.sender_id] = {
                    "phone": phone_clean,
                    "client": client,
                    "phone_code_hash": result.phone_code_hash
                }
                # 🛡 v5.1: نحفظ الرقم في الإعدادات أيضاً ليُستخدم لإعادة الإرسال
                # لو ضاعت الجلسة المؤقتة (إعادة تشغيل البوت) أو انتهت صلاحية الكود
                set_setting('_pending_phone', phone_clean)
                # 🛡 v5.2: نحفظ phone_code_hash أيضاً حتى لو اُعيد تشغيل البوت
                # ثم نظيف session في sign_in إذا الجلسة المؤقتة ضاعت
                set_setting('_pending_code_hash', result.phone_code_hash)
                set_setting('awaiting_code', 'true')
                logger.info(f"✅ send_code_request succeeded for user {event.sender_id}, phone={phone_clean}, hash={result.phone_code_hash[:20]}...")
                await event.respond(
                    f"📩 **تم إرسال الرمز إلى {phone_clean}**\n\n"
                    f"⏳ الرمز صالح لمدة ~5 دقائق\n\n"
                    f"✏️ **اكتب الرمز هنا كأرقام فقط** (مثال: 12345)\n"
                    f"⚠️ لا تضغط أي زر — فقط اكتب الرمز وأرسله",
                )
            except FloodWaitError as e:
                await event.respond(
                    f"⏸ تيليجرام طلب الانتظار {e.seconds} ثانية.\n\n"
                    f"⏰ بعد الانتظار، اضغط الزر لإعادة المحاولة:",
                    buttons=[[Button.inline("🔁 إعادة المحاولة", b"add_acc")]]
                )
            except Exception as e:
                error_msg = str(e)[:300]
                logger.error(f"❌ send_code_request failed for user {event.sender_id}: {error_msg}", exc_info=True)
                # 🔍 معالجة محددة لأخطاء شائعة
                err_str = str(e).lower()
                if 'phonenumber_invalid' in err_str or 'phone_number_invalid' in err_str or 'not registered' in err_str:
                    await event.respond(
                        f"❌ الرقم غير مسجل في تيليجرام: `{phone_clean}`\n\n"
                        f"💡 تأكد من الرقم — يجب أن يكون مسجلاً في تيليجرام",
                        buttons=[[Button.inline("🔁 إعادة المحاولة", b"add_acc")],
                                 [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                    )
                elif 'phonenumberbanned' in err_str or 'banned' in err_str:
                    await event.respond(
                        f"🚫 الرقم محظور من تيليجرام: `{phone_clean}`\n\n"
                        f"💡 هذا الرقم محظور من استخدام تيليجرام — جرب رقماً آخر",
                        buttons=[[Button.inline("➕ رقم آخر", b"add_acc")],
                                 [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                    )
                elif 'flood' in err_str:
                    await event.respond(
                        f"⏸ تيليجرام رفض بسبب كثرة الطلبات.\n\n💡 انتظر دقيقتين ثم اضغط الزر:",
                        buttons=[[Button.inline("🔁 إعادة المحاولة", b"add_acc")],
                                 [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                    )
                else:
                    await event.respond(
                        f"❌ خطأ: `{error_msg}`\n\n💡 اضغط الزر لإعادة المحاولة أو /cancel",
                        buttons=[[Button.inline("🔁 إعادة المحاولة", b"add_acc")],
                                 [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                    )
                    set_setting('awaiting_phone', 'true')  # إعادة التفعيل للمحاولة مرة أخرى
            return

        # إضافة حساب - رمز التحقق
        if get_setting('awaiting_code') == 'true':
            set_setting('awaiting_code', '')
            logger.info(f"📥 awaiting_code triggered: user={event.sender_id}, raw_text={event.raw_text!r}")
            # 👤 رسالة فورية للمستخدم - يعرف أن البوت استلم الكود
            processing_msg = await event.respond("⏳ **جاري التحقق من الرمز...**")
            # 🔧 v5.3: تنظيف شامل للكود — تحويل الأرقام العربية/الفارسية إلى لاتينية + نزيل كل ما ليس رقم
            raw_code = event.raw_text.strip()
            # تحويل الأرقام العربية (٠-٩) والفارسية (۰-۹) إلى أرقام لاتينية
            ar_digits = '٠١٢٣٤٥٦٧٨٩'
            fa_digits = '۰۱۲۳۴۵۶۷۸۹'
            code = raw_code
            for i, d in enumerate(ar_digits):
                code = code.replace(d, str(i))
            for i, d in enumerate(fa_digits):
                code = code.replace(d, str(i))
            # الآن نزيل أي شيء ليس رقم
            code = re.sub(r'[^0-9]', '', code)
            if not code or len(code) < 4:
                await event.respond(
                    f"❌ الرمز غير صحيح!\n\n"
                    f"📩 الذي أرسلته: `{raw_code}`\n\n"
                    f"💡 أرسل الرمز كأرقام فقط (مثال: `12345`)",
                    buttons=[[Button.inline("🔄 إرسال رمز جديد", b"resend_code")],
                             [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                )
                set_setting('awaiting_code', 'true')
                return
            session_data = temp_sessions.get(event.sender_id)
            stored_phone = get_setting('_pending_phone')
            if not session_data:
                if stored_phone:
                    # 🔄 v5.3: الجلسة المؤقتة ضاعت — نرسل رمز جديد تلقائياً
                    try:
                        new_client = TelegramClient(StringSession(), API_ID, API_HASH)
                        await new_client.connect()
                        result = await new_client.send_code_request(stored_phone)
                        temp_sessions[event.sender_id] = {
                            "phone": stored_phone,
                            "client": new_client,
                            "phone_code_hash": result.phone_code_hash
                        }
                        set_setting('_pending_code_hash', result.phone_code_hash)
                        set_setting('awaiting_code', 'true')
                        await event.respond(
                            f"🔄 **تم إرسال رمز جديد إلى** `{stored_phone}`\n\n"
                            f"💡 الجلسة القديمة انتهت — استخدم الرمز الجديد الذي وصلك الآن:",
                            buttons=[[Button.inline("🔄 إعادة الإرسال", b"resend_code")],
                                     [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                        )
                    except FloodWaitError as fe:
                        await event.respond(
                            f"⏸ تيليجرام طلب الانتظار {fe.seconds} ثانية قبل إرسال رمز جديد.",
                            buttons=[[Button.inline("🔄 إعادة المحاولة", b"resend_code")],
                                     [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                        )
                        set_setting('awaiting_code', 'true')
                    except Exception as e:
                        await event.respond(
                            f"❌ تعذّر إرسال رمز جديد: {str(e)[:200]}\n\n💡 اضغط الزر لإعادة المحاولة:",
                            buttons=[[Button.inline("🔄 إعادة المحاولة", b"resend_code")],
                                     [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                        )
                        set_setting('awaiting_code', 'true')
                    return
                await event.respond("❌ انتهت الجلسة! اضغط إضافة حساب مرة أخرى", buttons=get_main_menu())
                return

            async def _auto_send_new_code(reason):
                """🔄 v5.3: إرسال رمز جديد تلقائياً بعد فشل sign_in"""
                try:
                    # تنظيف الجلسة القديمة
                    try:
                        await session_data["client"].disconnect()
                    except Exception:
                        pass
                    if event.sender_id in temp_sessions:
                        del temp_sessions[event.sender_id]
                    new_client = TelegramClient(StringSession(), API_ID, API_HASH)
                    await new_client.connect()
                    result = await new_client.send_code_request(stored_phone or session_data["phone"])
                    temp_sessions[event.sender_id] = {
                        "phone": stored_phone or session_data["phone"],
                        "client": new_client,
                        "phone_code_hash": result.phone_code_hash
                    }
                    set_setting('_pending_code_hash', result.phone_code_hash)
                    set_setting('awaiting_code', 'true')
                    await event.respond(
                        f"🔄 **تم إرسال رمز جديد إلى** `{stored_phone or session_data['phone']}`\n\n"
                        f"📋 السبب: {reason}\n\n"
                        f"💡 استخدم الرمز الجديد الذي وصلك الآن (دون الضغط على أي زر):",
                        buttons=[[Button.inline("📱 إرسال عبر SMS", b"resend_sms")],
                                 [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                    )
                    return True
                except FloodWaitError as fe:
                    await event.respond(
                        f"⏸ تيليجرام طلب الانتظار {fe.seconds} ثانية.",
                        buttons=[[Button.inline("🔄 إعادة المحاولة", b"resend_code")],
                                 [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                    )
                    set_setting('awaiting_code', 'true')
                    return False
                except Exception as e:
                    await event.respond(
                        f"❌ تعذّر إرسال رمز جديد: {str(e)[:200]}\n\n💡 اضغط الزر لإعادة المحاولة:",
                        buttons=[[Button.inline("🔄 إعادة المحاولة", b"resend_code")],
                                 [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                    )
                    set_setting('awaiting_code', 'true')
                    return False

            try:
                # 🔐 v5.3: محاولة sign_in — لو فشلت لأي سبب يتعلق بالكود، نرسل رمز جديد تلقائياً
                logger.info(f"🔑 sign_in attempt: user={event.sender_id}, phone={session_data['phone']}, code={code}, hash={session_data['phone_code_hash'][:20]}...")
                await session_data["client"].sign_in(
                    session_data["phone"], code,
                    phone_code_hash=session_data["phone_code_hash"]
                )
                logger.info(f"✅ sign_in succeeded for user {event.sender_id}")
                me = await session_data["client"].get_me()
                logger.info(f"✅ get_me succeeded: phone={me.phone}, id={me.id}")
                session_str = session_data["client"].session.save()
                logger.info(f"✅ session.save() returned {len(session_str)} chars")
                # 🔁 v7.6: استبدال نظيف — لو نفس الرقم مضاف سابقاً لنفس المستخدم
                # نحذف القديم أولاً (منع التكرار: نشر مزدوج من نفس الحساب + أخطاء لاحقة)
                try:
                    _old_ids = multiuser.delete_accounts_by_phone(DB_PATH, me.phone, get_current_user())
                    for _oid in _old_ids:
                        _oc = user_clients.pop(_oid, None)
                        user_clients_owner.pop(_oid, None)
                        if _oc is not None:
                            try:
                                await _oc.disconnect()
                            except Exception:
                                pass
                    if _old_ids:
                        logger.info(f"🔁 v7.6: استُبدل حساب قديم بنفس الرقم ({len(_old_ids)} صف حُذف)")
                except Exception as _de:
                    logger.warning(f"⚠️ dedupe old accounts: {_de}")
                acc_id = mu_insert_account(DB_PATH, session_str, me.phone, 'active')
                logger.info(f"✅ insert_account: acc_id={acc_id}")
                user_clients[acc_id] = session_data["client"]
                user_clients_owner[acc_id] = get_current_user()
                del temp_sessions[event.sender_id]
                # تنظيف الإعدادات المؤقتة
                set_setting('_pending_phone', '')
                set_setting('_pending_code_hash', '')
                vault_mark_dirty()
                # حذف رسالة "جاري التحقق"
                try:
                    await processing_msg.delete()
                except Exception:
                    pass
                # ⚡ v7.6: نجاح فوري — الاستيراد + إشعار الأدمنز صارا في الخلفية
                # (كان المستخدم ينتظر مسح كل الحوارات 5-30 ثانية قبل رسالة النجاح!)
                await event.respond(
                    f"✅ **تم إضافة** `{me.phone}`\n"
                    f"📥 جاري استيراد القروبات في الخلفية — ستصلك رسالة بالنتيجة",
                    buttons=get_main_menu())
                _notify_flag = (get_setting('admin_auto_notify_new_accounts', 'on') == 'on')
                asyncio.create_task(_post_add_import(
                    bot, acc_id, session_data["client"], event.sender_id, me.phone,
                    notify_admins=_notify_flag))
            except SessionPasswordNeededError:
                set_setting('awaiting_password', 'true')
                await event.respond("🔐 الحساب محمي بكلمة مرور\nأرسل كلمة المرور:")
            except PhoneCodeInvalidError:
                # 🔄 v5.3: الكود خاطئ — نطلب من المستخدم إعادة الإرسال فقط (لا نرسل تلقائياً لأنه قد يكون خطأ مطبعي)
                await event.respond(
                    f"❌ **رمز غير صحيح** (`{code}`)\n\n"
                    f"💡 تأكد من الرمز كما وصل في تيليجرام وأعد إرساله:\n"
                    f"📅 لو انتهى الرمز، اضغط الزر لطلب رمز جديد:",
                    buttons=[[Button.inline("🔄 إرسال رمز جديد", b"resend_code")],
                             [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                )
                set_setting('awaiting_code', 'true')  # إعادة التفعيل للمحاولة مرة أخرى
            except PhoneCodeExpiredError:
                # 🔄 v5.3: الكود انتهت صلاحيته — نرسل رمز جديد تلقائياً
                await _auto_send_new_code("انتهت صلاحية الرمز القديم")
            except FloodWaitError as e:
                await event.respond(
                    f"⏸ تيليجرام طلب الانتظار {e.seconds} ثانية.\n\n"
                    f"بعد الانتظار، اضغط الزر لإرسال رمز جديد:",
                    buttons=[[Button.inline("🔄 إرسال رمز جديد", b"resend_code")],
                             [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                )
            except Exception as e:
                error_msg = str(e)[:300]
                err_str = str(e).lower()
                logger.warning(f"⚠️ sign_in failed for user {event.sender_id}: {error_msg}")
                # 🩺 v5.3: معالجة كل أنواع الأخطاء
                if 'code expired' in err_str or 'phone_code_expired' in err_str or 'expired' in err_str:
                    # الكود منتهٍ — نرسل رمز جديد تلقائياً
                    await _auto_send_new_code("انتهت صلاحية الرمز")
                elif 'code invalid' in err_str or 'phone_code_invalid' in err_str:
                    # الكود خاطئ — نطلب من المستخدم إعادة الإرسال
                    await event.respond(
                        f"❌ **رمز غير صحيح**\n\n💡 أعد إرسال الرمز الصحيح، أو اضغط الزر لطلب رمز جديد:",
                        buttons=[[Button.inline("🔄 إرسال رمز جديد", b"resend_code")],
                                 [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                    )
                    set_setting('awaiting_code', 'true')
                elif 'auth' in err_str and ('unauthorized' in err_str or 'invalid' in err_str):
                    # مشكلة في الـ session — نرسل رمز جديد تلقائياً
                    await _auto_send_new_code("انتهت صلاحية الجلسة المؤقتة")
                elif 'phonenumber' in err_str and ('invalid' in err_str or 'not' in err_str):
                    await event.respond(
                        f"❌ الرقم غير مسجل في تيليجرام: `{session_data['phone']}`\n\n💡 ابدأ من جديد برقم صحيح.",
                        buttons=[[Button.inline("➕ إضافة حساب", b"add_acc")],
                                 [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                    )
                else:
                    # أي خطأ آخر — نرسل رمز جديد تلقائياً كحل أخير
                    await _auto_send_new_code(f"خطأ غير متوقع: {error_msg[:100]}")
            return

        # إضافة حساب - كلمة المرور
        if get_setting('awaiting_password') == 'true':
            set_setting('awaiting_password', '')
            password = event.raw_text.strip()
            session_data = temp_sessions.get(event.sender_id)
            if not session_data:
                stored_phone = get_setting('_pending_phone')
                if stored_phone:
                    await event.respond(
                        "❌ انتهت الجلسة المؤقتة (البوت أُعيد تشغيله).\n\n"
                        f"📞 الرقم المحفوظ: `{stored_phone}`\n\n"
                        "اضغط الزر لإعادة إرسال رمز جديد ثم أدخل كلمة المرور:",
                        buttons=[[Button.inline("🔄 إعادة إرسال الرمز", b"resend_code")],
                                 [Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                    )
                else:
                    await event.respond("❌ انتهت الجلسة! اضغط إضافة حساب مرة أخرى", buttons=get_main_menu())
                return
            try:
                await session_data["client"].sign_in(password=password)
                me = await session_data["client"].get_me()
                # 🔁 v7.6: استبدال نظيف لنفس الرقم (منع التكرار مثل مسار الكود)
                try:
                    _old_ids = multiuser.delete_accounts_by_phone(DB_PATH, me.phone, get_current_user())
                    for _oid in _old_ids:
                        _oc = user_clients.pop(_oid, None)
                        user_clients_owner.pop(_oid, None)
                        if _oc is not None:
                            try:
                                await _oc.disconnect()
                            except Exception:
                                pass
                    if _old_ids:
                        logger.info(f"🔁 v7.6: استُبدل حساب قديم بنفس الرقم ({len(_old_ids)} صف حُذف)")
                except Exception as _de:
                    logger.warning(f"⚠️ dedupe old accounts: {_de}")
                acc_id = mu_insert_account(DB_PATH, session_data["client"].session.save(), me.phone, 'active')
                user_clients[acc_id] = session_data["client"]
                user_clients_owner[acc_id] = get_current_user()
                del temp_sessions[event.sender_id]
                set_setting('_pending_phone', '')  # تنظيف
                vault_mark_dirty()
                # ⚡ v7.6: نجاح فوري — الاستيراد + إشعار الأدمنز في الخلفية
                await event.respond(
                    f"✅ **تم إضافة** `{me.phone}`\n"
                    f"📥 جاري استيراد القروبات في الخلفية — ستصلك رسالة بالنتيجة",
                    buttons=get_main_menu())
                _notify_flag = (get_setting('admin_auto_notify_new_accounts', 'on') == 'on')
                asyncio.create_task(_post_add_import(
                    bot, acc_id, session_data["client"], event.sender_id, me.phone,
                    notify_admins=_notify_flag))
            except FloodWaitError as e:
                await event.respond(
                    f"⏸ تيليجرام طلب الانتظار {e.seconds} ثانية.\n\nانتظر ثم أعد إرسال كلمة المرور:"
                )
                set_setting('awaiting_password', 'true')
            except Exception as e:
                error_msg = str(e)[:300]
                await event.respond(
                    f"❌ خطأ: {error_msg}\n\n💡 حاول مرة أخرى أو /cancel",
                    buttons=[[Button.inline("🔙 إلغاء", b"cancel_add_acc")]]
                )
                set_setting('awaiting_password', 'true')
            return

        # === جدولة النشر (محسنة) ===
        if get_setting('awaiting_schedule') == 'true':
            set_setting('awaiting_schedule', '')
            text = event.raw_text.strip()
            try:
                post_time = None
                repeat_type = 'once'
                repeat_interval = 0
                post_mode = 'fast'  # افتراضي: سريع

                # تحقق من وضع النشر (سريع/عادي)
                if 'سريع' in text:
                    post_mode = 'fast'
                    text = text.replace('سريع', '').strip()
                elif 'عادي' in text:
                    post_mode = 'normal'
                    text = text.replace('عادي', '').strip()

                # Parse "15:30 أسبوعي"
                if 'أسبوعي' in text:
                    time_part = text.replace('أسبوعي', '').strip()
                    hour, minute = map(int, time_part.split(':'))
                    today = datetime.now()
                    post_time = today.replace(hour=hour, minute=minute, second=0, microsecond=0)
                    if post_time <= today:
                        post_time += timedelta(weeks=1)
                    repeat_type = 'weekly'

                # Parse "15:30 يومي"
                elif 'يومي' in text:
                    time_part = text.replace('يومي', '').strip()
                    hour, minute = map(int, time_part.split(':'))
                    today = datetime.now()
                    post_time = today.replace(hour=hour, minute=minute, second=0, microsecond=0)
                    if post_time <= today:
                        post_time += timedelta(days=1)
                    repeat_type = 'daily'

                # Parse "15:30 ساعي"
                elif 'ساعي' in text:
                    time_part = text.replace('ساعي', '').strip()
                    hour, minute = map(int, time_part.split(':'))
                    today = datetime.now()
                    post_time = today.replace(hour=hour, minute=minute, second=0, microsecond=0)
                    if post_time <= today:
                        post_time += timedelta(hours=1)
                    repeat_type = 'hourly'

                # Parse "30د كل 60" or "2س كل 120"
                elif 'كل' in text:
                    parts = text.split('كل')
                    first_part = parts[0].strip()
                    repeat_interval = int(parts[1].strip())
                    if 'د' in first_part:
                        delay_min = int(first_part.replace('د', '').strip())
                        post_time = datetime.now() + timedelta(minutes=delay_min)
                    elif 'س' in first_part:
                        delay_hours = int(first_part.replace('س', '').strip())
                        post_time = datetime.now() + timedelta(hours=delay_hours)
                    repeat_type = 'repeat'

                # Parse "15:30" (specific time today)
                elif re.match(r'^\d{1,2}:\d{2}$', text):
                    hour, minute = map(int, text.split(':'))
                    today = datetime.now()
                    post_time = today.replace(hour=hour, minute=minute, second=0, microsecond=0)
                    if post_time <= today:
                        post_time += timedelta(days=1)

                # Parse "30د" (after 30 minutes)
                elif 'د' in text:
                    delay_min = int(text.replace('د', '').strip())
                    post_time = datetime.now() + timedelta(minutes=delay_min)

                # Parse "2س" (after 2 hours)
                elif 'س' in text:
                    delay_hours = int(text.replace('س', '').strip())
                    post_time = datetime.now() + timedelta(hours=delay_hours)

                if post_time is None:
                    await event.respond(
                        "❌ صيغة غير صحيحة!\n\nاستخدم:\n"
                        "• `15:30` للوقت المحدد\n"
                        "• `30د` للدقائق\n"
                        "• `2س` للساعات\n"
                        "• `30د كل 60` للتكرار\n"
                        "• `15:30 يومي` لليومي\n"
                        "• `15:30 أسبوعي` للأسبوعي\n"
                        "• `15:30 ساعي` لكل ساعة\n"
                        "• أضف `سريع` أو `عادي` لنوع النشر",
                        buttons=get_main_menu()
                    )
                    return

                # تحقق من وجود رسائل ( للمستخدم الحالي)
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                uid = get_current_user()
                c.execute("SELECT id FROM messages WHERE owner_id=?", (uid,))
                msg_ids = [row[0] for row in c.fetchall()]
                conn.close()
                if not msg_ids:
                    await event.respond("⚠️ لا توجد رسائل! أضف رسالة أولاً", buttons=get_main_menu())
                    return

                # جدولة كل الرسائل
                sched_ids = []
                for msg_id in msg_ids:
                    sched_id = add_scheduled_post(msg_id, post_time.isoformat(), repeat_type, repeat_interval, post_mode)
                    sched_ids.append(sched_id)

                repeat_text = ""
                if repeat_type == 'repeat':
                    repeat_text = f"\n🔄 يتكرر كل {repeat_interval} دقيقة"
                elif repeat_type == 'daily':
                    repeat_text = "\n📅 يتكرر يومياً"
                elif repeat_type == 'weekly':
                    repeat_text = "\n📆 يتكرر أسبوعياً"
                elif repeat_type == 'hourly':
                    repeat_text = "\n⏰ يتكرر كل ساعة"

                mode_text = "⚡ سريع" if post_mode == 'fast' else "🚀 عادي"

                await event.respond(
                    f"✅ **تمت الجدولة بنجاح!**\n\n"
                    f"🕐 وقت النشر: {post_time.strftime('%Y-%m-%d %H:%M')}\n"
                    f"📝 عدد الرسائل: {len(msg_ids)}\n"
                    f"📌 أرقام الجدولة: {', '.join(map(str, sched_ids))}\n"
                    f"📋 وضع النشر: {mode_text}"
                    f"{repeat_text}",
                    buttons=get_main_menu()
                )
            except Exception as e:
                await event.respond(f"❌ خطأ: {e}\n\nاستخدم الصيغ المطلوبة", buttons=get_main_menu())
            return

        # === حذف جدولة ===
        if get_setting('awaiting_schedule_delete') == 'true':
            set_setting('awaiting_schedule_delete', '')
            try:
                sched_id = int(event.raw_text.strip())
                delete_scheduled_post(sched_id)
                await event.respond(f"✅ تم حذف الجدولة #{sched_id}", buttons=get_main_menu())
            except:
                await event.respond("❌ رقم غير صالح", buttons=get_main_menu())
            return

        if get_setting('awaiting_fast_delay') == 'true':
            set_setting('awaiting_fast_delay', '')
            try:
                val = int(event.raw_text.strip())
                if 2 <= val <= 30:
                    set_setting('fast_post_delay', str(val))
                    await event.respond(f"✅ تم ضبط سرعة النشر السريع إلى {val} ثانية", buttons=get_main_menu())
                else:
                    await event.respond("❌ الرجاء إدخال قيمة بين 2 و 30", buttons=get_main_menu())
            except:
                await event.respond("❌ أرسل رقماً صحيحاً", buttons=get_main_menu())
            return

        # 🛡 v4.2: نص زر الارتباط التشعبي المخصص
        if get_setting('awaiting_lg_anchor') == 'true':
            set_setting('awaiting_lg_anchor', '')
            custom = event.raw_text.strip()
            if not custom or custom.startswith('/'):
                await event.respond("❌ تم إلغاء ضبط النص", buttons=get_main_menu())
                return
            # حماية: النص يجب ألا يحوي روابط أو يوزرات (تصادم مع الدرع نفسه)
            if re.search(r'https?://|t\.me/|wa\.me/|www\.|@[a-zA-Z0-9_]{4,}', custom):
                await event.respond(
                    "❌ لا يمكن استخدام روابط أو يوزرات كنص للزر\n\n"
                    "⚠️ لو كان النص يحوي يوزراً أو رابطاً فسيحوله الدرع مجدداً ويدخل في حلقة!\n"
                    "أعد المحاولة بنص عربي عادي مثل: للطلب اضغط هنا",
                    buttons=get_main_menu())
                return
            if len(custom) > 40:
                custom = custom[:40]
            from link_guard import ANCHOR_PRESETS
            set_setting('link_guard_anchor', custom)
            if custom not in ANCHOR_PRESETS:
                ANCHOR_PRESETS.append(custom)
            await event.respond(
                f"✅ **تم ضبط نص الزر:** {custom}\n\n"
                "كل هدف من أهدافك المحددة سيظهر في الإعلان بهذا النص\n"
                "والضغط عليه ينقل القارئ للوجهة التي حددتها",
                buttons=get_main_menu())
            return

        # 🎯 v4.3: إضافة هدف ارتباط تشعبي (المستخدم وحده المصدر - لا اكتشاف تلقائي)
        if get_setting('awaiting_lg_target_add') == 'true':
            set_setting('awaiting_lg_target_add', '')
            raw = (event.raw_text or '').strip()
            if not raw or raw.startswith('/'):
                await event.respond("❌ تم إلغاء الإضافة", buttons=get_main_menu())
                return
            try:
                from link_guard import normalize_target_input
                cc = get_setting('link_guard_country_code', '967')
                t = normalize_target_input(raw, cc)
            except Exception:
                t = None
            if not t:
                await event.respond(
                    "❌ الهدف غير صالح!\n\n"
                    "أمثلة صحيحة:\n"
                    "• @ppppokl أو ppppokl أو t.me/ppppokl\n"
                    "• 0777123456 أو +967777123456\n"
                    "• https://wa.me/967777123456 أو أي رابط\n\n"
                    "أعد الإرسال أو /cancel",
                    buttons=get_main_menu())
                set_setting('awaiting_lg_target_add', 'true')
                return
            # منع التكرار
            current = get_setting('link_guard_targets', '') or ''
            parts = [p.strip() for p in re.split(r'[\n,،;]+', current) if p.strip()]
            if any(p.lstrip('@').lower() == raw.lstrip('@').lower() for p in parts):
                await event.respond(f"⚠️ هذا الهدف مضاف مسبقاً:\n{t['label']}", buttons=get_main_menu())
                return
            parts.append(t['raw'])
            set_setting('link_guard_targets', '\n'.join(parts))
            await event.respond(
                f"✅ **تمت إضافة الهدف:**\n{t['label']}\n\n"
                f"🔗 وجهة الضغط: {t['url']}\n\n"
                "📌 كل إعلان يحتوي هذا الهدف سيظهر فيه زر ارتباط تشعبي\n"
                "والإعلانات التي لا تحتويه تُنشر كما هي بلا أي إضافات",
                buttons=get_main_menu())
            return

        # 🆕 كثافة الكشيدة
        if get_setting('awaiting_kashida_intensity') == 'true':
            set_setting('awaiting_kashida_intensity', '')
            try:
                val = float(event.raw_text.strip())
                if 0.1 <= val <= 0.8:
                    set_setting('kashida_intensity', str(val))
                    await event.respond(f"✅ تم ضبط كثافة الكشيدة إلى {val}", buttons=get_main_menu())
                else:
                    await event.respond("❌ بين 0.1 و 0.8", buttons=get_main_menu())
            except:
                await event.respond("❌ أرسل رقماً عشرياً", buttons=get_main_menu())
            return

        # 🆕 مراحل Swarm
        if get_setting('awaiting_swarm_stages') == 'true':
            set_setting('awaiting_swarm_stages', '')
            try:
                val = int(event.raw_text.strip())
                if 1 <= val <= 10:
                    set_setting('ghost_swarm_stages', str(val))
                    await event.respond(f"✅ تم ضبط مراحل Swarm إلى {val}", buttons=get_main_menu())
                else:
                    await event.respond("❌ بين 1 و 10", buttons=get_main_menu())
            except:
                await event.respond("❌ أرسل رقماً صحيحاً", buttons=get_main_menu())
            return

        # 🆕 فاصل Swarm
        if get_setting('awaiting_swarm_interval') == 'true':
            set_setting('awaiting_swarm_interval', '')
            try:
                val = int(event.raw_text.strip())
                if 5 <= val <= 120:
                    set_setting('ghost_swarm_interval', str(val))
                    await event.respond(f"✅ تم ضبط فاصل Swarm إلى {val} ثانية", buttons=get_main_menu())
                else:
                    await event.respond("❌ بين 5 و 120", buttons=get_main_menu())
            except:
                await event.respond("❌ أرسل رقماً صحيحاً", buttons=get_main_menu())
            return

        # 🆕 Human Delay Min
        if get_setting('awaiting_hd_min') == 'true':
            set_setting('awaiting_hd_min', '')
            try:
                val = int(event.raw_text.strip())
                if 1 <= val <= 30:
                    set_setting('human_delay_min', str(val))
                    await event.respond(f"✅ تم ضبط الحد الأدنى لـ Human Delay إلى {val} ثانية", buttons=get_main_menu())
                else:
                    await event.respond("❌ بين 1 و 30", buttons=get_main_menu())
            except:
                await event.respond("❌ أرسل رقماً صحيحاً", buttons=get_main_menu())
            return

        # 🆕 Human Delay Max
        if get_setting('awaiting_hd_max') == 'true':
            set_setting('awaiting_hd_max', '')
            try:
                val = int(event.raw_text.strip())
                if 5 <= val <= 60:
                    set_setting('human_delay_max', str(val))
                    await event.respond(f"✅ تم ضبط الحد الأقصى لـ Human Delay إلى {val} ثانية", buttons=get_main_menu())
                else:
                    await event.respond("❌ بين 5 و 60", buttons=get_main_menu())
            except:
                await event.respond("❌ أرسل رقماً صحيحاً", buttons=get_main_menu())
            return

        if get_setting('awaiting_msg_interval') == 'true':
            set_setting('awaiting_msg_interval', '')
            try:
                val = int(event.raw_text.strip())
                if 2 <= val <= 600:
                    set_setting('message_interval', str(val))
                    await event.respond(f"✅ تم الضبط إلى {val} ثانية", buttons=get_main_menu())
                else:
                    await event.respond("❌ بين 2 و 600", buttons=get_main_menu())
            except:
                await event.respond("❌ رقم غير صالح", buttons=get_main_menu())
            return

        if get_setting('awaiting_join_interval') == 'true':
            set_setting('awaiting_join_interval', '')
            try:
                val = int(event.raw_text.strip())
                if 5 <= val <= 300:
                    set_setting('join_interval', str(val))
                    await event.respond(f"✅ تم ضبط الفاصل بين الروابط إلى {val} ثانية", buttons=get_main_menu())
                else:
                    await event.respond("❌ بين 5 و 300 ثانية", buttons=get_main_menu())
            except:
                await event.respond("❌ رقم غير صالح", buttons=get_main_menu())
            return

        # Blacklist add
        if get_setting('awaiting_add_blacklist') == 'true':
            set_setting('awaiting_add_blacklist', '')
            try:
                group_id = event.raw_text.strip()
                group_name = ""
                for acc_id, client in user_clients.items():
                    try:
                        entity = await client.get_entity(int(group_id))
                        group_name = getattr(entity, 'title', str(group_id))
                        break
                    except:
                        continue
                add_to_blacklist(group_id, group_name)
                await event.respond(f"✅ تمت إضافة المجموعة إلى القائمة السوداء: {group_name or group_id}", buttons=get_main_menu())
            except:
                await event.respond("❌ معرف غير صالح", buttons=get_main_menu())
            return

        # Blacklist remove
        if get_setting('awaiting_del_blacklist') == 'true':
            set_setting('awaiting_del_blacklist', '')
            try:
                group_id = event.raw_text.strip()
                remove_from_blacklist(group_id)
                await event.respond(f"✅ تمت إزالة المجموعة من القائمة السوداء: {group_id}", buttons=get_main_menu())
            except:
                await event.respond("❌ معرف غير صالح", buttons=get_main_menu())
            return

        # 🆕 حد الانضمام لكل حساب
        if get_setting('awaiting_join_limit') == 'true':
            set_setting('awaiting_join_limit', '')
            try:
                val = int(event.raw_text.strip())
                if 5 <= val <= 50:
                    set_setting('join_per_account_limit', str(val))
                    await event.respond(f"✅ تم ضبط حد الانضمام إلى {val} لكل حساب/ساعة", buttons=get_main_menu())
                else:
                    await event.respond("❌ بين 5 و 50", buttons=get_main_menu())
            except:
                await event.respond("❌ رقم غير صالح", buttons=get_main_menu())
            return

        # ═══════════════════════════════════════════
        #  🟡 أولوية ثانية: إضافة رسالة (قبل الروابط!)
        #  يجب أن يكون قبل كشف الروابط التلقائي
        # ═══════════════════════════════════════════

        # إضافة رسالة
        if get_setting('awaiting_msg') == 'true':
            set_setting('awaiting_msg', '')
            logger.info(f"📝 awaiting_msg triggered: user={event.sender_id}, msg_type={event.media_type if hasattr(event, 'media_type') else 'text'}")
            msg_type = 'text'
            media_path = None
            content = event.raw_text or ""
            media_data = None
            if event.photo:
                msg_type = 'photo'
                os.makedirs('media', exist_ok=True)
                media_path = await bot.download_media(event.message, 'media/')
                content = event.raw_text or ""
            elif event.video:
                msg_type = 'video'
                os.makedirs('media', exist_ok=True)
                media_path = await bot.download_media(event.message, 'media/')
                content = event.raw_text or ""
            elif event.audio:
                msg_type = 'audio'
                os.makedirs('media', exist_ok=True)
                media_path = await bot.download_media(event.message, 'media/')
                content = event.raw_text or ""
            elif event.document:
                msg_type = 'document'
                os.makedirs('media', exist_ok=True)
                media_path = await bot.download_media(event.message, 'media/')
                content = event.raw_text or ""
            elif event.contact:
                msg_type = 'contact'
                contact = event.message.media
                contact_data = {
                    'phone': contact.phone_number,
                    'first_name': contact.first_name,
                    'last_name': contact.last_name or '',
                    'vcard': contact.vcard or ''
                }
                media_data = json.dumps(contact_data)
                content = event.raw_text or f"جهة اتصال: {contact.first_name}"
            elif event.raw_text and event.raw_text.strip():
                msg_type = 'text'
                content = event.raw_text
            else:
                await event.respond("❌ نوع غير مدعوم!", buttons=get_main_menu())
                return
            msg_id = mu_insert_message(DB_PATH, content, media_path, msg_type, media_data)
            vault_mark_dirty()  # ☁️ الرسائل الجديدة تدخل النسخة السحابية التالية
            types = {'text':'نص','photo':'صورة','video':'فيديو','audio':'صوت','document':'ملف','contact':'جهة اتصال'}
            # 🛠 v4.4: تنبيه إذا كانت الرسالة تحوي روابط (قد يكون المستخدم أراد الانضمام لا الحفظ)
            saved_links = extract_telegram_links(content or '')
            link_note = ""
            if saved_links:
                link_note = (f"\n\n⚠️ **ملاحظة:** رسالتك تحتوي {len(saved_links)} رابط تيليجرام\n"
                             "إن كان هدفك **الانضمام** للروابط: أرسلها مباشرة للبوت "
                             "بدون الضغط على زر إضافة رسالة وسينضم لها فوراً")
            await event.respond(
                f"✅ **تم حفظ الرسالة #{msg_id}!**\n\n"
                f"📎 النوع: {types.get(msg_type, msg_type)}\n\n"
                f"💡 التشويش والتشفير يحافظان على المحتوى كما هو\n"
                f"التغييرات غير مرئية للعين - فقط الآلات تكتشفها{link_note}",
                buttons=get_main_menu()
            )
            return

        # 🚀 الانضمام التلقائي المتقدم
        if get_setting('awaiting_auto_join') == 'true':
            set_setting('awaiting_auto_join', '')
            # استخراج الروابط المتقدمة
            extracted_links = extract_telegram_links(event.raw_text)
            # محاولة بسيطة: كل سطر يحتوي على t.me/
            if not extracted_links:
                extracted_links = [l.strip() for l in event.raw_text.split('\n') if l.strip() and 't.me/' in l]
            if extracted_links:
                progress_msg = await event.respond(
                    f"🚀 **بدء الانضمام التلقائي**\n\n"
                    f"📡 تم اكتشاف {len(extracted_links)} رابط\n"
                    f"👥 حسابات متاحة: {len(user_clients)}\n"
                    f"⏱ الفاصل الزمني: {get_setting('join_interval', '30')}ث\n\n"
                    f"⏳ جاري المعالجة..."
                )
                # دالة تحديث التقدم
                async def update_progress(text):
                    try:
                        await progress_msg.edit(text)
                    except:
                        pass
                
                success, failed, skipped, result_msg = await auto_join_links(extracted_links, progress_callback=update_progress)
                try:
                    await progress_msg.edit(result_msg, buttons=get_main_menu())
                except:
                    await event.respond(result_msg, buttons=get_main_menu())
            else:
                await event.respond("❌ لم يتم العثور على روابط تيليجرام صالحة\n💡 أرسل الروابط مرة أخرى أو /cancel", buttons=get_main_menu())
                set_setting('awaiting_auto_join', 'true')  # إعادة التفعيل
            return

        # الروابط - انضمام تلقائي مباشر (إرسال روابط بدون الضغط على زر)
        # 🛠 v4.4: إزالة awaiting_slow_join (علم يتيم بلا معالج كان يعلق في القاعدة
        #           ويمنع الانضمام التلقائي للأبد بصمت) + لا تجاهل صامت بعد اليوم:
        #           كل حالة (بلا حسابات / طابور / فشل كشف) تجيب المستخدم برسالة واضحة
        any_awaiting = any(get_setting(k) == 'true' for k in [
            'awaiting_msg', 'awaiting_phone', 'awaiting_code', 'awaiting_password',
            'awaiting_auto_join', 'awaiting_join_limit',
            'awaiting_del_msg', 'awaiting_del_acc', 'awaiting_msg_interval',
            'awaiting_join_interval', 'awaiting_fast_delay', 'awaiting_add_blacklist',
            'awaiting_del_blacklist', 'awaiting_schedule', 'awaiting_schedule_delete',
            'awaiting_lg_anchor', 'awaiting_lg_target_add', 'awaiting_kashida_intensity', 'awaiting_swarm_stages',
            'awaiting_swarm_interval', 'awaiting_hd_min', 'awaiting_hd_max'
        ])
        if not any_awaiting:
            auto_detected_links = extract_telegram_links(event.raw_text or '')

            if auto_detected_links:
                # لا حسابات متصلة → رسالة واضحة (كانت تجاهلاً صامتاً تاماً!)
                if not user_clients:
                    await event.respond(
                        "❌ **لا توجد حسابات متصلة!**\n\n"
                        f"📡 تم اكتشاف {len(auto_detected_links)} رابط لكن لا يوجد حساب ينضم بها\n"
                        "👥 أضف حساباً أولاً ثم أعد إرسال الروابط وسينضم لها فوراً",
                        buttons=[[Button.inline("👥 الحسابات", b"accounts")]]
                    )
                    return

                # عملية انضمام جارية → الطابور (💾 محفوظ في قاعدة البيانات الآن)
                if is_joining_active:
                    join_queue.extend(auto_detected_links)
                    save_join_queue()
                    await event.respond(
                        f"📋 **تم إضافة {len(auto_detected_links)} رابط للطابور**\n\n"
                        f"⏳ عملية انضمام جارية - سيتم الانضمام تلقائياً بعد انتهاء الدفعة الحالية\n"
                        f"📋 إجمالي الطابور: {len(join_queue)} رابط\n"
                        "💾 الطابور محفوظ - لن يضيع حتى لو تحدّث البوت"
                    )
                    return

                # انضمام فوري
                progress_msg = await event.respond(
                    f"🚀 **انضمام تلقائي**\n\n"
                    f"📡 تم اكتشاف {len(auto_detected_links)} رابط\n"
                    f"👥 حسابات: {len(user_clients)}\n"
                    f"⏱ الفاصل الزمني: {get_setting('join_interval', '30')}ث\n\n"
                    f"⏳ جاري المعالجة..."
                )
                async def update_progress2(text):
                    try:
                        await progress_msg.edit(text)
                    except:
                        pass

                success, failed, skipped, result_msg = await auto_join_links(auto_detected_links, progress_callback=update_progress2)
                try:
                    await progress_msg.edit(result_msg, buttons=get_main_menu())
                except:
                    await event.respond(result_msg, buttons=get_main_menu())
                return
            else:
                # 🛠 v4.4: النص يحتوي ما يشبه روابط لكن لم يُتعرف على شيء - تفسير + حل
                low_text = (event.raw_text or '').lower()
                if 't.me' in low_text or 'telegram.me' in low_text:
                    await event.respond(
                        "⚠️ **رسالتك تحتوي ما يشبه روابط تيليجرام لكن لم أتعرّف على روابط صالحة**\n\n"
                        "💡 السبب غالباً: أحرف خفية ملتصقة بالروابط (نسختها من إعلان مشفر)\n"
                        "أو أن الرابط ناقص - تأكد من إرسال الرابط كاملاً\n\n"
                        "✅ الصيغ المقبولة:\n"
                        "• https://t.me/username\n"
                        "• https://t.me/+AbCdEf (رابط خاص)\n"
                        "• https://t.me/joinchat/AbCdEf\n"
                        "• @username (كل رابط في سطر منفصل)"
                    )
                    return

        if get_setting('awaiting_del_msg') == 'true':
            set_setting('awaiting_del_msg', '')
            try:
                msg_id = int(event.raw_text.strip())
                uid = get_current_user()
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                c.execute('DELETE FROM messages WHERE id=? AND owner_id=?', (msg_id, uid))
                conn.commit()
                conn.close()
                await event.respond("✅ تم الحذف", buttons=get_main_menu())
            except:
                await event.respond("❌ رقم غير صالح", buttons=get_main_menu())
            return

        if get_setting('awaiting_del_acc') == 'true':
            set_setting('awaiting_del_acc', '')
            try:
                acc_id = int(event.raw_text.strip())
                uid = get_current_user()
                # تحقق من أن الحساب يخص المستخدم الحالي
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                c.execute('SELECT 1 FROM accounts WHERE id=? AND owner_id=?', (acc_id, uid))
                if not c.fetchone():
                    conn.close()
                    await event.respond("❌ الحساب غير موجود أو لا يخصك", buttons=get_main_menu())
                    return
                conn.close()
                if acc_id in user_clients:
                    await user_clients[acc_id].disconnect()
                    del user_clients[acc_id]
                if acc_id in user_clients_owner:
                    del user_clients_owner[acc_id]
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                c.execute('DELETE FROM accounts WHERE id=? AND owner_id=?', (acc_id, uid))
                conn.commit()
                conn.close()
                vault_mark_dirty()
                await event.respond("✅ تم الحذف", buttons=get_main_menu())
            except:
                await event.respond("❌ رقم غير صالح", buttons=get_main_menu())
            return

    await bot.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())
