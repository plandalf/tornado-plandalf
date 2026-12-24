# Plandalf for Tornado

Setup guide with screenshots: https://plandalf.com/docs/frameworks/tornado

Add a Buy button, inline Checkout or Deadline timer. Sellers need a [Plandalf account](https://plandalf.com). Free for your first $2k in sales.

## Start a new app

In an empty directory with Python 3.11 or later download [tornado_plandalf-1.0.0-py3-none-any.whl](https://github.com/plandalf/tornado-plandalf/releases/download/v1.0.0/tornado_plandalf-1.0.0-py3-none-any.whl). With uv installed run

```sh
uv venv
. .venv/bin/activate
uv pip install tornado_plandalf-1.0.0-py3-none-any.whl
```

Create `app.py`. Replace YOUR-ORG with your shop subdomain.

```python
import asyncio
from tornado.web import Application, RequestHandler
from tornado_plandalf import Settings, setup

shop = Settings(host="YOUR-ORG.plandalf.dev", mode="test", everywhere=False)

class Course(RequestHandler):
    def get(self):
        self.render("course.html")

async def main():
    app = Application([(r"/", Course)], template_path=".", **setup(shop))
    app.listen(8000, address="127.0.0.1")
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
```

Create `course.html` alongside app.py and replace course with your Checkout slug.

```html
<!doctype html><title>Course</title><body>
{% module PlandalfBuyButton(link="course", label="Join now") %}
{% module PlandalfScripts() %}
</body>
```

Run `python app.py` and open http://127.0.0.1:8000/. Use `{% module PlandalfInlineCheckout(link="course") %}` or `{% module PlandalfDeadlineTimer(timer="spring") %}` before the script call.

With RequestHandler.render and a closing body tag the elements can also insert the script automatically. Keep PlandalfScripts last in the base template for plain pages with everywhere enabled or to pass nonce=. Keep modules outside fragment caches. For existing modules merge tornado_plandalf.ui_modules into your ui_modules dictionary and pass plandalf=shop to Application. Merge tornado_plandalf.sources(shop.host) into your public response policy.

## Options

- Checkout link (`link`) accepts a slug or the final path segment of a pasted HTTP or HTTPS link. Button text (`label`) is required on Buy buttons.
- Opens as (`frame`) defaults to modal (Centred box). Other values are slideout (Panel from the side), bottom (Sheet from the bottom) and fullscreen (Full screen).
- Checkout size (`size`) accepts standard, compact, wide or fullscreen. Alignment (`align`) accepts left, center (Centre) or right. The first value is the default. CSS class (`css`) defaults to plandalf-buy. The starter style is used until you enter your own class.
- Timer slug (`timer`) is optional on a button and required for a Deadline timer. Deadline timers need your shop’s own Plandalf host. Shows as (`frame`) accepts inline (In the page, default), bar (Floating bar) or banner (Strip at the top of the page).
- Mode (`mode`) accepts live or test. Omit for the site default. **Add your site's address in Plandalf under Settings > Advanced > Test domains and connect a Stripe test account. Without both the checkout is live even when you choose Test.**

The host defaults to admin.plandalf.dev and must be a subdomain of plandalf.dev. The default mode is live. Visitors’ browsers load the async script `https://<host>/js/plandalf-sdk.js` once on pages with elements or on every page if enabled (off by default). No server requests to Plandalf or API keys are needed. See [content security policy](https://plandalf.com/docs/help/troubleshooting#csp).

For static records call `tornado_plandalf.check_element(filename, kind, options)` at build time with buy, inline or timer. Skip absent records. Invalid elements raise ValueError.

## Removal

Stop the server. Remove template calls, package imports and registration, then run `uv pip uninstall tornado-plandalf`. Restart and clear cached pages.

Tested with Tornado 6.6.2 on Python 3.11.15, 3.12.13 and 3.13.12. With the wheel installed run `python -m unittest discover tests` from the source directory.

MIT · Plandalf · https://github.com/plandalf/tornado-plandalf
