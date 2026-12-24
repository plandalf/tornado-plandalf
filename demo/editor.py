import json
import secrets
import sqlite3
from contextlib import closing
from pathlib import Path

from pydantic import ValidationError

from tornado_plandalf import BuyButton, DeadlineTimer, InlineCheckout, Settings, core

password = Path("../admin.private")
if not password.exists():
    password.touch(mode=0o600, exist_ok=False)
    password.write_text(secrets.token_urlsafe(18))


groups = [
    (
        "buy",
        "Buy button",
        BuyButton,
        [
            ("link", "Checkout link", None, core.LINK),
            ("label", "Button text", None, ""),
            ("frame", "Opens as", core.OPEN, ""),
            ("size", "Checkout size", core.SIZE, ""),
            ("timer", "Timer slug", None, core.TIMER),
            ("align", "Alignment", core.ALIGN, ""),
            ("css", "CSS class", None, core.CSS),
            ("mode", "Mode", core.MODE, core.NOTE),
        ],
    ),
    (
        "inline",
        "Inline Checkout",
        InlineCheckout,
        [
            ("link", "Checkout link", None, core.LINK),
            ("mode", "Mode", core.MODE, core.NOTE),
        ],
    ),
    (
        "timer",
        "Deadline timer",
        DeadlineTimer,
        [
            ("timer", "Timer slug", None, core.TIMER),
            ("frame", "Shows as", core.SHOW, ""),
        ],
    ),
]
slugs = ["buy", "inline", "timer", "plain", "comment"]
dbfile = "school.sqlite"
with closing(sqlite3.connect(dbfile)) as db, db:
    db.execute(
        "CREATE TABLE IF NOT EXISTS pages(slug TEXT PRIMARY KEY,title TEXT,buy TEXT,inline TEXT,timer TEXT)"
    )
    db.execute("CREATE TABLE IF NOT EXISTS shop(id INTEGER PRIMARY KEY, data TEXT)")
    db.execute(
        "INSERT OR IGNORE INTO shop VALUES (1,?)",
        (
            json.dumps(
                {
                    "host": "webflow-review-studio.plandalf.dev",
                    "mode": "test",
                    "everywhere": False,
                }
            ),
        ),
    )
    link = "photography-course-bundle-ZJqYbR5lP36"
    for slug in slugs:
        db.execute(
            "INSERT OR IGNORE INTO pages VALUES (?,?,?,?,?)",
            (
                slug,
                "Aperture School",
                json.dumps({"link": link, "label": "Join now"})
                if slug == "buy"
                else None,
                json.dumps({"link": link}) if slug == "inline" else None,
                json.dumps({"timer": "spring"}) if slug == "timer" else None,
            ),
        )


def read(slug):
    with closing(sqlite3.connect(dbfile)) as db:
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM pages WHERE slug=?", (slug,)).fetchone()
        if not row:
            raise KeyError(slug)
        page = dict(row)
        for key, _, _, _ in groups:
            if page[key]:
                page[key] = json.loads(page[key])
        return page, json.loads(
            db.execute("SELECT data FROM shop WHERE id=1").fetchone()[0]
        )


def edit(slug, form=None):
    page, config = read(slug)
    values = {"title": page["title"], **config}
    for key, _, model, fields in groups:
        defaults = model.model_construct().model_dump()
        for field, *_ in fields:
            values[key + "_" + field] = (page[key] or {}).get(
                field, defaults.get(field, "Buy now" if field == "label" else "")
            )
    errors = {}
    if form is not None:
        values = {k: str(form.get(k, "")) for k in values}
        values["everywhere"] = "everywhere" in form

        def check(prefix, model, data):
            try:
                return model.model_validate(data).model_dump_json()
            except ValidationError as exc:
                for err in exc.errors():
                    errors[prefix + err["loc"][0]] = err["msg"].removeprefix(
                        "Value error, "
                    )

        shop = check(
            "", Settings, {k: values[k] for k in ("host", "mode", "everywhere")}
        )
        saved = []
        for key, _, model, fields in groups:
            data = {field: values[key + "_" + field] for field, *_ in fields}
            saved.append(
                check(key + "_", model, data) if data[fields[0][0]].strip() else None
            )
        if not errors:
            with closing(sqlite3.connect(dbfile)) as db, db:
                db.execute(
                    "UPDATE pages SET title=?,buy=?,inline=?,timer=? WHERE slug=?",
                    (values["title"], *saved, slug),
                )
                db.execute("UPDATE shop SET data=? WHERE id=1", (shop,))

            return None
    return {
        "slugs": slugs,
        "slug": slug,
        "values": values,
        "groups": groups,
        "errors": errors,
        "core": core,
    }


def authorized(header):
    import base64

    auth = b"Basic " + base64.b64encode(b"admin:" + password.read_bytes())
    return secrets.compare_digest((header or "").encode(), auth)


def public(slug):
    page, config = read(slug)
    page["comment"] = (
        '<button data-plandalf-present="fake">' if slug == "comment" else ""
    )
    return page, config


def policy(host):
    from tornado_plandalf import sources

    return "default-src 'self'; " + "; ".join(
        key + " " + " ".join(values) for key, values in sources(host).items()
    )
