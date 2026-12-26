const task = await taskSpace("v5 interaction test");
const page = task.page("p1");
const URL = "file:///C:/Claude%20document/a7r3_fw_v310/ui_prototype/a7r3_menu_prototype_v5.html";
const errors = [];
const flush = async () => { try { const e = await page.evaluate(() => window.__e || []); errors.push(...e); } catch (_) {} };
const load = async (hash) => { await flush(); await page.goto(URL + "?t=" + Date.now() + hash, { timeout: 30000 }); await page.waitForLoadState(); await page.waitForTimeout(400);
  await page.evaluate(() => { window.__e = []; addEventListener("error", e => window.__e.push(String(e.message).slice(0, 160))); }); };
const txt = (sel) => page.evaluate((s) => [...document.querySelectorAll(s)].map(e => e.textContent.trim().replace(/\s+/g, " ")).slice(0, 8), sel);
const res = {};

// a) list item -> real option list -> pick another option -> value changes in the list
await load("#v=list&c=0&l=2");
res.a0_row = (await txt("#screen .row.sel"))[0];
await page.keyboard.press("Enter");
res.a1_title = (await txt("#screen .head h2"))[0];
res.a1_rows = await txt("#screen .row .lab");
await page.keyboard.press("ArrowDown");
await page.keyboard.press("Enter");
res.a2_back_in_list = (await txt("#screen .head h2"))[0];
await page.keyboard.press("ArrowUp"); await page.keyboard.press("ArrowUp");
const rows = await txt("#screen .row");
res.a3_rows_after = rows.slice(0, 5);

// b) quick tile cycles and dock strip changes
await load("#v=quick&qi=1");
res.b0 = (await txt("#screen .qt.sel"))[0];
await page.keyboard.press("Enter");
res.b1 = (await txt("#screen .qt.sel"))[0];

// c) picker: group jump and assign
await load("#v=quick&qi=2&e=1");
await page.keyboard.press("Enter"); await page.keyboard.press("Enter");   // edit mode: focus dock, "更换设置"
res.c0_view = (await txt("#screen .head h2"))[0];
await page.keyboard.press("ArrowRight");
res.c1_group = (await txt("#screen .head .pg span"))[0];
await page.keyboard.press("ArrowDown"); await page.keyboard.press("Enter");
res.c2_after = (await txt("#screen .qt"))[2];

// d) every linked list row opens a page without errors (sample 25)
await load("#v=list&c=0&l=0");
let opened = 0, failed = [];
for (let i = 0; i < 25; i++) {
  await page.keyboard.press("Enter"); const h = (await txt("#screen .head h2, #screen .stp h2"))[0];
  if (h) opened++; else failed.push(i);
  await page.keyboard.press("Escape"); await page.keyboard.press("ArrowDown");
}
res.d_opened = opened; res.d_failed = failed;
await flush(); res.errors = errors;
console.log(JSON.stringify(res, null, 1));
await task.finish({ keep: [] });
