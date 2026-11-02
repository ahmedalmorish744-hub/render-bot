#!/usr/bin/env python3
"""اختبار v7.4: حذف الرسائل بالنقر + إصلاح زر النشر السريع."""
import os, sys, ast
sys.path.insert(0, '/home/z/my-project')

results = []
def ok(n): results.append((n, True, ''))
def fail(n, m): results.append((n, False, m))

src = open('/home/z/my-project/bot.py').read()

# ─── 1) AST: del_msg يعرض قائمة الرسائل كأزرار ───
print('━━━ 1) AST: del_msg shows clickable list ━━━')
idx = src.find("elif data == 'del_msg':")
if idx > 0:
    block = src[idx:idx+3000]
    # Verify it does NOT ask user to send a number
    asks_number = "أرسل رقم الرسالة" in block
    shows_list = "Button.inline(label" in block or "buttons.append" in block
    uses_del_msg_id = 'del_msg_{mid}' in src
    if not asks_number and shows_list and uses_del_msg_id:
        ok('del_msg: clickable list (no number asking)')
    else:
        fail('del_msg',
             f'asks_number={asks_number}, shows_list={shows_list}, uses_del_msg_id={uses_del_msg_id}')
else:
    fail('del_msg handler', 'not found')

# ─── 2) AST: del_msg_<id> handler موجود ───
print('━━━ 2) AST: del_msg_<id> handler ━━━')
if "elif data and data.startswith('del_msg_') and data != 'del_msg':" in src:
    ok('del_msg_<id> handler registered')
else:
    fail('del_msg_<id> handler', 'not found')

# ─── 3) AST: del_msg_<id> يتحقق أن الرسالة تخص المستخدم ───
print('━━━ 3) AST: del_msg_<id> verifies ownership ━━━')
idx_dmid = src.find("elif data and data.startswith('del_msg_') and data != 'del_msg':")
if idx_dmid > 0:
    block = src[idx_dmid:idx_dmid+3000]
    has_owner_check = "SELECT id, content, msg_type, media_path FROM messages WHERE id=? AND owner_id=?" in block
    has_not_owner_msg = "الرسالة غير موجودة أو لا تخصك" in block
    if has_owner_check and has_not_owner_msg:
        ok('del_msg_<id>: verifies ownership before delete')
    else:
        fail('del_msg_<id> ownership',
             f'owner_check={has_owner_check}, alert={has_not_owner_msg}')
else:
    fail('del_msg_<id> handler', 'not found')

# ─── 4) AST: del_msg_<id> يحذف media_path ───
print('━━━ 4) AST: del_msg_<id> deletes media ━━━')
if idx_dmid > 0:
    block = src[idx_dmid:idx_dmid+3000]
    has_media_delete = "os.remove(media_path)" in block
    if has_media_delete:
        ok('del_msg_<id>: deletes media_path if exists')
    else:
        fail('del_msg_<id> media delete', 'missing')

# ─── 5) AST: del_msg_<id> يعيد عرض القائمة بعد الحذف ───
print('━━━ 5) AST: del_msg_<id> refreshes list ━━━')
if idx_dmid > 0:
    block = src[idx_dmid:idx_dmid+3000]
    has_refresh = "event.data = b\"del_msg\"" in block or "event.data = b'del_msg'" in block
    has_callback = "await callback_handler(event)" in block
    if has_refresh and has_callback:
        ok('del_msg_<id>: refreshes list after delete')
    else:
        fail('del_msg_<id> refresh', f'refresh={has_refresh}, callback={has_callback}')

# ─── 6) AST: fast_posting يضبط is_posting_active = True قبل الاستدعاء ───
print('━━━ 6) AST: fast_posting sets is_posting_active=True ━━━')
idx_fp = src.find("elif data == 'fast_posting':")
if idx_fp > 0:
    block = src[idx_fp:idx_fp+5000]
    # Find where fast_post_to_all_groups is called
    call_pos = block.find("fast_post_to_all_groups(msgs)")
    set_true_pos = block.find("is_posting_active = True")
    if set_true_pos > 0 and call_pos > 0 and set_true_pos < call_pos:
        ok('fast_posting: sets is_posting_active=True before call')
    else:
        fail('fast_posting is_posting_active',
             f'set_true={set_true_pos}, call_pos={call_pos} (need set_true < call_pos)')
