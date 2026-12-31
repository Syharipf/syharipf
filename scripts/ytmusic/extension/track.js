let previous = '';
let pending = false;

async function sync() {
  if (pending) return;
  const player = document.querySelector('ytmusic-player-bar');
  const audio = document.querySelector('video');
  const title = player?.querySelector('.title')?.textContent.trim();
  const artist = player?.querySelector('.byline a')?.textContent.trim();
  const playing = audio && !audio.paused && !audio.ended && title && artist;
  const track = playing ? {title, artist} : {};
  const key = JSON.stringify(track);
  if (previous === key) return;
  pending = true;
  try {
    const response = await chrome.runtime.sendMessage(track);
    if (response?.ok) previous = key;
  } finally {
    pending = false;
  }
}

chrome.storage.onChanged.addListener(changes => { if (changes.enabled) previous = ''; });
setInterval(sync, 10000);
