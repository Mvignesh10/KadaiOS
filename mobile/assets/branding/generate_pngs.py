"""Export the existing KadaiOS vectors with a local Chrome or Chromium binary."""

import argparse
import base64
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory


BRANDING = Path(__file__).resolve().parent
EXPORTS = (
    ("logo-primary.svg", "logo-primary.png", 640, 720),
    ("logo-horizontal.svg", "logo-horizontal.png", 960, 240),
    ("wordmark.svg", "wordmark.png", 640, 136),
    ("icon.svg", "icon-512.png", 512, 512),
    ("icon-light.svg", "icon-light-256.png", 256, 256),
    ("icon-dark.svg", "icon-dark-256.png", 256, 256),
    ("icon-monochrome.svg", "icon-monochrome-256.png", 256, 256),
    ("icon-android-1024.svg", "android-icon-1024.png", 1024, 1024),
    ("icon-adaptive-foreground.svg", "android-adaptive-foreground-1024.png", 1024, 1024),
    ("android-adaptive-background.svg", "android-adaptive-background-1024.png", 1024, 1024),
    ("icon-adaptive-monochrome.svg", "android-adaptive-monochrome-1024.png", 1024, 1024),
    ("splash-logo.svg", "splash-logo.png", 400, 400),
    ("favicon.svg", "favicon-32.png", 32, 32),
    ("favicon.svg", "favicon-48.png", 48, 48),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", required=True, help="Path to a local Chrome or Chromium executable")
    args = parser.parse_args()
    items = [
        (target, width, height, base64.b64encode((BRANDING / source).read_bytes()).decode("ascii"))
        for source, target, width, height in EXPORTS
    ]
    with TemporaryDirectory(prefix="kadaios-brand-") as temp:
        page = Path(temp) / "render.html"
        page.write_text(
            '<meta charset="utf-8"><pre id="result"></pre><script>'
            f'const items = {json.dumps(items)};'
            """
            const result = document.getElementById('result');
            Promise.all(items.map(async ([filename, width, height, svg]) => {
              const image = new Image();
              image.src = 'data:image/svg+xml;base64,' + svg;
              await image.decode();
              const canvas = document.createElement('canvas');
              canvas.width = width;
              canvas.height = height;
              canvas.getContext('2d').drawImage(image, 0, 0, width, height);
              return [filename, canvas.toDataURL('image/png').split(',')[1]];
            })).then(
              images => { result.textContent = JSON.stringify(Object.fromEntries(images)); },
              error => { result.textContent = 'Export failed: ' + error.message; }
            );
            </script>
            """,
            encoding="utf-8",
        )
        rendered = subprocess.run(
            [
                args.browser, "--headless", "--disable-gpu", "--no-first-run",
                "--disable-background-networking", "--disable-component-update",
                f"--user-data-dir={Path(temp) / 'profile'}", "--virtual-time-budget=15000",
                "--dump-dom", page.as_uri(),
            ],
            check=True,
            capture_output=True,
            encoding="utf-8",
            timeout=60,
        )
    result = re.search(r'<pre id="result">(.*?)</pre>', rendered.stdout, re.DOTALL)
    if not result or not result[1].startswith("{"):
        raise RuntimeError(result[1] if result else "Browser returned no export results")
    images = json.loads(result[1])
    if images.keys() != {item[0] for item in items}:
        raise RuntimeError("Browser did not return every branding asset")
    for filename, encoded in images.items():
        (BRANDING / filename).write_bytes(base64.b64decode(encoded, validate=True))
        print(f"Exported {filename}")


if __name__ == "__main__":
    main()
