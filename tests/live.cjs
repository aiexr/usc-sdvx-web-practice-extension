const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

(async () => {
  if (process.platform !== "darwin") throw Error("This live harness uses macOS native host registration.");
  const home = fs.mkdtempSync(path.join(require("node:os").tmpdir(),"usc-test-"));
  // A programmatic toolbar callback does not grant activeTab. Grant only this origin
  // in a disposable test copy. The distributed manifest still uses activeTab.
  const ext = path.join(home, "extension");
  fs.cpSync("extension",ext,{recursive:true});
  const manifest = require(path.join(ext,"manifest.json"));
  manifest.host_permissions = ["https://sdvx.dev/*"];
  fs.writeFileSync(path.join(ext,"manifest.json"),JSON.stringify(manifest));
  const songs = path.join(home,"songs");
  fs.mkdirSync(songs);
  const profile = path.join(home, "profile");
  const original = path.resolve(process.argv[2]);
  const bin = path.join(home,"bin");
  fs.mkdirSync(bin);
  for (const name of ["audio","fonts","skins","LightPlugins",path.basename(original)]) {
    fs.cpSync(path.join(path.dirname(original),name),path.join(bin,name),{recursive:true});
  }
  const game = path.join(bin,path.basename(original));
  const env = {...process.env, HOME: home, CFFIXED_USER_HOME: home};
  execFileSync("python3", ["native/install.py","--browser","chromium","--usc",game,"--songs",songs], {env});
  const helper = path.join(home, ".usc-practice/host.py");
  // Capture only the PID of the game spawned by this test, for cleanup.
  fs.writeFileSync(helper, fs.readFileSync(helper,"utf8").replace("subprocess.Popen(command", "child = subprocess.Popen(command")
    .replace('    return {"ok": True}', '    Path(__file__).with_name("pid").write_text(str(child.pid))\n    return {"ok": True}'));
  for (const dir of ["Library/Application Support/Chromium",".config/chromium"]) {
    const manifests = path.join(home,dir,"NativeMessagingHosts");
    if (fs.existsSync(manifests)) {
      for(const dir of [profile, path.join(home,"Library/Application Support/Google/Chrome for Testing"),
                        path.join(home,"Library/Application Support/Google/Chrome")]) {
        fs.cpSync(manifests,path.join(dir,"NativeMessagingHosts"),{recursive:true});
      }
    }
  }
  const context = await chromium.launchPersistentContext(profile, {
    channel:"chromium", headless:true, env, viewport:{width:1450,height:950},
    args:["--disable-extensions-except="+ext,"--load-extension="+ext]
  });
  try {
    const worker = context.serviceWorkers()[0] ?? await context.waitForEvent("serviceworker");
    console.log(worker.url(), await worker.evaluate(async () => {
      try { return await chrome.runtime.sendNativeMessage("dev.sdvx.usc_practice",{}); }
      catch (e) { return e.message; }
    }));
    const page = context.pages()[0];
    page.on("pageerror",e=>console.log(e.message.slice(0,120)));
    await page.goto("https://sdvx.dev/song/1824", {waitUntil:"domcontentloaded"});
    await page.getByLabel("Close Tutorial").click({timeout:15000});
    const img = page.locator('img[draggable="false"]');
    await img.waitFor();
    await page.waitForFunction(()=>document.querySelector("img[draggable]")?.naturalWidth);
    await worker.evaluate(async () => activate((await chrome.tabs.query({active:true}))[0]));
    const panel = page.locator('section[aria-label="USC practice loop"]');
    const status = panel.locator("[role=status]");
    const values = () => panel.locator("main input").evaluateAll(inputs=>inputs.map(i=>i.value));
    const click = async(x,y) => {
      const coords = await img.evaluate((i,[x,y])=>{
        const box=i.getBoundingClientRect();
        return [box.left+x*box.width/i.naturalWidth,box.top+y*box.height/i.naturalHeight];
      },[x,y]);
      await page.mouse.click(...coords);
    };
    await panel.waitFor({timeout:5000});
    assert.equal(await panel.getByRole("checkbox").count(),0);
    console.log(await panel.innerText());
    const count = () => worker.evaluate(async () => {
      const [result] = await chrome.scripting.executeScript({
        target: {tabId:(await chrome.tabs.query({active:true}))[0].id},
        func: () => measureRegions(document.querySelector("img[draggable]")).at(-1)?.number
      });
      return result.result;
    });
    assert.equal(await count(),93);
    await click(53,612);
    await click(253+136,850);
    await page.screenshot({path:path.join(home,"range.png")});
    console.log(home, await values(), await status.innerText());
    assert.deepEqual(await values(),["3","5"]);
    const play = panel.locator("#play");
    await play.click();
    await panel.locator("[role=status]").filter({hasNotText:/Looking in|Preparing the practice/}).waitFor({timeout:18000});
    console.log(await status.innerText());
    assert.equal(await status.innerText(),"Could not find chart in USC.");
    execFileSync("python3",["tests/fixture.py",songs]);
    await click(253+53,1390);
    await click(53,612);
    assert.deepEqual(await values(),["3","4"]);
    await play.click();
    await panel.locator("[role=status]").filter({hasNotText:/Looking in|Preparing the practice/}).waitFor({timeout:18000});
    console.log(await status.innerText());
    assert.match(await status.innerText(),/USC launched/);
    await page.getByRole("button",{name:/EXH/}).first().click();
    await panel.locator("#song").filter({hasText:"EXH"}).waitFor({timeout:20000});
    assert.equal(await count(),93);
    const before = await img.boundingBox();
    await page.getByText("+",{exact:true}).first().click();
    await wait(650);
    const after = await img.boundingBox();
    assert.notEqual(after.width,before.width);
    await page.mouse.move(865,500);
    await page.mouse.down();
    await page.mouse.move(590,500,{steps:10});
    await page.mouse.up();
    await wait(400);
    assert.ok((await img.boundingBox()).x < after.x-100);
    assert.deepEqual(await values(),["",""]);
    await click(3*253+135,850);
    await click(3*253+135,850);
    assert.deepEqual(await values(),["11","11"]);
    console.log("Verified 93 measures on MXM and EXH, pan, zoom, single measure and reset");
    await panel.locator("#close").click();
    assert.equal(await panel.count(),0);
    const log = path.join(path.dirname(game),"log_usc-game.txt");
    for (let i=0;i<40;i++) {
      if (fs.existsSync(log) && fs.statSync(log).mtimeMs > fs.statSync(path.join(home,".usc-practice/pid")).mtimeMs &&
          (fs.readFileSync(log,"utf8").match(/Practice loop restarting/g)||[]).length>=2) break;
      await wait(500);
    }
    const logs = fs.readFileSync(log,"utf8");
    assert.ok(fs.statSync(log).mtimeMs >= fs.statSync(path.join(home,".usc-practice/pid")).mtimeMs);
    console.log(logs.split("\n").filter(l=>l.includes("Practice")));
    assert.match(logs,/Practice measures 3-4 \[2600, 4600\)/);
    assert.ok((logs.match(/Practice loop restarting/g)||[]).length>=2);
  } catch (error) {
    console.error(error.message);
    throw error;
  } finally {
    const pid = path.join(home,".usc-practice/pid");
    if (fs.existsSync(pid)) {
      try { process.kill(Number(fs.readFileSync(pid,"utf8")),"SIGTERM"); } catch {}
    }
    await context.close();
  }
  fs.rmSync(home, {recursive:true});
})().catch(e=>{console.error(e);process.exitCode=1});
