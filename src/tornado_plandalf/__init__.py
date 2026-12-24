from typing import Literal

from markupsafe import Markup
from pydantic import BaseModel, ConfigDict, StrictBool, field_validator
from tornado.web import UIModule

from . import core
from .csp import sources as sources


class Options(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        str_strip_whitespace=True,
        revalidate_instances="always",
    )

    @field_validator("*", mode="before")
    @classmethod
    def defaults(cls, value, info):
        field = cls.model_fields[info.field_name]
        if value is None and not field.is_required():
            return field.default
        return value


class Settings(Options):
    host: str = "admin.plandalf.dev"
    mode: Literal["live", "test"] = "live"
    everywhere: StrictBool = False

    @field_validator("host")
    @classmethod
    def host_name(cls, value: str) -> str:
        return core.settings_for({"host": value})[0]


class InlineCheckout(Options):
    link: str
    mode: Literal["", "test", "live"] = ""

    @field_validator("link", mode="before")
    @classmethod
    def checkout_link(cls, value) -> str:
        link = core.slug(value, True)
        if not link:
            raise ValueError(core.LINK_ERROR)
        return link


class BuyButton(InlineCheckout):
    label: str
    frame: Literal["modal", "slideout", "bottom", "fullscreen"] = "modal"
    size: Literal["standard", "compact", "wide", "fullscreen"] = "standard"
    timer: str = ""
    align: Literal["left", "center", "right"] = "left"
    css: str = "plandalf-buy"

    @field_validator("label", mode="before")
    @classmethod
    def button_text(cls, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(core.LABEL_ERROR)
        return value

    @field_validator("timer")
    @classmethod
    def optional_timer(cls, value):
        if value and not core.slug(value):
            raise ValueError(core.TIMER_ERROR)
        return value


class DeadlineTimer(Options):
    timer: str
    frame: Literal["inline", "bar", "banner"] = "inline"

    @field_validator("timer", mode="before")
    @classmethod
    def timer_slug(cls, value):
        timer = core.slug(value)
        if not timer:
            raise ValueError(core.TIMER_ERROR)
        return timer


class Page:
    """Keep one helper per document when building HTML without templates."""

    def __init__(self, settings=None):
        self.settings = Settings.model_validate({} if settings is None else settings)
        self.needed = self.settings.everywhere
        self.sent = False

    def _draw(self, kind, model, options):
        data = model.model_validate(options).model_dump()
        result = core.render(kind, data, self.settings.model_dump())
        if not result:
            raise ValueError(f"Invalid {model.__name__} options")
        self.needed = True
        return Markup(result)

    def buy_button(self, **options):
        """Open a Plandalf Checkout from a button."""
        return self._draw("button", BuyButton, options)

    def inline_checkout(self, **options):
        """Show a Plandalf Checkout in the page."""
        return self._draw("inline", InlineCheckout, options)

    def deadline_timer(self, **options):
        """Show a Plandalf Deadline timer."""
        return self._draw("timer", DeadlineTimer, options)

    def scripts(self, nonce=None):
        if self.sent or not self.needed:
            return Markup()
        self.sent = True
        return Markup(core.script(self.settings.model_dump(), nonce))


def check_element(filename, kind, options):
    """Validate a required element in a static record before publication."""
    try:
        return {"buy": BuyButton, "inline": InlineCheckout, "timer": DeadlineTimer}[
            kind
        ].model_validate(options)
    except (KeyError, ValueError) as exc:
        raise ValueError(f"{filename}: {kind}: {exc}") from exc


class _Element(UIModule):
    @property
    def page(self):
        if not hasattr(self.handler, "_plandalf_page"):
            self.handler._plandalf_page = Page(self.handler.settings.get("plandalf"))
        return self.handler._plandalf_page

    def html_body(self):
        # Tornado visits every active module once after rendering the document.
        return self.page.scripts()


class PlandalfBuyButton(_Element):
    def render(self, **options):
        return self.page.buy_button(**options)


class PlandalfInlineCheckout(_Element):
    def render(self, **options):
        return self.page.inline_checkout(**options)


class PlandalfDeadlineTimer(_Element):
    def render(self, **options):
        return self.page.deadline_timer(**options)


class PlandalfScripts(_Element):
    def render(self, nonce=None):
        return self.page.scripts(nonce)


ui_modules = {
    module.__name__: module
    for module in (
        PlandalfBuyButton,
        PlandalfInlineCheckout,
        PlandalfDeadlineTimer,
        PlandalfScripts,
    )
}


def setup(settings=None):
    """Pass these keyword arguments to Application at startup."""
    return {"plandalf": Page(settings).settings, "ui_modules": ui_modules.copy()}
