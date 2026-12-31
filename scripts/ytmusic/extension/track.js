let previous = '';
let pending = false;

async function sync() {
  if (pending) return;
  const player = document.querySelector('ytmusic-player-bar');
  const audio = document.querySelector('video');
  const title = player?.querySelector('.title')?.textContent.trim();
  const artist = player?.querySelector('.byline a')?.textContent.trim();
  const playing = audio && !audio.paused && !audio.ended && title && artist;
  const image = player?.querySelector('img.image, .thumbnail img, img#img');
  const cover = image?.currentSrc || image?.src || navigator.mediaSession?.metadata?.artwork?.at(-1)?.src;
  const track = playing ? {title, artist, cover: cover?.length < 2048 ? cover : ''} : {};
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
