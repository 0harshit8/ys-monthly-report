"""One-off: do DataForSEO's rectangle coordinates share a pixel space with its screenshot?

One-off experiment for issue 02 / ADR 0010. Not part of the pipeline.
Reads DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD from the repo-root .env (gitignored),
or from the environment if they are already set there.

    python .scratch/monthly-report-pipeline/check-dataforseo-rectangles.py            # post a new task
    python .scratch/monthly-report-pipeline/check-dataforseo-rectangles.py <task_id>  # reuse a paid one

If rectangle-check/ already holds task_get.json and serp-full.png, the crops are redone
from those and nothing is called or charged. Move them aside to run against the API
again: a new run overwrites them, and the images of any earlier run with them.

Spend: ~$0.0052 for a new task (task $0.0006 + rectangles $0.0006 + screenshot $0.004).
Reusing a task id costs only the $0.004 screenshot; results stay fetchable for 7 days.
"""
import json, os, re, statistics, subprocess, sys, time
from pathlib import Path

import requests
from dotenv import load_dotenv
from PIL import Image

# Overridable for a one-off run:
#   KW="..." LOAD_AI=1 python .scratch/monthly-report-pipeline/check-dataforseo-rectangles.py
KEYWORD = os.environ.get("KW") or "Is kairos international school hyderabad good?"
# +$0.002. Without it DataForSEO returns the AI overview as an empty placeholder:
# asynchronous_ai_overview true, no text, no references.
LOAD_AI = os.environ.get("LOAD_AI") == "1"
# Hyderabad, not India: every Campus is in a Hyderabad locality and Google results
# are local. Code from /v3/serp/google/locations/in, a free call.
LOCATION_CODE = 1007740   # City: Hyderabad,Telangana,India
WANT_DOMAIN = "yellowslate.com"
WIDTH, HEIGHT = 1920, 1080
# 1 on both calls, but the two endpoints spell it differently: the search task takes
# browser_screen_resolution_ratio, the screenshot takes browser_screen_scale_factor.
SCALE = 1
OUT = Path(__file__).parent / "rectangle-check"   # gitignored except the proof crop
OUT.mkdir(exist_ok=True)
API = "https://api.dataforseo.com/v3"
SAVED_JSON, SAVED_IMAGE = OUT / "task_get.json", OUT / "serp-full.png"
OCR_JSON = OUT / "ocr-lines.json"


def post(path, body):
    r = requests.post(f"{API}{path}", auth=auth, json=body, timeout=120)
    r.raise_for_status()
    d = r.json()
    global spend
    spend += d.get("cost", 0.0) or 0.0
    if d.get("status_code") != 20000:
        sys.exit(f"{path} failed: {d.get('status_code')} {d.get('status_message')}")
    task = (d.get("tasks") or [{}])[0]
    if task.get("status_code") not in (20000, 20100):
        sys.exit(f"{path} task rejected: {task.get('status_code')} {task.get('status_message')}")
    return d


def get(path):
    r = requests.get(f"{API}{path}", auth=auth, timeout=120)
    r.raise_for_status()
    return r.json()


spend = 0.0
offline = SAVED_JSON.exists() and SAVED_IMAGE.exists()

if offline:
    print(f"re-cropping from the saved {SAVED_JSON.name} and {SAVED_IMAGE.name}; nothing charged")
    got = json.loads(SAVED_JSON.read_text(encoding="utf-8"))
