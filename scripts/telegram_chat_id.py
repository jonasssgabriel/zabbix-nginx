# -*- coding: utf-8 -*-
"""Descobre o TELEGRAM_CHAT_ID: mande uma mensagem qualquer ao seu bot e rode.

    python scripts/telegram_chat_id.py
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests"))
import zbx  # noqa: E402

token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
if not token:
    sys.exit("Preencha TELEGRAM_BOT_TOKEN no arquivo .env (o token vem do @BotFather).")

r = zbx.telegram("getUpdates", token)
if not r.get("ok"):
    sys.exit("O Telegram recusou: %s" % r.get("description"))
vistos = {}
for u in r.get("result", []):
    m = u.get("message") or u.get("channel_post") or {}
    c = m.get("chat")
    if c:
        vistos[c["id"]] = c.get("title") or c.get("username") or c.get("first_name") or ""
if not vistos:
    sys.exit("Nenhuma mensagem encontrada. Mande 'oi' ao bot no Telegram e rode de novo.")
for cid, nome in vistos.items():
    print("TELEGRAM_CHAT_ID=%s    (%s)" % (cid, nome))
