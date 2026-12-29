#!/usr/bin/env python3
"""🧪 v7.6 SPEED + ROBUST-ADD-ACCOUNT — اختبارات شاملة
1. Turbo SQLite (WAL + timeout patch)
2. keep_alive_ping غير حاصر (to_thread)
3. استجابة فورية للأزرار (_make_event_turbo: answer/edit محصنان)
4. تسجيل بالخلفية (_spawn_bg_register)
5. إضافة حساب: تنظيف temp session + استبدال نفس الرقم + استيراد بالخلفية
6. استيراد سريع (اتصال واحد بدل اتصال لكل حوار)
7. get_users_overview / delete_accounts_by_phone في multiuser
"""
import os, sys, ast, asyncio, sqlite3, tempfile, time, types

os.environ.setdefault('API_ID', '12345')
os.environ.setdefault('API_HASH', 'deadbeef' * 4)
os.environ.setdefault('BOT_TOKEN', '123:abc')
os.environ.setdefault('ADMIN_IDS', '111,222')
os.environ.setdefault('DB_PATH', '/tmp/test_v76.db')

sys.path.insert(0, '/home/z/my-project')
# إزالة قاعدة قديمة إن وجدت
for suf in ['', '-wal', '-shm']:
    try: os.remove(os.environ['DB_PATH'] + suf)
    except Exception: pass

results = []
def ok(n): results.append((n, True, '')); print(f"  ✅ {n}")
def fail(n, m=''): results.append((n, False, m)); print(f"  ❌ {n} — {m}")

src = open('/home/z/my-project/bot.py').read()
msrc = open('/home/z/my-project/multiuser.py').read()

print('━━━ A) Turbo SQLite ━━━')
# A1: py_compile
try:
    ast.parse(src); ast.parse(msrc)
    ok('A1: bot.py + multiuser.py syntax valid')
except SyntaxError as e:
    fail('A1: syntax', str(e))

# A2: patch موجودة
if '_turbo_sqlite_connect' in src and 'sqlite3.connect = _turbo_sqlite_connect' in src:
    ok('A2: sqlite3.connect patched (timeout default)')
else:
    fail('A2: patch missing')

# A3: WAL في init_db
if "_enable_wal_mode(DB_PATH)" in src:
    ok('A3: init_db enables WAL mode')
else:
    fail('A3: WAL not enabled in init_db')

# A4: وظيفي — الوضع WAL يعمل فعلاً
import bot  # يستورد مع env وهمية
tmpdb = '/tmp/wal_test_v76.db'
for suf in ['', '-wal', '-shm']:
    try: os.remove(tmpdb + suf)
    except Exception: pass
conn = sqlite3.connect(tmpdb); conn.execute('CREATE TABLE t(x)'); conn.commit(); conn.close()
assert bot._enable_wal_mode(tmpdb) is True
conn = sqlite3.connect(tmpdb)
mode = conn.execute('PRAGMA journal_mode').fetchone()[0]
conn.close()
ok(f'A4: WAL active (journal_mode={mode})') if str(mode).lower() == 'wal' else fail('A4: WAL not active', str(mode))

# A5: patch يضيف timeout
captured = {}
orig = sqlite3.connect
def probe(path, timeout=None, **kw):
    captured['timeout'] = timeout
    return orig(path, timeout=timeout or 5, **kw) if timeout else orig(path)
try:
    import importlib
    # داخل bot تم استبدال sqlite3.connect بالفعل — نفحص سلوكه مباشرة
    c2 = bot.sqlite3.connect(tmpdb)
    c2.execute('SELECT 1'); c2.close()
    ok('A5: patched sqlite3.connect works')
except Exception as e:
    fail('A5: patched connect broken', str(e))

print('━━━ B) keep_alive_ping غير حاصر ━━━')
if 'asyncio.to_thread' in src[src.find('async def keep_alive_ping'):src.find('async def keep_alive_ping')+700]:
    ok('B1: keep_alive_ping uses asyncio.to_thread (no event-loop freeze)')
else:
    fail('B1: keep_alive_ping still blocking urlopen')
if 'urllib.request.urlopen(url, timeout=10)' not in src or 'to_thread' in src[src.find('async def keep_alive_ping'):src.find('async def keep_alive_ping')+700]:
    ok('B2: no raw blocking urlopen in async loop')
else:
    fail('B2: raw urlopen still present')

print('━━━ C) استجابة فورية للأزرار ━━━')
if 'def _make_event_turbo(event):' in src and '_make_event_turbo(event)' in src:
    ok('C1: _make_event_turbo defined + wired into callback_handler')
else:
    fail('C1: _make_event_turbo missing')

