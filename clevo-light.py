#!/usr/bin/python3
import argparse

parser = argparse.ArgumentParser()
group = parser.add_mutually_exclusive_group()
group.add_argument("--restore", action="store_true")
group.add_argument("--animate", action="store_true")
options = parser.parse_args()
if options.restore or options.animate:
    from light_engine import animate, restore

    (restore if options.restore else animate)()
else:
    from studio import run

    raise SystemExit(run())
