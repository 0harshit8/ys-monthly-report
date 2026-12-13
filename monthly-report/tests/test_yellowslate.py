"""The page capturer, run against saved copies of real Yellow Slate listing pages.

Not a seam in the spec, and here for the same reason `test_decodo.py` is: this module
is the only other place a Monthly Run reaches outside the process. What it has to get
right — the Campus found by its slug, on whatever page it has drifted to, and the crop
cut to that Campus's own box — cannot be seen from the whole-run seam, where the
capturer is stubbed.

Every page here is a file on disk, and the browser is told to refuse every request
that is not one, so the suite cannot reach yellowslate.com even by accident.
"""

import pytest
from playwright.sync_api import sync_playwright

from placements import yellowslate
from tests.conftest import KAIROS_SLUG, saved_article, saved_page

# Measured by hand in the saved page: Kairos International School is the fourth card
# on page one of the Hyderabad listing, and The Shri Ram Academy is the second on
# page two.
ON_PAGE_ONE = (KAIROS_SLUG, 4)
ON_PAGE_TWO = ("the-shri-ram-academy-financial-district", 2)
# The Campus the saved blog article writes up, third in its list.
IN_THE_ARTICLE = "tatva-global-school-bachupally"


@pytest.fixture
def browser():
    with sync_playwright() as started:
        browser = started.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def page(browser):
    """A browser page that can open the saved listing pages and nothing else."""
    page = browser.new_page(
        viewport=yellowslate.VIEWPORT, device_scale_factor=yellowslate.SCALE
    )
    page.route(
        "**",
        lambda route: route.continue_()
        if route.request.url.startswith("file:")
        else route.abort(),
    )
    return page


def turn_to(page, number):
    """Stand in for clicking the listing's page controls: open the next saved page."""
    path = saved_page(number)
    if not path.exists():
        return False
    page.goto(path.as_uri(), wait_until="load")
    return True


def open_listing(page, number=1):
    page.goto(saved_page(number).as_uri(), wait_until="load")
    return page


def test_a_campus_on_page_one_is_found_there_and_cropped_to_its_rows(page, tmp_path):
    slug, position = ON_PAGE_ONE
    open_listing(page)

    found = yellowslate.capture(page, slug, tmp_path / "shot.png", turn=turn_to)

    assert found.page == 1
    assert found.position == position
    head, body = yellowslate.card(page, slug)
    width, height = _size_of(found.image)
    # Within a pixel: the browser rounds a box measured in points to whole pixels.
    assert abs(width - head["width"] * yellowslate.SCALE) <= 2
    assert abs(height - (head["height"] + body["height"]) * yellowslate.SCALE) <= 2, (
        "the picture is the two bands joined, and nothing else"
    )


def test_a_campus_that_has_slipped_to_a_later_page_is_screenshotted_there(page, tmp_path):
    """Page four and all: the Monthly Report tells the truth about where it is now."""
    slug, position = ON_PAGE_TWO
    open_listing(page)

    found = yellowslate.capture(page, slug, tmp_path / "shot.png", turn=turn_to)

    assert found.page == 2, "the run clicked through to the page the Campus is on now"
    assert found.position == position
    assert found.image.exists()


def test_a_campus_on_no_page_is_reported_as_not_found(page, tmp_path):
    open_listing(page)

    assert (
        yellowslate.capture(page, "no-such-school-anywhere", tmp_path / "shot.png", turn=turn_to)
        is None
    )
    assert not (tmp_path / "shot.png").exists(), "nothing is saved for a Campus not found"


def test_the_walk_stops_after_the_pages_it_was_given(page, tmp_path):
    """A listing runs to 194 pages. A Campus that has left it must not cost 194 clicks."""
    turned = []

    def turn(page, number):
        turned.append(number)
        return turn_to(page, number)

    open_listing(page)
    yellowslate.capture(page, "no-such-school-anywhere", tmp_path / "shot.png", pages=2, turn=turn)

    assert turned == [2], "one turn of the page, because the first page was page one"


def test_a_campus_is_found_by_its_slug_and_not_by_its_name_on_the_page(page, tmp_path):
    """Two schools share a name on this listing; only the slug tells them apart."""
    open_listing(page)

    assert yellowslate.position_of(page, "sanskriti-global-pre-school-kondapur") == 7
    assert yellowslate.position_of(page, "sanskriti-international-school-kondapur") == 6


def test_an_exact_slug_is_taken_as_it_stands(page):
    open_listing(page)

    assert yellowslate.as_the_page_has_it(page, KAIROS_SLUG) == KAIROS_SLUG


def test_a_slug_the_page_does_not_use_finds_the_one_school_it_can_only_mean(page):
    """Candiidus's real field map slug, against the real page it was wrong about."""
    open_listing(page)

    for wrong in (
        "candiidus-international-school",
        "candiidus-international-school-jp-colony-patancheru",
    ):
        assert (
            yellowslate.as_the_page_has_it(page, wrong)
            == "candiidus-international-school-patancheruvu"
        ), wrong


