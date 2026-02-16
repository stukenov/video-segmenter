import http.server
import socketserver
import os
import random
import shutil
import threading
import time
from urllib.parse import urlparse

# Настройки
SEGMENT_SRC_DIR = "segments"
WORK_DIR = "work"
SEGMENT_DURATION = 1  # сек
PORT = 8080

media_sequence = 0
live_segments = []  # список [("1715364211.mp4", 1715364211)]
last_generated = 0

os.makedirs(WORK_DIR, exist_ok=True)

def write_playlist():
    if not live_segments:
        return

    playlist_path = os.path.join(WORK_DIR, "stream.m3u8")
    try:
        with open(playlist_path, "w", encoding="utf-8") as f:
            f.write("#EXTM3U\n")
            f.write("#EXT-X-VERSION:7\n")
            f.write("#EXT-X-TARGETDURATION:2\n")

            try:
                first_seq = int(live_segments[0][0].split(".")[0])
            except (IndexError, ValueError):
                first_seq = 0

            f.write(f"#EXT-X-MEDIA-SEQUENCE:{first_seq}\n")

            for fname, _ in live_segments:
                f.write(f"#EXTINF:{SEGMENT_DURATION:.3f},\n")
                f.write(f"{fname}\n")

        print(f"📄 Плейлист обновлён: {playlist_path}")
    except Exception as e:
        print(f"❌ Не удалось записать плейлист: {e}")


def segment_scheduler():
    """Генерирует сегменты каждую секунду и обновляет плейлист"""
    global media_sequence, live_segments, last_generated

    while True:
        now = int(time.time())
        if now == last_generated:
            time.sleep(0.1)
            continue

        last_generated = now
        segment_name = f"{now}.mp4"
        dst_path = os.path.join(WORK_DIR, segment_name)

        if not os.path.exists(dst_path):
            src_files = [f for f in os.listdir(SEGMENT_SRC_DIR) if f.endswith(".mp4")]
            if not src_files:
                print("❌ Нет исходных сегментов в папке.")
                time.sleep(1)
                continue

            random_src = os.path.join(SEGMENT_SRC_DIR, random.choice(src_files))
            tmp_path = dst_path + ".tmp"

            try:
                shutil.copyfile(random_src, tmp_path)
                os.replace(tmp_path, dst_path)
                live_segments.append((segment_name, now))
                media_sequence += 1
                print(f"🟢 {time.strftime('%H:%M:%S')} Сгенерирован сегмент: {segment_name}")
            except Exception as e:
                print(f"❌ Ошибка при копировании сегмента: {e}")

        # Удаление сегментов старше 10 секунд
        threshold = now - 60
        updated_segments = []
        for name, timestamp in live_segments:
            if timestamp < threshold:
                try:
                    os.remove(os.path.join(WORK_DIR, name))
                    print(f"🗑️ Удалён устаревший сегмент: {name}")
                except FileNotFoundError:
                    pass
            else:
                updated_segments.append((name, timestamp))

        live_segments = updated_segments

        # Обновление плейлиста
        write_playlist()

        time.sleep(0.1)

class HLSHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urlparse(self.path).path

        if parsed_path == "/stream.m3u8":
            playlist_path = os.path.join(WORK_DIR, "stream.m3u8")
            if os.path.exists(playlist_path):
                self.send_response(200)
                self.send_header("Content-Type", "application/vnd.apple.mpegurl")
                self.end_headers()
                with open(playlist_path, "rb") as f:
                    shutil.copyfileobj(f, self.wfile)
            else:
                self.send_error(404, "Плейлист пока не создан")

        elif parsed_path.startswith("/work/"):
            segment_name = os.path.basename(parsed_path)
            segment_path = os.path.join(WORK_DIR, segment_name)

            if os.path.isfile(segment_path):
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                fs = os.stat(segment_path)
                self.send_header("Content-Length", str(fs.st_size))
                self.send_header("Accept-Ranges", "bytes")
                self.end_headers()
                with open(segment_path, "rb") as f:
                    shutil.copyfileobj(f, self.wfile)
            else:
                print(f"❌ Сегмент не найден: {segment_path}")
                self.send_error(404)  # безопасно без кириллицы
        else:
            print(f"❌ Файл не найден")
            self.send_error(404)

def run_server():
    handler = HLSHandler
    with socketserver.TCPServer(("", PORT), handler) as httpd:
        print(f"🚀 HLS-сервер запущен: http://localhost:{PORT}/stream.m3u8")
        httpd.serve_forever()

if __name__ == "__main__":
    threading.Thread(target=segment_scheduler, daemon=True).start()
    run_server()
