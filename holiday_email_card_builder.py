#!/usr/bin/env python3
"""Build personalized .eml files with an inline (CID) holiday-card image.

This tool only writes files. It does not send mail and needs no account,
password, SMTP server, or API key.
"""

from __future__ import annotations

import argparse
import csv
import html
import mimetypes
import re
import sys
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from pathlib import Path

SUPPORTED_IMAGES = {"image/png", "image/jpeg", "image/gif", "image/webp"}


def render(template: str, values: dict[str, str]) -> str:
    """Replace {field} placeholders using CSV columns; fail on unknown fields."""
    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in values:
            raise ValueError(f"template placeholder {{{key}}} has no CSV column")
        return values[key]

    return re.sub(r"\{([A-Za-z_][A-Za-z0-9_]*)\}", replace, template)


def safe_filename(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-.")
    return cleaned or "recipient"


def text_to_html(text: str, cid: str, image_alt: str, image_width: int) -> str:
    paragraphs = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = "<br>\n".join(html.escape(line) for line in block.splitlines())
        paragraphs.append(f'<p style="margin:0 0 18px;">{lines}</p>')
    body = "\n".join(paragraphs)
    return f"""<!doctype html>
<html><body style="margin:0;padding:24px;background:#f4f1ea;">
<div style="max-width:680px;margin:0 auto;background:#ffffff;padding:36px;
font-family:Georgia,'Times New Roman',serif;font-size:17px;line-height:1.65;color:#26332e;">
{body}
<p style="margin:28px 0 0;text-align:center;">
<img src="cid:{html.escape(cid, quote=True)}" width="{image_width}"
alt="{html.escape(image_alt, quote=True)}"
style="max-width:100%;height:auto;border:0;">
</p>
</div></body></html>
"""


def build_message(*, row: dict[str, str], template: str, subject: str,
                  sender_name: str, sender_email: str, image_path: Path,
                  image_bytes: bytes, mime_type: str, image_width: int) -> EmailMessage:
    name = row.get("name", "").strip()
    recipient = row.get("email", "").strip()
    if not name or not recipient:
        raise ValueError("each CSV row needs non-empty name and email columns")

    plain = render(template, row).strip() + "\n"
    message = EmailMessage()
    message["Subject"] = render(subject, row)
    message["To"] = formataddr((name, recipient))
    if sender_email:
        message["From"] = formataddr((sender_name, sender_email)) if sender_name else sender_email
    message.set_content(plain)

    cid = make_msgid(domain="holiday-card.local")
    message.add_alternative(
        text_to_html(plain, cid[1:-1], "Holiday greeting card", image_width),
        subtype="html",
    )
    maintype, subtype = mime_type.split("/", 1)
    message.get_payload()[1].add_related(
        image_bytes, maintype=maintype, subtype=subtype,
        cid=cid, filename=image_path.name,
    )
    return message


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", required=True, type=Path, help="CSV with name,email columns")
    parser.add_argument("--template", required=True, type=Path, help="Plain-text template, e.g. Dear {name},")
    parser.add_argument("--image", required=True, type=Path, help="Local PNG/JPEG/GIF/WebP card")
    parser.add_argument("--out", required=True, type=Path, help="Output directory for .eml files")
    parser.add_argument("--subject", default="Season's greetings")
    parser.add_argument("--from-name", default="")
    parser.add_argument("--from-email", default="", help="Optional From address written into files only")
    parser.add_argument("--image-width", type=int, default=620)
    args = parser.parse_args(argv)

    try:
        mime_type = mimetypes.guess_type(args.image.name)[0] or ""
        if mime_type not in SUPPORTED_IMAGES:
            raise ValueError(f"unsupported image type: {mime_type or 'unknown'}")
        template = args.template.read_text(encoding="utf-8")
        image_bytes = args.image.read_bytes()
        with args.csv.open(newline="", encoding="utf-8-sig") as handle:
            rows = [{k: (v or "").strip() for k, v in row.items() if k}
                    for row in csv.DictReader(handle)]
        if not rows:
            raise ValueError("CSV contains no recipient rows")
        args.out.mkdir(parents=True, exist_ok=True)
        for index, row in enumerate(rows, 1):
            message = build_message(
                row=row, template=template, subject=args.subject,
                sender_name=args.from_name, sender_email=args.from_email,
                image_path=args.image, image_bytes=image_bytes,
                mime_type=mime_type, image_width=args.image_width,
            )
            target = args.out / f"{index:03d}-{safe_filename(row['name'])}.eml"
            target.write_bytes(message.as_bytes())
            print(target)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
