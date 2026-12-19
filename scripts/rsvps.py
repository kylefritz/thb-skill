#!/usr/bin/env python3
"""Recent messages in one of your WhatsApp groups, with who reacted to each one.

    python3 -I rsvps.py "Group name" [--days N]

Reads the WhatsApp Mac app's own database, read-only; nothing leaves this computer. The terminal
needs Full Disk Access. The format is undocumented, so a WhatsApp update can break this.
"""
import argparse
import os
import sqlite3
import time

ROOT = os.path.expanduser("~/Library/Group Containers/group.net.whatsapp.WhatsApp.shared")
APPLE_EPOCH = 978307200


def connect(name):
    if not os.path.exists(f"{ROOT}/{name}"):
        raise SystemExit(f"can't find {name}: is the WhatsApp Mac app installed, with Full Disk Access for this terminal?")
    db = sqlite3.connect(f"file:{ROOT}/{name}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def varint(b, i):
    n = shift = 0
    while True:
        x = b[i]
        i += 1
        n |= (x & 127) << shift
        shift += 7
        if not x & 128:
            return n, i


def fields(b):
    """Decode one protobuf message into [(field number, value)]."""
    out, i = [], 0
    while i < len(b):
        tag, i = varint(b, i)
        num, wire = tag >> 3, tag & 7
        if wire == 0:
            val, i = varint(b, i)
        elif wire in (1, 2, 5):
            size = {1: 8, 5: 4}.get(wire)
            if size is None:
                size, i = varint(b, i)
            val = b[i : i + size]
            i += size
            if len(val) != size:
                raise ValueError("truncated")
        else:
            raise ValueError("bad wire type")
        if num == 0:
            raise ValueError("bad field")
        out.append((num, val))
    return out


def reactions(blob):
    """Every (jid or None for you, emoji) in a receipt blob, wherever it is nested."""
    try:
        parts = fields(blob)
    except (ValueError, IndexError):
        return []
    texts = []
    for _, v in parts:
        if isinstance(v, bytes):
            try:
                texts.append(v.decode())
            except UnicodeDecodeError:
                pass
    emoji = next((t for t in texts if 0 < len(t) <= 12 and not t.isascii() and t.isprintable()), None)
    if emoji:
        return [(next((t for t in texts if "@" in t and t.isprintable()), None), emoji)]
    return [r for _, v in parts if isinstance(v, bytes) for r in reactions(v)]


def names():
    found = {}
    for r in connect("ChatStorage.sqlite").execute("select ZJID j, ZPUSHNAME n from ZWAPROFILEPUSHNAME"):
        found[r["j"]] = r["n"]
    for r in connect("ContactsV2.sqlite").execute("select * from ZWAADDRESSBOOKCONTACT where ZFULLNAME is not null"):
        for col in ("ZLID", "ZWHATSAPPID"):
            if col in r.keys() and r[col]:
                found[r[col]] = r["ZFULLNAME"]
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("group", help="part of the group's name")
    ap.add_argument("--days", type=float, default=0.5)
    args = ap.parse_args()
    db, who = connect("ChatStorage.sqlite"), names()
    newest = db.execute("select max(ZMESSAGEDATE) from ZWAMESSAGE where ZMESSAGEDATE < ?",
                        (time.time() - APPLE_EPOCH + 60,)).fetchone()[0]
    print("newest WhatsApp message on this Mac:", time.strftime("%a %b %d %H:%M", time.localtime(newest + APPLE_EPOCH)))
    chats = db.execute("select Z_PK, ZPARTNERNAME from ZWACHATSESSION where ZPARTNERNAME like ?", (f"%{args.group}%",)).fetchall()
    if not chats:
        raise SystemExit(f"no WhatsApp chat matches {args.group!r}")
    for chat in chats:
        print(f"\n== {chat['ZPARTNERNAME']}")
        rows = db.execute(
            """select m.ZTEXT text, m.ZISFROMME me, m.ZMESSAGEDATE at, g.ZMEMBERJID jid, i.ZRECEIPTINFO info
               from ZWAMESSAGE m left join ZWAMESSAGEINFO i on i.ZMESSAGE = m.Z_PK
               left join ZWAGROUPMEMBER g on g.Z_PK = m.ZGROUPMEMBER
               where m.ZCHATSESSION = ? and m.ZMESSAGEDATE > ? order by m.ZMESSAGEDATE""",
            (chat["Z_PK"], time.time() - APPLE_EPOCH - args.days * 86400))
        for r in rows:
            sender = "me" if r["me"] else who.get(r["jid"], r["jid"])
            print(time.strftime("%H:%M", time.localtime(r["at"] + APPLE_EPOCH)), f"{sender}: {r['text'] or '[no text]'}")
            for jid, emoji in reactions(r["info"] or b""):
                print("       ", emoji, who.get(jid, jid) if jid else "(no id; probably you)")


if __name__ == "__main__":
    main()
