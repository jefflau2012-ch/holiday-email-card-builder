# Holiday Email Card Builder

A small Python standard-library CLI that turns a CSV list, a plain-text
message template, and a local greeting-card image into personalized `.eml`
files. The card is embedded in the HTML body with a CID reference, so it
appears inside the message instead of only as a separate attachment.

**It only writes files.** It does not send email and needs no mail account,
password, SMTP server, or API key. Open and review every generated file in
your own mail app before deciding whether to send it.

## Why I built it

Holiday greetings to business contacts are repetitive, but a generic image
attachment looks careless. This tool keeps the personal name, readable text,
and card layout together while leaving sending entirely under the user's
control.

## Requirements

- Python 3.10 or newer
- No third-party packages

## Usage

Prepare a CSV with at least `name,email`, a template containing placeholders
such as `{name}`, and your own PNG, JPEG, GIF, or WebP card.

```bash
python3 holiday_email_card_builder.py \
  --csv examples/contacts.csv \
  --template examples/template.txt \
  --image card.png \
  --out output \
  --subject "Merry Christmas and Happy New Year"
```

Optional flags: `--from-name`, `--from-email`, and `--image-width`. Any extra
CSV column can be used in the template or subject, for example `{company}`.
Unknown placeholders cause a clear error instead of silently producing a bad
message.

The example contacts are fictional and use `example.com`. Never commit a real
customer list to a public repository.

## Test

```bash
python3 -m unittest discover -s tests -v
```

## 中文说明

这个小工具把 CSV 名字、邮件模板和本地贺卡图片生成一封封 `.eml` 文件，
图片以内嵌方式显示在正文里。它只生成文件，不发送邮件，也不接触账号、
密码或 API key。真实客户名单不要放进公开仓库。

## Development note

Built for a real small-business workflow with AI assistance, then tested
locally. It is intentionally narrow rather than a bulk-mail platform.

## License

MIT
