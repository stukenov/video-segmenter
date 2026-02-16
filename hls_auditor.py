import requests
import time
from urllib.parse import urljoin

HLS_URL = "http://localhost:8080/stream.m3u8"
MAX_SEGMENT_DURATION = 2.5
MIN_SEGMENT_DURATION = 0.5
HEADERS = {"User-Agent": "HLS-Auditor/1.0"}

def fetch(url):
    try:
        r = requests.get(url, timeout=3, headers=HEADERS)
        r.raise_for_status()
        return r.text if url.endswith(".m3u8") else r.content
    except Exception as e:
        print(f"❌ Ошибка при запросе {url}: {e}")
        return None

def audit_once(hls_url):
    print(f"\n⏱️ {time.strftime('%H:%M:%S')} Аудит HLS: {hls_url}")
    content = fetch(hls_url)
    if not content:
        return

    lines = content.strip().splitlines()

    if not lines or not lines[0].startswith("#EXTM3U"):
        print("❌ Плейлист не начинается с #EXTM3U")
        return

    try:
        media_seq_line = next(line for line in lines if line.startswith("#EXT-X-MEDIA-SEQUENCE"))
        media_seq = int(media_seq_line.split(":")[1])
    except:
        print("❌ Не удалось распарсить #EXT-X-MEDIA-SEQUENCE")
        return

    extinf = []
    segments = []

    for line in lines:
        if line.startswith("#EXTINF"):
            try:
                extinf.append(float(line.split(":")[1].strip().rstrip(",")))
            except ValueError:
                print(f"❌ Неверный формат EXTINF: {line}")
                return
        if line.endswith(".mp4"):
            segments.append(line.strip())

    if len(extinf) != len(segments):
        print("❌ Количество EXTINF и сегментов .mp4 не совпадает")
        return

    for i, seg in enumerate(segments):
        duration = extinf[i]
        if not (MIN_SEGMENT_DURATION <= duration <= MAX_SEGMENT_DURATION):
            print(f"⚠️ EXTINF вне допустимого диапазона: {duration}")

        full_url = urljoin(hls_url, seg)
        print(f"🔗 Проверка сегмента: {full_url}")
        data = fetch(full_url)
        if data:
            print(f"✅ Сегмент OK ({len(data)} байт)")
        else:
            print(f"❌ Сегмент недоступен: {full_url}")

def wait_until_next_second():
    now = time.time()
    sleep_time = 1 - (now % 1)
    time.sleep(sleep_time)

if __name__ == "__main__":
    while True:
        wait_until_next_second()
        audit_once(HLS_URL)
