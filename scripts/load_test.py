import argparse
import concurrent.futures
import time
import urllib.request


def main():
    parser = argparse.ArgumentParser(description="Small standard-library HTTP load test")
    parser.add_argument("--url", default="http://localhost:8003/health")
    parser.add_argument("--seconds", type=int, default=30)
    parser.add_argument("--workers", type=int, default=20)
    args = parser.parse_args()
    deadline = time.time() + args.seconds
    counts = {"ok": 0, "error": 0}

    def request():
        try:
            with urllib.request.urlopen(args.url, timeout=3) as response:
                return response.status == 200
        except Exception:
            return False

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        while time.time() < deadline:
            futures = [pool.submit(request) for _ in range(args.workers)]
            for future in futures:
                counts["ok" if future.result() else "error"] += 1
    print(f"completed={sum(counts.values())} ok={counts['ok']} errors={counts['error']}")


if __name__ == "__main__":
    main()
