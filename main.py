import json
import os
import threading
import time
from flask import Flask
import telebot

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
if not BOT_TOKEN:
  print("ERROR: BOT_TOKEN environment variable is missing!")

bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None)
app = Flask(__name__)

# ခွင့်ပြုထားတဲ့ Owner User ID များ
OWNER_IDS = [7739378364, 7381085230, 8706190325, 6983620307]

GROUPS_FILE = "groups.json"
USERS_FILE = "users.json"
BROADCAST_DELAY = 1.5
TROLL_DELAY = 0.6
groups_lock = threading.Lock()
users_lock = threading.Lock()


def load_groups():
  if not os.path.exists(GROUPS_FILE):
    return set()
  try:
    with open(GROUPS_FILE, "r", encoding="utf-8") as f:
      data = json.load(f)
      return set(int(x) for x in data)
  except Exception:
    return set()


def save_groups(groups_set):
  try:
    with open(GROUPS_FILE, "w", encoding="utf-8") as f:
      json.dump(sorted(list(groups_set)), f, indent=2)
  except Exception:
    pass


def load_users():
  if not os.path.exists(USERS_FILE):
    return set()
  try:
    with open(USERS_FILE, "r", encoding="utf-8") as f:
      data = json.load(f)
      return set(int(x) for x in data)
  except Exception:
    return set()


def save_users(users_set):
  try:
    with open(USERS_FILE, "w", encoding="utf-8") as f:
      json.dump(sorted(list(users_set)), f, indent=2)
  except Exception:
    pass


known_groups = load_groups()
known_start_users = load_users()


def track_group(chat_id, remove=False):
  if chat_id is None:
    return
  with groups_lock:
    if remove:
      if chat_id in known_groups:
        known_groups.discard(chat_id)
        save_groups(known_groups)
    else:
      if chat_id not in known_groups:
        known_groups.add(chat_id)
        save_groups(known_groups)


def track_start_user(user_id):
  if user_id is None:
    return
  try:
    uid = int(user_id)
  except Exception:
    return
  with users_lock:
    if uid not in known_start_users:
      known_start_users.add(uid)
      save_users(known_start_users)


def get_tracked_groups():
  with groups_lock:
    return list(known_groups)


def get_tracked_start_users():
  with users_lock:
    return list(known_start_users)


