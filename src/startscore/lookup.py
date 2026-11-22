import argparse
import json
import sys

from startscore.data_loader import DataError, load_data
from startscore.scoring import evaluate
from startscore.tools import get_market_data, get_startup_info


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m startscore.lookup",
        description="Look at startup data and scores without the LLM.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("startup", help="show a startup profile").add_argument("startup_id")
    commands.add_parser("market", help="show market data for a sector").add_argument("sector")
    commands.add_parser("score", help="show the score of a startup").add_argument("startup_id")
    return parser


def run(args: argparse.Namespace, data: dict) -> dict:
    if args.command == "startup":
        return get_startup_info(args.startup_id, data)
    if args.command == "market":
        return get_market_data(args.sector, data)
    info = get_startup_info(args.startup_id, data)
    if "error" in info:
        return info
    market = get_market_data(info["sector"], data)
    return {"startup_id": info["id"], "name": info["name"], **evaluate(info, market)}


def main(argv: list[str]) -> int:
    args = build_parser().parse_args(argv)
    try:
        data = load_data()
    except DataError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    result = run(args, data)
    print(json.dumps(result, indent=2))
    return 1 if "error" in result else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))