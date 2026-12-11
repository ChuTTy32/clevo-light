"""Command-line entry point for the desktop app and user service."""

import argparse


def main():
    parser = argparse.ArgumentParser(description="Clevo Light keyboard backlight controls")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--restore", action="store_true", help="Restore the saved lighting profile")
    group.add_argument("--animate", action="store_true", help="Run the saved animated effect")
    options = parser.parse_args()
    if options.restore:
        from .engine import restore

        restore()
        return 0
    if options.animate:
        from .engine import animate

        animate()
        return 0

    from .ui.studio import run

    return run()


if __name__ == "__main__":
    raise SystemExit(main())
