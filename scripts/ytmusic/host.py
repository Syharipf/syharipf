#!/usr/bin/env python3
"""Opt-in native messaging host for the local YouTube Music tab."""
import base64
from datetime import datetime, timedelta, timezone
from html import escape
import json
import struct
import subprocess
import sys
import textwrap

REPO = 'repos/Syharipf/syharipf'
BRANCH = 'music-output'
FILE = f'{REPO}/contents/assets/profile/music.svg'


def card(track):
    title = ' '.join(track.get('title', '').split())
    artist = ' '.join(track.get('artist', '').split())
    if not title or not artist:
        title, artist = 'Playback idle', 'Open my YouTube Music playlist'
    else:
        now = datetime.now(timezone(timedelta(hours=7)))
        artist = f'{textwrap.shorten(artist, 31, placeholder="…")} · {now:%d %b %H:%M} WIB'
    bars = []
    for i, height in enumerate([16, 28, 50, 32, 19, 42, 68, 53, 26, 40, 18, 30, 14]):
        bars.append(f'<rect x="{722 + i * 11}" y="{86-height/2}" width="6" height="{height}" '
                    f'rx="3" style="animation-delay:-{i*.17:.2f}s"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="920" height="172" viewBox="0 0 920 172" font-family="monospace">
<title>YouTube Music · {escape(title)}</title>
<style>@media(prefers-reduced-motion:no-preference){{g rect{{transform-origin:center;transform-box:fill-box;animation:pulse 1s ease-in-out infinite alternate}} @keyframes pulse{{to{{transform:scaleY(.36)}}}}}}</style>
<defs>
  <linearGradient id="case"><stop stop-color="#192140"/><stop offset="1" stop-color="#082839"/></linearGradient>
  <radialGradient id="disc"><stop stop-color="#252747"/><stop offset=".8" stop-color="#090e20"/><stop offset="1" stop-color="#21355a"/></radialGradient>
</defs>
<path d="M86 0H892L920 28V144L892 172H86A86 86 0 0 1 86 0" fill="url(#case)"/>
<g transform="translate(86 86)">
  <circle r="76" fill="url(#disc)" stroke="#577193"/>
  <circle r="63" fill="none" stroke="#8d8ebc" stroke-width="13" stroke-dasharray="1 4" opacity=".32"/>
  <circle r="49" fill="none" stroke="#464d76"/>
  <circle r="31" fill="#e27a9d"/><circle r="22" fill="#0d1730"/>
  <path d="M-6 -11L12 0L-6 11Z" fill="#fff"/>
</g>
<text x="190" y="47" fill="#79ebd8" font-size="16">❯ YouTube Music</text>
<text x="190" y="94" fill="#edf5ff" font-weight="bold" font-size="23">{escape(title[:34] + ('…' if len(title)>34 else ''))}</text>
<text x="190" y="130" fill="#a8bfdb" font-size="15">{escape(artist[:54])}</text>
<g fill="#b591ef">{''.join(bars)}</g></svg>'''


def api(endpoint, payload=None):
    args = ['gh', 'api', endpoint]
    if payload is not None:
        args.extend(['--method', 'PUT' if endpoint == FILE else 'POST', '--input', '-'])
    result = subprocess.run(args, input=json.dumps(payload), text=True, capture_output=True, timeout=25, check=True)
    return json.loads(result.stdout)


def publish(track):
    branches = api(f'{REPO}/git/matching-refs/heads/{BRANCH}')
    if not any(b['ref'] == f'refs/heads/{BRANCH}' for b in branches):
        head = api(f'{REPO}/git/ref/heads/main')
        api(f'{REPO}/git/refs', {'ref': f'refs/heads/{BRANCH}', 'sha': head['object']['sha']})
    current = api(f'{FILE}?ref={BRANCH}')
    content = card(track).encode()
    if base64.b64decode(current['content']) != content:
        api(FILE, {'message': 'Update playback status', 'branch': BRANCH, 'sha': current['sha'],
                   'content': base64.b64encode(content).decode()})


if __name__ == '__main__':
    try:
        length, = struct.unpack('=I', sys.stdin.buffer.read(4))
        if not 0 < length < 8192:
            raise ValueError('Invalid message length')
        publish(json.loads(sys.stdin.buffer.read(length)))
        result = b'{"ok":true}'
    except (ValueError, KeyError, AttributeError, OSError, struct.error, subprocess.SubprocessError):
        result = b'{"ok":false}'
    sys.stdout.buffer.write(struct.pack('=I', len(result)) + result)
