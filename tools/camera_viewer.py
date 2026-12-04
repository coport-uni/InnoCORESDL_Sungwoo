"""Browser-based 2x2 live viewer for the bench's Hikvision RTSP cameras.

Each camera is decoded in its own thread with OpenCV (FFmpeg backend) and
re-served as MJPEG over HTTP, so any browser on the LAN can watch all four
without a local display.

Usage:
    python tools/camera_viewer.py                    # sub stream, :8090
    python tools/camera_viewer.py --stream main --port 8090
    then open http://<this-host>:8090/

The camera password is read from ``$RTSP_PASS`` or prompted; it is never
taken from the command line.

Requires ``opencv-python`` (or ``opencv-python-headless``) built with
FFmpeg.
"""

import argparse
import getpass
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote

import cv2
import numpy as np

DEFAULT_HOSTS = (
    "192.168.0.24",
    "192.168.0.94",
    "192.168.0.199",
    "192.168.0.250",
)
DEFAULT_USER = "admin"
DEFAULT_PORT = 8090
RTSP_PORT = 554
STREAM_CHANNELS = {"main": "101", "sub": "102"}
JPEG_QUALITY = 80
RECONNECT_DELAY_S = 3.0
STALE_AFTER_S = 5.0
SERVE_INTERVAL_S = 1.0 / 30
PLACEHOLDER_SIZE = (360, 640)  # (height, width)
TEXT_SCALE = 1.0
TEXT_THICKNESS = 2
TEXT_ORIGIN = (20, 50)
TEXT_COLOR = (255, 255, 255)


def _placeholder_jpeg(text):
    """Return a black JPEG frame with ``text`` written on it."""
    img = np.zeros((*PLACEHOLDER_SIZE, 3), dtype=np.uint8)
    cv2.putText(
        img,
        text,
        TEXT_ORIGIN,
        cv2.FONT_HERSHEY_SIMPLEX,
        TEXT_SCALE,
        TEXT_COLOR,
        TEXT_THICKNESS,
    )
    return cv2.imencode(".jpg", img)[1].tobytes()


class CameraWorker(threading.Thread):
    """Keeps the latest JPEG of one RTSP camera, reconnecting on failure."""

    def __init__(self, index, host, url):
        super().__init__(daemon=True, name=f"cam{index}")
        self.index = index
        self.host = host
        self.url = url
        self.lock = threading.Lock()
        self.jpeg = _placeholder_jpeg(f"cam{index} {host}: connecting")
        self.last_frame_t = 0.0
        self.status = "connecting"

    def run(self):
        os.environ.setdefault(
            "OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp"
        )
        params = [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
        while True:
            cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG)
            if not cap.isOpened():
                self._set_status("no signal (open failed)")
                time.sleep(RECONNECT_DELAY_S)
                continue
            self.status = "live"
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                jpeg = cv2.imencode(".jpg", frame, params)[1].tobytes()
                with self.lock:
                    self.jpeg = jpeg
                    self.last_frame_t = time.time()
            cap.release()
            self._set_status("no signal (stream lost)")
            time.sleep(RECONNECT_DELAY_S)

    def _set_status(self, text):
        self.status = text
        with self.lock:
            self.jpeg = _placeholder_jpeg(
                f"cam{self.index} {self.host}: {text}"
            )

    def latest(self):
        """Return ``(jpeg_bytes, frame_timestamp)``."""
        with self.lock:
            return self.jpeg, self.last_frame_t


def _index_html(workers):
    cells = "\n".join(
        f'<figure><img src="/stream/{w.index}" alt="cam{w.index}">'
        f"<figcaption>cam{w.index} &middot; {w.host}</figcaption></figure>"
        for w in workers
    )
    return f"""<!doctype html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bench Cameras</title>
<style>
  body {{ margin: 0; background: #111; color: #ddd; font: 14px sans-serif; }}
  main {{ display: grid; grid-template-columns: repeat(2, 1fr);
          gap: 4px; padding: 4px; }}
  @media (max-width: 800px) {{ main {{ grid-template-columns: 1fr; }} }}
  figure {{ margin: 0; position: relative; background: #000; }}
  img {{ width: 100%; display: block; aspect-ratio: 16 / 9;
         object-fit: contain; }}
  figcaption {{ position: absolute; left: 6px; top: 4px;
                background: rgba(0,0,0,.6); padding: 2px 6px; }}
</style></head>
<body><main>
{cells}
</main></body></html>
"""


def make_handler(workers):
    by_index = {w.index: w for w in workers}
    page = _index_html(workers).encode()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, "text/html; charset=utf-8", page)
            elif self.path.startswith("/stream/"):
                self._stream(self.path.rsplit("/", 1)[-1])
            elif self.path == "/status":
                body = "\n".join(
                    f"cam{w.index} {w.host} {w.status}" for w in workers
                )
                self._send(200, "text/plain", body.encode())
            else:
                self._send(404, "text/plain", b"not found")

        def _send(self, code, ctype, body):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _stream(self, key):
            worker = by_index.get(int(key)) if key.isdigit() else None
            if worker is None:
                self._send(404, "text/plain", b"no such camera")
                return
            self.send_response(200)
            self.send_header(
                "Content-Type", "multipart/x-mixed-replace; boundary=frame"
            )
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            last_sent = None
            try:
                while True:
                    jpeg, t = worker.latest()
                    if t and time.time() - t > STALE_AFTER_S:
                        jpeg = _placeholder_jpeg(
                            f"cam{worker.index} {worker.host}: stalled"
                        )
                    if jpeg is not last_sent:
                        self.wfile.write(
                            b"--frame\r\nContent-Type: image/jpeg\r\n"
                            + f"Content-Length: {len(jpeg)}\r\n\r\n".encode()
                            + jpeg
                            + b"\r\n"
                        )
                        last_sent = jpeg
                    time.sleep(SERVE_INTERVAL_S)
            except (BrokenPipeError, ConnectionResetError):
                pass

    return Handler


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("hosts", nargs="*", default=list(DEFAULT_HOSTS))
    ap.add_argument("--user", default=DEFAULT_USER)
    ap.add_argument("--stream", choices=STREAM_CHANNELS, default="sub")
    ap.add_argument("--bind", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = ap.parse_args()

    password = os.environ.get("RTSP_PASS") or getpass.getpass(
        "camera password: "
    )
    cred = f"{quote(args.user, safe='')}:{quote(password, safe='')}"
    channel = STREAM_CHANNELS[args.stream]
    workers = [
        CameraWorker(
            i,
            host,
            f"rtsp://{cred}@{host}:{RTSP_PORT}/Streaming/Channels/{channel}",
        )
        for i, host in enumerate(args.hosts, 1)
    ]
    for w in workers:
        w.start()

    server = ThreadingHTTPServer((args.bind, args.port), make_handler(workers))
    server.daemon_threads = True
    print(f"viewer on http://{args.bind}:{args.port}/ ({args.stream} stream)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
