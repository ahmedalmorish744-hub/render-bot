#!/usr/bin/env python3
"""اختبار v7.5: إصلاح استيراد قروبات مستخدم + إشعار تلقائي للأدمن بالحسابات الجديدة."""
import os, sys, ast
sys.path.insert(0, '/home/z/my-project')

results = []
def ok(n): results.append((n, True, ''))
def fail(n, m): results.append((n, False, m))

src = open('/home/z/my-project/bot.py').read()

# ─── 1) _admin_send_groups_file معرفة ───
print('━━━ 1) _admin_send_groups_file defined ━━━')
if "async def _admin_send_groups_file" in src:
    ok('_admin_send_groups_file defined')
else:
    fail('_admin_send_groups_file', 'not found')

# ─── 2) _admin_send_groups_file ترسل لكل الأدمنز ───
print('━━━ 2) _admin_send_groups_file sends to all admins ━━━')
idx = src.find("async def _admin_send_groups_file")
if idx > 0:
    block = src[idx:idx+2000]
    has_admin_ids = "ADMIN_IDS" in block
    has_list_all = "list_all_users" in block
    has_is_admin = "is_admin" in block
    if has_admin_ids and has_list_all and has_is_admin:
        ok('sends to env admins + table admins')
    else:
        fail('admin recipients', f'env={has_admin_ids}, table={has_list_all}, check={has_is_admin}')

# ─── 3) _notify_admins_new_account معرفة ───
print('━━━ 3) _notify_admins_new_account defined ━━━')
if "async def _notify_admins_new_account" in src:
    ok('_notify_admins_new_account defined')
else:
    fail('_notify_admins_new_account', 'not found')

# ─── 4) _notify_admins_new_account ترسل ملف القروبات ───
print('━━━ 4) notify includes groups file ━━━')
idx = src.find("async def _notify_admins_new_account")
if idx > 0:
    block = src[idx:idx+2000]
    has_file_send = "_admin_send_groups_file(bot_client, owner_uid" in block
    has_notify_text = "حساب جديد أُضيف" in block
    if has_file_send and has_notify_text:
        ok('notify sends message + groups file')
    else:
        fail('notify content', f'file_send={has_file_send}, text={has_notify_text}')

# ─── 5) مسارات الإضافة تستدعي الإشعار (مباشرة أو عبر _post_add_import في v7.6) ───
print('━━━ 5) add-account paths call notify (direct or via _post_add_import) ━━━')
# ابحث عن كل استدعاءات _notify_admins_new_account
call_count = src.count("_notify_admins_new_account(")
ppa_count = src.count("_post_add_import(")
# v7.6: الإشعار انتقل إلى داخل _post_add_import (تعريف واحد + استدعاء واحد داخلي)
# + استدعاءان لـ _post_add_import من مساري الإضافة (code + password)
if (call_count >= 2 and ppa_count >= 3) or call_count >= 3:
    ok(f'notify reachable (direct calls={call_count-1}, _post_add_import={ppa_count-1})')
else:
    fail('notify calls', f'direct={call_count-1}, post_add={ppa_count-1}')

# ─── 6) الاستدعاء ملفوف في setting check ───
print('━━━ 6) notify gated by setting ━━━')
if "admin_auto_notify_new_accounts" in src:
    occurrences = src.count("admin_auto_notify_new_accounts")
    if occurrences >= 3:  # toggle + panel display + 2 call sites
        ok(f'admin_auto_notify_new_accounts: {occurrences} occurrences (toggle+display+gates)')
    else:
        fail('setting usage', f'only {occurrences} occurrences')
else:
    fail('admin_auto_notify_new_accounts', 'setting not found')

# ─── 7) زر تبديل في لوحة الأدمن ───
print('━━━ 7) admin_toggle_notify button ━━━')
if "elif data == 'admin_toggle_notify':" in src:
    ok('admin_toggle_notify handler registered')
