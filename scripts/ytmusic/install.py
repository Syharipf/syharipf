"""Register the local browser bridge after loading the unpacked extension."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("extension_id", help="ID shown by the browser's extensions page")
parser.add_argument("--browser", choices=["brave", "chrome", "chromium"], default="brave")
args = parser.parse_args()
if len(args.extension_id) != 32 or set(args.extension_id) - set("abcdefghijklmnop"):
    parser.error("Expected a 32-character Chromium extension ID")
profiles = {"brave": "BraveSoftware/Brave-Browser", "chrome": "google-chrome", "chromium": "chromium"}
directory = Path.home() / ".config" / profiles[args.browser] / "NativeMessagingHosts"
directory.mkdir(parents=True, exist_ok=True)
manifest = {
    "name": "dev.syharipf.ytmusic",
    "description": "YouTube Music profile card",
    "path": str(Path(__file__).resolve().with_name("host.py")),
    "type": "stdio",
    "allowed_origins": [f"chrome-extension://{args.extension_id}/"],
}
target = directory / (manifest["name"] + ".json")
target.write_text(json.dumps(manifest, indent=2))
print(target)