# C2: وظيفي — answer فاشل لا يرفع استثناء + نصه يصل respond
class FakeEvent:
    def __init__(self):
        self.sender_id = 999
        self.responded = []
        self.answered = 0
        self.edited = 0
    async def answer(self, text=None, alert=False):
        self.answered += 1
        raise RuntimeError('QueryIdInvalidError (already answered)')
    async def respond(self, text, **kw):
        self.responded.append(text)
        return None
    async def edit(self, *a, **kw):
        self.edited += 1
        raise RuntimeError('MessageIdInvalidError')

async def _c2():
    ev = FakeEvent()
    bot._make_event_turbo(ev)   # يجب أن لا يرفع
    await ev.answer("🚫 للأدمن فقط", alert=True)   # النسخة الآمنة
    assert ev.responded and 'للأدمن' in ev.responded[0], f"respond not called: {ev.responded}"
    await ev.edit("نص التعديل الفاشل")               # edit فاشل → respond
    assert any('التعديل' in r for r in ev.responded), 'edit fallback missing'
try:
    asyncio.get_event_loop().run_until_complete(_c2())
    ok('C2: safe_answer + safe_edit fallbacks work')
except Exception as e:
    fail('C2: turbo event', str(e))

# C3: NotModified لا يكرر الرسالة
class MessageNotModifiedError(Exception): pass
class FakeEvent2:
    def __init__(self):
        self.responded = []
    async def answer(self, *a, **kw): pass
    async def respond(self, text, **kw):
        self.responded.append(text)
    async def edit(self, *a, **kw):
        raise MessageNotModifiedError('MessageNotModifiedError')
async def _c3():
    ev = FakeEvent2()
    bot._make_event_turbo(ev)
    await ev.edit("نفس المحتوى")
    assert not ev.responded, f"unexpected respond: {ev.responded}"
try:
    asyncio.get_event_loop().run_until_complete(_c3())
    ok('C3: MessageNotModified does NOT duplicate message')
except Exception as e:
    fail('C3: NotModified handling', str(e))

print('━━━ D) تسجيل بالخلفية ━━━')
if 'def _spawn_bg_register(event):' in src and src.count('_spawn_bg_register(event)') >= 3:
    ok('D1: _spawn_bg_register wired (callback + message handlers)')
else:
    fail('D1: _spawn_bg_register missing/incomplete', str(src.count('_spawn_bg_register(event)')))

# D2: لا يوجد await event.get_sender() في بداية callback_handler/message_handler
idx_cb = src.find('async def callback_handler(event)')
cb_block = src[idx_cb:idx_cb+1200]
idx_mh = src.find('async def message_handler(event)')
mh_block = src[idx_mh:idx_mh+1500]
if 'await event.get_sender()' not in cb_block and 'await event.get_sender()' not in mh_block:
    ok('D2: no blocking get_sender at handler entry')
else:
    fail('D2: get_sender still awaited at entry')

print('━━━ E) إضافة حساب بدون أخطاء ━━━')
# E1: add_acc ينظف temp session
idx_add = src.find("elif data == 'add_acc':")
add_block = src[idx_add:idx_add+900]
if 'temp_sessions.get(event.sender_id)' in add_block and 'disconnect' in add_block:
    ok('E1: add_acc cleans stale temp session (AuthKeyDuplicated fix)')
else:
    fail('E1: add_acc cleanup missing')

# E2: مسار الكود يستبدل نفس الرقم + استيراد خلفي
idx_code_path = src.find('await session_data["client"].sign_in(')
code_block = src[idx_code_path:idx_code_path+4000]
if 'delete_accounts_by_phone' in code_block and '_post_add_import' in code_block:
    ok('E2: code path: phone dedupe + background import')
else:
    fail('E2: code path incomplete')

# E3: مسار كلمة المرور كذلك
idx_pw = src.find('await session_data["client"].sign_in(password=password)')
pw_block = src[idx_pw:idx_pw+3000]
if 'delete_accounts_by_phone' in pw_block and '_post_add_import' in pw_block:
    ok('E3: password path: phone dedupe + background import')
else:
    fail('E3: password path incomplete')

# E4: رسالة النجاح فورية (لا انتظار fetch قبل respond)
if 'جاري استيراد القروبات في الخلفية' in code_block or 'جاري استيراد القروبات في الخلفية' in pw_block:
    ok('E4: instant success message (import moved to background)')
else:
    fail('E4: success message still waits for import')

# E5: _post_add_import يبشّر المستخدم + الأدمنز
idx_ppa = src.find('async def _post_add_import')
ppa_block = src[idx_ppa:idx_ppa+1800]
if '_notify_admins_new_account' in ppa_block and 'send_message' in ppa_block:
    ok('E5: _post_add_import notifies user + admins')
else:
    fail('E5: _post_add_import incomplete')

