"""GIF 匯出工具（需要 Pillow）

    python tools/export.py
    然後用瀏覽器開啟 http://127.0.0.1:8766/tools/export.html

網頁負責把遊戲畫面逐格畫出來，這支程式負責合成 GIF，存到 gif/ 資料夾。
"""
import base64
import io
import json
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
NAME = re.compile(r"(ox|moto|safari|tesla)/[a-z0-9_]+")


def make_gif(path, frames, ms):
    images = [Image.open(io.BytesIO(base64.b64decode(f.split(",", 1)[1]))).convert("RGBA") for f in frames]
    # 全部影格共用同一組調色盤，避免閃爍；第 255 色保留給透明
    sample = images[:: max(1, len(images) // 8)]
    w, h = images[0].size
    sheet = Image.new("RGB", (w, h * len(sample)))
    for i, im in enumerate(sample):
        sheet.paste(im.convert("RGB"), (0, h * i), im.getchannel("A"))
    palette = sheet.quantize(255)
    colors = (palette.getpalette() + [0] * 768)[:765] + [255, 0, 255]
    out, transparent = [], False
    for im in images:
        q = im.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE)
        q.putpalette(colors)
        holes = im.getchannel("A").point(lambda a: 255 if a < 128 else 0)
        if holes.getbbox():
            q.paste(255, mask=holes)
            transparent = True
        out.append(q)
    extra = {"transparency": 255, "disposal": 2} if transparent else {"disposal": 1}
    path.parent.mkdir(parents=True, exist_ok=True)
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0, optimize=False, **extra)


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path != "/save" or not NAME.fullmatch(data["name"]):
            return self.send_error(400)
        path = ROOT / "gif" / f"{data['name']}.gif"
        make_gif(path, data["frames"], data["ms"])
        print("saved", path.relative_to(ROOT), path.stat().st_size // 1024, "KB", flush=True)
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("http://127.0.0.1:8766/tools/export.html", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8766), partial(Handler, directory=str(ROOT))).serve_forever()
