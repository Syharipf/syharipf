let previous = '';
let pending = false;

function currentTrack() {
  const player = document.querySelector('ytmusic-player-bar');
  const media = document.querySelector('#movie_player video, video.html5-main-video') ||
    [...document.querySelectorAll('video, audio')].find(el => !el.paused && !el.ended);
  const session = navigator.mediaSession;
  const active = media ? !media.paused && !media.ended :
    session?.playbackState === 'playing' || !!player?.querySelector('#play-pause-button[state="playing"]');
  if (!active || !player) return {};

  const meta = session?.metadata;
  const title = player.querySelector('.title')?.textContent.trim() || meta?.title;
  const artist = player.querySelector('.byline a')?.textContent.trim() || meta?.artist ||
    player.querySelector('.byline')?.textContent.split('•')[0].trim();
  if (!title || !artist) return {};
  const image = player.querySelector('img.image, .thumbnail img, img#img');
  const cover = image?.currentSrc || image?.src || meta?.artwork?.at(-1)?.src;
  return {title, artist, cover: cover?.length < 2048 ? cover : ''};
}

async function sync() {
  if (pending || !chrome.runtime?.id) return;
  const track = currentTrack();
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

let timer;
function scheduleSync() {
  clearTimeout(timer);
  timer = setTimeout(sync, 1200);
}
chrome.storage.onChanged.addListener(changes => {
  if (changes.enabled) {
    previous = '';
    if (changes.enabled.newValue) scheduleSync();
  }
});
for (const event of ['playing', 'pause', 'ended', 'loadedmetadata']) {
  document.addEventListener(event, scheduleSync, true);
}
setInterval(sync, 10000);
scheduleSync();
