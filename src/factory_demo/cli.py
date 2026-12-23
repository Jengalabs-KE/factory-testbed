"""Command line: python3 -m factory_demo.cli <command> ..."""

import argparse
import json
import sys

from factory_demo import dates, paging, textutil


def build_parser():
    parser = argparse.ArgumentParser(prog="factory-demo")
    sub = parser.add_subparsers(dest="command", required=True)

    slug = sub.add_parser("slug", help="print the slug of TEXT")
    slug.add_argument("text")

    pages = sub.add_parser("pages", help="print how many pages TOTAL items need")
    pages.add_argument("total", type=int)
    pages.add_argument("--per-page", type=int, default=10)

    days = sub.add_parser("days", help="print the days between two dates")
    days.add_argument("first")
    days.add_argument("second")
    days.add_argument("--json", action="store_true", help="print one JSON object")
    return parser


def main(argv=None, out=None):
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    if args.command == "slug":
        print(textutil.slugify(args.text), file=out)
    elif args.command == "pages":
        print(paging.page_count(args.total, args.per_page), file=out)
    elif args.command == "days":
        count = dates.days_between(args.first, args.second)
        if args.json:
            result = {"first": args.first, "second": args.second, "days": count}
            print(json.dumps(result), file=out)
        else:
            print(count, file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
