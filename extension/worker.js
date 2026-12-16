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
  chrome.runtime.sendNativeMessage("dev.sdvx.usc_practice", request)
    .then(reply, () => reply({error: "USC helper unavailable. Run the local installer."}));
  return true;
});
