"""One Placement Screenshot per Placement slide, taken off Yellow Slate's own site.

No third party and no terms problem: the site belongs to Yellow Slate. The run drives
its own headless browser because the listing's pagination carries no URL — the page
controls have no `href` and a `?page=N` parameter does nothing — so a later page can
only be reached by clicking.

A Campus is found by the slug in its card's anchor, never by matching its name on the
page: two schools on one listing can read almost alike, and only the slug tells them
apart. Wherever that slug turns up, page four and all, is where the picture is taken
and what the run writes down (ADR 0006). The crop is the box those anchors span, for
the reasons in ADR 0018.
"""

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import Error as BrowserProblem
from playwright.sync_api import sync_playwright

HOSTS = ("yellowslate.com", "www.yellowslate.com")
# Yellow Slate's pages ask Facebook, Microsoft Clarity, Google Tag Manager and Google
# Ads for things, and the school photos come from Yellow Slate's own CDN. Letting only
# its own hosts answer is CLAUDE.md's "opens yellowslate.com and nothing else" made
# real: the page still looks like itself, and a Monthly Run never shows up in anyone
# else's numbers.
OURS = "yellowslate"
VIEWPORT = {"width": 1280, "height": 900}
# A card is a few hundred points wide on the page and the picture has to carry a
# Client's slide, so the page is rendered at twice the size and cropped at that size.
SCALE = 2
# A card's anchors sit inside the card's own padding, so the box they span is a little
# tighter than the card looks. Eight points of the page puts the edge back.
PAD = 8
# shortcut: a listing runs to 194 pages, and a Campus that has left it altogether must
# not cost 194 clicks. Raise it if a real Campus is ever found past here.
MAX_PAGES = 15
LOAD_TIMEOUT = 60_000
TURN_TIMEOUT = 30_000
# Next.js fills the list in after the document loads, so there is nothing to find for
# a moment after either a page load or a click.
SETTLE = 2_000

SCHOOL = re.compile(r"(?:https://[^/]+)?/school/[^/]+/([^/?#]+)$")
PAGE_LINKS = "ul.pagination a.page-link"
# The control for the page being shown is the one Yellow Slate paints in: that is how
# this reads back which page a click actually landed on.
ACTIVE_READS = """
number => {
    const links = [...document.querySelectorAll('ul.pagination a.page-link')];
    const painted = links.find(link => link.className.includes('bg-primary'));
    return !!painted && painted.textContent.trim() === number;
}
"""
SPANNED_BY_SLUG = """
slug => {
    const anchors = [...document.querySelectorAll('a[href]')].filter(
        anchor => (anchor.getAttribute('href') || '').split(/[?#]/)[0].endsWith('/' + slug)
    );
    if (!anchors.length) return null;
    const boxes = anchors.map(anchor => anchor.getBoundingClientRect());
    return {
        left: Math.min(...boxes.map(box => box.left)) + window.scrollX,
        top: Math.min(...boxes.map(box => box.top)) + window.scrollY,
        right: Math.max(...boxes.map(box => box.right)) + window.scrollX,
        bottom: Math.max(...boxes.map(box => box.bottom)) + window.scrollY,
        page_width: document.documentElement.scrollWidth,
        page_height: document.documentElement.scrollHeight,
    };
}
"""


class PlacementProblem(Exception):
    """The run could not take this Placement Screenshot at all."""


@dataclass(frozen=True)
class Found:
    """Where a Campus turned out to be, and the picture of it."""

    image: Path
    page: int
    position: int