TROLL_MESSAGES = [
    "ကျက်ထားတာတွေအကုန်ချရေးပြစ်",
    "သွေးရူးသွေးတမ်းနဲ့ဘာတွေ ပွတ်ချိတ် ကိုက်နေတာလဲ",
    "အရမ်းနှေးနေတယ်မင်းလက်",
    "ဂုတ်ချိုးလိုးပစ်မယ်",
    "အောက်ဆွဲခွေးသာသာကောင်က",
    "ဖာသည်မသား",
    "ရည်ရွယ်ချက်ရှိရှိမင်းအမေကိုချစ်တယ်",
    "မလိမ်ဘူး မင်းတကယ်ရုပ်ဆိုးတယ်",
    "အသုံးမကျတဲ့ကောင်",
    "ပါရမီပါမလာဘူးလား မြန်မြန်ရေးစမ်း",
    "မသနားဘူးအဲ့တိုင်းရုန်းနေ",
    "ရိုက်ဖားရေ ဘယ်လိုရုန်းမလဲကြည့်နေတယ်",
    "ငါ့ကိုဖားလိုက်ရင် အလျှော့ပေးမယ်",
    "မင်းအမေငါလိုး",
    "ဂမိုင်းဂဒိုက်နဲ့ မှိုင်းမိသွားပီလား ဒါကြောင့်မင်းအမေကိုငါလိုးတယ်",
    "ဖာသည်မသားလို့ခေါ်ရင်ထူးပစ်",
    "မအေလိုးတပည့်သေပြီလား",
    "ချဉ်ဖက်ရေ ဒီထက်စောက်သုံးကျအောင်ရေးပါဟ",
    "အလင်းထက်မြန်တဲ့လက်ဆိုတာ ဒါကွ ဒါ",
    "ငါလိုးမရိုက်ဖားအမြဲတမ်းခံဘက်ကြီးဘဲမင်းက",
    "မင်းအမေငါလိုး၅၀၀ဖိုး",
    "ငါတို့လို ဖြစ်ချင် မိုးခြိမ်းပြရုံနဲ့မရဘူး မိုးကြိုးပါပစ်ချနိုင်မှရမယ်",
    "မလိမ့်တပတ်မလုပ်နဲ့မင်းကငါငေါက်လဲခံရမှာ",
    "ခြေကလိန်မ မင်းခြေထောက်တွေရိုက်ချိုးပေးရမလား",
    "မင်းငါ့လောက်မမြန်လို့စိတ်ညစ်နေတာလား",
    "မင်းအမေကိုဘယ်လိပ်မျိုးနဲ့စေ့လိုးသွားတာလည်း",
    "ငါအသိအမှတ်ပြုတာခံရဖို့မင်းစာအဲ့လောက်ကုန်းရေးပြနေတာလား",
    "ငါ everything လိုးမသားလေး forever လိုးပဲမင်းကို",
    "လက်မြောက်ပြီလားငါလိုးမသား",
    "မင်းတန်ဖိုးထားသမျှ အရာရာတိုင်းကငါ့အတွက်အမှိုက်တောင်မဖြစ်တ",
    "မင်းတစ်သက်လုံး ရုန်းကန်သမျှက ငါ့ရဲ့one-second ပျင်းရိမှုစာစ",
    "အခုမှဘာလို့စောက်အပိုးကျိုးပြနေတာလဲ",
    "ရာဇဝင်ထဲကဘောမကတော့ကွာ",
    "မင်းအမေစောက်ချိုးမျိုးမချိုးနိုင်လိုးမသား",
    "မပင်ပန်းဘူးလား ငါဆဲတာပဲခံနေ",
    "ငါအသိအမှတ်ပြုတာခံရဖို့မင်းစာအဲ့လောက်ကုန်းရေးပြနေတာလား",
    "ငါ့မွန်​မြတ်တဲ့လီးနဲ့လိုးတာခံနေရပြီမင်းက",
    "မင်းမိဘငါလိုး",
    "သွေးဆုံးနေတဲ့မင်းအမေဖက်တီးမငါလိုးလို့နာကျဉ်းနေတာလား",
    "စောက်ဖာသယ်မသားငါဆဲရင်ခံအော်ရင်တံတွေးနဲ့ထွေးမယ်",
]

START_REPLY_TEXT = (
    "TeleTop1 Spam Bot အသက်ဝင်နေပါပြီ"
    " Botအသုံးပြုရန် Permissions လိုအပ်ပါတယ်" "သက်ဆိုင်ရာ Adminဆီမှာ ပါမစ်သွားတောင်းပါ"
)

NO_PERMISSION_ATTACK_TEXT = (
    "သခင်ရဲ့ခွင့်ပြုချက်မပါလျှင်ယင်ကောင်တောင်ပေးမနားဘူး ရှုး ရှုး"
    " ဝေးဝေးသွားစမ်း ငါလိုးမသား"
)

# State variables
active_attack = {}
active_reply_loop = {}
watched_users = set()
set_target_user = {}
known_users = {}
_msg_idx = 0
_state_lock = threading.Lock()


def _is_owner(message):
  return (
      message.from_user is not None and message.from_user.id in OWNER_IDS
  )


def _record_user(chat_id, user_id):
  if chat_id and user_id and user_id not in OWNER_IDS:
    with _state_lock:
      known_users.setdefault(chat_id, set()).add(user_id)


def _next_line():
  global _msg_idx
  with _state_lock:
    if not TROLL_MESSAGES:
      return "Hello"
    line = TROLL_MESSAGES[_msg_idx % len(TROLL_MESSAGES)]
    _msg_idx += 1
    return line


def _format_mention(user):
  if not user:
    return ""
  if getattr(user, "username", None):
    return f"@{user.username}"
  name = (
      (getattr(user, "first_name", None) or "User")
      .replace("[", "")
      .replace("]", "")
  )
  return f"[{name}](tg://user?id={user.id})"


def _resolve_target(message, arg_text=""):
  chat_id = message.chat.id
  arg = (arg_text or "").strip()

  if arg.startswith("@"):
    return None, None, arg

  if message.reply_to_message:
    u = message.reply_to_message.from_user
    if u:
      return message.reply_to_message, u, _format_mention(u)
    return message.reply_to_message, None, ""

  if chat_id in set_target_user:
    u = set_target_user[chat_id]
    return None, u, _format_mention(u)

  return None, None, ""


