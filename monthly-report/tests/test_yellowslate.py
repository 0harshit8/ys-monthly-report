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
from tests.conftest import KAIROS_SLUG, saved_page

# Measured by hand in the saved page: Kairos International School is the fourth card
# on page one of the Hyderabad listing, and The Shri Ram Academy is the second on
# page two.
ON_PAGE_ONE = (KAIROS_SLUG, 4)
ON_PAGE_TWO = ("the-shri-ram-academy-financial-district", 2)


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


def test_a_campus_on_page_one_is_found_there_and_cropped_to_its_own_card(page, tmp_path):
    slug, position = ON_PAGE_ONE
    open_listing(page)

    found = yellowslate.capture(page, slug, tmp_path / "shot.png", turn=turn_to)

    assert found.page == 1
    assert found.position == position
    box = yellowslate.card(page, slug)
    width, height = _size_of(found.image)
    # Within a pixel: the browser rounds a box measured in points to whole pixels.
    assert abs(width - box["width"] * yellowslate.SCALE) <= 2
    assert abs(height - box["height"] * yellowslate.SCALE) <= 2, (
        "the picture is the Campus's own box on the page, nothing else"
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


def test_the_crop_is_the_card_the_campus_sits_in(page):
    """Measured against the card element itself, not against the box that cut it."""
    open_listing(page)

    box = yellowslate.card(page, KAIROS_SLUG)

    card = page.evaluate(
        """slug => {
            const anchor = [...document.querySelectorAll('a[href]')].find(
                one => (one.getAttribute('href') || '').endsWith('/' + slug));
            const rect = anchor.closest('.card').getBoundingClientRect();
            return {
                left: rect.left + window.scrollX,
                top: rect.top + window.scrollY,
                right: rect.right + window.scrollX,
                bottom: rect.bottom + window.scrollY,
            };
        }""",
        KAIROS_SLUG,
    )
    edges = {
        "left": box["x"] - card["left"],
        "top": box["y"] - card["top"],
        "right": box["x"] + box["width"] - card["right"],
        "bottom": box["y"] + box["height"] - card["bottom"],
    }
    assert all(abs(gap) <= 3 * yellowslate.PAD for gap in edges.values()), edges


def test_the_walk_stops_when_the_listing_has_no_such_page(page):
    """The page-turning itself, against the saved listing's own real controls.

    Clicking one is all this can do offline: the control is wired up by the site's own
    code, which these saved pages do not carry. That a click on the number works was
    measured by hand against the live listing on 2026-12-03, and the next arrow was
    measured not to, which is why the number is what gets clicked.
    """
    open_listing(page)

    assert yellowslate._turn(page, 99) is False, "the listing stops at 194"
