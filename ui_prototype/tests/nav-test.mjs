const task = await taskSpace("v4 nav test");
const page = task.page("p1");
const URL = "file:///C:/Claude%20document/a7r3_fw_v310/ui_prototype/a7r3_menu_prototype_v4.html";
const st = () => page.evaluate(() => ({
  quick: !!document.querySelector("#screen .qg"), main: !!document.querySelector("#screen .mm"),
  list: !!document.querySelector("#screen .main.lv"), btn: !!document.querySelector("#screen .eb.mb"),
}));
const load = async (hash) => { await page.goto(URL + hash, { timeout: 30000 }); await page.waitForLoadState(); await page.waitForTimeout(500); };
const res = {};

await load("#v=quick");
res.start = await st();

// 1) 点右上"主菜单"按钮
await page.click("#screen .eb.mb");
res.afterButton = await st();

// 2) 向左滑（鼠标拖动模拟触控）
await load("#v=quick");
const r = await page.evaluate(() => { const b = document.querySelector("#screen").getBoundingClientRect(); return { x: b.x, y: b.y }; });
await page.mouse.move(r.x + 520, r.y + 210);
await page.mouse.down();
await page.mouse.move(r.x + 420, r.y + 214);
await page.mouse.move(r.x + 300, r.y + 216);
await page.mouse.up();
res.afterSwipeLeft = await st();

// 3) 主菜单里向右滑 → 回到快捷设置
await page.mouse.move(r.x + 200, r.y + 210);
await page.mouse.down();
await page.mouse.move(r.x + 300, r.y + 212);
await page.mouse.move(r.x + 420, r.y + 214);
await page.mouse.up();
res.afterSwipeRight = await st();

// 4) 键盘：焦点在最左列按 ◀ → 主菜单；主菜单最左列按 ◀ → 快捷设置
await load("#v=quick&qi=0");
await page.keyboard.press("ArrowLeft");
res.keyLeftFromQuick = await st();
await page.keyboard.press("ArrowLeft");
res.keyLeftFromMain = await st();

// 5) MENU(Esc)：快捷设置 → 主菜单；底部调节条内先返回一级
await load("#v=quick&qi=3&z=dock");
await page.keyboard.press("Escape");
res.escInDock = await st();
await page.keyboard.press("Escape");
res.escAgain = await st();

console.log(JSON.stringify(res));
await task.finish({ keep: [] });
console.log("finished");