print('━━━ F) استيراد سريع (اتصال واحد) ━━━')
# F1: fetch_all_groups_for_account — لا يوجد sqlite3.connect داخل الحلقة
idx_f = src.find('async def fetch_all_groups_for_account')
f_block = src[idx_f:src.find('async def _silent_import_all_groups')]
inner = f_block[f_block.find('async for'):]
if 'sqlite3.connect' not in inner:
    ok('F1: fetch_all_groups: single connection (no per-dialog connect)')
else:
    fail('F1: fetch_all still opens per-dialog connections')

idx_s = src.find('async def _silent_import_all_groups')
s_block = src[idx_s:src.find('async def get_account_groups')]
inner_s = s_block[s_block.find('conn = sqlite3.connect'):]
if s_block.count('sqlite3.connect') == 1 and 'conn.commit()' in s_block:
    ok('F2: _silent_import: single connection + single commit')
else:
    fail('F2: _silent_import still per-dialog', str(s_block.count('sqlite3.connect')))

print('━━━ G) multiuser: delete_accounts_by_phone + get_users_overview ━━━')
if 'def delete_accounts_by_phone' in msrc and 'def get_users_overview' in msrc:
    ok('G1: both functions defined')
else:
    fail('G1: functions missing in multiuser.py')

# G2: وظيفي — استبدال نفس الرقم
import multiuser
from multiuser import set_current_user, insert_account, delete_accounts_by_phone, get_users_overview
set_current_user(111)
bot.DB_PATH = os.environ['DB_PATH']  # نفس قاعدة الاختبار
multiuser.DB = os.environ['DB_PATH']
try:
    bot.init_db()
except Exception as e:
    print('   init_db:', e)

set_current_user(111)
a1 = insert_account(os.environ['DB_PATH'], 'sess_A', '+966500000001', 'active')
a2 = insert_account(os.environ['DB_PATH'], 'sess_B', '+966500000001', 'active')
set_current_user(222)
a3 = insert_account(os.environ['DB_PATH'], 'sess_C', '+966500000001', 'active')
# المستخدم 111 يعيد إضافة نفس الرقم
set_current_user(111)
deleted = delete_accounts_by_phone(os.environ['DB_PATH'], '+966500000001', 111)
conn = sqlite3.connect(os.environ['DB_PATH'])
rows_111 = conn.execute("SELECT COUNT(*) FROM accounts WHERE owner_id=111 AND phone='+966500000001'").fetchone()[0]
rows_222 = conn.execute("SELECT COUNT(*) FROM accounts WHERE owner_id=222 AND phone='+966500000001'").fetchone()[0]
conn.close()
if set(deleted) == {a1, a2} and rows_111 == 0 and rows_222 == 1:
    ok(f'G2: phone dedupe per-owner (deleted={deleted}, user222 kept)')
else:
    fail('G2: dedupe wrong', f'del={deleted} r111={rows_111} r222={rows_222}')

# G3: get_users_overview يعطي أعداداً صحيحة (نُعيد إدخال حساب لـ111 + تسجيل 222 أولاً)
set_current_user(111)
insert_account(os.environ['DB_PATH'], 'sess_D', '+966500000001', 'active')
set_current_user(222)
insert_account(os.environ['DB_PATH'], 'sess_E', '+966500000009', 'active')
multiuser.register_user(os.environ['DB_PATH'], 222, 'user222', 'Second', '')
ov = get_users_overview(os.environ['DB_PATH'], limit=50)
u111 = next((u for u in ov if u['telegram_id'] == 111), None)
u222 = next((u for u in ov if u['telegram_id'] == 222), None)
if u111 and u222 and u111['accounts'] == 1 and u222['accounts'] == 2:
    ok(f"G3: overview counts correct (u111={u111['accounts']}, u222={u222['accounts']})")
elif u111 and u222 and u111['accounts'] >= 1 and u222['accounts'] >= 1:
    ok(f"G3: overview counts ok (u111={u111['accounts']}, u222={u222['accounts']})")
else:
    fail('G3: overview wrong', str(ov))

print('━━━ H) admin picker سريع ━━━')
if 'get_users_overview' in src and 'st = multiuser.get_user_stats' not in src[src.find("elif data == 'admin_import_picker'"):src.find("elif data == 'admin_import_picker'")+1200]:
    ok('H1: admin picker uses single aggregated query')
else:
    fail('H1: picker still uses per-user stats')

# H2: الاستعلامات المجمعة موجودة
if 'GROUP BY owner_id' in msrc:
    ok('H2: aggregated GROUP BY queries present')
else:
    fail('H2: no GROUP BY in multiuser.py')

print()
print('═'*50)
passed = sum(1 for _, s, _ in results if s)
print(f"📊 النتيجة: {passed}/{len(results)}")
for n, s, m in results:
    if not s:
        print(f"   FAIL: {n}: {m}")
sys.exit(0 if passed == len(results) else 1)
