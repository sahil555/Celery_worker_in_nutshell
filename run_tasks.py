import argparse
import json

from tasks import fetch_open_data, filter_records, process_data, summarize_numbers


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the sample Celery tasks.")
    parser.add_argument(
        "--worker",
        action="store_true",
        help="Send tasks through Redis to a running Celery worker instead of executing locally.",
    )
    parser.add_argument(
        "--include-open-data",
        action="store_true",
        help="Also fetch live weather, cricket (if configured), and vulnerability data.",
    )
    parser.add_argument("--timeout", type=float, default=30, help="Worker result timeout in seconds.")
    parser.add_argument("--latitude", type=float, default=51.5072)
    parser.add_argument("--longitude", type=float, default=-0.1276)
    options = parser.parse_args()

    examples = [
        (process_data, ("  celery   makes background work simple  ",)),
        (summarize_numbers, ([12, 8, 19, 5, 11],)),
        (
            filter_records,
            ([{"name": "Ada", "active": True}, {"name": "Linus", "active": False}], "active", True),
        ),
    ]
    if options.include_open_data:
        examples.append((fetch_open_data, (options.latitude, options.longitude)))

    try:
        for task, args in examples:
            if options.worker:
                result = task.apply_async(args=args).get(timeout=options.timeout)
            else:
                result = task.apply(args=args).get(propagate=True)
            print(f"{task.name}: {json.dumps(result, indent=2, default=str)}")
    except Exception as error:
        print(f"Task run failed: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())