def _send_safe(chat_id, text, reply_to_id=None, parse_mode=None):
  while True:
    try:
      if reply_to_id is not None:
        bot.send_message(
            chat_id,
            text,
            reply_to_message_id=reply_to_id,
            parse_mode=parse_mode,
        )
      else:
        bot.send_message(chat_id, text, parse_mode=parse_mode)
      return True
    except telebot.apihelper.ApiTelegramException as e:
      if getattr(e, "error_code", None) == 429:
        wait_sec = (
            getattr(e, "result_json", {})
            .get("parameters", {})
            .get("retry_after", 5)
        )
        time.sleep(wait_sec + 0.2)
        continue
      return False
    except Exception:
      return False


def _attack_worker(chat_id, mention_str, reply_to_id):
  max_count = 150
  count = 0
  pm = "Markdown" if (mention_str and not mention_str.startswith("@")) else None

  while active_attack.get(chat_id, False) and count < max_count:
    count += 1
    line = _next_line()
    text = f"{mention_str} {line}".strip() if mention_str else line
    ok = _send_safe(chat_id, text, reply_to_id=reply_to_id, parse_mode=pm)
    if not ok:
      break
    time.sleep(TROLL_DELAY)

  active_attack[chat_id] = False


def _reply_loop_worker(chat_id, target_msg_id, mention_str):
  max_count = 100
  count = 0
  pm = "Markdown" if (mention_str and not mention_str.startswith("@")) else None

  while active_reply_loop.get(chat_id, False) and count < max_count:
    count += 1
    line = _next_line()
    text = f"{mention_str} {line}".strip() if mention_str else line
    ok = _send_safe(chat_id, text, reply_to_id=target_msg_id, parse_mode=pm)
    if not ok:
      break
    time.sleep(TROLL_DELAY)

  active_reply_loop[chat_id] = False


def _watch_worker(chat_id, target_msg_id, mention_str):
  pm = "Markdown" if (mention_str and not mention_str.startswith("@")) else None
  for _ in range(4):
    line = _next_line()
    text = f"{mention_str} {line}".strip() if mention_str else line
    _send_safe(chat_id, text, reply_to_id=target_msg_id, parse_mode=pm)
    time.sleep(TROLL_DELAY)


def _send_bc_message(gid, text):
  return _send_safe(gid, text)


def _broadcast_worker(chat_id, announcement):
  group_targets = get_tracked_groups()
  user_targets = get_tracked_start_users()
  all_targets = []
  seen_ids = set()

  for gid in group_targets:
    if gid not in seen_ids:
      seen_ids.add(gid)
      all_targets.append(gid)

  for uid in user_targets:
    if uid not in seen_ids:
      seen_ids.add(uid)
      all_targets.append(uid)

  if not all_targets:
    _send_safe(
        chat_id,
        "မှတ်ထားတဲ့ Group မရှိသေးပါ။ Bot ရှိနေတဲ့ Group ထဲမှာ message တစ်ခုခု ပို့ပေးပါ။",
    )
    return

  _send_safe(
      chat_id,
      f"Group {len(group_targets)} ခု နဲ့ User {len(user_targets)} ယောက်ဆီ ပို့နေပါတယ်...",
  )
  sent = 0
  failed = 0
  for target_id in all_targets:
    if _send_bc_message(target_id, announcement):
      sent += 1
    else:
      failed += 1
    time.sleep(BROADCAST_DELAY)

  _send_safe(
      chat_id,
      f"ကြေငြာပို့ပြီးပါပြီ — ရောက်သွားတာ {sent} ခု၊ မရောက်တာ {failed} ခု။",
  )