def test_a_slug_two_schools_could_answer_to_is_not_guessed_at(page, tmp_path):
    """This page has a Sanskriti International and a Sanskriti Global Pre-School."""
    open_listing(page)

    assert yellowslate.as_the_page_has_it(page, "sanskriti") is None
    assert yellowslate.capture(page, "sanskriti", tmp_path / "shot.png", pages=1) is None
    assert not (tmp_path / "shot.png").exists()


def test_a_corrected_slug_comes_back_with_the_picture(page, tmp_path):
    open_listing(page)

    found = yellowslate.capture(
        page, "candiidus-international-school", tmp_path / "shot.png", pages=1
    )

    assert found.slug == "candiidus-international-school-patancheruvu"
    assert (tmp_path / "shot.png").exists()


def test_a_page_that_is_not_on_yellowslate_is_refused_rather_than_opened(tmp_path):
    with pytest.raises(yellowslate.PlacementProblem) as refused:
        yellowslate.screenshot(
            "https://example.com/schools/hyderabad", KAIROS_SLUG, tmp_path / "shot.png"
        )

    assert "example.com" in str(refused.value)
    assert "yellowslate.com" in str(refused.value)


def _size_of(path):
    from PIL import Image

    with Image.open(path) as picture:
        return picture.size


def test_the_crop_is_the_page_header_and_the_two_rows_the_campus_is_in(page):
    """What every delivered Placement Screenshot shows (ADR 0023).

    Measured against the card element itself and the row above it: the head band is
    the page's own header, down to where the first row of cards begins, and the body
    band holds the Campus's row and the one above it.
    """
    open_listing(page)

    head, body = yellowslate.card(page, KAIROS_SLUG)

    rows = page.evaluate(
        """() => {
            const cards = [...document.querySelectorAll('.card')].map(one => {
                const rect = one.getBoundingClientRect();
                return {top: rect.top + window.scrollY,
                        bottom: rect.bottom + window.scrollY};
            }).sort((a, b) => a.top - b.top);
            return cards;
        }"""
    )
    card = page.evaluate(
        """slug => {
            const anchor = [...document.querySelectorAll('a[href]')].find(
                one => (one.getAttribute('href') || '').endsWith('/' + slug));
            const rect = anchor.closest('.card').getBoundingClientRect();
            return {top: rect.top + window.scrollY,
                    bottom: rect.bottom + window.scrollY};
        }""",
        KAIROS_SLUG,
    )

    assert head["x"] == 0 and body["x"] == 0, "the whole width of the page"
    assert head["y"] == 0, "the head is the page's own header, from the very top"
    assert abs(head["height"] - rows[0]["top"]) <= 2, (
        "and it stops where the first row of cards begins"
    )
    assert body["y"] <= card["top"] and body["y"] + body["height"] >= card["bottom"], (
        "the Campus's own card is in the body band"
    )
    assert body["height"] > (card["bottom"] - card["top"]) * 1.5, (
        "and so is the row beside it, which is what makes it two rows"
    )


def test_the_joined_picture_is_no_taller_than_a_screenful(page):
    """Why: a taller picture sits a quarter narrower in the seed's box (ADR 0023).

    The delivered reports are a person's own browser screenshot, so the second row runs
    off the bottom of the window. Two whole rows instead make the picture squarer than
    the box it goes in, and fitting it there shrinks everything in it.
    """
    open_listing(page)

    head, body = yellowslate.card(page, KAIROS_SLUG)

    assert head["height"] + body["height"] <= yellowslate.VIEWPORT["height"] + 1
    card = page.evaluate(
        """slug => {
            const anchor = [...document.querySelectorAll('a[href]')].find(
                one => (one.getAttribute('href') || '').endsWith('/' + slug));
            const rect = anchor.closest('.card').getBoundingClientRect();
            return {top: rect.top + window.scrollY,
                    bottom: rect.bottom + window.scrollY};
        }""",
        KAIROS_SLUG,
    )
    reaches = body["y"] + body["height"]
    assert reaches > card["top"] + (card["bottom"] - card["top"]) / 4, (
        "and the cut never lands above the Campus's own card, which it must show"
    )


