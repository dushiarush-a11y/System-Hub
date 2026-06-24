import argparse

from app.ui import run_app


def main() -> None:
    parser = argparse.ArgumentParser(description="System Hub")
    parser.add_argument(
        "--start-minimized",
        action="store_true",
        help="Start hidden in the system tray",
    )
    args = parser.parse_args()
    run_app(start_minimized=args.start_minimized)


if __name__ == "__main__":
    main()
