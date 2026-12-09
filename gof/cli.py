"""命令行入口：python -m gof <logo|disclaimer|concat> ..."""
import argparse
import sys

from . import concat, disclaimer, logo


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m gof", description="《无尽冬日》素材包装与拼接")
    sub = ap.add_subparsers(dest="command", required=True)
    for module in (logo, disclaimer, concat):
        module.add_parser(sub)
    a = ap.parse_args(argv)
    a.func(a)
