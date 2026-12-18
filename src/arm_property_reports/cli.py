import argparse
import logging


def main() -> None:
    parser = argparse.ArgumentParser(prog="arm-property-reports")
    parser.add_argument("--verbose", action="store_true")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("catalog")
    subparsers.add_parser("fetch")
    subparsers.add_parser("setup-ocr")
    extract_parser = subparsers.add_parser("extract")
    extract_parser.add_argument("--workers", type=int, default=4)
    extract_parser.add_argument("--force", action="store_true")
    build_parser = subparsers.add_parser("build")
    build_parser.add_argument("--strict-translations", action="store_true")
    translate_parser = subparsers.add_parser("translate")
    translate_parser.add_argument("--offline", action="store_true")
    subparsers.add_parser("qc")
    subparsers.add_parser("docs")
    subparsers.add_parser("snapshot")
    subparsers.add_parser("decompress")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if args.command == "catalog":
        from .catalog import collect

        collect()
    elif args.command == "fetch":
        from .fetch import download_all

        download_all()
    elif args.command == "setup-ocr":
        from .ocr import ensure_models

        ensure_models()
    elif args.command == "extract":
        from .extract import extract_all

        extract_all(workers=args.workers, force=args.force)
    elif args.command == "build":
        from .build import build

        build(strict_translations=args.strict_translations)
    elif args.command == "translate":
        from .translations import translate

        translate(offline=args.offline)
    elif args.command == "qc":
        from .build import print_qc

        print_qc()
    elif args.command == "docs":
        from .docs import generate

        generate()
    elif args.command == "snapshot":
        from .snapshot import snapshot

        snapshot()
    elif args.command == "decompress":
        from .snapshot import decompress

        decompress()
