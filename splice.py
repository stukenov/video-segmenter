import subprocess
import os

def segment_mp4_precise(input_file, output_dir):
    """
    Разделяет видеофайл на фрагментированные MP4-сегменты по 1 секунде.
    Каждый сегмент содержит заголовки, необходимые для потоковой передачи.
    """

    os.makedirs(output_dir, exist_ok=True)

    output_template = os.path.join(output_dir, "segment_%03d.mp4")

    command = [
        "ffmpeg",
        "-i", input_file,
        "-c:v", "libx264",
        "-preset", "ultrafast",            # Максимально быстрая обработка
        "-tune", "zerolatency",            # Подходит для потоковой передачи
        "-g", "30",                         # GOP: 30 кадров (примерно 1s при 30fps)
        "-keyint_min", "30",
        "-sc_threshold", "0",              # Отключить автоопределение сцен
        "-force_key_frames", "expr:gte(t,n_forced*1)",  # Ключевые кадры каждые 1 сек.
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "frag_keyframe+empty_moov+default_base_moof",
        "-f", "segment",
        "-segment_time", "1",              # Каждый сегмент = 1 секунда
        "-reset_timestamps", "1",
        output_template
    ]

    print("🚀 Запуск команды ffmpeg:")
    print(" ".join(command))
    subprocess.run(command, check=True)
    print("✅ Сегментация завершена. Сегменты сохранены в:", output_dir)


if __name__ == "__main__":
    # Пример: input.mp4 -> segments/segment_000.mp4, segment_001.mp4, ...
    input_video = "input.mp4"
    output_folder = "segments"

    segment_mp4_precise(input_video, output_folder)