else:
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    auth = (os.environ.get("DATAFORSEO_LOGIN", ""), os.environ.get("DATAFORSEO_PASSWORD", ""))
    if not all(auth):   # an empty value in .env is as good as missing
        sys.exit(f"DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD are not both filled in. Edit "
                 f"{Path(__file__).resolve().parents[2] / '.env'}")

    task_id = sys.argv[1] if len(sys.argv) > 1 else None
    if task_id:
        print(f"reusing already-paid task {task_id}")
    else:
        task_id = post("/serp/google/organic/task_post", [{
            "keyword": KEYWORD,
            "location_code": LOCATION_CODE,
            "language_code": "en",
            "device": "desktop",
            "priority": 1,                      # standard queue
            "calculate_rectangles": True,
            "load_async_ai_overview": LOAD_AI,
            "browser_screen_width": WIDTH,
            "browser_screen_height": HEIGHT,
            "browser_screen_resolution_ratio": SCALE,
        }])["tasks"][0]["id"]
        print(f"posted task {task_id}")

    # Wait on tasks_ready, not task_get: polling task_get for an unready task gets a 403.
    for attempt in range(30):
        ready = get("/serp/google/organic/tasks_ready")
        ids = {i.get("id") for t in (ready.get("tasks") or []) for i in (t.get("result") or [])}
        if task_id in ids:
            print(f"ready after ~{attempt * 20}s")
            break
        print(f"  not ready yet ({len(ids)} other task(s) ready)")
        time.sleep(20)
    else:
        sys.exit(f"task never appeared in tasks_ready. Re-run with the id: {task_id}")

    got = get(f"/serp/google/organic/task_get/advanced/{task_id}")
    SAVED_JSON.write_text(json.dumps(got, indent=2), encoding="utf-8")

t = got["tasks"][0]
if t.get("status_code") != 20000 or not t.get("result"):
    sys.exit(f"task_get failed: {t.get('status_code')} {t.get('status_message')}")
result = t["result"][0]

# What is in the AI overview, if anything was fetched.
for ai in [i for i in (result.get("items") or []) if i.get("type") == "ai_overview"]:
    refs = list(ai.get("references") or [])
    for inner in ai.get("items") or []:
        refs += inner.get("references") or []
    rect_ai = ai.get("rectangle") or {}
    cited = any(WANT_DOMAIN in (r.get("domain") or "") for r in refs)
    print()
    print(f"AI OVERVIEW  placeholder={ai.get('asynchronous_ai_overview')}"
          f"  y={rect_ai.get('y')} height={rect_ai.get('height')}"
          f"  text={len(ai.get('markdown') or [])} chars  references={len(refs)}")
    for r in refs:
        mark = "  <<< YELLOW SLATE" if WANT_DOMAIN in (r.get("domain") or "") else ""
        print(f"    - {r.get('domain')} | {(r.get('title') or '')[:64]}{mark}")
    if refs:
        print(f"    yellowslate.com cited in the AI overview: {cited}")

items = [i for i in (result.get("items") or []) if i.get("type") == "organic" and i.get("rectangle")]
if not items:
    sys.exit("no organic result carried a rectangle")
target = next((i for i in items if WANT_DOMAIN in (i.get("domain") or "")), None)
fallback = target is None
if fallback:
    # yellowslate.com is not on this page. The topmost organic result stands in: it is
    # the one least affected by drift, so if even it is misplaced the answer is settled.
    target = items[0]

rect = target["rectangle"]
print(f"\nresults captured {result.get('datetime')}; elements: {result.get('item_types')}")
print(f"{len(items)} organic results with rectangles; yellowslate.com "
      f"{'NOT on the page - standing in with the topmost result' if fallback else 'found'}")
print(f"chosen: rank_absolute={target.get('rank_absolute')} domain={target.get('domain')}")
print(f"rectangle: {rect}")

if not offline:
    shot = post("/serp/screenshot", [{
        "task_id": task_id,
        "browser_screen_width": WIDTH,
        "browser_screen_height": HEIGHT,
        "browser_screen_scale_factor": SCALE,
    }])
    try:
        image_url = shot["tasks"][0]["result"][0]["items"][0]["image"]
    except (KeyError, IndexError, TypeError):
        sys.exit(f"screenshot bought but no image in the response: {json.dumps(shot)[:400]}")
    img = requests.get(image_url, timeout=120)
    img.raise_for_status()          # else an error page gets saved as a .png
    SAVED_IMAGE.write_bytes(img.content)

im = Image.open(SAVED_IMAGE)
crop_bottom = rect["y"] + rect["height"]
last = items[-1]["rectangle"]
print(f"\nscreenshot pixels:   {im.width} x {im.height}")
print(f"width match:         image {im.width} vs requested {WIDTH} -> "
      f"{'SAME' if im.width == WIDTH else 'DIFFERENT'}")
