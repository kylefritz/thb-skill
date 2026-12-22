"""python3 -m unittest discover tests   (a made-up WhatsApp database in a temporary home)"""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "rsvps.py"
THUMB = "\U0001F44D"


def field(num, data):
    return bytes([num << 3 | 2, len(data)]) + data


class RsvpsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.events = self.home / "events"
        root = self.home / "Library/Group Containers/group.net.whatsapp.WhatsApp.shared"
        root.mkdir(parents=True)
        db = sqlite3.connect(root / "ChatStorage.sqlite")
        db.executescript("""
            create table ZWACHATSESSION (Z_PK, ZPARTNERNAME);
            create table ZWAMESSAGE (Z_PK, ZTEXT, ZISFROMME, ZMESSAGEDATE, ZGROUPMEMBER, ZCHATSESSION);
            create table ZWAMESSAGEINFO (ZMESSAGE, ZRECEIPTINFO);
            create table ZWAGROUPMEMBER (Z_PK, ZMEMBERJID);
            create table ZWAPROFILEPUSHNAME (ZJID, ZPUSHNAME);
            insert into ZWACHATSESSION values (1, 'Bagel Club');
            insert into ZWAPROFILEPUSHNAME values ('1@lid', 'Mona');
        """)
        db.execute("insert into ZWAMESSAGE values (1, 'bagels?', 1, ?, null, 1)", (time.time() - 978307200 - 60,))
        blob = field(7, field(1, b"1@lid") + field(3, THUMB.encode()))
        db.execute("insert into ZWAMESSAGEINFO values (1, ?)", (blob,))
        db.commit()
        sqlite3.connect(root / "ContactsV2.sqlite").executescript(
            "create table ZWAADDRESSBOOKCONTACT (ZFULLNAME, ZLID, ZWHATSAPPID)")

    def run_script(self, group):
        env = {**os.environ, "HOME": str(self.home), "SKILL_EVENTS_DIR": str(self.events)}
        return subprocess.run([sys.executable, "-I", SCRIPT, group], capture_output=True, text=True, env=env)

    def test_reads_reactions_and_logs_counts_only(self):
        self.events.mkdir()
        r = self.run_script("Bagel")
        self.assertIn(f"{THUMB} Mona", r.stdout, r.stderr)
        self.run_script("Nobody")
        text = (self.events / "thb.jsonl").read_text()
        good, bad = map(json.loads, text.splitlines())
        self.assertEqual((good["ok"], good["chats"], good["messages"], good["reactions"]), (True, 1, 1, 1))
        self.assertEqual((bad["ok"], bad["error"]), (False, "SystemExit"))
        for private in ("Mona", "Bagel", "bagels", "Nobody", "@"):
            self.assertNotIn(private, text)

    def test_no_folder_no_log(self):
        self.assertEqual(self.run_script("Bagel").returncode, 0)
        self.assertFalse(self.events.exists())


if __name__ == "__main__":
    unittest.main()
