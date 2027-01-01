"""Read an illustrated story, plan a Cody shot or search the gallery with Python 3.9+."""
import argparse
import hashlib
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent
PLAYER = "https://weidu-cody.gzed9.chatgpt.site/motion.html"
# Keep the file and topic allowlist in code. Public index data cannot add paths.
SINGER_SHEET = "https://claudia.gallery/kit/claudia-face-sheet.png"
PHOTO_SETS = {
    "lamp": dict(category="House lights", prefix="lamp", index="lamp.json", ages=(28,)),
    "bowl": dict(category="The away game", prefix="bowl", index="bowl.json", ages=(28,45)),
    "kite": dict(category="Ground crew", prefix="kite", index="kite.json", ages=(28,45)),
    "shift": dict(category="The relief", prefix="shift", index="shift.json", ages=(28,45)),
    "air": dict(category="Dead Air", prefix="air", index="air.json", ages=(28,45)),
    "lane": dict(category="The deep end", prefix="lane", index="lane.json", ages=(10,)),
    "fin": dict(category="Low bridge", prefix="fin", index="fin.json", ages=(28,)),
    "crumb": dict(category="Class 17", prefix="crumb", index="crumb.json", ages=(45,)),
    "trot": dict(category="The back half", prefix="trot", index="trot.json", ages=(28,)),
    "aisle": dict(category="The back row", prefix="aisle", index="aisle.json", ages=(28,)),
    "tide": dict(category="The high board", prefix="tide", index="tide.json", ages=(28,45,70)),
    "spin": dict(category="Spin cycle", prefix="spin", index="spin.json", age=28),
    "move": dict(category="Saturday rate", prefix="move", index="move.json", ages=(28,45)),
    "sky": dict(category="Fixed point", prefix="sky", index="sky.json", age=45),
    "bird": dict(category="Bird fare", prefix="bird", index="bird.json", age=28),
    "freewheel": dict(category="Freewheel", prefix="wheel", index="freewheel.json", age=70),
    "after": dict(category="After the show", prefix="after", index="editorial.json", age=28),
}
GUIDES = {"epoch": "EPOCH.md", **{key: key.upper() + ".md" for key in PHOTO_SETS}, "pair": "PAIR.md", "rink": "RINK.md", "thunder": "THUNDER.md", "canon": "CANON.md", "story": "STORY.md", "prompts": "PROMPTS.md",
          "motion": "MOTION.md", "scenes": "SCENES.md", "making": "MAKING.md",
          "direct": "DIRECT.md", "video": "VIDEO.md", "film": "FILM.md", "credits": "CREDITS.md"}
TAPS = re.compile(r"\b(two (?:little )?(?:taps|knocks)|(?:taps|knocks) twice)\b", re.I)
WAIT = re.compile(r"\b(pause[sd]?|wait(?:s|ed|ing)?|reply|answer|silence|empty beat)\b", re.I)
PLACES = {
    "windows": "The Four Windows",
    "diner": "The Birthday Diner",
    "coat": "The Coat Check",
    "doors": "The Field of Doors",
    "jam": "The Jam Room",
}
SET_DETAILS = {
    "windows": "Four loading rings reflect in the glass.",
    "diner": "A small metal wheel sits where the sugar should be.",
    "coat": "Numbered hooks line the wall behind the mirror.",
    "doors": "Light spills from open doorways across the wet grass.",
    "jam": "Four sliders share the desk with a worn patch of bare wood.",
}


def local_file(name):
    """Only regular files directly inside this flat kit are valid."""
    if (not isinstance(name, str) or not name or "/" in name or "\\" in name
            or ":" in name or "\x00" in name or name in (".", "..")):
        raise ValueError("Expected a single filename from this kit.")
    path = ROOT / name
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing file or unsupported link: {name}")
    return path


def read_json(name):
    return json.loads(local_file(name).read_text(encoding="utf-8"))


DATA = read_json("cody.json")


def _text(value, field, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"Use 1 to {limit} characters for {field}.")
    return " ".join(value.split())


def read_books():
    """Load any number of books and pages. Older kits have no story index."""
    index = ROOT / "books.json"
    if not index.exists() and not index.is_symlink():
        return []
    books = read_json("books.json")
    if not isinstance(books, list):
        raise ValueError("Expected an array in books.json.")
    seen = {"list"}

    def validate(item, fields):
        if not isinstance(item, dict) or not all(
                isinstance(item.get(k), str) and item[k].strip() for k in fields):
            raise ValueError("Missing or empty fields in books.json.")
        key = item["id"]
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", key) or key in seen:
            raise ValueError(f"Invalid or duplicate story identifier: {key}")
        seen.add(key)

    for story in books:
        validate(story, ("id", "title"))
        if not isinstance(story.get("pages"), list) or not story["pages"]:
            raise ValueError(f"Expected pages for {story['id']}.")
        for page in story["pages"]:
            validate(page, ("id", "file", "title", "line", "alt", "prompt"))
            if page["file"] != page["id"] + ".webp":
                raise ValueError(f"Expected {page['id']}.webp in books.json.")
    return books