def test_a_blog_article_is_cropped_to_the_header_and_the_campuss_own_write_up(page):
    """What the delivered blog Placement Screenshots show (ADR 0023).

    Not the article's title and not another school: Yellow Slate's header bar, then
    the Campus's own entry. The two seeds carry the same picture, so this is settled.
    """
    page.goto(saved_article().as_uri(), wait_until="load")

    head, body = yellowslate.card(page, IN_THE_ARTICLE, blog=True)

    measured = page.evaluate(
        r"""slug => {
            const bar = document.querySelector('nav').getBoundingClientRect();
            const anchor = [...document.querySelectorAll('a[href]')].find(
                one => (one.getAttribute('href') || '').endsWith('/' + slug));
            let node = anchor, card = node;
            while (node.parentElement && node.parentElement !== document.body) {
                node = node.parentElement;
                const others = [...node.querySelectorAll('a[href]')].filter(one => {
                    const path = (one.getAttribute('href') || '').split(/[?#]/)[0];
                    return /\/school\/[^/]+\/[^/]+$/.test(path)
                        && !path.endsWith('/' + slug);
                });
                if (others.length) break;
                card = node;
            }
            const box = card.getBoundingClientRect();
            return {bar: bar.bottom + window.scrollY,
                    top: box.top + window.scrollY, right: box.right + window.scrollX};
        }""",
        IN_THE_ARTICLE,
    )

    assert head["y"] == 0 and abs(head["height"] - measured["bar"]) <= 2, (
        "the head is the site's own header bar and nothing above or below it"
    )
    assert abs(body["y"] - measured["top"]) <= 2, (
        "and the body starts at the Campus's own write-up, not the article's title"
    )
    assert abs(head["width"] - measured["right"]) <= 2, (
        "cut at the write-up's right edge, which is where the sidebar begins"
    )


def test_the_campuss_write_up_is_the_one_opened_out(page):
    """Why: the delivered picture shows the whole entry, and the page ships it short.

    The button is found inside the Campus's own entry, so a run never opens another
    school's. Clicking it is all this can do offline — the saved page does not carry
    the site's own code, so nothing expands.
    """
    page.goto(saved_article().as_uri(), wait_until="load")

    assert yellowslate.OPEN_CAPSULE, "the opener exists"
    opened = page.evaluate(yellowslate.OPEN_CAPSULE, IN_THE_ARTICLE)
    missing = page.evaluate(yellowslate.OPEN_CAPSULE, "a-school-that-is-not-here")

    assert opened is True, "the Campus's own Show More was found and clicked"
    assert missing is False, "and a Campus that is not on the page opens nothing"


def test_which_pages_are_blog_articles():
    """The two kinds of Placement page are told apart by their address alone."""
    assert yellowslate._is_blog("https://yellowslate.com/blog/best-schools-in-x")
    assert not yellowslate._is_blog("https://yellowslate.com/search?q=bachupally")
    assert not yellowslate._is_blog("https://yellowslate.com/schools/hyderabad")


def test_the_walk_stops_when_the_listing_has_no_such_page(page):
    """The page-turning itself, against the saved listing's own real controls.

    Clicking one is all this can do offline: the control is wired up by the site's own
    code, which these saved pages do not carry. That a click on the number works was
    measured by hand against the live listing on 2026-12-03, and the next arrow was
    measured not to, which is why the number is what gets clicked.
    """
    open_listing(page)

    assert yellowslate._turn(page, 99) is False, "the listing stops at 194"


def test_an_unrendered_anchor_does_not_drag_the_crop_to_the_top_of_the_page(page):
    """A hidden link to the same Campus must not reach into its card's box.

    Measured on the live blog article on 2026-12-09: Yellow Slate's
    `best-schools-in-bachupally-hyderabad` carries four anchors to the Campus, two of
    them unrendered. An unrendered element reports a box of all zeros, which sits at
    the page's top-left corner, so the span ran from the site header down past two
    other schools and the Placement Screenshot was a picture of the competition.
    """
    open_listing(page)
    tight = yellowslate.card(page, KAIROS_SLUG)

    page.evaluate(
        """slug => {
            const hidden = document.createElement('a');
            hidden.href = '/school/hyderabad/' + slug;
            hidden.style.display = 'none';
            document.body.prepend(hidden);
        }""",
        KAIROS_SLUG,
    )

    assert yellowslate.card(page, KAIROS_SLUG) == tight


def test_a_search_page_without_a_city_is_refused_rather_than_called_not_found():
    """Yellow Slate lists nothing on /search until a city has been chosen.

    A browser that has just started has not chosen one, so every Campus on such a page
    reads as having dropped off its listing. Saying so is the point: a silent
    not-found puts last month's picture on the slide and tells a person the Campus
    slipped, which is a different and wrong piece of news.
    """
    with pytest.raises(yellowslate.PlacementProblem) as refused:
        yellowslate.screenshot(
            "https://yellowslate.com/search?q=bachupally", KAIROS_SLUG, None, city=None
        )

    assert "until a city is chosen" in str(refused.value)


def test_which_pages_need_a_city_chosen_first():
    needs = yellowslate._needs_a_city
    assert needs("https://yellowslate.com/search?q=bachupally")
    assert needs("https://yellowslate.com/search?board=cbse&page=3")
    assert not needs("https://yellowslate.com/schools/hyderabad")
    assert not needs("https://yellowslate.com/blog/best-schools-in-bachupally-hyderabad")