def screenshot(url, slug, out_path, pages=MAX_PAGES):
    """The Yellow Slate page at `url`, cropped to where that Campus is on it now.

    Returns a `Found`, or None when the Campus is on none of the pages looked at: that
    is not a failure of this module, it is the month's news, and the run records it as
    not found and flags the Monthly Report.
    """
    _check_host(url)
    with sync_playwright() as started:
        browser = started.chromium.launch()
        try:
            page = browser.new_page(viewport=VIEWPORT, device_scale_factor=SCALE)
            page.route("**", _ours_only)
            page.goto(url, wait_until="load", timeout=LOAD_TIMEOUT)
            page.wait_for_timeout(SETTLE)
            return capture(page, slug, out_path, pages)
        except BrowserProblem as problem:
            raise PlacementProblem(
                f"the browser could not read {url} for {slug}: "
                f"{str(problem).splitlines()[0]}"
            ) from problem
        finally:
            browser.close()


def capture(page, slug, out_path, pages=MAX_PAGES, turn=None):
    """Walk the listing until this Campus is on the page, then cut its card out.

    Returns a `Found`, or None when the Campus is on none of them. Nothing is saved
    for a Campus that was not found: a picture of the wrong school on a slide says
    less than no picture at all.
    """
    turn = turn or _turn
    for number in range(1, max(pages, 1) + 1):
        position = position_of(page, slug)
        if position is not None:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out_path), clip=card(page, slug), full_page=True)
            return Found(image=out_path, page=number, position=position)
        if number == pages or not turn(page, number + 1):
            return None
    return None


def position_of(page, slug):
    """Which school on this page the Campus is, counting from one, or None.

    Counted over the schools the page links to, in the order they sit in, because that
    is the order a parent reads them in and the number last month's report recorded.
    """
    found = _slugs(page)
    return found.index(slug) + 1 if slug in found else None


def card(page, slug):
    """The box this Campus's own card takes up on the page, for the browser to cut.

    Every link to the Campus counts here, including "Get Admission" and "View
    Reviews", which `position_of` passes over: they sit inside the card, so they belong
    in the picture, but they are not the school page that says where in the list it is.

    shortcut: the box is the one spanned by every anchor on the page that points at
    the Campus — its picture, its name and its "Read more" — which on a listing card
    and in a blog article's school card is that card. A page that linked the same
    Campus twice, far apart, would give a box with both in it.
    """
    spanned = page.evaluate(SPANNED_BY_SLUG, slug)
    if spanned is None:
        raise PlacementProblem(f"{slug} is not on the page this was asked to cut")
    left = max(spanned["left"] - PAD, 0)
    top = max(spanned["top"] - PAD, 0)
    return {
        "x": left,
        "y": top,
        "width": min(spanned["right"] + PAD, spanned["page_width"]) - left,
        "height": min(spanned["bottom"] + PAD, spanned["page_height"]) - top,
    }


def _slugs(page):
    """Every school this page links to, once each, in the order they appear."""
    found = []
    for href in page.eval_on_selector_all(
        "a[href]", "anchors => anchors.map(anchor => anchor.getAttribute('href'))"
    ):
        school = SCHOOL.fullmatch(href or "")
        if school and school.group(1) not in found:
            found.append(school.group(1))
    return found


def _turn(page, number):
    """Click through to one later page of the listing. Returns whether it moved.

    The numbered control is clicked rather than the next arrow: the arrow is an icon
    with no text and clicking it does nothing, while the number beside the page being
    shown is always there and always works.
    """
    link = page.locator(PAGE_LINKS, has_text=re.compile(rf"^{number}$"))
    if link.count() == 0:
        return False
    link.first.click()
    page.wait_for_function(ACTIVE_READS, arg=str(number), timeout=TURN_TIMEOUT)
    page.wait_for_timeout(SETTLE)
    return True


def _ours_only(route):
    """Let Yellow Slate's own hosts answer, and refuse every other one."""
    host = (urlparse(route.request.url).hostname or "").lower()
    if OURS in host:
        route.continue_()
    else:
        route.abort()


def _check_host(url):
    """Refuse any page that is not Yellow Slate's own, before a browser is started."""
    host = (urlparse(url).hostname or "").lower()
    if host not in HOSTS:
        raise PlacementProblem(
            f"the Placement URL points at {host or url!r}, and this browser opens "
            "yellowslate.com and nothing else"
        )