def book(query="list"):
    """Return the story index, an entire chapter or one page with its art prompt."""
    key = _text(query, "query", 200).casefold()
    books = read_books()
    if key == "list":
        return {"count": len(books), "books": [
            {"id": b["id"], "title": b["title"], "pages": len(b["pages"]),
             "first": b["pages"][0]["id"]} for b in books]}
    for story in books:
        if key == story["id"]:
            return story
        for number, page in enumerate(story["pages"], 1):
            if key in (page["id"], page["file"]):
                return {**page, "book": story["id"], "book_title": story["title"],
                        "number": number, "resource": "cody://kit/" + page["file"]}
    raise ValueError("Unknown story or page. Use 'list' to see available story IDs.")


def editorial():
    """Location photographs, with one public WebP per reviewed record."""
    return photographs("after")


def freewheel():
    """Adult Cody at seventy, separate from the original studio references."""
    return photographs("freewheel")


def lamp():
    """House lights, at the last showing in a remote Australian drive-in."""
    return photographs("lamp")


def bowl():
    """The away game, from the green in Western Australia to the roller rink in Chicago."""
    return photographs("bowl")


def kite():
    """Ground crew, a day at the beach with the singer."""
    return photographs("kite")


def shift():
    """The relief, Cody at the listening station."""
    return photographs("shift")


def air():
    """Dead Air, an encounter between the two Claudias and Cody."""
    return photographs("air")


def lane():
    """The deep end, Cody and Claudia at ten."""
    return photographs("lane")


def fin():
    """Low bridge, Cody in the lantern parade at twenty-eight."""
    return photographs("fin")


def crumb():
    """Class 17, Cody at the country show at forty-five."""
    return photographs("crumb")


def trot():
    """The back half, Cody in rehearsal at twenty-eight."""
    return photographs("trot")


def aisle():
    """The back row, photographed at a drive-in when Cody is twenty-eight."""
    return photographs("aisle")


def tide():
    """The high board, age-specific photographs at the ocean pool."""
    return photographs("tide")


def spin():
    """Spin cycle, photographed at twenty-eight."""
    return photographs("spin")


def move():
    """Saturday rate, photographed at twenty-eight and forty-five."""
    return photographs("move")


def sky():
    """Fixed point at forty-five."""
    return photographs("sky")


def bird():
    """Bird fare at twenty-eight."""
    return photographs("bird")


def photographs(topic):
    if topic not in PHOTO_SETS:
        raise ValueError("Unknown photograph collection.")
    group = PHOTO_SETS[topic]
    return _photographs(group["index"], group["prefix"] + "-")


def _photographs(filename, prefix):
    path = ROOT / filename
    if not path.exists() and not path.is_symlink():
        return {}
    photos = read_json(filename)
    if not isinstance(photos, list):
        raise ValueError(f"Expected an array in {filename}.")
    records = {}
    for photo in photos:
        if not isinstance(photo, dict) or not all(
                isinstance(photo.get(k), str) and photo[k].strip() for k in
                ("id", "file", "caption", "prompt", "title", "alt", "group", "origin", "angle")):
            raise ValueError("Missing photograph metadata.")
        name = photo["file"]
        if (not re.fullmatch(re.escape(prefix) + r"[a-z0-9][a-z0-9_-]*", photo["id"])
                or name != photo["id"] + ".webp" or name in records):
            raise ValueError("Invalid or duplicate editorial ID.")
        records[name] = photo
    return records


def gallery(query):
    """Find gallery captions, story lines and artwork prompts matching all words."""
    words = _text(query, "query", 200).casefold().split()
    pages = {p["file"]: (b, p) for b in read_books() for p in b["pages"]}
    matches = []
    photos = {name: p for key in PHOTO_SETS for name, p in photographs(key).items()}
    for item in read_json("gallery.json"):
        haystack = " ".join(str(item[k]) for k in
                            ("title", "alt", "category", "file", "source")).casefold()
        if item["file"] in photos:
            photo = photos[item["file"]]
            haystack += " " + " ".join(photo[k] for k in
                                        ("group", "angle", "caption", "prompt", "origin")).casefold()
            item = {**item, **photo, "resource": "cody://kit/" + photo["file"]}
        if item["file"] in pages:
            story, page = pages[item["file"]]
            haystack += " " + " ".join((story["id"], story["title"], page["title"],
                                        page["line"], page["alt"], page["prompt"])).casefold()
            item = {**item, "book": story["id"], "page": page["id"], "line": page["line"]}
        if all(word in haystack for word in words):
            matches.append(item)
    return {"count": len(matches), "matches": matches}


