const host = 'dev.syharipf.ytmusic';
let queue = Promise.resolve();

function publish(track) {
  queue = queue.catch(() => {}).then(async () => {
    const result = await chrome.runtime.sendNativeMessage(host, track);
    if (!result.ok) throw new Error('Unable to update the profile');
  });
  return queue;
}

async function badge() {
  const {enabled} = await chrome.storage.local.get('enabled');
  await chrome.action.setBadgeText({text: enabled ? 'ON' : ''});
}

chrome.action.onClicked.addListener(async () => {
  const {enabled} = await chrome.storage.local.get('enabled');
  if (enabled) await publish({});
  await chrome.storage.local.set({enabled: !enabled, owner: null});
  await badge();
});

chrome.runtime.onMessage.addListener((track, sender, reply) => {
  if (sender.origin !== 'https://music.youtube.com' || !sender.tab) return;
  (async () => {
    const {enabled, owner} = await chrome.storage.local.get(['enabled', 'owner']);
    if (!enabled || (!track.title && owner !== sender.tab.id)) return;
    await publish(track);
    await chrome.storage.local.set({owner: track.title ? sender.tab.id : null});
    await badge();
  })().then(() => reply({ok: true}), () => {
    chrome.action.setBadgeText({text: '!'});
    reply({ok: false});
  });
  return true;
});

chrome.tabs.onRemoved.addListener(async id => {
  const {owner} = await chrome.storage.local.get('owner');
  if (id === owner) {
    await publish({});
    await chrome.storage.local.set({owner: null});
  }
});
chrome.runtime.onStartup.addListener(badge);
