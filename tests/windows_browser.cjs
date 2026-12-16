// Run only on the disposable Windows CI runner after per-user registration.
const {chromium} = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
const pause = ms => new Promise(resolve => setTimeout(resolve,ms));

(async () => {
  assert.equal(process.env.GITHUB_ACTIONS,"true");
  assert.equal(process.platform,"win32");
  const channel = process.argv[2] || "chromium";
  const song = channel === "msedge" ? "My Songs/Edge" : "My Songs/Chromium";
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(),"browser-test-"));
  const ext = path.join(tmp,"extension");
  fs.cpSync("dist/extension",ext,{recursive:true});
  // The test invokes the action callback instead of clicking the toolbar.
  const manifest = require(path.join(ext,"manifest.json"));
  manifest.host_permissions = ["https://sdvx.dev/*"];
  fs.writeFileSync(path.join(ext,"manifest.json"), JSON.stringify(manifest));
  const context = await chromium.launchPersistentContext(path.join(tmp,"profile"),{
    channel, headless:true,
    args:["--disable-extensions-except="+ext,"--load-extension="+ext]
  });
  try {
    const isOurs = w => w.url().includes("mjmbiagmmmocnfhcilcmeecpibejldgb/worker.js");
    const worker = context.serviceWorkers().find(isOurs) ||
      await context.waitForEvent("serviceworker",{predicate:isOurs, timeout:15000});
    console.log("Loaded USC Practice Loop",channel,worker.url());
    const page = context.pages()[0];
    await page.route("https://sdvx.dev/**", route => route.fulfill({contentType:"text/html; charset=utf-8",
      body:'<h1>Star☆Beat</h1><span>PandaBoY feat.ななひら</span>'+
        '<button class="ring-1"><span class="uppercase">MXM</span><span>18.1</span></button><div><img draggable="false"></div>'}));
    await page.goto("https://sdvx.dev/song/1824");
    assert.equal(await page.locator("h1").textContent(),"Star☆Beat");
    assert.equal(await page.locator("h1 + span").textContent(),"PandaBoY feat.ななひら");
    const config=JSON.parse(fs.readFileSync(path.join(os.homedir(),".usc-practice/config.json"),"utf8"));
    assert.equal(config.songs.toLowerCase(),path.resolve("My Songs").toLowerCase());
    await page.evaluate(async () => {
      const c=document.createElement("canvas");
      c.width=556; c.height=520;
      const ctx=c.getContext("2d");
      ctx.fillStyle="#000"; ctx.fillRect(0,0,556,520);
      ctx.fillStyle="#fff";
      for(const x of [45,298]) for(const y of [510,390,270,150]) ctx.fillRect(x,y-5,16,12);
      const img=document.querySelector("img");
      img.src=URL.createObjectURL(await new Promise(r=>c.toBlob(r)));
      await img.decode();
    });
    await worker.evaluate(async () => activate((await chrome.tabs.query({active:true}))[0]));
    const panel=page.locator('section[aria-label="USC practice loop"]');
    const status=panel.locator("[role=status]");
    const focus=panel.getByRole("checkbox",{name:"Focus USC after launch"});
    await focus.waitFor();
    assert.equal(await focus.isChecked(),false);
    await focus.check();
    await panel.locator("#close").click();
    await worker.evaluate(async () => activate((await chrome.tabs.query({active:true}))[0]));
    await focus.waitFor();
    assert.equal(await focus.isChecked(),true,"Remember the focus setting across picker sessions");
    await page.locator('img').click({position:{x:53,y:270}});
    await page.locator('img').click({position:{x:53,y:150}});
    assert.deepEqual(await panel.locator("main input").evaluateAll(inputs=>inputs.map(i=>i.value)),["3","4"]);
    async function play() {
      await panel.locator("#play").click();
      await status.filter({hasNotText:/Looking in|Preparing the practice/}).waitFor({timeout:50000});
      console.log(await status.innerText());
      return status.innerText();
    }
    assert.equal(await play(),"Could not find chart in USC.");
    execFileSync("python",["tests/fixture.py",song]);
    assert.ok(fs.existsSync(path.resolve(song,"test.ksh")));
    const message=await play();
    assert.equal(message,"USC launched for measures 3–4.");
    const foreground = execFileSync("python",["-c",[
      "import ctypes,sys",
      "from ctypes import wintypes as w",
      "user=ctypes.windll.user32",
      "user.GetForegroundWindow.restype=w.HWND",
      "pid=w.DWORD()",
      "user.GetWindowThreadProcessId(w.HWND(user.GetForegroundWindow()),ctypes.byref(pid))",
      "print(pid.value)"
    ].join(";")],{encoding:"utf8"}).trim();
    const gamePid=execFileSync("pwsh",["-NoProfile","-Command",
      "$exe=(Resolve-Path game/usc-game.exe).Path; (Get-Process usc-game | Where-Object Path -eq $exe).Id"],
      {encoding:"utf8"}).trim();
    assert.equal(foreground,gamePid,"USC owns the foreground window");
    console.log("Confirmed foreground USC process",foreground);
    const files=()=>fs.readdirSync(os.tmpdir()).filter(d=>d.startsWith("usc-practice-"))
      .map(d=>path.join(os.tmpdir(),d,"practice.events")).filter(p=>fs.existsSync(p));
    let [events]=files();
    assert.ok(events,"Practice session should survive the browser reply");
    for(let i=0;i<80 && !fs.readFileSync(events,"utf8").includes("loop 2");i++) await pause(500);
    const trace=fs.readFileSync(events,"utf8");
    console.log(trace);
    assert.match(trace,/menu 2600 4600 true 7 Start practice/);
    assert.match(trace,/loop 2/);
    if (channel === "msedge") {
      // Start a second loop while the first window is still running.
      const previous=events;
      await panel.locator("main input").last().fill("5");
      assert.equal(await play(),"USC launched for measures 3–5.");
      assert.equal(fs.existsSync(previous),false);
      assert.equal(files().length,1);
      [events]=files();
      assert.match(fs.readFileSync(events,"utf8"),/menu 2600 5600 true 7 Start practice/);
      console.log("Previous practice closed and replacement started");
    }
    const exit=execFileSync("pwsh",["-NoProfile","-Command",
      "$exe=(Resolve-Path game/usc-game.exe).Path; Get-Process usc-game | Where-Object Path -eq $exe | ForEach-Object { $_.CloseMainWindow() }"]);
    console.log("Close test game:",exit.toString());
    for(let i=0;i<40 && fs.existsSync(events);i++) await pause(250);
    assert.equal(fs.existsSync(events),false,"Session must be removed after USC exits");
    if (channel === "msedge") {
      // No controller is connected on the runner. Verify the shipped plugin
      // reports this instead of leaving the player in an autoplay preview.
      const cfg=path.resolve("game/Main.cfg");
      fs.writeFileSync(cfg,"ConfigVersion = 2\r\nButtonInputDevice = Controller\r\n",{flag:"wx"});
      try { assert.match(await play(),/^USC did not open your controller/); }
      finally { fs.unlinkSync(cfg); }
    }
    fs.rmSync(song,{recursive:true});
  } finally {
    await context.close();
  }
})().catch(error=>{console.error(error);process.exitCode=1});