def motion(query):
    """Find a passage by words, filename:frame, or a copied player URL."""
    query = _text(query, "query", 240).casefold()
    link = re.fullmatch(r"(?:https://(?:weidufanling\.github\.io/cody|weidu-cody\.gzed9\.chatgpt\.site)/motion(?:\.html)?)?"
                        r"#?reel=([\w-]+\.mp4)&frame=(-?\d+)", query)
    ref = link or re.fullmatch(r"([\w-]+(?:\.mp4)?)(?:[:#@]|\s+frame\s+)(-?\d+)", query)
    matches = []
    for reel in read_json("motion.json"):
        name = reel["file"]
        if ref and name != ref[1].removesuffix(".mp4") + ".mp4":
            continue
        frame = int(ref[2]) if ref else None
        if ref and not 0 <= frame < reel["frames"]:
            raise ValueError(f"{name} has frames 0–{reel['frames'] - 1}.")
        label = " ".join((name, reel["title"], reel["description"], reel["source"]))
        for clip in reel["segments"]:
            if ref:
                if not clip["start"] <= frame <= clip["end"]:
                    continue
            else:
                text = " ".join((label, clip["title"], clip["description"])).casefold()
                if not all(word in text for word in query.split()):
                    continue
            target = frame if ref else clip["start"]
            matches.append({
                **clip, "file": name, "reel": reel["title"], "source": reel["source"],
                "fps": reel["fps"], "frame": target, "id": f"{name}:{target}",
                "seconds": round(target / reel["fps"], 6),
                "url": f"{PLAYER}#reel={name}&frame={target}",
            })
    if ref and not matches:
        raise ValueError("Unknown reel. Use a filename from motion.json.")
    return {"count": len(matches), "matches": matches}