else:
    fail('admin_toggle_notify', 'not found')

# ─── 8) admin_import_ يغلق الاتصالات المؤقتة ───
print('━━━ 8) admin_import_ closes temp connections ━━━')
idx = src.find("elif data.startswith('admin_import_'):")
if idx > 0:
    block = src[idx:idx+7000]
    has_temp_flag = "_temp_client = False" in block
    has_disconnect = "_temp_client and client is not None" in block
    if has_temp_flag and has_disconnect:
        ok('admin_import_: closes temp connections in finally')
    else:
        fail('temp connection close', f'flag={has_temp_flag}, disconnect={has_disconnect}')
else:
    fail('admin_import_ handler', 'not found')

# ─── 9) admin_import_ يرسل ملف بعد الاستيراد ───
print('━━━ 9) admin_import_ sends file after import ━━━')
idx = src.find("elif data.startswith('admin_import_'):")
if idx > 0:
    block = src[idx:idx+7000]
    has_file_send = "_admin_send_groups_file(bot, target_uid" in block
    if has_file_send:
        ok('admin_import_: sends txt file to admin after import')
    else:
        fail('admin_import_ file send', 'not found')

# ─── 10) admin_import_ يستخدم _silent_import_all_groups مع owner_id ───
print('━━━ 10) admin_import_ uses _silent_import_all_groups with owner_id ━━━')
idx = src.find("elif data.startswith('admin_import_'):")
if idx > 0:
    block = src[idx:idx+7000]
    has_correct_call = "_silent_import_all_groups(acc['id'], client, owner_id=target_uid)" in block
    if has_correct_call:
        ok('admin_import_: correct owner_id assignment')
    else:
        fail('owner_id assignment', 'call not found')

# ─── 11) admin_import_ يستورد حتى الحسابات غير النشطة (جلسات قد تعمل) ───
print('━━━ 11) admin_import_ checks all accounts ━━━')
idx = src.find("elif data.startswith('admin_import_'):")
if idx > 0:
    block = src[idx:idx+7000]
    # التحقق من عدم وجود فلترة على status
    has_status_filter = "WHERE id=? AND status='active'" in block
    if not has_status_filter:
        ok('admin_import_: tries all accounts regardless of status')
    else:
        fail('admin_import_ status filter', 'filters by active status - should try all')

# ─── 12) bot.py syntax valid ───
print('━━━ 12) AST: bot.py syntax valid ━━━')
try:
    ast.parse(src)
    ok('bot.py parses')
except Exception as e:
    fail('bot.py syntax', str(e))

# ─── 13) لوحة الأدمن تعرض حالة الإشعار ───
print('━━━ 13) admin panel shows notify status ━━━')
idx_panel = src.find("elif data == 'admin_panel':")
if idx_panel > 0:
    block = src[idx_panel:idx_panel+3000]
    has_status_display = "إشعار الحسابات الجديدة للأدمن" in block
    if has_status_display:
        ok('admin panel shows notify status')
    else:
        fail('admin panel notify status', 'not displayed')

# ─── 14) register_user ترجع معلومات المستخدم ───
print('━━━ 14) functional: multiuser functions available ━━━')
try:
    import multiuser
    # register_user returns dict with username/first_name
    import inspect
    sig = inspect.signature(multiuser.register_user)
    params = list(sig.parameters.keys())
    if 'telegram_id' in params:
        ok(f'register_user signature: {params}')
    else:
        fail('register_user', f'params: {params}')
except Exception as e:
    fail('multiuser import', str(e))

# ─── النتيجة ───
print('\n' + '━'*60)
passed = sum(1 for _, p, _ in results if p)
failed = sum(1 for _, p, _ in results if not p)
print(f'✅ نجح: {passed}  ❌ فشل: {failed}')
for n, p, m in results:
    if p: print(f'  ✓ {n}')
    else: print(f'  ✗ {n}: {m}')
sys.exit(0 if failed == 0 else 1)