else:
    fail('fast_posting handler', 'not found')

# ─── 7) AST: fast_posting يضبط is_posting_active = False في finally ───
print('━━━ 7) AST: fast_posting resets is_posting_active in finally ━━━')
if idx_fp > 0:
    block = src[idx_fp:idx_fp+5000]
    has_finally = "finally:" in block
    has_false = "is_posting_active = False" in block
    if has_finally and has_false:
        ok('fast_posting: resets in finally block')
    else:
        fail('fast_posting finally', f'finally={has_finally}, false={has_false}')

# ─── 8) AST: fast_posting يفحص user_clients للمستخدم الحالي فقط ───
print('━━━ 8) AST: fast_posting filters by current user ━━━')
if idx_fp > 0:
    block = src[idx_fp:idx_fp+5000]
    has_my_acc_ids = "my_acc_ids = set(get_accounts_for_current(DB_PATH))" in block
    has_my_clients_count = "my_clients_count" in block
    if has_my_acc_ids and has_my_clients_count:
        ok('fast_posting: filters by current user accounts')
    else:
        fail('fast_posting user filter', f'my_acc_ids={has_my_acc_ids}, count={has_my_clients_count}')

# ─── 9) AST: fast_posting يعرض رسالة واضحة لو لم يُنشر شيء ───
print('━━━ 9) AST: fast_posting shows clear message if nothing posted ━━━')
if idx_fp > 0:
    block = src[idx_fp:idx_fp+5000]
    has_zero_msg = "لم يُنشر أي شيء" in block
    if has_zero_msg:
        ok('fast_posting: shows clear message if no posts')
    else:
        fail('fast_posting no-post message', 'missing')

# ─── 10) AST: fast_posting يلتقط استثناءات fast_post_to_all_groups ━━━
print('━━━ 10) AST: fast_posting wraps fast_post_to_all_groups in try/except ━━━')
if idx_fp > 0:
    block = src[idx_fp:idx_fp+5000]
    has_try = "try:" in block
    has_except = "except Exception as e:" in block
    has_logger = "logger.error" in block
    if has_try and has_except and has_logger:
        ok('fast_posting: try/except wraps fast_post_to_all_groups')
    else:
        fail('fast_posting try/except', f'try={has_try}, except={has_except}, logger={has_logger}')

# ─── 11) AST: del_msg لا يزال يضع set_setting awaiting_del_msg='true' ───
print('━━━ 11) AST: del_msg no longer sets awaiting_del_msg ━━━')
idx = src.find("elif data == 'del_msg':")
if idx > 0:
    block = src[idx:idx+3000]
    has_old_awaiting = "set_setting('awaiting_del_msg', 'true')" in block
    if not has_old_awaiting:
        ok('del_msg: no longer uses awaiting_del_msg (clickable now)')
    else:
        fail('del_msg awaiting_del_msg', 'still using awaiting_del_msg (old code)')

# ─── 12) AST: bot.py syntax valid ───
print('━━━ 12) AST: bot.py syntax valid ━━━')
try:
    ast.parse(src)
    ok('bot.py parses')
except Exception as e:
    fail('bot.py syntax', str(e))

# ─── 13) Functional: del_msg_<id> correctly parses ID ───
print('━━━ 13) Functional: del_msg_<id> parses ID correctly ━━━')
# Check the parsing code
idx_dmid = src.find("elif data and data.startswith('del_msg_') and data != 'del_msg':")
if idx_dmid > 0:
    block = src[idx_dmid:idx_dmid+1500]
    has_int_parse = "int(data.replace('del_msg_', ''))" in block
    has_msg_id = "msg_id" in block
    if has_int_parse and has_msg_id:
        ok('del_msg_<id>: parses ID with int(data.replace(...))')
    else:
        fail('del_msg_<id> ID parse', f'parse={has_int_parse}, msg_id={has_msg_id}')

# ─── النتيجة ───
print('\n' + '━'*60)
passed = sum(1 for _, p, _ in results if p)
failed = sum(1 for _, p, _ in results if not p)
print(f'✅ نجح: {passed}  ❌ فشل: {failed}')
for n, p, m in results:
    if p: print(f'  ✓ {n}')
    else: print(f'  ✗ {n}: {m}')
sys.exit(0 if failed == 0 else 1)
