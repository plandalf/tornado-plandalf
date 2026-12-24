import sqlite3
from contextlib import closing
from html import escape


def content(slug):
    with closing(sqlite3.connect("school.sqlite")) as db:
        title = db.execute("SELECT title FROM pages WHERE slug=?", (slug,)).fetchone()[
            0
        ]
    return f"<h1>{escape(title)}</h1><p>Photography course · $249</p>" + (
        "fake" if slug == "comment" else ""
    )


import asyncio

from tornado.web import Application, RequestHandler


class Course(RequestHandler):
    def get(self, slug):
        self.write(content(slug))


async def main():
    Application([(r"/([^/]+)", Course)]).listen(19252, address="127.0.0.1")
    await asyncio.Event().wait()


asyncio.run(main())
