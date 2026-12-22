# thb-skill

A [Claude Code](https://claude.com/claude-code) skill that orders bagels from
[THB](https://eatthb.com) in Charles Village, Baltimore, for you and whoever's coming over. It
fills the bag. You pay on your phone.

> "check the group chat and order THB for whoever's in"

## How it works

1. **Who's in.** Post your order doc in the group chat and ask for a thumbs up. The skill reads the
   reactions and sorts people into in, out and unclear. It only orders for people who asked.
2. **Who gets what.** Orders live in a doc your friends can edit, or in a local `orders.md`, in plain
   words: "turkey sausage, egg, cheddar, everything, scooped". Claude maps that to the menu.
3. **Fill the bag.** Claude drives THB's own site in your Chrome. `scripts/thb.js` picks the options
   and refuses to continue if what's ticked isn't exactly what was asked for.
4. **You pay.** You get a checkout link that opens the same bag on your phone. Claude never needs your
   THB login or your card.

## Install

```bash
git clone https://github.com/kylefritz/thb-skill ~/code/thb-skill
ln -s ~/code/thb-skill ~/.claude/skills/thb
cp ~/code/thb-skill/orders.example.md ~/code/thb-skill/orders.md   # then edit; it's gitignored
```

Needs [Claude in Chrome](https://claude.com/chrome). Reading WhatsApp reactions is optional and needs a
Mac with the WhatsApp app, Python 3, and Full Disk Access for your terminal.

## What's in here

| File | What it is |
|---|---|
| `SKILL.md` | the instructions Claude follows |
| `scripts/thb.js` | in-page helper: opens an item, ticks options, checks them, adds to the bag. No pay function, on purpose |
| `scripts/rsvps.py` | a WhatsApp group's recent messages with who reacted. Read-only and local |
| `orders.example.md` | the order list format |

## Caveats

- Tested up to the checkout page in December 2026, takeout and delivery. Nothing here tests payment.
- Only the Charles Village shop. The menu URL and option names are specific to it.
- It clicks through a website and reads an undocumented WhatsApp database. Either can change and
  break it.
- Not affiliated with THB.

## Event log

Off unless you turn it on: if `~/.local/state/skill-events/` exists (or the folder in
`$SKILL_EVENTS_DIR`), `rsvps.py` adds one JSON line to `thb.jsonl` there with the time, whether it
worked, how long it took and how many messages and reactions it read. No names, messages or orders,
and nothing leaves your machine.

## License

MIT
