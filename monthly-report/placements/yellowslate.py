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

import io
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image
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
# A blog article is two columns, and the write-up only gets as wide as the window lets
# it. At 1280 it comes out 831 points wide against 900 of height, so the picture is
# square and sits in the seed's box a third narrower than the hand-made one. A wider
# window widens the write-up without bringing the sidebar in, because the picture is
# cut at the write-up's own right edge either way (ADR 0023).
ARTICLE_VIEWPORT = {"width": 1440, "height": VIEWPORT["height"]}
# A card is a few hundred points wide on the page and the picture has to carry a
# Client's slide, so the page is rendered at twice the size and cropped at that size.
SCALE = 2
# shortcut: a listing runs to 194 pages, and a Campus that has left it altogether must
# not cost 194 clicks. Raise it if a real Campus is ever found past here.
MAX_PAGES = 15
LOAD_TIMEOUT = 60_000
TURN_TIMEOUT = 30_000
# Next.js fills the list in after the document loads, so there is nothing to find for
# a moment after either a page load or a click.
SETTLE = 2_000
# Opening a school's write-up on a blog article is a layout change, not a load.
OPENING = 500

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
# Where the Campus sits on a listing, as two bands to be joined: the page's own header
# above, and the two rows of cards the Campus is in below. A card is found the way ADR
# 0018 found one, by the anchors that point at its school, and then walked up to the
# element those anchors share with nothing else on the page — never by a class, which
# Yellow Slate's build renames (ADR 0018, ADR 0023).
# Finding one school's card without naming a class, which Yellow Slate's build renames
# (ADR 0018): the anchors that point at that school, walked up to the element they share
# with no other school. Shared by the two programs below.
_WALK = r"""
    const SCHOOL = /\/school\/[^/]+\/([^/?#]+)$/;
    const path = anchor => (anchor.getAttribute('href') || '').split(/[?#]/)[0];
    // An element that is not rendered reports a box of all zeros, at the page's
    // top-left corner. Yellow Slate's pages carry a second, hidden copy of each
    // school's links, and counting those put the whole top of the page in the picture.
    const shown = element => {
        const box = element.getBoundingClientRect();
        return box.width > 0 && box.height > 0;
    };
    const anchors = [...document.querySelectorAll('a[href]')].filter(shown);
    const schools = new Map();
    for (const anchor of anchors) {
        const found = SCHOOL.exec(path(anchor));
        if (!found) continue;
        if (!schools.has(found[1])) schools.set(found[1], []);
        schools.get(found[1]).push(anchor);
    }
    const spans = (element, name) => anchors.some(anchor => {
        const found = SCHOOL.exec(path(anchor));
        return found && found[1] !== name && element.contains(anchor);
    });
    const elementOf = name => {
        const mine = schools.get(name);
        let node = mine[0];
        let card = node;
        while (node.parentElement && node.parentElement !== document.body) {
            node = node.parentElement;
            if (spans(node, name)) break;
            card = node;
        }
        return card;
    };
    const boxOf = name => {
        const boxes = [elementOf(name), ...schools.get(name)]
            .map(one => one.getBoundingClientRect());
        return {
            name: name,
            top: Math.min(...boxes.map(box => box.top)) + window.scrollY,
            bottom: Math.max(...boxes.map(box => box.bottom)) + window.scrollY,
            left: Math.min(...boxes.map(box => box.left)) + window.scrollX,
            right: Math.max(...boxes.map(box => box.right)) + window.scrollX,
        };
    };
"""

# Where the Campus sits, as the two bands its picture is joined from, and the pieces
# both page kinds are cut out of (ADR 0023).
BANDS_BY_SLUG = "slug => {\n" + _WALK + r"""
    if (!schools.has(slug)) return null;
    const cards = [...schools.keys()].map(boxOf).sort((a, b) => a.top - b.top);
    // A row is the cards that start at about the same height. Half a card's height is
    // the slack: cards in one row are ragged by a few points, and the next row down is
    // a whole card away. On a blog article each school is its own row.
    const rows = [];
    for (const card of cards) {
        const row = rows[rows.length - 1];
        const slack = (card.bottom - card.top) / 2;
        if (row && Math.abs(row[0].top - card.top) < slack) row.push(card);
        else rows.push([card]);
    }
    const which = rows.findIndex(row => row.some(card => card.name === slug));
    // The row above the Campus's, so a listing picture holds two rows as the delivered
    // reports do. A Campus in the first row takes the row below it instead.
    const first = which === 0 ? 0 : which - 1;
    const pair = rows.slice(first, first + 2).flat();
    const bar = document.querySelector('nav') || document.querySelector('header');

    return {
        rows: {
            top: Math.min(...pair.map(card => card.top)),
            bottom: Math.max(...pair.map(card => card.bottom)),
        },
        first_row_top: Math.min(...rows[0].map(card => card.top)),
        bar: bar ? bar.getBoundingClientRect().bottom + window.scrollY : null,
        campus: boxOf(slug),
        page_width: document.documentElement.scrollWidth,
        page_height: document.documentElement.scrollHeight,
    };
}
"""

