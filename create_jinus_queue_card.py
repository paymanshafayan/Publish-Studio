import argparse
import json
import shutil
from pathlib import Path

JINUS_QUEUE_READY = Path(r"C:\projects\jinus-v1.1.0\mailbox110\publish-queue\ready")
JINUS_QUEUE_MEDIA = Path(r"C:\projects\jinus-v1.1.0\mailbox110\publish-queue\media")


def main():
    parser = argparse.ArgumentParser(description="Create a valid Jinus 1.1.0 publish-queue card.")
    parser.add_argument("--id", required=True, help="Unique card ID (e.g. reel-gta6-key-cloner-tr)")
    parser.add_argument("--title", required=True, help="Card title")
    parser.add_argument("--video", required=True, help="Local path to final .mp4 video")
    parser.add_argument("--cover", required=True, help="Local path to final .jpg cover")
    parser.add_argument("--scheduled-for", required=True, help="ISO-8601 timestamp with +03:00 (e.g. 2026-12-03T17:00:00+03:00)")
    parser.add_argument("--caption", required=True, help="Post caption text")
    parser.add_argument("--language", default="tr", help="Language code (default: tr)")
    parser.add_argument("--platform", default="instagram", help="Target platform (default: instagram)")
    parser.add_argument("--account-id", default="6b0e6f55293fb3cb1dea3852", help="Zernio accountId")
    args = parser.parse_args()

    video_path = Path(args.video)
    cover_path = Path(args.cover)
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")
    if not cover_path.exists():
        raise FileNotFoundError(f"Cover not found: {cover_path}")

    JINUS_QUEUE_READY.mkdir(parents=True, exist_ok=True)
    JINUS_QUEUE_MEDIA.mkdir(parents=True, exist_ok=True)

    shutil.copy2(video_path, JINUS_QUEUE_MEDIA / video_path.name)
    shutil.copy2(cover_path, JINUS_QUEUE_MEDIA / cover_path.name)

    card = {
        "id": args.id,
        "PostId": args.id,
        "Title": args.title,
        "title": args.title,
        "type": "reel",
        "language": args.language,
        "VideoUrl": str(video_path),
        "CoverImage": str(cover_path),
        "cover_path": str(cover_path),
        "media": [
            {
                "type": "video",
                "path": str(video_path),
                "previewPath": str(cover_path),
            }
        ],
        "ScheduledAt": args.scheduled_for,
        "scheduled_at": args.scheduled_for,
        "scheduledFor": args.scheduled_for,
        "publishAt": args.scheduled_for,
        "timezone": "Europe/Nicosia",
        "platforms": [
            {
                "platform": args.platform,
                "accountId": args.account_id,
            }
        ],
        "Caption": args.caption,
        "caption": args.caption,
        "status": "ready",
    }

    out_card = JINUS_QUEUE_READY / f"{args.id}.json"
    out_card.write_text(json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Created Jinus queue card: {out_card}")


if __name__ == "__main__":
    main()
