#!/usr/bin/env python3
"""Opt-in native messaging host for the local YouTube Music tab."""
import base64
from datetime import datetime, timedelta, timezone
from html import escape
from http.client import HTTPSConnection, HTTPException
from pathlib import Path
from urllib.parse import urlsplit
import json
import struct
import subprocess
import sys
from unicodedata import east_asian_width, combining
from math import sin, cos

REPO = 'repos/Syharipf/syharipf'
BRANCH = 'music-output'
FILE = f'{REPO}/contents/assets/profile/music.svg'


def fit_line(text, limit):
    width = 0
    for i, char in enumerate(text):
        width += 0 if combining(char) else 2 if east_asian_width(char) in ('W', 'F') else 1
        if width > limit:
            return text[:i].rstrip() + '…'
    return text


def artwork(url):
    """Only fetch bounded raster thumbnails from YouTube, without redirects."""
    try:
        parts = urlsplit(url)
        if parts.scheme != 'https' or parts.netloc not in {
            'lh3.googleusercontent.com', 'yt3.googleusercontent.com',
            'i.ytimg.com', 'i1.ytimg.com', 'yt3.ggpht.com',
        }:
            return None
        conn = HTTPSConnection(parts.hostname, timeout=5)
        try:
            conn.request('GET', parts.path + ('?' + parts.query if parts.query else ''))
            response = conn.getresponse()
            if response.status != 200:
                return None
            data = response.read(300001)
        finally:
            conn.close()
        if len(data) <= 300000:
            if data.startswith(b'\xff\xd8\xff'):
                return 'jpeg', data
            if data.startswith(b'\x89PNG\r\n\x1a\n'):
                return 'png', data
            if data.startswith(b'RIFF') and data[8:12] == b'WEBP':
                return 'webp', data
    except (HTTPException, OSError, ValueError):
        pass
    return None


def card(track):
    title = ' '.join(track.get('title', '').split())
    artist = ' '.join(track.get('artist', '').split())
    playing = bool(title and artist)
    now = datetime.now(timezone(timedelta(hours=7)))
    if not playing:
        title, artist = 'My playlist', 'Open on YouTube Music ↗'
    cover = artwork(track.get('cover', '')) if playing else (
        'jpeg', (Path(__file__).resolve().parents[2] / 'assets/profile/playlist.jpg').read_bytes())
    sleeve = ''
    if cover:
        mime, data = cover
        encoded = base64.b64encode(data).decode('ascii')
        sleeve = f'''<clipPath id="sleeve"><rect x="15" y="22" width="146" height="146" rx="8"/></clipPath>
<image x="15" y="22" width="146" height="146" clip-path="url(#sleeve)"
 preserveAspectRatio="xMidYMid slice" href="data:image/{mime};base64,{encoded}"/>
<rect x="15" y="22" width="146" height="146" rx="8" fill="none" stroke="#b5e6ff" stroke-opacity=".4"/>'''
    status = f'Playing · {now:%H:%M} WIB' if playing else 'Playback idle'
    bars = []
    for i in range(39):
        height = 5 + int((51 if playing else 13) * abs(sin(i*.47) * cos(i*.16)))
        bars.append(f'<rect x="{654+i*6}" y="{94-height/2}" width="3" height="{height}" '
                    f'rx="1.5" style="animation-delay:-{i*.13:.2f}s"/>')
    rings = ''.join(f'<circle r="{r}" fill="none" stroke="#8baace" opacity=".21"/>' for r in range(38, 72, 5))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="920" height="190" viewBox="0 0 920 190"
  font-family="ui-monospace,monospace" class="{'playing' if playing else 'idle'}">
<title>YouTube Music · {escape(title)} · {escape(artist)}</title>
<style>
@media(prefers-reduced-motion:no-preference){{
 .playing #bars rect{{transform-origin:center;transform-box:fill-box;animation:pulse .72s ease-in-out infinite alternate}}
 .idle #grooves{{animation:spin 26s linear infinite}}
 .idle #bars rect{{transform-origin:center;transform-box:fill-box;animation:pulse 2.5s ease-in-out infinite alternate}}
 .playing #grooves{{animation:spin 8s linear infinite}}
 #stars{{animation:glow 3s ease-in-out infinite alternate}}
 @keyframes glow{{to{{opacity:.42}}}}
 @keyframes spin{{to{{transform:rotate(360deg)}}}}
 @keyframes pulse{{to{{transform:scaleY(.26)}}}}
}}
</style>
<defs>
 <linearGradient id="night" x2="0" y2="1"><stop stop-color="#101b30"/><stop offset="1" stop-color="#081321"/></linearGradient>
 <linearGradient id="signal"><stop stop-color="#6ae3ce"/><stop offset="1" stop-color="#b3a4ee"/></linearGradient>
 <linearGradient id="wax" x2=".8" y2="1"><stop stop-color="#304967"/><stop offset=".5" stop-color="#0b1121"/><stop offset="1" stop-color="#1e3656"/></linearGradient>
 <pattern id="sea" width="104" height="23" patternUnits="userSpaceOnUse">
  <text y="10" font-size="11" fill="#578cb0">-- ·  ~_  .  --</text>
  <text y="21" font-size="10" fill="#427795">  .──   _   · ─</text>
 </pattern>
 <clipPath id="info"><rect x="205" width="430" height="190"/></clipPath>
</defs>
<rect x=".5" y=".5" width="919" height="189" rx="12" fill="url(#night)" stroke="#273e58"/>
<path d="M1 146Q112 129 250 164T560 160T919 137V178Q919 189 907 189H13Q1 189 1 178Z" fill="url(#sea)" opacity=".47"/>
<g transform="translate({125 if cover else 99} 95) scale({.88 if cover else 1})">
 <circle r="79" fill="url(#wax)" stroke="#466584"/>
 <g id="grooves">{rings}
  <path d="M-64 -18A67 67 0 0 1 -35 -57M62 22A66 66 0 0 1 39 53" stroke="#accde8" opacity=".65" fill="none" stroke-width="2"/>
  <text x="-9" y="-47" fill="#80dfd5" font-size="12">+ ·</text>
 </g>
 <circle r="33" fill="#284b65"/><circle r="23" fill="#101c2c"/>
 <path d="M-12 -4q12 -13 24 0M-12 5q12 13 24 0" fill="none" stroke="#85ded6" stroke-width="2"/>
 <circle r="3" fill="#d4eafa"/>
</g>
{sleeve}
<g clip-path="url(#info)">
 <circle cx="219" cy="44" r="12" fill="#ee657a"/><circle cx="219" cy="44" r="8" fill="none" stroke="#fff"/>
 <path d="M217 40l6 4-6 4Z" fill="#fff"/>
 <text x="241" y="50" fill="#c1d7ed" font-size="17">YouTube Music</text>
 <text x="206" y="100" fill="#eff6ff" font-size="26" font-weight="700">{escape(fit_line(title, 25))}</text>
 <text x="207" y="134" fill="#94cbd5" font-size="17">{escape(fit_line(artist, 38))}</text>
</g>
<g id="stars" fill="#86aecd" font-size="15"><text x="656" y="44">✦</text><text x="851" y="35">· +</text><text x="803" y="59">·</text></g>
<g id="bars" fill="url(#signal)">{''.join(bars)}</g>
<text x="770" y="147" text-anchor="middle" fill="#a6bad1" font-size="15">{status}</text>
</svg>'''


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