# A blog article shows each school short, with the rest behind a button. The delivered
# reports show the Campus's write-up open, so the run opens it (ADR 0023).
OPEN_CAPSULE = "slug => {\n" + _WALK + r"""
    if (!schools.has(slug)) return false;
    const card = elementOf(slug);
    const button = [...card.querySelectorAll('button, a, span')].find(one => {
        const box = one.getBoundingClientRect();
        return box.width > 0 && box.height > 0
            && /^show more$/i.test((one.textContent || '').trim());
    });
    if (!button) return false;
    button.click();
    return true;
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
    # The slug the page turned out to use, which is not always the one asked for.
    slug: str | None = None


def screenshot(url, slug, out_path, pages=MAX_PAGES, city=None):
    """The Yellow Slate page at `url`, cropped to where that Campus is on it now.

    Returns a `Found`, or None when the Campus is on none of the pages looked at: that
    is not a failure of this module, it is the month's news, and the run records it as
    not found and flags the Monthly Report.

    A `/search` page lists nothing until a city has been chosen, which Yellow Slate
    remembers in a cookie, so a browser that has just started sees an empty page and
    every Campus on it reads as having dropped off. `city` is visited first to set
    that cookie, the way a visitor arriving at the site does.
    """
    _check_host(url)
    blog = _is_blog(url)
    needs_city = _needs_a_city(url)
    if needs_city and not city:
        raise PlacementProblem(
            f"{url} lists nothing until a city is chosen, and this Campus has no "
            "search_location to take one from, so it cannot be looked for here"
        )
    with sync_playwright() as started:
        browser = started.chromium.launch()
        try:
            page = browser.new_page(
                viewport=ARTICLE_VIEWPORT if blog else VIEWPORT,
                device_scale_factor=SCALE,
            )
            page.route("**", _ours_only)
            if needs_city:
                page.goto(
                    f"https://yellowslate.com/schools/{city}",
                    wait_until="load",
                    timeout=LOAD_TIMEOUT,
                )
                page.wait_for_timeout(SETTLE)
            page.goto(url, wait_until="load", timeout=LOAD_TIMEOUT)
            page.wait_for_timeout(SETTLE)
            return capture(page, slug, out_path, pages, blog=blog)
        except BrowserProblem as problem:
            raise PlacementProblem(
                f"the browser could not read {url} for {slug}: "
                f"{str(problem).splitlines()[0]}"
            ) from problem
        finally:
            browser.close()


def capture(page, slug, out_path, pages=MAX_PAGES, turn=None, blog=False):
    """Walk the listing until this Campus is on the page, then cut its card out.

    Returns a `Found`, or None when the Campus is on none of them. Nothing is saved
    for a Campus that was not found: a picture of the wrong school on a slide says
    less than no picture at all.
    """
    turn = turn or _turn
    for number in range(1, max(pages, 1) + 1):
        here = as_the_page_has_it(page, slug)
        position = position_of(page, here) if here else None
        if position is not None:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            if blog and page.evaluate(OPEN_CAPSULE, here):
                page.wait_for_timeout(OPENING)
            out_path.write_bytes(_joined(page, here, blog))
            return Found(image=out_path, page=number, position=position, slug=here)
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


def as_the_page_has_it(page, slug):
    """The slug this page uses for the Campus the field map's slug means, or None.

    A field map's `yellowslate_slug` is manufactured at onboarding out of the deck and
    was never compared to the site: of the 61 Campus Blocks, 18 match what Yellow
    Slate's own anchors say. The rest are a locality missing, a locality the site
    renamed, or the deck's short name where the site has the school's full one. Taking
    the slug as final means no picture and a slide that silently keeps last month's.

    So an exact match is used as it stands, and otherwise the Campus is looked for by
    the longest leading part of its slug that **exactly one** school on this page
    answers to. One school is a correction; two is a choice, and this does not make
    choices -- a page carrying two of a Client's campuses would otherwise put one
    campus's picture on the other's slide, which is the failure ADR 0011 exists for.
    A correction is reported and never written back: the field map is a person's file.
    """
    here = _slugs(page)
    if slug in here:
        return slug
    parts = slug.split("-")
    for keep in range(len(parts), 0, -1):
        start = "-".join(parts[:keep])
        near = [one for one in here if one == start or one.startswith(f"{start}-")]
        if len(near) == 1:
            return near[0]
    return None


def card(page, slug, blog=False):
    """The two bands of the page this Campus's picture is made of.

    The delivered Monthly Reports show two different pictures, one per kind of page.

    A **listing or search page**: Yellow Slate's own header, the page's heading and
    filters, then two rows of school cards with the Campus in them. In October every
    Campus sat in the first two rows, so one rectangle off the top gave that; a Campus
    further down needs the header kept and the rows it is actually in, which is two
    bands with the page between them left out (ADR 0023).

    A **blog article**: just Yellow Slate's header bar and the Campus's own write-up,
    opened out. No article title, no other school. The article is about a list of
    schools, so the Campus's entry is the Placement, and the page around it is what the
    reader already knows.

    Returns `head` and `body`, each a clip for the browser.
    """
    bands = page.evaluate(BANDS_BY_SLUG, slug)
    if bands is None:
        raise PlacementProblem(f"{slug} is not on the page this was asked to cut")
    campus = bands["campus"]

    if blog:
        # Stopping at the write-up's own right edge. The hand-made crops carry a
        # margin past it, but the article is two columns now and a "Parent Tools" panel
        # begins where the write-up ends, so any margin brings half of that in. The bar
        # falls back to the top of the page when the article has no nav of its own.
        width = min(campus["right"], bands["page_width"])
        head = {"top": 0, "bottom": bands["bar"] or 0}
        body = {"top": campus["top"], "bottom": campus["bottom"]}
    else:
        width = min(VIEWPORT["width"], bands["page_width"])
        head = {"top": 0, "bottom": bands["first_row_top"]}
        body = bands["rows"]

    def clip(band):
        top = max(0.0, min(band["top"], bands["page_height"]))
        bottom = max(top + 1, min(band["bottom"], bands["page_height"]))
        return {"x": 0, "y": top, "width": width, "height": bottom - top}

    head, body = clip(head), clip(body)
    # Joined, no taller than one screenful. The delivered reports are a person's own
    # browser screenshot, so a listing's second row runs off the bottom of the window
    # and the picture comes out about three to two — the shape of the box it goes in.
    # Two whole rows instead would make it a quarter narrower in that box, and
    # everything in it a quarter smaller to read.
    least = campus["top"] + (campus["bottom"] - campus["top"]) / 3
    room = max(VIEWPORT["height"] - head["height"], 0)
    bottom = max(min(body["y"] + body["height"], body["y"] + room), least)
    body["height"] = max(bottom - body["y"], 1)
    return head, body


def _joined(page, slug, blog=False):
    """This Campus's two bands, cut and joined one above the other, as PNG bytes."""
    head, body = card(page, slug, blog)
    # Contiguous when the Campus is in the first two rows, which is most of them: the
    # body starts where the head ends and the join cannot be seen.
    if abs(body["y"] - (head["y"] + head["height"])) < 1:
        whole = dict(head, height=body["y"] + body["height"] - head["y"])
        return page.screenshot(clip=whole, full_page=True)

    pictures = [
        Image.open(io.BytesIO(page.screenshot(clip=band, full_page=True)))
        for band in (head, body)
    ]
    joined = Image.new(
        "RGB",
        (max(one.width for one in pictures), sum(one.height for one in pictures)),
        "white",
    )
    at = 0
    for one in pictures:
        joined.paste(one, (0, at))
        at += one.height
    cut_to = io.BytesIO()
    joined.save(cut_to, format="PNG")
    return cut_to.getvalue()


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


def _is_blog(url):
    """Whether this is a blog article rather than a listing or a search page."""
    return urlparse(url).path.startswith("/blog/")


def _needs_a_city(url):
    """Whether this page shows nothing until a city has been chosen.

    The `/search` pages do; `/schools/<city>` says its own city in the path, and a blog
    article is an article. Checked on the path so that a query string of any shape,
    `?q=`, `?board=` or both, is read the same way.
    """
    return urlparse(url).path.rstrip("/") == "/search"


def _check_host(url):
    """Refuse any page that is not Yellow Slate's own, before a browser is started."""
    host = (urlparse(url).hostname or "").lower()
    if host not in HOSTS:
        raise PlacementProblem(
            f"the Placement URL points at {host or url!r}, and this browser opens "
            "yellowslate.com and nothing else"
        )
