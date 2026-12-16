const songPage = /^https:\/\/sdvx\.dev\/song\/(\d+)\/?(?:[?#]|$)/;

async function activate(tab) {
  if (!songPage.test(tab.url)) {
    await chrome.action.setBadgeText({tabId: tab.id, text: "SONG"});
    await chrome.action.setTitle({tabId: tab.id, title: "Open a song on sdvx.dev first"});
    return;
  }
  await chrome.action.setBadgeText({tabId: tab.id, text: ""});
  await chrome.action.setTitle({tabId: tab.id, title: "Select a USC practice loop"});
  await chrome.scripting.executeScript({target: {tabId: tab.id}, files: ["measures.js", "picker.js"]});
}

chrome.action.onClicked.addListener(activate);
chrome.runtime.onMessage.addListener((request, sender, reply) => {
  const id = songPage.exec(sender.url)?.[1];
  if (!id || sender.frameId !== 0 || sender.id !== chrome.runtime.id ||
      request?.action !== "play" || request.song !== id) return;
  // Keep the native session alive while USC owns the temporary chart files.
  const port = chrome.runtime.connectNative("dev.sdvx.usc_practice");
  let answered = false;
  port.onMessage.addListener(result => {
    answered = true;
    reply(result);
  });
  port.onDisconnect.addListener(() => {
    const error = chrome.runtime.lastError;
    if (!answered) reply({error: error ? "USC helper unavailable. Run the local installer." :
      "USC helper closed before confirming practice."});
  });
  port.postMessage(request);
  return true;
});