print(f"crop at rectangle:   {crop_bottom}")
print(f"last result's bottom:{last['y'] + last['height']:>9.1f}  (the page height the "
      f"coordinates imply; image is {im.height})")
if crop_bottom > im.height:
    print(f"!! the crop is below the bottom of the image")

im.crop((0, 0, im.width, min(crop_bottom, im.height))).save(OUT / "serp-cropped.png")
# What is actually sitting at the chosen result's coordinates. This is the proof image:
# if the two agree it shows that result, and if they do not it shows something else.
im.crop((int(rect["x"]), int(rect["y"]),
         int(rect["x"] + rect["width"]), int(min(crop_bottom, im.height)))
        ).save(OUT / "proof-at-claimed-rect.png")
print(f"\nwrote serp-full.png, serp-cropped.png, proof-at-claimed-rect.png, task_get.json to {OUT}")
print(f"spend this run: ${spend:.4f}")


# ---------------------------------------------------------------------------
# The fallback: find the results in the image itself and correct the offset.
# ---------------------------------------------------------------------------
# OCR is only used to work out how far the image is shifted from the coordinates.
# The rectangle heights are still DataForSEO's, so the cut stays exact.

STAND_IN = "topschools.in"   # yellowslate.com is not on this page; this one stands in


def ocr_lines(image):
    """Every line of text in the image, via the OCR engine built into Windows."""
    out = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(Path(__file__).parent / "ocr-lines.ps1"),
         str(Path(image).resolve()), str(OCR_JSON.resolve())],
        capture_output=True, timeout=300)
    if out.returncode != 0 or not OCR_JSON.exists():
        sys.exit(f"OCR failed: {out.stderr.decode('utf-8', 'replace').strip()[:400]}")
    return sorted(json.loads(OCR_JSON.read_text(encoding="utf-8-sig")), key=lambda l: l["y"])


def flatten(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def site_token(domain):
    """The registrable name: www.glassdoor.ie -> glassdoor, a.quora.com -> quora."""
    parts = domain.lower().removeprefix("www.").split(".")
    if len(parts) >= 3 and parts[-2] in ("co", "com", "org"):
        return flatten(parts[-3])
    return flatten(parts[-2] if len(parts) >= 2 else parts[0])


print()
print("--- fallback: locating the results in the image ---")
lines = ocr_lines(SAVED_IMAGE)
print(f"OCR read {len(lines)} lines of text")

# Every (result, matching line) pair is a candidate offset. A domain can appear twice on
# one page, and OCR can match a line inside the wrong result, so a single match per result
# is not safe. Take the largest cluster of candidates that agree, counted by how many
# different sites are in it.
candidates = [(i["domain"], l["y"] - i["rectangle"]["y"])
              for i in items for l in lines
              if site_token(i["domain"]) in flatten(l["text"])]
cluster = []
for _, c in candidates:
    near = [(d, o) for d, o in candidates if abs(o - c) <= 5]
    if len({d for d, _ in near}) > len({d for d, _ in cluster}):
        cluster = near
domains = {d for d, _ in cluster}
print(f"{len(candidates)} candidate matches from {len(items)} results")
if len(domains) < 3:
    sys.exit(f"only {len(domains)} sites agree on an offset; too few to trust the crop")
offset = statistics.median([o for _, o in cluster])
print(f"offset {offset:.1f}px, agreed by {len(domains)} sites: {', '.join(sorted(domains))}")
missed = sorted({i["domain"] for i in items} - domains)
if missed:
    print(f"not matched, or outside the cluster: {', '.join(missed)}")

chosen = next((i for i in items if WANT_DOMAIN in i["domain"]), None)
if chosen is None:
    chosen = next((i for i in items if i["domain"] == STAND_IN), items[-1])
    print()
    print(f"{WANT_DOMAIN} is not on this page; {chosen['domain']} stands in for it")
r = chosen["rectangle"]
corrected = r["y"] + r["height"] + offset
print(f"{chosen['domain']}: rectangle bottom {r['y'] + r['height']:.1f} "
      f"-> corrected crop at {corrected:.0f}")
im.crop((0, 0, im.width, int(min(corrected, im.height)))).save(OUT / "fallback-crop.png")
print("wrote fallback-crop.png")
