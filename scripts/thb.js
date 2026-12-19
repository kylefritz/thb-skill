// In-page helper for https://thb.orderexperience.net (THB's own ordering site).
// Paste the whole file into mcp__claude-in-chrome__javascript_tool on the menu page;
// it defines window.thb. It fills in sandwiches and reads the bag back. It has no
// checkout or pay function on purpose: that step is done by hand, with the person's OK.
window.thb = (() => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  // Menu names carry stray trailing periods and footnote marks ("Hot Peppers.", "Scooped").
  const norm = (s) => s.toLowerCase().replace(/[.*?]+\s*$/, '').replace(/\s+/g, ' ').trim();
  const visible = (e) => e.getClientRects().length > 0;

  async function until(fn, what, ms = 10000) {
    const end = Date.now() + ms;
    while (Date.now() < end) {
      const v = fn();
      if (v) return v;
      await sleep(150);
    }
    throw new Error('timed out waiting for ' + what);
  }

  const dialog = () =>
    [...document.querySelectorAll('[role=dialog]')].filter((d) => visible(d) && d.querySelector('.option-form')).pop();
  const groups = (d) =>
    [...d.querySelectorAll('.option-form')].map((el) => ({
      el,
      name: el.innerText.split('\n')[0].trim(),
      required: el.classList.contains('required'),
      inputs: [...el.querySelectorAll('input[type=checkbox]')],
    }));
  const picked = (d) =>
    groups(d).flatMap((g) => g.inputs.filter((i) => i.checked).map((i) => `${g.name}: ${i.value}`));

  async function open(item) {
    if (dialog()) throw new Error('an item is already open; add or close it first');
    const btn = [...document.querySelectorAll('button, [role=button]')].find(
      (b) => norm(b.getAttribute('aria-label') || b.innerText) === norm(item)
    );
    if (!btn) throw new Error('no menu item named: ' + item);
    btn.click();
    const d = await until(dialog, 'the item to open');
    await sleep(600);
    return d;
  }

  // Every option on the open item, by group.
  const options = () =>
    groups(dialog()).map((g) => `${g.name}${g.required ? ' (required)' : ''}: ${g.inputs.map((i) => i.value).join(', ')}`);

  // Opens `item`, ticks `choices` ({group: [option, ...]}), and reports what is ticked.
  // Does not add to the bag: compare the result with what was asked, then call add().
  async function build(item, choices) {
    const d = await open(item);
    const want = [];
    for (const [group, names] of Object.entries(choices)) {
      const g = groups(d).find((x) => norm(x.name) === norm(group));
      if (!g) throw new Error(`${item} has no group "${group}"; has ${groups(d).map((x) => x.name).join(' / ')}`);
      for (const name of [].concat(names)) {
        const input = g.inputs.find((i) => norm(i.value) === norm(name));
        if (!input) throw new Error(`"${group}" has no option "${name}"; has ${g.inputs.map((i) => i.value).join(', ')}`);
        if (!input.checked) input.click();
        want.push(`${g.name}: ${input.value}`);
        await sleep(250);
      }
    }
    const got = picked(d);
    const same = want.length === got.length && want.every((w) => got.includes(w));
    if (!same) throw new Error(`picked [${got.join('; ')}] but wanted [${want.join('; ')}]`);
    return { item, picked: got };
  }

  const button = (root, re) => [...root.querySelectorAll('button')].find((b) => visible(b) && re.test(b.innerText.trim()));
  const bagCount = () => {
    const b = [...document.querySelectorAll('header button, button')].find((x) => /^bag\b/i.test(x.innerText.trim()));
    return Number((b?.innerText.match(/\d+/) || [0])[0]);
  };

  // Adds the open item, waits for the bag count to go up, then says no to the upsell.
  async function add() {
    const before = bagCount();
    button(dialog(), /^add to order/i).click();
    await until(() => bagCount() > before, 'the bag count to go up (a required option may be missing)');
    await sleep(1500);
    if (dialog()) {
      const no = button(dialog(), /^no thanks$/i);
      if (!no) throw new Error('added, but a window is still open that is not the upsell');
      no.click();
      await until(() => !dialog(), 'the upsell to close');
      await sleep(500);
    }
    return `added; bag has ${bagCount()}`;
  }

  return { open, options, build, add, bagCount };
})();
'thb ready';
