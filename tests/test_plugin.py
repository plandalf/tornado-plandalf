import unittest

from tornado.testing import AsyncHTTPTestCase

from tornado_plandalf import BuyButton, DeadlineTimer, InlineCheckout, Settings


class Options(unittest.TestCase):
    def test_invalid(self):
        for host in [
            "plandalf.dev",
            "-a.plandalf.dev",
            "x.plandalf.dev.evil",
            "x.plandalf.dev/",
            "<x>.plandalf.dev",
        ]:
            with self.assertRaisesRegex(ValueError, "host"):
                Settings(host=host)
        for link in [
            "",
            None,
            "javascript:foo",
            "https://x/",
            "a b",
            "https://user@evil/ok",
            "<svg>",
        ]:
            with self.assertRaisesRegex(ValueError, "Checkout link"):
                InlineCheckout(link=link)
        for opts in [
            {"size": "full"},
            {"frame": "evil"},
            {"align": "abc"},
            {"timer": "<tag>"},
            {"mode": "foo"},
        ]:
            with self.assertRaises(ValueError):
                BuyButton(link="x", label="Join", **opts)
        with self.assertRaisesRegex(ValueError, "Button text"):
            BuyButton(link="x", label=" ")
        with self.assertRaisesRegex(ValueError, "Timer slug"):
            DeadlineTimer(timer="https://x/y")

    def test_defaults(self):
        self.assertEqual(Settings(mode=None, host=None, everywhere=None), Settings())
        self.assertEqual(
            InlineCheckout(link=" &nbsp;https://example.org/c/slug-1_/?x#y ").link,
            "slug-1_",
        )


class Elements(unittest.TestCase):
    def test_plain(self):
        from tornado_plandalf import Page

        page = Page()
        self.assertFalse(page.scripts())
        with self.assertRaisesRegex(ValueError, "BuyButton"):
            page.buy_button(label="test")
        button = page.buy_button(
            link="x", label="<script>", timer="spring", css='x" onclick="foo'
        )
        self.assertIn("&lt;script&gt;", button)
        self.assertNotIn("background", button)
        self.assertIn('data-plandalf-apply-promo="spring"', button)
        self.assertIn('data-plandalf-mode="live"', page.inline_checkout(link="abc"))
        self.assertIn(
            'data-plandalf-frame="bar"',
            page.deadline_timer(timer="x", frame="bar"),
        )
        self.assertIn('nonce="&quot;"', page.scripts(nonce='"'))
        self.assertFalse(page.scripts())
        self.assertIn("admin.plandalf.dev", Page({"everywhere": True}).scripts())

    def test_files_and_policy(self):
        from tornado_plandalf import check_element, sources

        for record in [{}, {"link": "<bad>"}]:
            with self.assertRaisesRegex(ValueError, "page.json"):
                check_element("page.json", "inline", record)
        with self.assertRaises(ValueError):
            sources("bad")
        policy = sources()
        self.assertEqual([5, 5, 6, 2, 1, 2, 5], list(map(len, policy.values())))
        for endpoint in (
            "https://api.stripe.com",
            "https://*.paypal.com",
            "https://fonts.googleapis.com",
            "https://fonts.gstatic.com",
            "https://countdown.plandalf.dev",
        ):
            self.assertIn(endpoint, policy["connect-src"])
        self.assertIn("https://*.r2.cloudflarestorage.com", policy["img-src"])
        self.assertIn("'unsafe-inline'", policy["style-src-attr"])


class ModuleTest(AsyncHTTPTestCase):
    def get_app(self):
        from tornado.template import DictLoader
        from tornado.web import Application, RequestHandler

        from tornado_plandalf import setup

        with self.assertRaises(ValueError):
            setup({"host": "bad"})

        class Course(RequestHandler):
            def get(self):
                self.render("course.html")

        loader = DictLoader(
            {
                "course.html": """<body>
        {% module PlandalfBuyButton(link="a", label="<x>") %}
        {% module PlandalfBuyButton(link="b", label="B") %}
        {% module PlandalfInlineCheckout(link="c") %}
        {% module PlandalfDeadlineTimer(timer="t") %}
        </body>"""
            }
        )
        return Application(
            [("/", Course)], template_loader=loader, **setup({"mode": "test"})
        )

    def test_automatic(self):
        for _ in range(2):
            html = self.fetch("/").body.decode()
            self.assertEqual(html.count("<script async"), 1)
            self.assertEqual(html.count("<button"), 2)
            self.assertIn("&lt;x&gt;", html)
            self.assertIn('data-plandalf-mode="test"', html)
