import argparse
import http.client
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


DEFAULT_REQUESTS_COUNT = 10
CHUNK_SIZE = 64 * 1024


class SpeedCheckError(Exception):
    pass


def measure_download_speed(url, count, timeout):
    total_bytes = 0
    total_time = 0.0
    headers = {
        "User-Agent": "SpeedCheckCLI/1.0",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    }

    for attempt in range(1, count + 1):
        request = urllib.request.Request(url, headers=headers, method="GET")
        start_time = time.perf_counter()

        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                downloaded = 0
                while True:
                    chunk = response.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    downloaded += len(chunk)
        except (
            urllib.error.URLError,
            TimeoutError,
            OSError,
            http.client.HTTPException,
            ValueError,
        ) as exc:
            raise SpeedCheckError(f"Запрос #{attempt} не выполнен: {exc}") from exc

        elapsed = time.perf_counter() - start_time
        total_bytes += downloaded
        total_time += elapsed
        print(
            f"[{attempt}/{count}] Скачано: {downloaded / (1024 * 1024):.2f} МиБ "
            f"за {elapsed:.3f} с"
        )

    return {
        "requests_count": count,
        "total_bytes": total_bytes,
        "total_time": total_time,
        "average_time": total_time / count,
        "speed_mbps": total_bytes * 8 / total_time / 1_000_000 if total_time else 0.0,
        "speed_mib_per_sec": total_bytes / (1024 * 1024) / total_time
        if total_time
        else 0.0,
    }


def parse_args():
    parser = argparse.ArgumentParser(
        description="Измерение скорости скачивания по URL."
    )
    parser.add_argument("url", help="URL для скачивания (HTTP или HTTPS)")
    parser.add_argument(
        "-n",
        "--count",
        type=int,
        default=DEFAULT_REQUESTS_COUNT,
        help=f"Количество последовательных запросов (по умолчанию: {DEFAULT_REQUESTS_COUNT})",
    )
    parser.add_argument(
        "-t",
        "--timeout",
        type=float,
        default=30.0,
        help="Таймаут одного запроса в секундах (по умолчанию: 30)",
    )
    args = parser.parse_args()

    try:
        parsed_url = urllib.parse.urlsplit(args.url)
        valid_url = parsed_url.scheme in {"http", "https"} and bool(parsed_url.netloc)
    except ValueError:
        valid_url = False

    if not valid_url:
        parser.error("укажите корректный URL с протоколом http:// или https://")
    if args.count <= 0:
        parser.error("количество запросов должно быть больше нуля")
    if args.timeout <= 0:
        parser.error("таймаут должен быть больше нуля")

    return args


def main():
    args = parse_args()
    print(f"Замер скорости для: {args.url}")
    print(f"Количество последовательных запросов: {args.count}\n")

    try:
        stats = measure_download_speed(args.url, args.count, args.timeout)
    except SpeedCheckError as exc:
        print(f"\nОшибка выполнения: {exc}", file=sys.stderr)
        return 1

    print("\n--- Результаты ---")
    print(f"Выполнено запросов:      {stats['requests_count']}")
    print(
        f"Общий объём данных:      {stats['total_bytes']} байт "
        f"({stats['total_bytes'] / (1024 * 1024):.2f} МиБ)"
    )
    print(f"Общее время загрузки:    {stats['total_time']:.3f} с")
    print(f"Среднее время запроса:   {stats['average_time']:.3f} с")
    print(
        f"Средняя скорость:        {stats['speed_mbps']:.2f} Мбит/с (Mbps) | "
        f"{stats['speed_mib_per_sec']:.2f} МиБ/с (MiB/s)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