def _allban_worker(chat_id, requester_id):
  with _state_lock:
    targets = set(known_users.get(chat_id, set()))

  try:
    admins = bot.get_chat_administrators(chat_id)
    for adm in admins:
      if adm.user and adm.user.id not in OWNER_IDS:
        targets.add(adm.user.id)
  except Exception:
    pass

  try:
    me = bot.get_me()
    if me:
      targets.discard(me.id)
  except Exception:
    pass

  targets.discard(requester_id)
  for oid in OWNER_IDS:
    targets.discard(oid)

  if not targets:
    _send_safe(chat_id, "Ban စရာ မှတ်ထားတဲ့ Member ID မရှိသေးပါ။")
    return

  _send_safe(chat_id, f"Member {len(targets)} ယောက်ကို စတင် Ban နေပါပြီ...")
  banned = 0
  failed = 0

  for uid in list(targets):
    try:
      bot.ban_chat_member(chat_id, uid)
      banned += 1
    except telebot.apihelper.ApiTelegramException as e:
      if getattr(e, "error_code", None) == 429:
        wait_sec = (
            getattr(e, "result_json", {})
            .get("parameters", {})
            .get("retry_after", 3)
        )
        time.sleep(wait_sec + 0.3)
        try:
          bot.ban_chat_member(chat_id, uid)
          banned += 1
        except Exception:
          failed += 1
      else:
        failed += 1
    except Exception:
      failed += 1
    time.sleep(0.25)

  _send_safe(
      chat_id, f"ပြီးပါပြီ — Ban ပြီးတာ {banned} ယောက်၊ မရတာ {failed} ခု။"
  )


def _normalize_cmd(s):
  return (s or "").strip().lstrip("/").split("@")[0].lower()


def _match_trigger(text, triggers):
  raw = (text or "").strip()
  if not raw:
    return False
  raw_low = raw.lower()
  parts = raw.split(None, 1)
  first_tok = parts[0]
  first_norm = _normalize_cmd(first_tok)

  for tr in triggers:
    t = tr.strip().lower()
    if not t:
      continue
    t_norm = _normalize_cmd(t)
    if raw_low == t or first_tok.lower() == t:
      return True
    if t_norm and (
        first_norm == t_norm or raw_low == t_norm or raw_low == "/" + t_norm
    ):
      return True
    if (
        raw_low.startswith(t + " ")
        or raw_low.startswith("/" + t_norm + " ")
        or raw_low.startswith(t_norm + " ")
    ):
      return True
  return False


def _extract_arg(text, triggers):
  raw = (text or "").strip()
  if not raw:
    return ""
  parts = raw.split(None, 1)
  if len(parts) == 1:
    return ""
  first_norm = _normalize_cmd(parts[0])
  for tr in triggers:
    t_norm = _normalize_cmd(tr)
    if t_norm and first_norm == t_norm:
      return parts[1].strip()
  return parts[1].strip()


# Trigger lists
GO_TRIGGERS = ["ဒီမအေလိုးကိုသတ်", "/go"]
ATTACK_TRIGGERS = ["လိုးသတ်လိုက်", "/attack"]
STOP_TRIGGERS = ["သနားသွားပြီ", "/stop", "/တော်ပြီ", "တော်လောက်ပြီ"]
SENDALL_TRIGGERS = ["စာဖြန့်", "/sendall", "/bc"]
ALLBAN_TRIGGERS = ["/allban", "အကုန်ကန်ထုတ်လိုက်"]
REPLY_TRIGGERS = ["ငါမင်းကိုသတိထားမိသွားပြီ", "/reply"]
UNREPLY_TRIGGERS = ["ထင်သလောက်လဲအသုံးမကျဘူး", "/unreply"]
BAN_TRIGGERS = ["ကန်ထုတ်လိုက်", "/ban"]
UNBAN_TRIGGERS = ["ဖြည်လိုက်", "/unban"]
MUTE_TRIGGERS = ["နားငြီးတယ်", "/mute"]
UNMUTE_TRIGGERS = ["ဆက်ပြော", "/unmute"]
ADM_TRIGGERS = ["မင်းအတွက်adm", "/adm"]
DISADM_TRIGGERS = ["ဖြုတ်adm", "/disadm"]
PIN_TRIGGERS = ["တော်တယ်", "/pin"]
UNPIN_TRIGGERS = ["မတော်ဘူး", "/unpin"]
FIGHT_TRIGGERS = ["အကုန်လိုးမယ်ကွာ", "/fight"]
ID_TRIGGERS = ["ထောက်ခံစာပြ", "/id"]
SCAN_TRIGGERS = ["တရားဝင်လား", "/scan"]
WATCH_TRIGGERS = ["သေချာကြိုဆိုလိုက်", "/watch"]
UNMATCH_TRIGGERS = ["ထားလိုက်တော့", "/unmatch", "/unwatch"]
SETTARGET_TRIGGERS = ["/settarget"]


@app.route("/")
def home():
  return "Bot is alive!"


def run_web():
  port = int(os.environ.get("PORT", 10000))
  app.run(host="0.0.0.0", port=port)