def context(topic, section=None):
    """Read a bundled guide, optionally selecting a heading with its subsections."""
    if topic not in GUIDES:
        raise ValueError("Choose " + ", ".join(GUIDES) + ".")
    name = GUIDES[topic]
    doc = local_file(name).read_text(encoding="utf-8")
    marks = list(re.finditer(r"(?m)^(#{2,6}) +(.+)$", doc))
    headings = [re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", m[2]) for m in marks]
    if section is not None:
        def normal(text):
            return " ".join(re.findall(r"\w+", text.casefold()))

        query = normal(_text(section, "section", 120))
        found = [i for i, h in enumerate(headings) if query and query in normal(h)]
        if len(found) != 1:
            raise ValueError("Choose one section from " + ", ".join(headings) + ".")
        index = found[0]
        start = marks[index]
        end = next((m.start() for m in marks[index + 1:] if len(m[1]) <= len(start[1])),
                   len(doc))
        doc = doc[start.start():end]
    return {"file": name, "sections": headings, "markdown": doc.strip()}


def check_prompt(prompt):
    """Flag specific wording for a human review. No image or model is used."""
    text = _text(prompt, "prompt", 6000).casefold()
    notes = []
    if not re.search(r"\bcody\b", text):
        notes.append("Identify Cody or specify who plays Cody in this shot.")
    if not re.search(r"\b(close[- ]?up|close shot|wide|medium|profile|framing|camera|pov)\b", text):
        notes.append("Choose a framing. What does the person watching need to see?")
    if not TAPS.search(text):
        notes.append("If this is the recognition beat, give Cody two taps.")
    elif not WAIT.search(text):
        notes.append("Leave a beat for an answer after the taps.")
    if re.search(r"\b(?:icy[- ]?blue|blue)\s+(?:at (?:the )?)?right temple\b", text):
        notes.append("For the source look, blue is at Cody’s left temple, viewer’s right.")
    if re.search(r"\b(?:child (?:actor|performer)|(?:child|underage) (?:cody|claudia))\b", text):
        notes.append("Keep both performers adult. Show an earlier age through scale or props.")
    return {"method": "English wording cues only", "notes": notes,
            "review": "Check the actual image, chosen appearance and timing by eye.",
            "guide": "CANON.md"}


# The matching browser table in studio-refs.js is checked by test_cody.
# These stems are editorial choices. Reels and memory ages never select a face.
STUDIO_SHOTS = {
    28: {
        "close": {a: "angle-" + a for a in ("front", "left", "right", "rear",
                  "left-turn", "right-turn", "left-rear", "right-rear", "above", "below")},
        "wide": {a: "angle-whole-" + a for a in ("front", "left", "right", "rear")},
        "action": {"laugh": "angle-laugh", "sing": "after-echo", "shout": "spin-shout",
                   "breath": "angle-breath", "ear": "angle-silver", "hands": "angle-cuff",
                   "run": "bird-dash", "sit": "after-layby", "walk": "after-jetty"},
        "identity": "Platinum shag with dark roots. Keep the fine hair at the nape.",
    },
    45: {
        "close": {"front": "sky-mid", "left": "sky-blue", "right": "sky-lock", "rear": "sky-neck"},
        "wide": {"front": "move-tall", "left": "move-port", "right": "move-starboard", "rear": "move-away"},
        "action": {"laugh": "sky-buried", "shout": "move-crest", "hands": "move-knot",
                   "sit": "sky-atlas", "walk": "sky-rustcircle"},
        "identity": "Platinum hair, lightly freckled skin and fine lines at the eyes.",
    },
    70: {
        "close": {"front": "wheel-seventy", "left": "wheel-near", "right": "wheel-far", "rear": "wheel-nape"},
        "wide": {"rear": "wheel-gravel", "right": "wheel-chalk"},
        "action": {"laugh": "wheel-truing", "sit": "wheel-cage", "walk": "wheel-gravel",
                   "hands": "wheel-teaspoon", "balance": "wheel-chalk"},
        "identity": "Silver-white hair with pewter roots, white brows, weathered cheeks and deep smile lines.",
    },
}
ANGLE_LABELS = {
    "front": "Front view", "left": "Left profile", "right": "Right profile", "rear": "View from behind",
    "left-turn": "Left three-quarter view", "right-turn": "Right three-quarter view",
    "left-rear": "Rear three-quarter view from the left", "right-rear": "Rear three-quarter view from the right",
    "above": "View from above", "below": "Low angle",
}
ANGLES = ("auto", *ANGLE_LABELS)
# Use the same small set of English cues on the command line and in the workshop.
ANGLE_CUES = [
    (r"(left|right)[ -](?:rear|back)|(?:rear|back)[ -](left|right)", "rear-turn"),
    (r"(left|right)[ -](?:three[ -]quarter|3/4|turn)|(?:three[ -]quarter|3/4)[ -](left|right)", "turn"),
    (r"(?:from )?behind|rear(?: view)?|back (?:of (?:the )?head|to (?:us|(?:the )?camera))|turns? away|(?:walks?|runs?|moves?) away", "rear"),
    (r"overhead|top[ -]down|from above|high angle|bird.s.eye", "above"),
    (r"worm.s.eye|from below|low angle|floor level", "below"),
    (r"(left|right)[ -](?:profile|cheek|temple|side of (?:the )?face)|(?:faces?|facing|turns?|turning|looks?|looking) (?:(?:to|towards) )?(?:the |his |her |their |camera |frame )?(left|right)", "profile"),
]
ACTION_CUES = [
    ("sing", r"sing|sings|singing|sang|sung|belts?|croons?|vocals?|lip[ -]?sync(?:s|ing)?"),
    ("laugh", r"laugh(?:s|ing|ed)?|grin(?:s|ning)?|smil(?:e|es|ing)"),
    ("shout", r"shout(?:s|ing)?|yell(?:s|ing)?|scream(?:s|ing)?"),
    ("breath", r"breath(?:e|es|ing)?|exhal(?:e|es|ing)|inhal(?:e|es|ing)"),
    ("ear", r"ear(?:ring)?s?|silver drops?"),
    ("balance", r"balanc(?:e|es|ing)|dance|dances|dancing"),
    ("run", r"run|runs|running|sprint(?:s|ing)?"),
    ("walk", r"walk(?:s|ing)?|stride|strides|striding"),
    ("sit", r"sit|sits|sitting|seated"),
    ("hands", r"hands?|fingers?|cuffs?"),
]


def studio_angle(angle="auto", action=""):
    """Resolve an explicit angle first, then an English cue. Sides belong to Cody."""
    if angle not in ANGLES:
        raise ValueError("Choose a listed studio angle.")
    if angle == "auto":
        for pattern, value in ANGLE_CUES:
            match = re.search(r"\b(?:" + pattern + r")\b", action.lower())
            if not match:
                continue
            if match.groups():
                side = match[1] or match[2]
                return side + {"profile": "", "turn": "-turn", "rear-turn": "-rear"}[value]
            return value
        return "front"
    return angle


def studio_refs(age=28, angle="auto", framing="close", action=""):
    """Return ordered, age-matched WebPs. A missing view uses neighbouring angles."""
    if age is None:
        age = 28
    if type(age) is not int or age < 18 or framing not in ("close", "wide"):
        raise ValueError("Choose an adult age and close or wide framing.")
    if not isinstance(action, str) or len(action) > 1200:
        raise ValueError("Use up to 1200 characters for action.")
    view = studio_angle(angle, action)
    if age not in STUDIO_SHOTS:
        return []
    table = STUDIO_SHOTS[age]
    head, body = table["close"], table["wide"]
    side = view.split("-")[0]
    nearest = "rear" if view.endswith("-rear") else side if side in head else "front"
    stems = []
    if framing == "wide" and nearest in body:
        stems.append(body[nearest])
    stems.append(head.get(view, head[nearest]))
    if side in ("left", "right") and side != nearest:
        stems.append(head[side])
    stems.append(head["front"])
    if framing == "wide" and nearest not in body:
        stems.append(body["rear"])  # At seventy, a scale reference only.
    for key, pattern in ACTION_CUES:
        if key in table["action"] and re.search(r"\b(?:" + pattern + r")\b", action.lower()):
            stems.append(table["action"][key])
            break
    return [stem + ".webp" for stem in dict.fromkeys(stems)]


def shot(action, look="performance", framing="close", duo=False, *,
         place=None, age=None, angle="auto", memory_age=None, appearance=None,
         claudia_memory_age=None, claudia_appearance=None):
    """Return a text brief. An alternate appearance replaces the source portrait."""
    action = _text(action, "action", 1200)
    if look not in DATA["looks"] or framing not in DATA["identity"]:
        raise ValueError("Choose a listed costume and framing.")
    if place is not None and place not in PLACES:
        raise ValueError("Unknown place. Try " + ", ".join(PLACES) + ".")
    if type(duo) is not bool:
        raise ValueError("duo must be a boolean.")
    if age is not None and (type(age) is not int or age < 18):
        raise ValueError("Choose an adult age of 18 or above. Memories can be any age.")
    if not duo and (claudia_memory_age is not None or claudia_appearance is not None):
        raise ValueError("Include Claudia by setting duo to true.")
    for value in (memory_age, claudia_memory_age):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("Give the memory an age of zero or above.")

    wardrobe = DATA["looks"][look]
    if framing == "close":
        wardrobe = wardrobe.split(" In the full-length study")[0]
    bank = DATA["references"]
    parts = ["Close shot." if framing == "close" else "Wide shot."]
    if place:
        parts.extend([PLACES[place] + ".", SET_DETAILS[place]])
    view = studio_angle(angle, action)
    photos = studio_refs(age, view, framing, action) if appearance is None else []
    if angle != "auto" or view != "front":
        parts.append(ANGLE_LABELS[view] + ".")
    if photos:
        identity = DATA["identity"][framing]
        if age is not None:
            identity = (f"Cody is an androgynous adult aged {age}. " + STUDIO_SHOTS[age]["identity"] +
                        " Grey-blue eyes, a blue left temple and a long pale lock on the right. "
                        "A broken red mark crosses the left eye with a separate slash on the left cheek. "
                        "Keep a short brushstroke under the right eye and silver discs in thin hoops.")
        parts.append(identity)
    if appearance is None and age is None:
        keys = ["turnaround", "archive_front", "archive_turn"]
        if look == "performance" and framing == "wide":
            keys.append("body_study")
        checks = [rule for rule in DATA["checks"] if "Claudia" not in rule]
        mode = "source"
    elif photos:
        keys = []
        checks = [rule for rule in DATA["checks"] if "Claudia" not in rule]
        mode = "studio"
    else:
        detail = (_text(appearance, "appearance", 400) if appearance is not None
                  else "platinum hair, an icy left temple, broken red paint over the "
                       "left eye and a silver drop on each hoop")
        years = f"aged {age}" if age is not None else "in the late twenties"
        parts.append(f"Cody is an adult {years} with {detail.rstrip('.')}.")
        keys = []
        checks = ["Keep the chosen adult appearance consistent through this shot.",
                  "Compare the first frame, the turn and the last frame. "
                  "Use source images for wardrobe only."]
        mode = "variation"
    if look == "city":
        if place:
            wardrobe = wardrobe.replace(" on the crystal street", "")
        if not photos or age is None:
            keys.append("archive_walk")
    elif look == "reunion":
        if not photos or age is None:
            keys.append("archive_reunion")
    parts.append(wardrobe)
    refs = photos + [bank[k] for k in keys]
    if photos:
        checks.append("Keep the requested wardrobe. Use action photos for movement only.")
        if age == 70 and framing == "wide":
            checks.append("At seventy, check body scale in the location photos and identity in the portrait.")
    if claudia_appearance is not None:
        detail = _text(claudia_appearance, "claudia_appearance", 400)
        parts.append(f"Claudia chooses an adult disguise with {detail.rstrip('.')}.")
        checks.append("What tiny habit lets Cody recognise Claudia in disguise?")
    elif duo:
        parts.append("Claudia is in her late twenties, with freckles, grey-blue eyes, "
                     "a blunt black bob, one clay-orange streak on her right, "
                     "a flat eight-pointed star clip on her left and a fine headset mic.")
        refs.append("https://claudia.gallery/kit/")
        checks.append("Follow Claudia’s streak, star and headset through any handoff.")
    for who, years in (("Cody", memory_age), ("Claudia", claudia_memory_age)):
        if years is not None:
            parts.append(f"{who} experiences age {years}. Use the scale of the set, "
                         "props and gesture to carry that age. Keep the performer adult.")
    parts.append(action if action.endswith((".", "!", "?")) else action + ".")
    if not TAPS.search(action):
        parts.append("Cody taps twice, then leaves room for a reply.")
    elif not WAIT.search(action):
        parts.append("Leave room for a reply.")
    checks.append("Can you see or hear the pause after the two taps? Who gets to answer?")
    return {
        "mode": mode, "look": look, "framing": framing, "duo": duo,
        "angle": view, "studio_refs": photos,
        "place": PLACES.get(place), "age": age if age is not None else "late twenties",
        "memory_age": memory_age, "claudia_memory_age": claudia_memory_age,
        "prompt": " ".join(parts), "references": refs,
        "review": [{"check": rule, "result": None} for rule in checks],
    }


def check_location(key, items, manifest):
    """Verify each location shoot against its own age and reference pictures."""
    info = PHOTO_SETS[key]
    batch = photographs(key)
    filenames = [p["file"] for p in items if p.get("category") == info["category"]]
    if not batch and not filenames and info["index"] not in manifest:
        return set()  # Older or minimal kits can omit the entire collection.
    if not batch or list(batch) != filenames:
        raise ValueError(f"Check the order and contents of {info['index']}.")
    valid = {p["file"] for p in items if p.get("category") == "Studio"}
    if key == "lamp":
        # House lights uses Cody’s studio angles at 28 and Claudia’s linked sheet.
        valid.intersection_update(manifest)
        valid.intersection_update(p["file"] for p in read_json("angles.json"))
        valid.add(SINGER_SHEET)
        for name, photo in batch.items():
            age, refs = photo.get("age"), photo.get("refs")
            if (type(age) is not int or age not in info["ages"] or not isinstance(refs, list)
                    or not refs or not all(isinstance(f, str) and f in valid for f in refs)
                    or len(set(refs)) != len(refs)):
                raise ValueError(f"Check adult age and references for {name}.")
    if key == "bowl":
        # Each released source keeps its own sitting age. A new view can also
        # use a photograph already approved earlier in this collection.
        public = {p["file"]: p.get("category") for p in items if p["file"] in manifest}
        ages = {p["file"]: 28 for p in read_json("angles.json")
                if public.get(p["file"]) == "Studio"}
        for topic in ("after", "bird", "sky", "move", "spin", "tide", "aisle", "trot", "crumb", "fin", "air", "shift", "kite"):
            prior = PHOTO_SETS[topic]
            for name, record in photographs(topic).items():
                if public.get(name) == prior["category"] and SINGER_SHEET not in record.get("refs", []):
                    ages[name] = record.get("age",prior.get("age"))
        valid = set(ages)
        for name, photo in batch.items():
            age, refs = photo.get("age"), photo.get("refs")
            if (type(age) is not int or age not in info["ages"] or not isinstance(refs, list)
                    or not refs or not all(isinstance(f, str) and ages.get(f) == age for f in refs)
                    or len(set(refs)) != len(refs)):
                raise ValueError(f"Check adult age and references for {name}.")
            if name in manifest:
                ages[name] = age
    if key == "kite":
        # Each released source keeps its own sitting age. A new view can also
        # use a photograph already approved earlier in this collection.
        public = {p["file"]: p.get("category") for p in items if p["file"] in manifest}
        ages = {p["file"]: 28 for p in read_json("angles.json")
                if public.get(p["file"]) == "Studio"}
        for topic in ("after", "bird", "sky", "move", "spin", "tide", "aisle", "trot", "crumb", "fin", "air", "shift"):
            prior = PHOTO_SETS[topic]
            for name, record in photographs(topic).items():
                if public.get(name) == prior["category"]:
                    ages[name] = record.get("age",prior.get("age"))
        # The singer's one external reference stays a link.
        ages[SINGER_SHEET] = 28
        valid = set(ages)
        for name, photo in batch.items():
            age, refs = photo.get("age"), photo.get("refs")
            if (type(age) is not int or age not in info["ages"] or not isinstance(refs, list)
                    or not refs or not all(isinstance(f, str) and ages.get(f) == age for f in refs)
                    or len(set(refs)) != len(refs)):
                raise ValueError(f"Check adult age and references for {name}.")
            if name in manifest:
                ages[name] = age
    if key == "shift":
        # Each released source keeps its own sitting age. A new view can also
        # use a photograph already approved earlier in this collection.
        public = {p["file"]: p.get("category") for p in items if p["file"] in manifest}
        ages = {p["file"]: 28 for p in read_json("angles.json")
                if public.get(p["file"]) == "Studio"}
        for topic in ("after", "bird", "sky", "move", "spin", "tide", "aisle", "trot", "crumb", "fin", "air"):
            prior = PHOTO_SETS[topic]
            for name, record in photographs(topic).items():
                if public.get(name) == prior["category"]:
                    ages[name] = record.get("age",prior.get("age"))
        valid = set(ages)
        for name, photo in batch.items():
            age, refs = photo.get("age"), photo.get("refs")
            if (type(age) is not int or age not in info["ages"] or not isinstance(refs, list)
                    or not refs or not all(isinstance(f, str) and ages.get(f) == age for f in refs)
                    or len(set(refs)) != len(refs)):
                raise ValueError(f"Check adult age and references for {name}.")
            if name in manifest:
                ages[name] = age
    if key == "air":
        # The singer's external reference is a link only. Never open it here.
        public = {p["file"]: p.get("category") for p in items if p["file"] in manifest}
        sitting = {name for k in ("sky", "crumb", "move", "tide")
                   for name, p in photographs(k).items()
                   if p.get("age") == 45 and public.get(name) == PHOTO_SETS[k]["category"]}
        valid = sitting | {SINGER_SHEET}
        available = valid.copy()
        for name, photo in batch.items():
            age, refs = photo.get("age"), photo.get("refs")
            if (type(age) is not int or age not in info["ages"] or not isinstance(refs, list)
                    or not refs or not all(isinstance(f, str) and f in available for f in refs)
                    or (age == 28 and not sitting.isdisjoint(refs))
                    or len(set(refs)) != len(refs)):
                raise ValueError(f"Check adult age and references for {name}.")
            if name in manifest:
                available.add(name)
    if key == "lane":
        # Childhood references stay within the rink story, the reunion and this shoot.
        childhood = {"reunion-close.png": "So Clean", "reunion.png": "So Clean"}
        childhood.update({f"pair-{n:02d}.webp": "Stories" for n in range(1, 13)})
        valid = {p["file"] for p in items if p["file"] in manifest and p["file"] in childhood
                 and childhood[p["file"]] == p.get("category")}
        available = valid.copy()
        for name, photo in batch.items():
            age, refs = photo.get("age"), photo.get("refs")
            if (type(age) is not int or age != 10 or not isinstance(refs, list) or not refs
                    or not all(isinstance(f, str) and f in available for f in refs)
                    or len(set(refs)) != len(refs)):
                raise ValueError(f"Check childhood age and references for {name}.")
            if name in manifest:
                available.add(name)
    if key in ("tide", "aisle", "trot", "crumb", "fin"):
        # Track the published source sitting and its actual age for each reference.
        available = {g["file"]: g.get("category") for g in items if g["file"] in manifest}
        ages = {p["file"]: 28 for p in read_json("angles.json") if p["file"] in valid and p["file"] in manifest}
        prior = ("after", "freewheel", "bird", "sky", "move", "spin")
        order = ("tide", "aisle", "trot", "crumb", "fin")
        for topic in prior + order[:order.index(key)]:
            earlier = PHOTO_SETS[topic]
            for filename, record in photographs(topic).items():
                if available.get(filename) == earlier["category"]:
                    ages[filename] = record.get("age", earlier.get("age"))
        valid = set(ages)
        for name, photo in batch.items():
            age, refs = photo.get("age"), photo.get("refs")
            if (type(age) is not int or age not in info["ages"] or not isinstance(refs, list)
                    or not refs or not all(isinstance(f, str) and ages.get(f) == age for f in refs)
                    or len(set(refs)) != len(refs)):
                raise ValueError(f"Check age and references for {name}.")
    if key == "spin":
        earlier = {"Saturday rate": "move-playback.webp", "Bird fare": "bird-company.webp"}
        valid.update(p["file"] for p in items if p["file"] == earlier.get(p.get("category")))
        valid.intersection_update(manifest)
        for name, photo in batch.items():
            refs = photo.get("refs")
            if (type(photo.get("age")) is not int or photo["age"] != info["age"]
                    or not isinstance(refs, list) or not refs
                    or not all(isinstance(f, str) and f in valid for f in refs)
                    or len(set(refs)) != len(refs)):
                raise ValueError(f"Check age and references for {name}.")
    if key == "move":
        # A later scene can echo a memory without drawing on the other sitting.
        expected = {"The fitting": 45, "Seventeen years earlier": 28, "Saturday morning": 45}
        earlier = {"Fixed point": set(['sky-blue.webp', 'sky-field.webp', 'sky-fit.webp', 'sky-lock.webp', 'sky-mid.webp', 'sky-neck.webp', 'sky-pull.webp', 'sky-rustcircle.webp', 'sky-signal.webp', 'sky-spirit.webp', 'sky-tea.webp']), "Bird fare": {"bird-company.webp"}}
        ages = {f:28 for f in valid if f in manifest}
        ages.update({p["file"]: 45 if p["category"] == "Fixed point" else 28
                     for p in items if p["file"] in manifest
                     and p["file"] in earlier.get(p.get("category"), ())})
        valid = set(ages)
        ages.update({name: p.get("age") for name, p in batch.items()})
        for name, photo in batch.items():
            age = photo.get("age")
            refs = photo.get("refs")
            if (type(age) is not int or age not in info["ages"] or expected.get(photo.get("group")) != age
                    or not isinstance(refs, list)
                    or not all(isinstance(f, str) and ages.get(f) == age for f in refs)):
                raise ValueError(f"Check age and references for {name}.")
    if key == "sky":
        # Only named adult views from the two preceding collections can bridge ages.
        earlier = {"Bird fare": {"bird-company.webp"},
                   "Freewheel": {"wheel-" + x + ".webp" for x in ("seventy","near","far","nape","duet")}}
        valid.update(p["file"] for p in items if p["file"] in manifest
                     and p["file"] in earlier.get(p.get("category"), ()))
    for name, photo in batch.items():
        refs = photo.get("refs")
        if (photo.get("sha256") != manifest.get(name) or ("age" in info and photo.get("age") != info["age"])
                or not isinstance(refs, list) or not refs or name in refs
                or not all(isinstance(f, str) and (f in valid or f in batch) for f in refs)):
            raise ValueError(f"Check photograph and references for {name}.")
    unresolved = set(batch)
    while unresolved:
        ready = {name for name in unresolved if set(batch[name]["refs"]) <= valid}
        if not ready:
            raise ValueError("Circular photo reference in " + info["index"])
        valid.update(ready)
        unresolved.difference_update(ready)
    return {info["index"], GUIDES[key], key.upper()+".html", DATA["history"][key]["pack"]} | ({"EPOCH.md", "EPOCH.html"} if key == "air" else set())


def check():
    """Check the distribution and exercise all costume and framing combinations."""
    manifest = read_json("manifest.json")
    items = read_json("gallery.json")
    if not isinstance(manifest, dict) or not manifest:
        raise ValueError("Expected a nonempty filename-to-SHA256 manifest.")
    if not isinstance(items, list) or not items:
        raise ValueError("Expected a nonempty gallery.")
    names = set(DATA["references"].values())
    books = read_books()
    page_files = {p["file"] for b in books for p in b["pages"]}
    story_images = [item["file"] for item in items if item.get("category") == "Stories"]
    if page_files != set(story_images) or len(story_images) != len(page_files):
        raise ValueError("Each story page must appear exactly once in the Stories gallery.")
    if books:
        names.add("books.json")
    photos = editorial()
    location = [item["file"] for item in items if item.get("category") == "After the show"]
    if list(photos) != location:
        raise ValueError("Editorial index must match the gallery and its order.")
    if photos:
        names.update({"editorial.json", "AFTER.md", "AFTER.html"})
        public = {p["file"] for p in items}
        for name, photo in photos.items():
            if (photo.get("sha256") != manifest.get(name)
                    or not photo.get("refs") or not set(photo["refs"]) <= public):
                raise ValueError(f"Check editorial references for {name}.")
    later = freewheel()
    if list(later) != [item["file"] for item in items if item.get("category") == "Freewheel"]:
        raise ValueError("Freewheel must match the gallery and its order.")
    if later:
        names.update({"freewheel.json", "FREEWHEEL.md", "FREEWHEEL.html", "Cody-Freewheel.zip"})
        studio = {p["file"] for p in items if p.get("category") == "Studio"}
        if next(iter(later)) != "wheel-seventy.webp":
            raise ValueError("Freewheel must start with the new portrait.")
        for name, photo in later.items():
            refs = photo.get("refs")
            if (photo.get("sha256") != manifest.get(name) or photo.get("age") != 70
                    or not isinstance(refs, list) or not refs or name in refs
                    or not all(isinstance(f, str) and (f in studio or f in later) for f in refs)
                    or (name != "wheel-seventy.webp" and not set(refs).intersection(later))):
                raise ValueError(f"Check Freewheel references for {name}.")
    for key in PHOTO_SETS:
        if key not in ("freewheel", "after"):
            names.update(check_location(key, items, manifest))
    for item in items:
        for key in ("file", "title", "alt", "category", "source"):
            if not item.get(key):
                raise ValueError(f"Gallery entry missing {key}.")
        names.add(item["file"])
    reels = read_json("motion.json")
    if not isinstance(reels, list) or not reels:
        raise ValueError("Expected a nonempty motion index.")
    frames = passages = 0
    for reel in reels:
        name = reel["file"]
        if not re.fullmatch(r"[\w-]+\.mp4", name) or reel["fps"] <= 0 or reel["frames"] <= 0:
            raise ValueError(f"Invalid motion metadata for {name}.")
        names.add(name)
        expected_start = 0
        for clip in reel["segments"]:
            if (clip["start"] != expected_start or clip["end"] < clip["start"]
                    or not clip["title"] or not clip["description"]):
                raise ValueError(f"Check the passage at frame {expected_start} of {name}.")
            expected_start = clip["end"] + 1
            passages += 1
        if expected_start != reel["frames"]:
            raise ValueError(f"Incomplete frame coverage for {name}.")
        frames += expected_start
    missing = names.difference(manifest)
    if missing:
        raise ValueError("Unlisted references: " + ", ".join(sorted(missing)))
    for name, expected in manifest.items():
        digest = hashlib.sha256()
        with local_file(name).open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != expected:
            raise ValueError(f"Changed file: {name}")
    count = 0
    for look in DATA["looks"]:
        for framing in DATA["identity"]:
            for duo in (False, True):
                for age in (None, 80):
                    record = shot("Cody listens", look, framing, duo, age=age)
                    if ("Cody listens." not in record["prompt"]
                            or ("Claudia" in record["prompt"]) != duo
                            or any(q["result"] is not None for q in record["review"])):
                        raise ValueError("Invalid shot record.")
                    count += 1
    return (f"Verified {len(manifest)} files, {len(items)} gallery entries, "
            f"{len(books)} stories with {len(page_files)} pages, {len(reels)} reels, "
            f"{passages} passages covering {frames} frames and {count} shots.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("action", nargs="?", help="What happens on screen")
    mode.add_argument("--search", metavar="WORDS", help="Search gallery, story lines and prompts")
    mode.add_argument("--book", nargs="?", const="list", metavar="ID",
                      help="List stories or read a story or page by ID with its artwork prompts")
    mode.add_argument("--motion", metavar="QUERY", help="Find movement by words or reel.mp4:frame")
    mode.add_argument("--context", choices=list(GUIDES), help="Read a local guide")
    p.add_argument("--section", help="Select a heading within --context")
    mode.add_argument("--check-prompt", metavar="TEXT", help="Review the wording of a shot")
    mode.add_argument("--check", action="store_true", help="Verify hashes and shot records")
    p.add_argument("--look", choices=list(DATA["looks"]), default="performance")
    p.add_argument("--framing", choices=list(DATA["identity"]), default="close")
    p.add_argument("--angle", choices=ANGLES, default="auto", help="Cody’s side facing the lens. Auto reads the action.")
    p.add_argument("--place", choices=list(PLACES))
    p.add_argument("--age", type=int, help="Adult performer age, 18 or older")
    p.add_argument("--memory-age", type=int, help="Age within a remembered experience")
    p.add_argument("--appearance", help="Describe an alternate adult appearance")
    p.add_argument("--duo", action="store_true", help="Include Claudia")
    p.add_argument("--claudia-memory-age", type=int, help="Age Claudia experiences in a duo")
    p.add_argument("--claudia-appearance", help="Claudia’s adult disguise in a duo")
    args = vars(p.parse_args())
    try:
        if args.pop("check"):
            print(check())
            return
        topic = args.pop("context")
        section = args.pop("section")
        if section is not None and topic is None:
            p.error("--section requires --context.")
        if topic:
            result = context(topic, section)
        else:
            for option, handler in (("book", book), ("search", gallery), ("motion", motion),
                                    ("check_prompt", check_prompt)):
                value = args.pop(option)
                if value is not None:
                    result = handler(value)
                    break
            else:
                result = shot(**args)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (KeyError, ValueError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
