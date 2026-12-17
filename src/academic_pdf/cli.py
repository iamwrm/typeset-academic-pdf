"""Build a standalone academic manuscript with Tectonic."""
import argparse

from . import __version__, build_pdf, init_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="LaTeX (.tex) or experimental Markdown (.md, prompt-memo or article)")
    parser.add_argument("-o", "--output", help="PDF path (default: next to the source)")
    parser.add_argument("--init", action="store_true", help="Create a new starter before building")
    parser.add_argument("--include", action="append", default=[], metavar="FILE",
                        help="Stage an extra file relative to the manuscript, repeat as needed")
    parser.add_argument("--no-cache", action="store_true", help="Skip reading and writing build records")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args()
    try:
        if args.init:
            init_source(args.source)
        print(build_pdf(args.source, args.output, include=args.include, cache=not args.no_cache))
    except (ValueError, OSError, RuntimeError) as error:
        parser.exit(1, f"academic-pdf: {error}\n")