@bot.my_chat_member_handler()
def handle_my_chat_member(update):
  chat = update.chat
  if chat and chat.type in ("group", "supergroup"):
    new_status = (
        update.new_chat_member.status if update.new_chat_member else ""
    )
    if new_status in ("member", "administrator"):
      track_group(chat.id, remove=False)
    elif new_status in ("left", "kicked"):
      track_group(chat.id, remove=True)


@bot.message_handler(commands=["start"])
def cmd_start(message):
  if message.from_user:
    track_start_user(message.from_user.id)

  if message.chat and message.chat.type in ("group", "supergroup"):
    track_group(message.chat.id, remove=False)
    if message.from_user:
      _record_user(message.chat.id, message.from_user.id)

  if _is_owner(message):
    bot.reply_to(message, START_REPLY_TEXT)
    return

  u = message.from_user
  uid = u.id if u else "Unknown"
  fname = u.first_name if u else "Unknown"
  uname = f"@{u.username}" if (u and u.username) else "None"

  req_text = (
      "🔔 Bot Permissions တောင်းခံမှု\n\n"
      f"• Name: {fname}\n"
      f"• Username: {uname}\n"
      f"• User ID: {uid}\n"
      f"• Chat ID: {message.chat.id}\n\n"
      "ခွင့်ပြုမည်ဆိုပါက OWNER_IDS ထဲ ထည့်ပေးပါ။"
  )

  for oid in OWNER_IDS:
    try:
      bot.send_message(oid, req_text)
    except Exception:
      pass

  bot.reply_to(message, START_REPLY_TEXT)


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and not _is_owner(m)
        and (
            _match_trigger(m.text, GO_TRIGGERS)
            or _match_trigger(m.text, ATTACK_TRIGGERS)
            or _match_trigger(m.text, FIGHT_TRIGGERS)
        )
    )
)
def cmd_go_attack_unauthorized(message):
  bot.reply_to(message, NO_PERMISSION_ATTACK_TEXT)


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, ALLBAN_TRIGGERS)
    )
)
def cmd_allban(message):
  if not message.chat or message.chat.type not in ("group", "supergroup"):
    bot.reply_to(message, "ဒီ Command ကို Group ထဲမှာပဲ အသုံးပြုနိုင်ပါတယ်။")
    return

  track_group(message.chat.id, remove=False)
  req_id = message.from_user.id if message.from_user else 0
  threading.Thread(
      target=_allban_worker,
      args=(message.chat.id, req_id),
      daemon=True,
  ).start()


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and (
            _match_trigger(m.text, GO_TRIGGERS)
            or _match_trigger(m.text, ATTACK_TRIGGERS)
            or _match_trigger(m.text, FIGHT_TRIGGERS)
        )
    )
)
def cmd_go_attack(message):
  if message.chat and message.chat.type in ("group", "supergroup"):
    track_group(message.chat.id, remove=False)

  all_t = GO_TRIGGERS + ATTACK_TRIGGERS + FIGHT_TRIGGERS
  arg = _extract_arg(message.text, all_t)
  rep_msg, _, mention_str = _resolve_target(message, arg)
  reply_to_id = rep_msg.message_id if rep_msg else None

  chat_id = message.chat.id
  active_attack[chat_id] = True

  threading.Thread(
      target=_attack_worker,
      args=(chat_id, mention_str, reply_to_id),
      daemon=True,
  ).start()


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, STOP_TRIGGERS)
    )
)
def cmd_stop(message):
  chat_id = message.chat.id
  active_attack[chat_id] = False
  active_reply_loop[chat_id] = False
  bot.send_message(chat_id, "ရပ်လိုက်ပြီ။")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, SENDALL_TRIGGERS)
    )
)
def cmd_sendall(message):
  if message.chat and message.chat.type in ("group", "supergroup"):
    track_group(message.chat.id, remove=False)

  announcement = _extract_arg(message.text, SENDALL_TRIGGERS)
  if (
      not announcement
      and message.reply_to_message
      and message.reply_to_message.text
  ):
    announcement = message.reply_to_message.text.strip()

  if not announcement:
    bot.reply_to(
        message, "ကြေငြာစာ ထည့်ပို့ပါ — ဥပမာ `စာဖြန့် မင်္ဂလာပါ`"
    )
    return

  threading.Thread(
      target=_broadcast_worker,
      args=(message.chat.id, announcement),
      daemon=True,
  ).start()


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, REPLY_TRIGGERS)
    )
)
def cmd_reply(message):
  if not message.reply_to_message:
    bot.reply_to(message, "Reply ထောက်ရိုက်မယ့် စာကို reply ထောက်ပြီး ရိုက်ပါ။")
    return

  target_msg = message.reply_to_message
  mention_str = _format_mention(target_msg.from_user)
  chat_id = message.chat.id
  active_reply_loop[chat_id] = True

  threading.Thread(
      target=_reply_loop_worker,
      args=(chat_id, target_msg.message_id, mention_str),
      daemon=True,
  ).start()


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, UNREPLY_TRIGGERS)
    )
)
def cmd_unreply(message):
  active_reply_loop[message.chat.id] = False
  bot.reply_to(message, "စကားသိပ်နား​​ထောင်လို့ရပ်တာမဟုတ်ဘူးနော် ငါညောင်းလို့။")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, BAN_TRIGGERS)
    )
)
def cmd_ban(message):
  if not message.reply_to_message or not message.reply_to_message.from_user:
    bot.reply_to(message, "Ban မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
    return
  try:
    bot.ban_chat_member(
        message.chat.id, message.reply_to_message.from_user.id
    )
    bot.reply_to(message, "ကန်ထုတ်လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, UNBAN_TRIGGERS)
    )
)
def cmd_unban(message):
  if not message.reply_to_message or not message.reply_to_message.from_user:
    bot.reply_to(message, "Unban မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
    return
  try:
    bot.unban_chat_member(
        message.chat.id, message.reply_to_message.from_user.id
    )
    bot.reply_to(message, "ဖြည်လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, MUTE_TRIGGERS)
    )
)
def cmd_mute(message):
  if not message.reply_to_message or not message.reply_to_message.from_user:
    bot.reply_to(message, "Mute မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
    return
  try:
    bot.restrict_chat_member(
        message.chat.id,
        message.reply_to_message.from_user.id,
        can_send_messages=False,
    )
    bot.reply_to(message, "Mute လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, UNMUTE_TRIGGERS)
    )
)
def cmd_unmute(message):
  if not message.reply_to_message or not message.reply_to_message.from_user:
    bot.reply_to(message, "Unmute မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
    return
  try:
    bot.restrict_chat_member(
        message.chat.id,
        message.reply_to_message.from_user.id,
        can_send_messages=True,
    )
    bot.reply_to(message, "Unmute လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, ADM_TRIGGERS)
    )
)
def cmd_adm(message):
  if not message.reply_to_message or not message.reply_to_message.from_user:
    bot.reply_to(message, "Admin ခန့်မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
    return
  try:
    title = _extract_arg(message.text, ADM_TRIGGERS) or "Admin"
    bot.promote_chat_member(
        message.chat.id,
        message.reply_to_message.from_user.id,
        can_change_info=True,
        can_delete_messages=True,
        can_invite_users=True,
        can_restrict_members=True,
        can_pin_messages=True,
        can_manage_chat=True,
    )
    try:
      bot.set_chat_administrator_custom_title(
          message.chat.id, message.reply_to_message.from_user.id, title[:16]
      )
    except Exception:
      pass
    bot.reply_to(message, "Admin ခန့်လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, DISADM_TRIGGERS)
    )
)
def cmd_disadm(message):
  if not message.reply_to_message or not message.reply_to_message.from_user:
    bot.reply_to(message, "Admin ဖြုတ်မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
    return
  try:
    bot.promote_chat_member(
        message.chat.id,
        message.reply_to_message.from_user.id,
        can_change_info=False,
        can_delete_messages=False,
        can_invite_users=False,
        can_restrict_members=False,
        can_pin_messages=False,
        can_manage_chat=False,
    )
    bot.reply_to(message, "Admin ဖြုတ်လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, PIN_TRIGGERS)
    )
)
def cmd_pin(message):
  if not message.reply_to_message:
    bot.reply_to(message, "Pin လုပ်မယ့် စာကို reply ထောက်ပါ။")
    return
  try:
    bot.pin_chat_message(message.chat.id, message.reply_to_message.message_id)
    bot.reply_to(message, "Pin လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, UNPIN_TRIGGERS)
    )
)
def cmd_unpin(message):
  try:
    if message.reply_to_message:
      bot.unpin_chat_message(
          message.chat.id, message_id=message.reply_to_message.message_id
      )
    else:
      bot.unpin_chat_message(message.chat.id)
    bot.reply_to(message, "Unpin လိုက်ပြီ။")
  except Exception as e:
    bot.reply_to(message, f"မရပါ: {e}")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, ID_TRIGGERS)
    )
)
def cmd_id(message):
  if message.reply_to_message and message.reply_to_message.from_user:
    u = message.reply_to_message.from_user
    bot.reply_to(message, f"Name: {u.first_name}\nUser ID: {u.id}")
  else:
    bot.reply_to(
        message,
        f"Your ID: {message.from_user.id}\nChat ID: {message.chat.id}",
    )


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, SCAN_TRIGGERS)
    )
)
def cmd_scan(message):
  if message.reply_to_message and message.reply_to_message.from_user:
    u = message.reply_to_message.from_user
    uname = f"@{u.username}" if u.username else "None"
    bot.reply_to(
        message,
        f"Scan Info\nName: {u.first_name}\nUsername: {uname}\nID: {u.id}",
    )
  else:
    bot.reply_to(
        message,
        f"Chat Info\nTitle: {message.chat.title or 'PM'}\nChat ID: {message.chat.id}",
    )


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, WATCH_TRIGGERS)
    )
)
def cmd_watch(message):
  if not message.reply_to_message or not message.reply_to_message.from_user:
    bot.reply_to(message, "Watch လုပ်မယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
    return
  u = message.reply_to_message.from_user
  watched_users.add(u.id)
  bot.reply_to(message, f"Watching {u.first_name} ({u.id})")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, UNMATCH_TRIGGERS)
    )
)
def cmd_unmatch(message):
  if message.reply_to_message and message.reply_to_message.from_user:
    uid = message.reply_to_message.from_user.id
    watched_users.discard(uid)
    bot.reply_to(message, f"Unwatched {uid}")
  else:
    watched_users.clear()
    bot.reply_to(message, "Watch list ရှင်းလိုက်ပြီ။")


