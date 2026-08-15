import argparse

from videorag.ingest.pipeline import ingest_video


def cmd_ingest(args: argparse.Namespace) -> None:
    def on_progress(step: str) -> None:
        print(f"[{step}]")

    video_id = ingest_video(args.path, on_progress=on_progress)
    print(f"video_id={video_id}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="videorag")
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest_parser = subparsers.add_parser("ingest", help="Ingest a video file")
    ingest_parser.add_argument("path")
    ingest_parser.set_defaults(func=cmd_ingest)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
