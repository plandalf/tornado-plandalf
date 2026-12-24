import asyncio
from pathlib import Path

from editor import authorized, edit, policy, public, read, slugs
from jinja2 import Environment, FileSystemLoader
from tornado.web import Application, HTTPError, RequestHandler

from tornado_plandalf import Settings, setup

templates = Path(__file__).parent / "templates"
editor = Environment(loader=FileSystemLoader(templates), autoescape=True)


class Editor(RequestHandler):
    def get(self, slug="buy"):
        self.set_header("Cache-Control", "no-store")
        if not authorized(self.request.headers.get("Authorization")):
            self.set_status(401)
            self.set_header("WWW-Authenticate", "Basic")
            return
        if slug not in slugs:
            raise HTTPError(404)
        form = None
        if self.request.method == "POST":
            if self.request.headers.get("Origin") != "http://127.0.0.1:19252":
                raise HTTPError(403)
            form = {k: self.get_body_argument(k) for k in self.request.body_arguments}
        ctx = edit(slug, form)
        if ctx is None:
            self.settings["plandalf"] = Settings(**read(slug)[1])
            self.redirect("/editor/" + slug, status=303)
            return
        if ctx["errors"]:
            self.set_status(422)
        self.write(editor.get_template("edit.html").render(**ctx))

    post = get


class Course(RequestHandler):
    def get(self, slug):
        if slug not in slugs:
            raise HTTPError(404)
        page, shop = public(slug)
        self.set_header("Cache-Control", "no-store")
        self.set_header("Content-Security-Policy", policy(shop["host"]))
        self.render("page.html", page=page)


async def main():
    app = Application(
        [(r"/editor", Editor), (r"/editor/([^/]+)", Editor), (r"/([^/]+)", Course)],
        template_path=str(templates),
        **setup(read("buy")[1]),
    )
    app.listen(19252, address="127.0.0.1")
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