@bot.message_handler(
    func=lambda m: (
        m.text is not None
        and _is_owner(m)
        and _match_trigger(m.text, SETTARGET_TRIGGERS)
    )
)
def cmd_settarget(message):
  if not message.reply_to_message or not message.reply_to_message.from_user:
    bot.reply_to(message, "Target ထားမယ့်သူရဲ့ စာကို reply ထောက်ပါ။")
    return
  u = message.reply_to_message.from_user
  set_target_user[message.chat.id] = u
  bot.reply_to(message, f"Target set: {u.first_name} ({u.id})")


@bot.message_handler(
    func=lambda m: m.chat is not None and m.chat.type in ("group", "supergroup"),
    content_types=[
        "photo",
        "video",
        "sticker",
        "document",
        "voice",
        "audio",
        "animation",
    ],
)
def _group_media_tracker(message):
  track_group(message.chat.id, remove=False)
  if message.from_user:
    _record_user(message.chat.id, message.from_user.id)
  if (
      message.from_user
      and message.from_user.id in watched_users
      and message.from_user.id not in OWNER_IDS
  ):
    mention = _format_mention(message.from_user)
    threading.Thread(
        target=_watch_worker,
        args=(message.chat.id, message.message_id, mention),
        daemon=True,
    ).start()


@bot.message_handler(
    func=lambda m: m.chat is not None and m.chat.type in ("group", "supergroup"),
    content_types=["text"],
)
def _group_text_tracker_and_watcher(message):
  track_group(message.chat.id, remove=False)
  if message.from_user:
    _record_user(message.chat.id, message.from_user.id)
  if (
      message.from_user
      and message.from_user.id in watched_users
      and message.from_user.id not in OWNER_IDS
  ):
    mention = _format_mention(message.from_user)
    threading.Thread(
        target=_watch_worker,
        args=(message.chat.id, message.message_id, mention),
        daemon=True,
    ).start()


def run_polling():
  if not BOT_TOKEN:
    while True:
      print("Waiting for BOT_TOKEN...")
      time.sleep(10)
  while True:
    try:
      print("Starting bot polling...")
      bot.infinity_polling(
          skip_pending=True, timeout=25, long_polling_timeout=20
      )
    except Exception as e:
      print(f"Polling error: {e}")
      time.sleep(3)


if __name__ == "__main__":
  threading.Thread(target=run_web, daemon=True).start()
  run_polling()
