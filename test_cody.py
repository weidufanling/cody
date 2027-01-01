"""Run from this directory with python3 -B -m unittest -v test_cody."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import cody
import cody_mcp as mcp
from test_film import BoardTests


class Kit(unittest.TestCase):
    def test_shared_bend(self):
        self.assertIn("popcorn", cody.context("pair", "The bend")["markdown"])
        self.assertIn("wheel", cody.context("rink")["markdown"])
        self.assertEqual(cody.DATA["history"]["rink"]["age"], 10)
        self.assertEqual(mcp.RESOURCES["cody://kit/PAIR.md"], "PAIR.md")
        self.assertEqual(mcp.RESOURCES["cody://kit/RINK.md"], "RINK.md")
        self.assertIn("pair-09.webp", {p["file"] for p in cody.gallery("readmission")["matches"]})

    def test_picture_references_and_previews(self):
        gallery = {p["file"] for p in cody.read_json("gallery.json")}
        lookup = json.loads(cody.local_file("previews.js").read_text(encoding="utf8").splitlines()[0].split("=",1)[1].rstrip(";"))
        self.assertEqual(set(lookup),gallery)
        groups = {name: cody.local_file(name).read_text(encoding="utf8") for name in set(lookup.values())}
        for name, group in lookup.items():
            self.assertIn(json.dumps(name),groups[group])
        for book in cody.read_books():
            for page in book["pages"]:
                for ref in page.get("refs",book.get("refs",[])):
                    self.assertIn(ref,gallery)

    def test_no_repeated_images(self):
        gallery = cody.read_json("gallery.json")
        manifest = cody.read_json("manifest.json")
        self.assertEqual(len(gallery),len({manifest[p["file"]] for p in gallery}))

    def test_boyhood(self):
        self.assertIn("cupboard", cody.context("thunder")["markdown"].lower())
        self.assertIn("Kit", cody.context("thunder", "same hall")["markdown"])
        self.assertEqual(mcp.RESOURCES["cody://kit/THUNDER.md"], "THUNDER.md")
        self.assertEqual(cody.book("thunder-01")["file"], "thunder-01.webp")

    def test_source(self):
        shot = cody.shot("Cody looks up", framing="wide")
        self.assertEqual(shot["mode"], "source")
        self.assertIn("cody-full-length-study.png", shot["references"])
        self.assertNotIn("Claudia", shot["prompt"])
        self.assertTrue(all(q["result"] is None for q in shot["review"]))
        self.assertIn("crystal-back.png", cody.shot("Walk", "city")["references"])
        self.assertIn("reunion.png", cody.shot("Look", "reunion")["references"])

    def test_studio_angles(self):
        for age, front, left, rear in (
                (28, "angle-front", "angle-left", "angle-whole-rear"),
                (45, "sky-mid", "sky-blue", "move-away"),
                (70, "wheel-seventy", "wheel-near", "wheel-gravel")):
            shot = cody.shot("Cody sings the last line and turns left.", age=age)
            self.assertEqual((shot["mode"], shot["angle"]), ("studio", "left"))
            self.assertEqual(shot["references"][:2], [left+".webp", front+".webp"])
            self.assertEqual(shot["studio_refs"], shot["references"])
            self.assertEqual(cody.shot("Left profile", age=age, angle="rear",
                                       framing="wide")["references"][0], rear+".webp")
            self.assertIn("aged " + str(age), shot["prompt"])
        self.assertIn("after-echo.webp", cody.shot("Singing.", age=28)["references"])
        self.assertIn("wheel-truing.webp", cody.shot("Cody laughs.", age=70)["references"])
        for angle in ("elsewhere", "constructor", None):
            with self.assertRaises(ValueError):
                cody.shot("A nod", angle=angle)

    def test_studio_age_and_casting(self):
        ages = {p["file"]: 28 for p in cody.read_json("angles.json")}
        for key, group in cody.PHOTO_SETS.items():
            ages.update({name: p.get("age", group.get("age"))
                         for name, p in cody.photographs(key).items()})
        for age, table in cody.STUDIO_SHOTS.items():
            for group in ("close", "wide", "action"):
                for stem in table[group].values():
                    name = stem + ".webp"
                    self.assertEqual(ages[name], age)
                    self.assertIn("cody://kit/" + name, mcp.RESOURCES)
            for look in cody.DATA["looks"]:
                for angle in cody.ANGLES:
                    for framing in ("close", "wide"):
                        record = cody.shot("Laughs.", look, framing, age=age, angle=angle, memory_age=9)
                        self.assertEqual({ages[n] for n in record["references"]}, {age})
                        self.assertIn("experiences age 9", record["prompt"])
            self.assertEqual(cody.shot("A nod", age=age, appearance="a new face")["studio_refs"], [])
        self.assertEqual(cody.shot("A nod", age=52)["mode"], "variation")

    def test_studio_command_line_and_mcp(self):
        shot = json.loads(subprocess.check_output(
            [sys.executable, "-B", str(cody.ROOT / "cody.py"), "--age", "45",
             "--framing", "wide", "--angle", "right", "Walking."], timeout=10))
        self.assertEqual(shot["references"][0], "move-starboard.webp")
        reply = mcp.call({"name": "cody_shot", "arguments": {
            "action": "Walking.", "age": 45, "framing": "wide", "angle": "right"}})
        self.assertEqual(shot, json.loads(reply["content"][0]["text"]))
        self.assertTrue(mcp.call({"name": "cody_shot", "arguments": {
            "action": "Cody waits.", "angle": "left/right"}})["isError"])

    def test_browser_studio_tables(self):
        js = cody.local_file("studio-refs.js").read_text(encoding="utf-8")
        for name in ("STUDIO_SHOTS", "ANGLE_LABELS", "ANGLE_CUES", "ACTION_CUES"):
            data, _ = json.JSONDecoder().raw_decode(js.split("const " + name + " = ", 1)[1])
            self.assertEqual(data, json.loads(json.dumps(getattr(cody, name))))

    def test_browser_and_python_agree(self):
        import shutil
        if not shutil.which("node"):
            self.skipTest("Optional browser logic check needs Node.")
        cases = [(age, angle, framing, action)
                 for age in (28, 45, 70, 83)
                 for angle in cody.ANGLES
                 for framing in ("wide", "close")
                 for action in ("Cody sings and turns left.", "Behind Cody", "Rear right",
                                "Cody is laughing", "Cody shows a right cheek", "Cody runs.",
                                "Left three-quarter", "Cody looks to the right.", "From above")]
        program = """
const vm=require('vm'), fs=require('fs');
const box=vm.createContext({});
vm.runInContext(fs.readFileSync('studio-refs.js','utf8'),box);
const cases=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(cases.map(a=>box.studioRefs(...a))));
"""
        actual = json.loads(subprocess.check_output(
            ["node", "-e", program], cwd=cody.ROOT, input=json.dumps(cases).encode(), timeout=12))
        self.assertEqual(actual, [cody.studio_refs(*args) for args in cases])

    def test_variation(self):
        shot = cody.shot("Cody pockets the candle.", duo=True, place="diner",
                         age=73, memory_age=6, appearance="a crown of silver curls")
        self.assertEqual(shot["mode"], "variation")
        for term in ("Birthday Diner", "aged 73", "silver curls", "experiences age 6",
                     "Claudia", "taps twice", "reply"):
            self.assertIn(term, shot["prompt"])
        self.assertNotIn("platinum", shot["prompt"])
        self.assertNotIn("cody-face-sheet.png", shot["references"])
        self.assertEqual(cody.shot("Smile", age=18, memory_age=0)["memory_age"], 0)

    def test_diner_and_coat_check(self):
        shot = cody.shot("Cody ducks under the table.", duo=True, age=83,
                         claudia_memory_age=7, place="diner")
        self.assertIn("Claudia experiences age 7.", shot["prompt"])
        self.assertIn("Keep the performer adult.", shot["prompt"])
        disguise = "a silver braid"
        shot = cody.shot("They turn.", duo=True, place="coat", appearance=disguise,
                         claudia_appearance=disguise)
        self.assertEqual(shot["prompt"].count(disguise), 2)
        with self.assertRaises(ValueError):
            cody.shot("Smile", claudia_appearance=disguise)

    def test_input(self):
        for args in ({"action": " "}, {"action": "x" * 1201}, {"age": 17},
                     {"age": True}, {"memory_age": -1}, {"duo": 1}, {"place": "road"},
                     {"appearance": ""}, {"framing": "overhead"}, {"look": "unknown"}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                cody.shot(**{"action": "Smile", **args})

    def test_gallery(self):
        self.assertIn("doors.jpg", [m["file"] for m in cody.gallery("GRASS doors")["matches"]])
        self.assertEqual(cody.gallery("unmatched_xyz")["count"], 0)
        for art in cody.read_json("gallery.json"):
            self.assertIn(art["file"], mcp.RESOURCES.values())

    def test_motion(self):
        record = cody.motion("silver temple")["matches"][0]
        self.assertEqual((record["title"], record["frame"]), ("The new face", 192))
        frame = cody.motion("change.mp4:207")["matches"][0]
        self.assertEqual(frame["url"], "https://weidu-cody.gzed9.chatgpt.site/"
                         "motion.html#reel=change.mp4&frame=207")
        self.assertEqual(cody.motion(frame["url"])["matches"], [frame])
        self.assertEqual(frame["seconds"], 6.9)
        for query in ("change.mp4:-1", "change.mp4:300", "missing.mp4:0"):
            with self.assertRaises(ValueError):
                cody.motion(query)
        self.assertEqual(cody.motion("unmatched_xyz")["count"], 0)

    def test_all_passage_boundaries(self):
        reels = cody.read_json("motion.json")
        self.assertEqual(len({r["file"] for r in reels}), len(reels))
        for reel in reels:
            self.assertEqual(len(reel["segments"]), cody.motion(reel["file"])["count"])
            for clip in reel["segments"]:
                for edge in ("start", "end"):
                    key = f"{reel['file']}:{clip[edge]}"
                    found = cody.motion(key)
                    self.assertEqual(found["count"], 1)
                    self.assertEqual(found["matches"][0]["title"], clip["title"])

    def test_context(self):
        recipe = cody.context("prompts", "third-knock")
        self.assertIn("linocut", recipe["markdown"])
        self.assertNotIn("cloakroom.png", recipe["markdown"])
        self.assertIn("Cody", cody.context("canon")["markdown"])
        self.assertIn("Table for three", cody.context("scenes", "Three beginnings")["markdown"])
        self.assertNotIn("Table for three", cody.context("scenes", "Leave the gap")["markdown"])
        for args in (("story", "unmatched_xyz"), ("../outside",), ("canon", "!")):
            with self.assertRaises(ValueError):
                cody.context(*args)

    def test_prompt_review(self):
        short = cody.check_prompt("Close shot. Cody taps twice.")
        self.assertTrue(any("answer" in note for note in short["notes"]))
        prompt = cody.shot("Cody taps twice.")["prompt"]
        self.assertEqual(prompt.count("taps twice"), 1)
        self.assertFalse(cody.check_prompt(prompt)["notes"])
        side = cody.check_prompt("Medium shot. Cody has an icy blue right temple.")
        self.assertTrue(any("left temple" in note for note in side["notes"]))

    def test_cli(self):
        output = subprocess.check_output(
            [sys.executable, "-B", str(cody.ROOT / "cody.py"), "--duo", "--place", "jam",
             "--age", "68", "--memory-age", "9", "The fader slips."], timeout=10)
        self.assertEqual(json.loads(output)["place"], "The Jam Room")

    def test_manifest_changes_and_links(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            root = Path(tmp)
            image = {"file": "front.png", "category": "Test", "alt": "Face",
                     "title": "Front", "source": "test"}
            (root / "gallery.json").write_text(json.dumps([image]))
            clip = {"title": "Intro", "description": "Watch the door.", "start": 0, "end": 1}
            reel = {"file": "change.mp4", "fps": 24, "frames": 2, "segments": [clip]}
            (root / "motion.json").write_text(json.dumps([reel]))
            names = set(cody.DATA["references"].values()) | {"front.png"}
            for name in names:
                (root / name).write_bytes(b"test")
            digest = hashlib.sha256(b"test").hexdigest()
            (root / "manifest.json").write_text(json.dumps(dict.fromkeys(sorted(names), digest)))
            self.assertIn("Verified", cody.check())
            (root / "motion.json").write_text(json.dumps([{**reel, "frames": 3}]))
            with self.assertRaisesRegex(ValueError, "Incomplete frame coverage"):
                cody.check()
            (root / "motion.json").write_text(json.dumps([reel]))
            front = root / "front.png"
            front.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Changed file"):
                cody.check()
            front.unlink()
            try:
                front.symlink_to(root / "gallery.json")
            except OSError:
                self.skipTest("Symlinks unavailable on this computer")
            with self.assertRaises(mcp.ProtocolError):
                mcp.resource("cody://kit/front.png", read=True)


def request(method, params=None, number=1):
    msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    if number is not None:
        msg["id"] = number
    return msg


def initialize(version="2025-11-25"):
    return request("initialize", {"protocolVersion": version, "capabilities": {},
                                 "clientInfo": {"name": "test", "version": "1"}})


class Books(unittest.TestCase):
    """Use a small independent edition to exercise mixed chapter lengths and access."""

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ("cody.py", "cody_mcp.py", "cody.json"):
            (self.root / name).write_bytes(cody.local_file(name).read_bytes())
        patcher = patch.object(cody, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.books = []
        self.art = []
        # A header fixture for byte transport only. The server never decodes images.
        self.payload = b"RIFF\x04\x00\x00\x00WEBP"
        for slug, count in (("sea", 2), ("half-moon", 1)):
            pages = []
            for number in range(1, count + 1):
                key = f"{slug}-{number:02d}"
                image = key + ".webp"
                entry = {"file": image, "title": "A turn", "alt": "A small door."}
                pages.append({**entry, "id": key, "line": "It creaked.",
                              "prompt": "Dry brush with vermilion ink."})
                self.art.append({**entry, "category": "Stories", "source": slug})
                (self.root / image).write_bytes(self.payload)
            self.books.append({"id": slug, "title": slug.title(), "pages": pages})
        self.write_indexes()

    def write_indexes(self):
        (self.root / "books.json").write_text(json.dumps(self.books), encoding="utf-8")
        (self.root / "gallery.json").write_text(json.dumps(self.art), encoding="utf-8")

    def test_lookup(self):
        self.assertEqual([s["pages"] for s in cody.book()["books"]], [2, 1])
        self.assertEqual(cody.book("sea"), self.books[0])
        page = cody.book("SEA-02")
        self.assertEqual(page["number"], 2)
        self.assertEqual(page["prompt"], "Dry brush with vermilion ink.")
        self.assertEqual(cody.book(page["file"]), page)
        self.assertEqual(page["resource"], "cody://kit/sea-02.webp")
        result = cody.gallery("half-moon creaked vermilion")
        self.assertEqual([p["page"] for p in result["matches"]], ["half-moon-01"])
        for query in ("../books.json", "sea-03", " "):
            with self.assertRaises(ValueError):
                cody.book(query)
        (self.root / "books.json").unlink()
        self.assertEqual(cody.book()["count"], 0)
        self.assertFalse(mcp.story_resources())

    def test_cli_and_stdio(self):
        def run(*args):
            return json.loads(subprocess.check_output(
                [sys.executable, "-B", str(self.root / "cody.py"), "--book", *args], timeout=10))
        self.assertEqual(run(), cody.book())
        self.assertEqual(run("sea"), cody.book("sea"))
        self.assertEqual(run("sea-01"), cody.book("sea-01"))
        messages = [initialize(), request("notifications/initialized", number=None),
                    request("tools/call", {"name": "cody_book", "arguments": {"query": "sea-01"}}, 2),
                    request("resources/read", {"uri": "cody://kit/sea-01.webp"}, 3)]
        replies = subprocess.check_output(
            [sys.executable, "-B", str(self.root / "cody_mcp.py")], timeout=10,
            input=b"".join(json.dumps(m).encode() + b"\n" for m in messages))
        _, shot, image = [json.loads(line)["result"] for line in replies.splitlines()]
        self.assertEqual(json.loads(shot["content"][0]["text"]), cody.book("sea-01"))
        self.assertEqual(image["contents"][0]["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(image["contents"][0]["blob"]), self.payload)

    def test_webp_allowlist(self):
        uri = "cody://kit/sea-01.webp"
        self.assertIn(uri, mcp.story_resources())
        with patch.object(mcp, "RESOURCES", mcp.story_resources()):
            (self.root / "sea-01.webp").write_bytes(b"Not a picture")
            with self.assertRaises(mcp.ProtocolError):
                mcp.resource(uri, read=True)
            with self.assertRaises(mcp.ProtocolError):
                mcp.resource("cody://kit/../sea-01.webp", read=True)
        self.art[0]["category"] = "Private"
        self.write_indexes()
        self.assertNotIn(uri, mcp.story_resources())
        for filename in ("../sea-01.webp", "sea-01.webp.txt", "cody.py", "other.webp"):
            self.books[0]["pages"][0]["file"] = filename
            self.art[0].update(file=filename, category="Stories")
            self.write_indexes()
            self.assertFalse(mcp.story_resources())

    def test_metadata(self):
        self.books.append(self.books[0])
        self.write_indexes()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            cody.read_books()
        self.books.pop()
        self.art.pop()
        self.write_indexes()
        (self.root / "manifest.json").write_text('{"books.json":"unused"}')
        with self.assertRaisesRegex(ValueError, "Stories gallery"):
            cody.check()


class Protocol(unittest.TestCase):
    def setUp(self):
        self.server = mcp.Server()
        self.server.handle(initialize())
        self.server.handle(request("notifications/initialized", number=None))

    def test_negotiation(self):
        s = mcp.Server()
        self.assertIn("error", s.handle(request("tools/list")))
        self.assertEqual(s.handle(initialize("unknown"))["result"]["protocolVersion"],
                         mcp.VERSIONS[0])
        self.assertEqual(mcp.Server().handle(initialize("2025-06-18"))["result"]["protocolVersion"],
                         "2025-06-18")
        self.assertIn("error", s.handle(request("tools/list")))
        self.assertIsNone(s.handle(request("notifications/initialized", number=None)))
        self.assertIn("result", s.handle(request("tools/list")))

    def test_no_arbitrary_paths(self):
        for uri in ("file:///etc/hosts", "cody://kit/../outside", "cody://kit/cody.py",
                    "cody://kit/%2Fetc", "cody://kit/manifest.json", 99):
            result = self.server.handle(request("resources/read", {"uri": uri}))
            self.assertEqual(result["error"]["code"], -32002)
        self.assertEqual(self.server.handle(request("resources/write"))["error"]["code"], -32601)

    def test_resources(self):
        records = self.server.handle(request("resources/list"))["result"]["resources"]
        self.assertIn("cody.json", [r["name"] for r in records])
        art = mcp.resource("cody://kit/doors.jpg", read=True)
        self.assertEqual(art["mimeType"], "image/jpeg")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file("doors.jpg").read_bytes())

    def test_creator_tools(self):
        self.assertEqual(set(mcp.HANDLERS), {tool["name"] for tool in mcp.TOOLS})
        for name, args, expected in [
                ("cody_book", {"query": "list"}, "books"),
                ("cody_motion", {"query": "change.mp4:207"}, "frame=207"),
                ("cody_context", {"topic": "making", "section": "two clocks"}, "two clocks"),
                ("cody_check_prompt", {"prompt": "Cody taps twice."}, "answer")]:
            reply = self.server.handle(request("tools/call", {"name": name, "arguments": args}))
            self.assertFalse(reply["result"]["isError"])
            self.assertIn(expected, reply["result"]["content"][0]["text"])

    def test_bad_arguments(self):
        for args in (None, {"action": "a", "duo": "false"}, {"action": "a", "age": 2},
                     {"action": "a", "path": "CANON.md"}, {"action": "a", "place": []}):
            result = self.server.handle(request("tools/call", {"name": "cody_shot",
                                                               "arguments": args}))
            self.assertTrue(result["result"]["isError"])

    def test_stdio(self):
        messages = [initialize(), request("notifications/initialized", number=None),
                    request("tools/list", number=2),
                    request("tools/call", {"name": "cody_shot",
                           "arguments": {"action": "Cody waves."}}, 3),
                    request("tools/call", {"name": "cody_gallery",
                           "arguments": {"query": "doors"}}, 4),
                    request("resources/read", {"uri": "cody://kit/cody.json"}, 5),
                    request("ping", number="alive")]
        payload = b"{bad json\n" + (b"x" * (mcp.MAX_REQUEST + 2)) + b"\n"
        payload += b"".join(json.dumps(msg).encode() + b"\n" for msg in messages)
        raw = subprocess.check_output([sys.executable, "-B", str(cody.ROOT / "cody_mcp.py")],
                                      input=payload, timeout=10)
        replies = [json.loads(line) for line in raw.splitlines()]
        self.assertEqual([r["id"] for r in replies], [None, None, 1, 2, 3, 4, 5, "alive"])
        self.assertEqual(replies[0]["error"]["code"], -32700)
        self.assertEqual(replies[1]["error"]["code"], -32600)
        self.assertEqual({t["name"] for t in replies[3]["result"]["tools"]}, set(mcp.HANDLERS))
        self.assertIn("Cody waves.", replies[4]["result"]["content"][0]["text"])
        self.assertIn("doors.jpg", replies[5]["result"]["content"][0]["text"])
        self.assertEqual(json.loads(replies[6]["result"]["contents"][0]["text"])["name"], "Cody")
        self.assertEqual(replies[7]["result"], {})



def video_permissions(credits):
    """Compare the shared terms without rewriting any prior release credits."""
    start = credits.index(b"## Make something")
    return credits[start:credits.index(b"## Where the materials come from", start)].strip()


class LampTests(unittest.TestCase):
    def test_lamp(self):
        photos = cody.lamp()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "House lights"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["lamp"]["cover"], photos)
        ages = sorted({p["age"] for p in photos.values()})
        self.assertEqual(cody.DATA["history"]["lamp"]["age"], ages[0] if len(ages) == 1 else ages)
        guide = cody.local_file("LAMP.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in (cody.SINGER_SHEET, "BOWL.html", "EPOCH.html", "AIR.html", "SHIFT.html", "KITE.html", "index.html#lamp"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertEqual(photo["age"], 28)
            who = ("Claudia" if photo["refs"] == [cody.SINGER_SHEET] else
                   "Cody and Claudia" if cody.SINGER_SHEET in photo["refs"] else "Cody")
            self.assertIn(f"{who} at 28 ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_lamp_context(self):
        shots = cody.gallery("house lights")["matches"]
        records = cody.lamp()
        self.assertEqual([p["file"] for p in shots if p["category"] == "House lights"],list(records))
        guide = cody.context("lamp", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        cast = cody.DATA["history"]["lamp"]["cast"]
        self.assertEqual(set(cast), {"Cody", "Claudia"})
        for detail in ("singer", "left", "eight-point star", "diner", "orange", "black bob"):
            self.assertIn(detail, cast["Claudia"])
        for name, details in cast.items():
            self.assertIn("**" + name + ".** " + details, guide)
        self.assertIn("left", cast["Cody"])
        self.assertEqual(cody.DATA["history"]["lamp"]["earlier_stories"], ["BOWL.md","KITE.md","SHIFT.md","AIR.md","EPOCH.md"])
        for name in ["lamp.json", "LAMP.md", "BOWL.md", "KITE.md", "SHIFT.md", "AIR.md", "EPOCH.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_lamp_pack(self):
        import re
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Lamp.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.lamp()) + 4)
            body=pack.read("LAMP.md").decode()
            self.assertTrue(body.startswith("# House lights"))
            self.assertIn("CREDITS.md",body)
            self.assertIn(cody.DATA["history"]["lamp"]["byline"],body)
            self.assertIn(cody.DATA["history"]["lamp"]["credit"],body)
            for chapter in ("EPOCH","AIR","SHIFT","KITE","BOWL"):
                self.assertIn(f"(https://weidu-cody.gzed9.chatgpt.site/{chapter}.html)",body)
            for filename in re.findall(r"\]\((lamp-[\w-]+\.webp)\)", body):
                self.assertIn(filename,pack.namelist())
            self.assertEqual(json.loads(pack.read("lamp.json")), cody.read_json("lamp.json"))
            self.assertEqual(pack.read("CREDITS.md"), cody.local_file("CREDITS.md").read_bytes())
            for photo in cody.lamp().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("House lights. " + photo["title"] + "."))
                self.assertIn(photo["alt"], caption)
                self.assertTrue(caption.endswith("\n\n" + photo["caption"] + "\n"))

    def test_lamp_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("lamp-../private", "lamp-/tmp/test", "after-dock", "lamp-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="House lights")
                for index in ("gallery.json", "lamp.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.lamp()
                self.assertEqual(mcp.photo_resources("lamp"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_lamp_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.lamp()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        source = photo["refs"][0]
        wrong_age = "wheel-nape.webp"
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "lamp" else orig(k)):
            cody.check_location("lamp", items, manifest)
            for refs in ([wrong_age], ["reunion.png"], ["lane-peg.webp"], [name], [], ["angle-unknown.webp"], ["nonsense.webp"], ["thunder-01.webp"], [source, source],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("lamp", items, manifest)
            for age in (10, 70, 18, 9, "45", 45.0, 45, 28.0, "28", None, False):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("lamp", items, manifest)

    def test_lamp_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "lamp", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "LAMP.md")
        index = mcp.resource("cody://kit/lamp.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("lamp.json"))
        hero = cody.DATA["history"]["lamp"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())

    def test_lamp_entry_points(self):
        from html import escape
        import re
        from zipfile import ZipFile
        record = cody.DATA["history"]["lamp"]
        self.assertEqual(record["story"], "LAMP.md")
        self.assertEqual(record["photographs"], "lamp.json")
        self.assertEqual(record["pack"], "Cody-Lamp.zip")
        address = "https://weidu-cody.gzed9.chatgpt.site/"
        cover = cody.lamp()[record["cover"]]
        home = cody.local_file("index.html").read_text()
        self.assertIn('aria-labelledby="lamp-title"', home)
        self.assertIn('id="lamp-title">' + escape(record["title"]), home)
        self.assertIn('href="#picture=' + cover["file"] + '"', home)
        self.assertIn('alt="' + escape(cover["alt"]) + '"', home)
        guide = cody.local_file("LAMP.html").read_text()
        self.assertIn('property="og:image" content="' + address + cover["file"] + '"', guide)
        self.assertIn('content="' + escape(record["scope"]), guide)
        for text in (home, guide):
            self.assertIn('href="Cody-Lamp.zip"', text)
        self.assertIn(address + "#lamp", cody.local_file("README.md").read_text())
        with ZipFile(cody.local_file(record["pack"])) as pack:
            instructions = pack.read("Read me.txt").decode()
            for filename in ("EPOCH.html", "LAMP.html", "BOWL.html", "KITE.html", "SHIFT.html", "AIR.html"):
                self.assertIn(address + filename, instructions)
                self.assertTrue(cody.local_file(filename).is_file())

    def test_lamp_reference_links(self):
        guide = cody.local_file("LAMP.html").read_text()
        self.assertIn('href="angles.html#left~right"', guide)
        self.assertIn('href="#choosing-a-reference"', guide)
        records = cody.lamp()
        angles = {p["file"] for p in cody.read_json("angles.json")}
        for record in records.values():
            fragment = guide.split('<span id="' + record["id"] + '"></span>', 1)[1].split('<span id="lamp-', 1)[0]
            self.assertIn('href="index.html#picture=' + record["file"] + '"', fragment)
            pos = 0
            for ref in record["refs"]:
                target = 'href="' + ref + '"'
                self.assertIn(target, fragment[pos:])
                pos = fragment.find(target, pos) + len(target)
                if ref == cody.SINGER_SHEET:
                    self.assertIn("Singer sheet by anabology", fragment)
                    self.assertNotIn('src="' + ref + '"', guide)
                    self.assertNotIn("cody://kit/" + ref, mcp.RESOURCES)
                    continue
                self.assertIn(ref, angles)
                self.assertTrue(cody.local_file(ref).is_file())
                self.assertEqual(mcp.RESOURCES["cody://kit/" + ref], ref)

    def test_lamp_separate_from_performance(self):
        session = set(cody.lamp()) | {cody.SINGER_SHEET}
        for age in [None, *cody.STUDIO_SHOTS]:
            for angle in cody.ANGLES:
                for framing in ("close", "wide"):
                    self.assertTrue(session.isdisjoint(cody.studio_refs(age, angle, framing)))
            for look in cody.DATA["looks"]:
                shot = cody.shot("Two taps at the table", look, age=age, duo=True, memory_age=10)
                self.assertTrue(session.isdisjoint(shot["references"]))
                self.assertIn("adult", shot["prompt"])
        with self.assertRaises(ValueError):
            cody.shot("Two taps", age=10)
        with self.assertRaises(ValueError):
            cody.studio_refs(age=10)

    def test_lamp_only_sitting(self):
        batch = cody.lamp()
        photo = next(iter(batch.values()))
        items = cody.read_json("gallery.json")
        manifest = cody.read_json("manifest.json")
        angles = {p["file"] for p in cody.read_json("angles.json")}
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "lamp" else orig(k)):
            for source in angles:
                with patch.dict(photo, refs=[source]):
                    cody.check_location("lamp", items, manifest)
                    with self.assertRaisesRegex(ValueError, "references"):
                        cody.check_location("lamp", items, {k:v for k,v in manifest.items() if k != source})
            for bad in ("sky-mid.webp", "air-pencil.webp", "after-dock.webp", "kite-lesson.webp",
                        "bowl-dot.webp", "bowl-ticket.webp", "shift-clock.webp", "pair-01.webp", *batch):
                with patch.dict(photo, refs=[bad]), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("lamp", items, manifest)

    def test_lamp_continuity(self):
        record = cody.DATA["history"]["lamp"]
        self.assertEqual(record["earlier_stories"], ["BOWL.md","KITE.md","SHIFT.md","AIR.md","EPOCH.md"])
        self.assertIn("chair", cody.context("epoch","On the other end")["markdown"])
        self.assertIn(record["byline"],cody.local_file("LAMP.md").read_text())
        self.assertIn(record["credit"],cody.local_file("LAMP.md").read_text())
        self.assertIn(record["credit"],cody.local_file("CREDITS.md").read_text())
        self.assertIn(record["byline"],cody.local_file("CREDITS.md").read_text())
        for name in ("README.md","CANON.md","llms.txt","TOOLS.md"):
            raw = cody.local_file(name).read_text()
            for link in ("(LAMP.md)","(BOWL.md)","(KITE.md)","(SHIFT.md)","(EPOCH.md)","(AIR.md)"):
                self.assertIn(link,raw)
        for name in ("CANON.html","index.html"):
            self.assertIn('href="LAMP.html"',cody.local_file(name).read_text())
        self.assertIn('href="index.html#lamp"',cody.local_file("LAMP.html").read_text())

    def test_lamp_singer(self):
        batch = cody.lamp()
        last = list(batch.values())[-1]
        items = cody.read_json("gallery.json")
        manifest = cody.read_json("manifest.json")
        guide = cody.local_file("LAMP.html").read_text()
        self.assertIn("face sheet by anabology", guide)
        self.assertIn('href="https://claudia.gallery/claudia/"', guide)
        self.assertIn('href="' + cody.SINGER_SHEET + '"', guide)
        self.assertNotIn(cody.SINGER_SHEET, manifest)
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "lamp" else orig(k)):
            for refs in ([cody.SINGER_SHEET], [cody.SINGER_SHEET, "angle-front.webp"],
                         ["angle-whole-left.webp", "angle-left.webp", cody.SINGER_SHEET]):
                with patch.dict(last, refs=refs):
                    cody.check_location("lamp", items, manifest)
            for refs in ([cody.SINGER_SHEET + "?wrong"], [cody.SINGER_SHEET] * 2,
                         ["https://example.com/portrait.png"], ["angle-left.webp", "air-pencil.webp"],
                         ["air-sugar.webp", cody.SINGER_SHEET], [cody.SINGER_SHEET, "sky-tea.webp"]):
                with patch.dict(last, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("lamp", items, manifest)


class BowlTests(unittest.TestCase):
    def test_bowl(self):
        photos = cody.bowl()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "The away game"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["bowl"]["cover"], photos)
        ages = sorted({p["age"] for p in photos.values()})
        self.assertEqual(cody.DATA["history"]["bowl"]["age"], ages[0] if len(ages) == 1 else ages)
        guide = cody.local_file("BOWL.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in ("SKY.html#three-ages", "EPOCH.html", "AIR.html", "SHIFT.html", "KITE.html", "index.html#bowl"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertIn(photo["age"], (28,45))
            self.assertIn(f"Cody at {photo['age']} ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_bowl_context(self):
        shots = cody.gallery("the away game")["matches"]
        records = cody.bowl()
        self.assertEqual([p["file"] for p in shots if p["category"] == "The away game"],list(records))
        guide = cody.context("bowl", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        cast = cody.DATA["history"]["bowl"]["cast"]
        self.assertEqual(set(cast), {"Cody", "Chicago Claudia"})
        self.assertIn("broadcaster", cast["Chicago Claudia"])
        for name, details in cast.items():
            self.assertIn("**" + name + ".** " + details, guide)
        self.assertIn("left", cast["Cody"])
        self.assertEqual(cody.DATA["history"]["bowl"]["earlier_stories"], ["KITE.md","SHIFT.md","AIR.md","EPOCH.md"])
        for name in ["bowl.json", "BOWL.md", "KITE.md", "SHIFT.md", "AIR.md", "EPOCH.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_bowl_pack(self):
        import re
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Bowl.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.bowl()) + 4)
            body=pack.read("BOWL.md").decode()
            self.assertTrue(body.startswith("# The away game"))
            self.assertIn("CREDITS.md",body)
            self.assertIn(cody.DATA["history"]["bowl"]["byline"],body)
            self.assertIn(cody.DATA["history"]["bowl"]["credit"],body)
            for chapter in ("EPOCH","AIR","SHIFT","KITE"):
                self.assertIn(f"(https://weidu-cody.gzed9.chatgpt.site/{chapter}.html)",body)
            for filename in re.findall(r"\]\((bowl-[\w-]+\.webp)\)", body):
                self.assertIn(filename,pack.namelist())
            self.assertEqual(json.loads(pack.read("bowl.json")), cody.read_json("bowl.json"))
            self.assertEqual(hashlib.sha256(pack.read("CREDITS.md")).hexdigest(), "b11117d6e6e5b556df5618fe0b218cb7d7285a623cac74c175877958b43739ee")
            for photo in cody.bowl().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("The away game. " + photo["title"] + "."))
                self.assertIn(photo["alt"], caption)
                self.assertTrue(caption.endswith("\n\n" + photo["caption"] + "\n"))

    def test_bowl_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("bowl-../private", "bowl-/tmp/test", "after-dock", "bowl-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="The away game")
                for index in ("gallery.json", "bowl.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.bowl()
                self.assertEqual(mcp.photo_resources("bowl"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_bowl_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.bowl()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        source = photo["refs"][0]
        wrong_age = "wheel-nape.webp"
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "bowl" else orig(k)):
            cody.check_location("bowl", items, manifest)
            for refs in ([wrong_age], ["reunion.png"], ["lane-peg.webp"], [name], [], ["angle-unknown.webp"], ["nonsense.webp"], ["thunder-01.webp"], [source, source],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("bowl", items, manifest)
            for age in (10, 70, 18, 9, "45", 45.0, None, False):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("bowl", items, manifest)

    def test_bowl_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "bowl", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "BOWL.md")
        index = mcp.resource("cody://kit/bowl.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("bowl.json"))
        hero = cody.DATA["history"]["bowl"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())

    def test_bowl_entry_points(self):
        from html import escape
        import re
        from zipfile import ZipFile
        record = cody.DATA["history"]["bowl"]
        self.assertEqual(record["story"], "BOWL.md")
        self.assertEqual(record["photographs"], "bowl.json")
        self.assertEqual(record["pack"], "Cody-Bowl.zip")
        address = "https://weidu-cody.gzed9.chatgpt.site/"
        cover = cody.bowl()[record["cover"]]
        home = cody.local_file("index.html").read_text()
        self.assertIn('aria-labelledby="bowl-title"', home)
        self.assertIn('id="bowl-title">' + escape(record["title"]), home)
        self.assertIn('href="#picture=' + cover["file"] + '"', home)
        self.assertIn('alt="' + escape(cover["alt"]) + '"', home)
        guide = cody.local_file("BOWL.html").read_text()
        self.assertIn('property="og:image" content="' + address + cover["file"] + '"', guide)
        self.assertIn('content="' + escape(record["scope"]), guide)
        for text in (home, guide):
            self.assertIn('href="Cody-Bowl.zip"', text)
        self.assertIn(address + "#bowl", cody.local_file("README.md").read_text())
        with ZipFile(cody.local_file(record["pack"])) as pack:
            instructions = pack.read("Read me.txt").decode()
            for filename in ("EPOCH.html", "BOWL.html", "KITE.html", "SHIFT.html", "AIR.html"):
                self.assertIn(address + filename, instructions)
                self.assertTrue(cody.local_file(filename).is_file())

    def test_bowl_reference_links(self):
        guide = cody.local_file("BOWL.html").read_text()
        self.assertIn('href="angles.html#left~right"', guide)
        self.assertIn('href="#choosing-a-reference"', guide)
        records = cody.bowl()
        earlier = {p["file"]:28 for p in cody.read_json("angles.json")}
        for key in ("after","bird","sky","move","spin","tide","aisle","trot","crumb","fin","air","shift","kite"):
            earlier.update({name:p.get("age",cody.PHOTO_SETS[key].get("age"))
                            for name,p in cody.photographs(key).items() if cody.SINGER_SHEET not in p.get("refs",[])})
        for record in records.values():
            fragment = guide.split('<span id="' + record["id"] + '"></span>', 1)[1].split('<span id="bowl-', 1)[0]
            self.assertIn('href="index.html#picture=' + record["file"] + '"', fragment)
            pos = 0
            for ref in record["refs"]:
                target = 'href="' + ref + '"'
                self.assertIn(target, fragment[pos:])
                pos = fragment.find(target, pos) + len(target)
                self.assertNotEqual(ref, cody.SINGER_SHEET)
                self.assertTrue(cody.local_file(ref).is_file())
                self.assertEqual(earlier[ref], record["age"])
                self.assertEqual(mcp.RESOURCES["cody://kit/" + ref], ref)
            earlier[record["file"]] = record["age"]

    def test_bowl_separate_from_performance(self):
        session = set(cody.bowl()) | {cody.SINGER_SHEET}
        for age in [None, *cody.STUDIO_SHOTS]:
            for angle in cody.ANGLES:
                for framing in ("close", "wide"):
                    self.assertTrue(session.isdisjoint(cody.studio_refs(age, angle, framing)))
            for look in cody.DATA["looks"]:
                shot = cody.shot("Two taps at the table", look, age=age, duo=True, memory_age=10)
                self.assertTrue(session.isdisjoint(shot["references"]))
                self.assertIn("adult", shot["prompt"])
        with self.assertRaises(ValueError):
            cody.shot("Two taps", age=10)
        with self.assertRaises(ValueError):
            cody.studio_refs(age=10)

    def test_bowl_only_earlier_photographs(self):
        batch = cody.bowl()
        names = list(batch)
        items = cody.read_json("gallery.json")
        manifest = cody.read_json("manifest.json")
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "bowl" else orig(k)):
            first = batch[names[0]]
            for source, age in (("sky-mid.webp",45),("sky-blue.webp",45),("sky-lock.webp",45),
                                ("sky-neck.webp",45),("sky-tea.webp",45),("air-pencil.webp",45),
                                ("air-platform.webp",45),("kite-thread.webp",28),
                                ("angle-left.webp",28),("fin-fuel.webp",28),("shift-clock.webp",28)):
                # Patch the final shot so no dependent reference changes age.
                last = batch[names[-1]]
                with patch.dict(last, refs=[source],age=age):
                    cody.check_location("bowl",items,manifest)
                    with self.assertRaisesRegex(ValueError,"references"):
                        cody.check_location("bowl",items,{k:v for k,v in manifest.items() if k!=source})
                with patch.dict(last,refs=[source],age=(45 if age == 28 else 28)),self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("bowl",items,manifest)
            for bad in ("https://example.com/portrait.png", cody.SINGER_SHEET + "?test", "pair-01.webp"):
                with patch.dict(first,refs=[bad]), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("bowl",items,manifest)
            if len(names) > 1:
                with patch.dict(last,refs=[names[0]],age=first["age"]):
                    cody.check_location("bowl",items,manifest)
                with patch.dict(last,refs=[names[0]],age=(45 if first["age"] == 28 else 28)), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("bowl",items,manifest)
                with patch.dict(first,refs=[names[-1]]), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("bowl",items,manifest)

    def test_bowl_continuity(self):
        record = cody.DATA["history"]["bowl"]
        self.assertEqual(record["earlier_stories"], ["KITE.md","SHIFT.md","AIR.md","EPOCH.md"])
        self.assertIn("chair", cody.context("epoch","On the other end")["markdown"])
        self.assertIn(record["byline"],cody.local_file("BOWL.md").read_text())
        self.assertIn(record["credit"],cody.local_file("BOWL.md").read_text())
        self.assertIn(record["credit"],cody.local_file("CREDITS.md").read_text())
        self.assertIn(record["byline"],cody.local_file("CREDITS.md").read_text())
        for name in ("README.md","CANON.md","llms.txt","TOOLS.md"):
            raw = cody.local_file(name).read_text()
            for link in ("(BOWL.md)","(KITE.md)","(SHIFT.md)","(EPOCH.md)","(AIR.md)"):
                self.assertIn(link,raw)
        for name in ("CANON.html","index.html"):
            self.assertIn('href="BOWL.html"',cody.local_file(name).read_text())
        self.assertIn('href="index.html#bowl"',cody.local_file("BOWL.html").read_text())

    def test_bowl_broadcaster(self):
        batch = cody.bowl()
        last = list(batch.values())[-1]
        items = cody.read_json("gallery.json")
        manifest = cody.read_json("manifest.json")
        guide = cody.local_file("BOWL.html").read_text()
        self.assertNotIn(cody.SINGER_SHEET, guide)
        for ref in ("AIR.html#air-pencil", "SKY.html#sky-tea", "SKY.html#sky-mid",
                    "SKY.html#sky-blue", "SKY.html#sky-lock", "SKY.html#sky-neck"):
            self.assertIn('href="' + ref + '"', guide)
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "bowl" else orig(k)):
            with patch.dict(last, refs=["sky-mid.webp", "sky-blue.webp", "air-pencil.webp"], age=45):
                cody.check_location("bowl", items, manifest)
            for refs, age in (([cody.SINGER_SHEET],45), ([cody.SINGER_SHEET],28),
                              (["air-sugar.webp"],28), (["air-names.webp"],45),
                              (["kite-lesson.webp"],28), (["sky-mid.webp","angle-front.webp"],45),
                              (["angle-left.webp","air-pencil.webp"],28)):
                with patch.dict(last, refs=refs, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("bowl",items,manifest)


class KiteTests(unittest.TestCase):
    def test_kite(self):
        photos = cody.kite()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "Ground crew"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["kite"]["cover"], photos)
        ages = sorted({p["age"] for p in photos.values()})
        self.assertEqual(cody.DATA["history"]["kite"]["age"], ages[0] if len(ages) == 1 else ages)
        guide = cody.local_file("KITE.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in ("SKY.html#three-ages", "EPOCH.html", "AIR.html", "SHIFT.html", "index.html#kite"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertIn(photo["age"], (28,45))
            self.assertIn(f"Cody at {photo['age']} ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_kite_context(self):
        shots = cody.gallery("ground crew")["matches"]
        records = cody.kite()
        self.assertEqual([p["file"] for p in shots if p["category"] == "Ground crew"],list(records))
        guide = cody.context("kite", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        cast = cody.DATA["history"]["kite"]["cast"]
        self.assertEqual(set(cast), {"Cody", "Claudia"})
        self.assertIn("left", cast["Claudia"])
        for name, details in cast.items():
            self.assertIn("**" + name + ".** " + details, guide)
        self.assertIn("left", cast["Cody"])
        self.assertEqual(cody.DATA["history"]["kite"]["earlier_stories"], ["SHIFT.md","AIR.md","EPOCH.md"])
        for name in ["kite.json", "KITE.md", "SHIFT.md", "EPOCH.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_kite_pack(self):
        import re
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Kite.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.kite()) + 4)
            body=pack.read("KITE.md").decode()
            self.assertTrue(body.startswith("# Ground crew"))
            self.assertIn("CREDITS.md",body)
            self.assertIn(cody.DATA["history"]["kite"]["byline"],body)
            self.assertIn(cody.DATA["history"]["kite"]["credit"],body)
            self.assertIn("(https://weidu-cody.gzed9.chatgpt.site/EPOCH.html)",body)
            for filename in re.findall(r"\]\((kite-[\w-]+\.webp)\)", body):
                self.assertIn(filename,pack.namelist())
            self.assertEqual(json.loads(pack.read("kite.json")), cody.read_json("kite.json"))
            self.assertEqual(hashlib.sha256(pack.read("CREDITS.md")).hexdigest(), "769a2fc05576f09639fc2d622172398eb876a042189cd6dc82f3045b341b1b85")
            for photo in cody.kite().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("Ground crew. " + photo["title"] + "."))
                self.assertIn(photo["alt"], caption)

    def test_kite_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("kite-../private", "kite-/tmp/test", "after-dock", "kite-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="Ground crew")
                for index in ("gallery.json", "kite.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.kite()
                self.assertEqual(mcp.photo_resources("kite"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_kite_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.kite()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        source = photo["refs"][0]
        wrong_age = "wheel-nape.webp"
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "kite" else orig(k)):
            cody.check_location("kite", items, manifest)
            for refs in ([wrong_age], ["reunion.png"], ["lane-peg.webp"], [name], [], ["angle-unknown.webp"], ["nonsense.webp"], ["thunder-01.webp"], [source, source],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("kite", items, manifest)
            for age in (10, 70, 18, 9, "45", 45.0, None, False):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("kite", items, manifest)

    def test_kite_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "kite", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "KITE.md")
        index = mcp.resource("cody://kit/kite.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("kite.json"))
        hero = cody.DATA["history"]["kite"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())

    def test_kite_entry_points(self):
        from html import escape
        import re
        from zipfile import ZipFile
        record = cody.DATA["history"]["kite"]
        self.assertEqual(record["story"], "KITE.md")
        self.assertEqual(record["photographs"], "kite.json")
        self.assertEqual(record["pack"], "Cody-Kite.zip")
        address = "https://weidu-cody.gzed9.chatgpt.site/"
        cover = cody.kite()[record["cover"]]
        home = cody.local_file("index.html").read_text()
        self.assertIn('aria-labelledby="kite-title"', home)
        self.assertIn('id="kite-title">' + escape(record["title"]), home)
        self.assertIn('href="#picture=' + cover["file"] + '"', home)
        self.assertIn('alt="' + escape(cover["alt"]) + '"', home)
        guide = cody.local_file("KITE.html").read_text()
        self.assertIn('property="og:image" content="' + address + cover["file"] + '"', guide)
        self.assertIn('content="' + escape(record["scope"]), guide)
        for text in (home, guide):
            self.assertIn('href="Cody-Kite.zip"', text)
        self.assertIn(address + "#kite", cody.local_file("README.md").read_text())
        with ZipFile(cody.local_file(record["pack"])) as pack:
            instructions = pack.read("Read me.txt").decode()
            for filename in ("EPOCH.html", "KITE.html", "SHIFT.html", "AIR.html"):
                self.assertIn(address + filename, instructions)
                self.assertTrue(cody.local_file(filename).is_file())

    def test_kite_reference_links(self):
        guide = cody.local_file("KITE.html").read_text()
        self.assertIn('href="angles.html#left~right"', guide)
        self.assertIn('href="#choosing-a-reference"', guide)
        records = cody.kite()
        earlier = {p["file"]:28 for p in cody.read_json("angles.json")}
        for key in ("after","bird","sky","move","spin","tide","aisle","trot","crumb","fin","air","shift"):
            earlier.update({name:p.get("age",cody.PHOTO_SETS[key].get("age"))
                            for name,p in cody.photographs(key).items()})
        for record in records.values():
            fragment = guide.split('<span id="' + record["id"] + '"></span>', 1)[1].split('<span id="kite-', 1)[0]
            self.assertIn('href="index.html#picture=' + record["file"] + '"', fragment)
            pos = 0
            for ref in record["refs"]:
                target = 'href="' + ref + '"'
                self.assertIn(target, fragment[pos:])
                pos = fragment.find(target, pos) + len(target)
                if ref == cody.SINGER_SHEET:
                    self.assertEqual(record["age"], 28)
                    self.assertNotIn('src="' + ref + '"', guide)
                    self.assertNotIn("cody://kit/" + ref, mcp.RESOURCES)
                    continue
                self.assertTrue(cody.local_file(ref).is_file())
                self.assertEqual(earlier[ref], record["age"])
                self.assertEqual(mcp.RESOURCES["cody://kit/" + ref], ref)
            earlier[record["file"]] = record["age"]

    def test_kite_separate_from_performance(self):
        session = set(cody.kite()) | {cody.SINGER_SHEET}
        for age in [None, *cody.STUDIO_SHOTS]:
            for angle in cody.ANGLES:
                for framing in ("close", "wide"):
                    self.assertTrue(session.isdisjoint(cody.studio_refs(age, angle, framing)))
            for look in cody.DATA["looks"]:
                shot = cody.shot("Two taps at the table", look, age=age, duo=True, memory_age=10)
                self.assertTrue(session.isdisjoint(shot["references"]))
                self.assertIn("adult", shot["prompt"])
        with self.assertRaises(ValueError):
            cody.shot("Two taps", age=10)
        with self.assertRaises(ValueError):
            cody.studio_refs(age=10)

    def test_kite_only_earlier_photographs(self):
        batch = cody.kite()
        names = list(batch)
        items = cody.read_json("gallery.json")
        manifest = cody.read_json("manifest.json")
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "kite" else orig(k)):
            first = batch[names[0]]
            for source, age in (("sky-mid.webp",45),("air-platform.webp",45),
                                ("angle-left.webp",28),("fin-fuel.webp",28),("shift-clock.webp",28)):
                # Patch the final shot so no dependent reference changes age.
                last = batch[names[-1]]
                with patch.dict(last, refs=[source],age=age):
                    cody.check_location("kite",items,manifest)
                    with self.assertRaisesRegex(ValueError,"references"):
                        cody.check_location("kite",items,{k:v for k,v in manifest.items() if k!=source})
                with patch.dict(last,refs=[source],age=(45 if age == 28 else 28)),self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("kite",items,manifest)
            for bad in ("https://example.com/portrait.png", cody.SINGER_SHEET + "?test", "pair-01.webp"):
                with patch.dict(first,refs=[bad]), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("kite",items,manifest)
            if len(names) > 1:
                with patch.dict(last,refs=[names[0]],age=first["age"]):
                    cody.check_location("kite",items,manifest)
                with patch.dict(last,refs=[names[0]],age=(45 if first["age"] == 28 else 28)), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("kite",items,manifest)
                with patch.dict(first,refs=[names[-1]]), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("kite",items,manifest)

    def test_kite_continuity(self):
        record = cody.DATA["history"]["kite"]
        self.assertEqual(record["earlier_stories"], ["SHIFT.md","AIR.md","EPOCH.md"])
        self.assertIn("chair", cody.context("epoch","On the other end")["markdown"])
        self.assertIn(record["byline"],cody.local_file("KITE.md").read_text())
        self.assertIn(record["credit"],cody.local_file("KITE.md").read_text())
        self.assertIn(record["credit"],cody.local_file("CREDITS.md").read_text())
        self.assertIn(record["byline"],cody.local_file("CREDITS.md").read_text())
        for name in ("README.md","CANON.md","llms.txt","TOOLS.md"):
            raw = cody.local_file(name).read_text()
            for link in ("(KITE.md)","(SHIFT.md)","(EPOCH.md)","(AIR.md)"):
                self.assertIn(link,raw)
        for name in ("CANON.html","index.html"):
            self.assertIn('href="KITE.html"',cody.local_file(name).read_text())
        self.assertIn('href="index.html#kite"',cody.local_file("KITE.html").read_text())

    def test_kite_claudia_sheet(self):
        batch = cody.kite()
        last = list(batch.values())[-1]
        items = cody.read_json("gallery.json")
        manifest = cody.read_json("manifest.json")
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "kite" else orig(k)):
            with patch.dict(last, refs=["angle-left.webp", cody.SINGER_SHEET], age=28):
                cody.check_location("kite", items, manifest)
            for refs, age in (([cody.SINGER_SHEET],45), ([cody.SINGER_SHEET] * 2,28),
                              (["angle-left.webp", cody.SINGER_SHEET+"#wrong"],28)):
                with patch.dict(last, refs=refs, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("kite",items,manifest)


class ShiftTests(unittest.TestCase):
    def test_shift(self):
        photos = cody.shift()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "The relief"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["shift"]["cover"], photos)
        ages = sorted({p["age"] for p in photos.values()})
        self.assertEqual(cody.DATA["history"]["shift"]["age"], ages[0] if len(ages) == 1 else ages)
        guide = cody.local_file("SHIFT.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in ("SKY.html#three-ages", "EPOCH.html", "AIR.html", "index.html#shift"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertIn(photo["age"], (28,45))
            self.assertIn(f"Cody at {photo['age']} ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_shift_context(self):
        shots = cody.gallery("the relief")["matches"]
        records = cody.shift()
        self.assertEqual([p["file"] for p in shots if p["category"] == "The relief"],list(records))
        guide = cody.context("shift", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        cast = cody.DATA["history"]["shift"]["cast"]
        self.assertEqual(set(cast), {"Cody"})
        for name, details in cast.items():
            self.assertIn("**" + name + ".** " + details, guide)
        self.assertIn("left", cast["Cody"])
        self.assertEqual(cody.DATA["history"]["shift"]["earlier_stories"], ["AIR.md","EPOCH.md"])
        for name in ["shift.json", "SHIFT.md", "EPOCH.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_shift_pack(self):
        import re
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Shift.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.shift()) + 4)
            body=pack.read("SHIFT.md").decode()
            self.assertTrue(body.startswith("# The relief"))
            self.assertIn("CREDITS.md",body)
            self.assertIn(cody.DATA["history"]["shift"]["byline"],body)
            self.assertIn(cody.DATA["history"]["shift"]["credit"],body)
            self.assertIn("(https://weidu-cody.gzed9.chatgpt.site/EPOCH.html)",body)
            for filename in re.findall(r"\]\((shift-[\w-]+\.webp)\)", body):
                self.assertIn(filename,pack.namelist())
            self.assertEqual(json.loads(pack.read("shift.json")), cody.read_json("shift.json"))
            self.assertEqual(hashlib.sha256(pack.read("CREDITS.md")).hexdigest(), "7bdadeeede05c66ed7ae610a99f46fb69f16d0efee1351909f1331ddec83ccb5")
            for photo in cody.shift().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("The relief. " + photo["title"] + "."))
                self.assertIn(photo["alt"], caption)

    def test_shift_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("shift-../private", "shift-/tmp/test", "after-dock", "shift-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="The relief")
                for index in ("gallery.json", "shift.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.shift()
                self.assertEqual(mcp.photo_resources("shift"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_shift_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.shift()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        source = photo["refs"][0]
        wrong_age = "wheel-nape.webp"
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "shift" else orig(k)):
            cody.check_location("shift", items, manifest)
            for refs in ([wrong_age], ["reunion.png"], ["lane-peg.webp"], [name], [], ["angle-unknown.webp"], ["nonsense.webp"], ["thunder-01.webp"], [source, source],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("shift", items, manifest)
            for age in (10, 70, 18, 9, "45", 45.0, None, False):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("shift", items, manifest)

    def test_shift_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "shift", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "SHIFT.md")
        index = mcp.resource("cody://kit/shift.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("shift.json"))
        hero = cody.DATA["history"]["shift"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())

    def test_shift_entry_points(self):
        from html import escape
        import re
        from zipfile import ZipFile
        record = cody.DATA["history"]["shift"]
        self.assertEqual(record["story"], "SHIFT.md")
        self.assertEqual(record["photographs"], "shift.json")
        self.assertEqual(record["pack"], "Cody-Shift.zip")
        address = "https://weidu-cody.gzed9.chatgpt.site/"
        cover = cody.shift()[record["cover"]]
        home = cody.local_file("index.html").read_text()
        self.assertIn('aria-labelledby="shift-title"', home)
        self.assertIn('id="shift-title">' + escape(record["title"]), home)
        self.assertIn('href="#picture=' + cover["file"] + '"', home)
        self.assertIn('alt="' + escape(cover["alt"]) + '"', home)
        guide = cody.local_file("SHIFT.html").read_text()
        self.assertIn('property="og:image" content="' + address + cover["file"] + '"', guide)
        self.assertIn('content="' + escape(record["scope"]), guide)
        for text in (home, guide):
            self.assertIn('href="Cody-Shift.zip"', text)
        self.assertIn(address + "#shift", cody.local_file("README.md").read_text())
        with ZipFile(cody.local_file(record["pack"])) as pack:
            instructions = pack.read("Read me.txt").decode()
            for filename in ("EPOCH.html", "SHIFT.html", "AIR.html"):
                self.assertIn(address + filename, instructions)
                self.assertTrue(cody.local_file(filename).is_file())

    def test_shift_reference_links(self):
        guide = cody.local_file("SHIFT.html").read_text()
        self.assertIn('href="angles.html#left~right"', guide)
        self.assertIn('href="#choosing-a-reference"', guide)
        records = cody.shift()
        earlier = {p["file"]:28 for p in cody.read_json("angles.json")}
        for key in ("after","bird","sky","move","spin","tide","aisle","trot","crumb","fin","air"):
            earlier.update({name:p.get("age",cody.PHOTO_SETS[key].get("age"))
                            for name,p in cody.photographs(key).items()})
        for record in records.values():
            fragment = guide.split('<span id="' + record["id"] + '"></span>', 1)[1].split('<span id="shift-', 1)[0]
            self.assertIn('href="index.html#picture=' + record["file"] + '"', fragment)
            pos = 0
            for ref in record["refs"]:
                target = 'href="' + ref + '"'
                self.assertIn(target, fragment[pos:])
                pos = fragment.find(target, pos) + len(target)
                self.assertTrue(cody.local_file(ref).is_file())
                self.assertEqual(earlier[ref], record["age"])
                self.assertEqual(mcp.RESOURCES["cody://kit/" + ref], ref)
            earlier[record["file"]] = record["age"]

    def test_shift_separate_from_performance(self):
        session = set(cody.shift()) | {cody.SINGER_SHEET}
        for age in [None, *cody.STUDIO_SHOTS]:
            for angle in cody.ANGLES:
                for framing in ("close", "wide"):
                    self.assertTrue(session.isdisjoint(cody.studio_refs(age, angle, framing)))
            for look in cody.DATA["looks"]:
                shot = cody.shot("Two taps at the table", look, age=age, duo=True, memory_age=10)
                self.assertTrue(session.isdisjoint(shot["references"]))
                self.assertIn("adult", shot["prompt"])
        with self.assertRaises(ValueError):
            cody.shot("Two taps", age=10)
        with self.assertRaises(ValueError):
            cody.studio_refs(age=10)

    def test_shift_only_earlier_photographs(self):
        batch = cody.shift()
        names = list(batch)
        items = cody.read_json("gallery.json")
        manifest = cody.read_json("manifest.json")
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "shift" else orig(k)):
            first = batch[names[0]]
            for source, age in (("sky-mid.webp",45),("air-platform.webp",45),
                                ("angle-left.webp",28),("fin-fuel.webp",28)):
                # Patch the final shot so no dependent reference changes age.
                last = batch[names[-1]]
                with patch.dict(last, refs=[source],age=age):
                    cody.check_location("shift",items,manifest)
                    with self.assertRaisesRegex(ValueError,"references"):
                        cody.check_location("shift",items,{k:v for k,v in manifest.items() if k!=source})
                with patch.dict(last,refs=[source],age=(45 if age == 28 else 28)),self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("shift",items,manifest)
            for bad in ("https://example.com/portrait.png", cody.SINGER_SHEET, "pair-01.webp"):
                with patch.dict(first,refs=[bad]), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("shift",items,manifest)
            if len(names) > 1:
                with patch.dict(last,refs=[names[0]],age=first["age"]):
                    cody.check_location("shift",items,manifest)
                with patch.dict(last,refs=[names[0]],age=(45 if first["age"] == 28 else 28)), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("shift",items,manifest)
                with patch.dict(first,refs=[names[-1]]), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("shift",items,manifest)

    def test_shift_continuity(self):
        record = cody.DATA["history"]["shift"]
        self.assertEqual(record["earlier_stories"], ["AIR.md","EPOCH.md"])
        self.assertIn("chair", cody.context("epoch","On the other end")["markdown"])
        self.assertIn(record["byline"],cody.local_file("SHIFT.md").read_text())
        self.assertIn(record["credit"],cody.local_file("SHIFT.md").read_text())
        self.assertIn(record["credit"],cody.local_file("CREDITS.md").read_text())
        self.assertIn(record["byline"],cody.local_file("CREDITS.md").read_text())
        for name in ("README.md","CANON.md","llms.txt","TOOLS.md"):
            raw = cody.local_file(name).read_text()
            for link in ("(SHIFT.md)","(EPOCH.md)","(AIR.md)"):
                self.assertIn(link,raw)
        for name in ("CANON.html","index.html"):
            self.assertIn('href="SHIFT.html"',cody.local_file(name).read_text())
        self.assertIn('href="index.html#shift"',cody.local_file("SHIFT.html").read_text())


class AirTests(unittest.TestCase):
    def test_air(self):
        photos = cody.air()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "Dead Air"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["air"]["cover"], photos)
        ages = sorted({p["age"] for p in photos.values()})
        self.assertEqual(cody.DATA["history"]["air"]["age"], ages[0] if len(ages) == 1 else ages)
        guide = cody.local_file("AIR.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in ("SKY.html", "EPOCH.html", cody.SINGER_SHEET, "index.html#air"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertIn(photo["age"], (28,45))
            self.assertIn("Singer 28 ·" if photo["age"] == 28 else "Age 45 ·", item["source"])
            if cody.SINGER_SHEET in photo["refs"]:
                self.assertIn("Singer 28 ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_air_context(self):
        shots = cody.gallery("dead air")["matches"]
        records = cody.air()
        self.assertEqual([p["file"] for p in shots if p["category"] == "Dead Air"],list(records))
        guide = cody.context("air", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        cast = cody.DATA["history"]["air"]["cast"]
        self.assertEqual(set(cast), {"Cody","Chicago Claudia","The singer"})
        for name, details in cast.items():
            self.assertIn("**" + name + ".** " + details, guide)
        self.assertIn("left", cast["Cody"])
        self.assertEqual(cody.DATA["history"]["air"]["earlier_stories"], ["PAIR.md","STORY.md"])
        for name in ["air.json", "AIR.md", "EPOCH.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_air_pack(self):
        import re
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Air.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.air()) + 5)
            for page,heading in (("AIR.md","# Dead Air"),("EPOCH.md","# The Age of Correspondence")):
                body=pack.read(page).decode()
                self.assertTrue(body.startswith(heading))
                self.assertIn("CREDITS.md",body)
                for filename in re.findall(r"\]\((air-[\w-]+\.webp)\)", body):
                    self.assertIn(filename,pack.namelist())
            self.assertEqual(json.loads(pack.read("air.json")), cody.read_json("air.json"))
            self.assertEqual(hashlib.sha256(pack.read("CREDITS.md")).hexdigest(), "a778be509d793f4846f0277bfa6c94cb81ef5fb67a6661941714b71de142273c")
            for photo in cody.air().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("Dead Air. " + photo["title"] + "."))
                self.assertIn(photo["alt"], caption)

    def test_air_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("air-../private", "air-/tmp/test", "after-dock", "air-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="Dead Air")
                for index in ("gallery.json", "air.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.air()
                self.assertEqual(mcp.photo_resources("air"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_air_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.air()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        source = photo["refs"][0]
        wrong_age = "wheel-nape.webp"
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "air" else orig(k)):
            cody.check_location("air", items, manifest)
            for refs in ([wrong_age], ["reunion.png"], ["lane-peg.webp"], [name], [], ["angle-front.webp"], ["fin-fuel.webp"], ["thunder-01.webp"], [source, source],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("air", items, manifest)
            for age in (10, 70, 18, 9, "45", 45.0, None, False):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("air", items, manifest)

    def test_air_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "air", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "AIR.md")
        index = mcp.resource("cody://kit/air.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("air.json"))
        hero = cody.DATA["history"]["air"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())

    def test_air_entry_points(self):
        from html import escape
        import re
        from zipfile import ZipFile
        record = cody.DATA["history"]["air"]
        self.assertEqual(record["story"], "AIR.md")
        self.assertEqual(record["photographs"], "air.json")
        self.assertEqual(record["pack"], "Cody-Air.zip")
        address = "https://weidu-cody.gzed9.chatgpt.site/"
        cover = cody.air()[record["cover"]]
        home = cody.local_file("index.html").read_text()
        self.assertIn('aria-labelledby="air-title"', home)
        self.assertIn('id="air-title">' + escape(record["title"]), home)
        self.assertIn('href="#picture=' + cover["file"] + '"', home)
        self.assertIn('alt="' + escape(cover["alt"]) + '"', home)
        guide = cody.local_file("AIR.html").read_text()
        self.assertIn('property="og:image" content="' + address + cover["file"] + '"', guide)
        self.assertIn('content="' + escape(record["scope"]), guide)
        for text in (home, guide):
            self.assertIn('href="Cody-Air.zip"', text)
        self.assertIn(address + "#air", cody.local_file("README.md").read_text())
        with ZipFile(cody.local_file(record["pack"])) as pack:
            instructions = pack.read("Read me.txt").decode()
            for filename in ("EPOCH.html", "AIR.html"):
                self.assertIn(address + filename, instructions)
                self.assertTrue(cody.local_file(filename).is_file())

    def test_air_reference_links(self):
        guide = cody.local_file("AIR.html").read_text()
        self.assertNotIn('href="angles.html#left~right"', guide)
        self.assertIn('href="#choosing-a-reference"', guide)
        records = cody.air()
        earlier = {name for key in ("sky","crumb","move","tide") for name,p in cody.photographs(key).items() if p.get("age") == 45}
        for record in records.values():
            fragment = guide.split('<span id="' + record["id"] + '"></span>', 1)[1].split('<span id="air-', 1)[0]
            self.assertIn('href="index.html#picture=' + record["file"] + '"', fragment)
            pos = 0
            for ref in record["refs"]:
                target = 'href="' + ref + '"'
                self.assertIn(target, fragment[pos:])
                pos = fragment.find(target, pos) + len(target)
                if ref == cody.SINGER_SHEET:
                    self.assertNotIn("cody://kit/" + ref, mcp.RESOURCES)
                    continue
                self.assertTrue(cody.local_file(ref).is_file())
                self.assertIn(ref, earlier)
                self.assertEqual(mcp.RESOURCES["cody://kit/" + ref], ref)
            earlier.add(record["file"])

    def test_air_separate_from_performance(self):
        session = set(cody.air()) | {cody.SINGER_SHEET}
        for age in [None, *cody.STUDIO_SHOTS]:
            for angle in cody.ANGLES:
                for framing in ("close", "wide"):
                    self.assertTrue(session.isdisjoint(cody.studio_refs(age, angle, framing)))
            for look in cody.DATA["looks"]:
                shot = cody.shot("Two taps at the table", look, age=age, duo=True, memory_age=10)
                self.assertTrue(session.isdisjoint(shot["references"]))
                self.assertIn("adult", shot["prompt"])
        with self.assertRaises(ValueError):
            cody.shot("Two taps", age=10)
        with self.assertRaises(ValueError):
            cody.studio_refs(age=10)

    def test_air_only_earlier_photographs(self):
        batch = cody.air()
        names = list(batch)
        items = cody.read_json("gallery.json")
        manifest = cody.read_json("manifest.json")
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "air" else orig(k)):
            first = batch[names[0]]
            for source in ("sky-mid.webp", "sky-signal.webp", "sky-tea.webp"):
                with patch.dict(first,refs=[source],age=45):
                    cody.check_location("air",items,manifest)
                with patch.dict(first,refs=[source],age=45), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("air",items,{k:v for k,v in manifest.items() if k!=source})
            with patch.dict(first, refs=["sky-mid.webp"], age=28), self.assertRaisesRegex(ValueError,"references"):
                cody.check_location("air",items,manifest)
            for bad in ("https://example.com/portrait.png", cody.SINGER_SHEET + "?q=1", "pair-01.webp"):
                with patch.dict(first,refs=[bad]), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("air",items,manifest)
            if len(names) > 1:
                with patch.dict(batch[names[-1]],refs=[names[0]]):
                    cody.check_location("air",items,manifest)
                with patch.dict(first,refs=[names[-1]]), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("air",items,manifest)

    def test_epoch(self):
        self.assertEqual(cody.DATA["history"]["air"]["essay"], "EPOCH.md")
        response = mcp.call({"name":"cody_context","arguments":{"topic":"epoch"}})
        self.assertFalse(response["isError"])
        self.assertEqual(json.loads(response["content"][0]["text"])["file"],"EPOCH.md")
        self.assertTrue(cody.context("epoch")["markdown"].startswith("# The Age of Correspondence"))
        self.assertEqual(mcp.resource("cody://kit/EPOCH.md",read=True)["text"], cody.local_file("EPOCH.md").read_text())
        for name in ("README.md","CANON.md","llms.txt","TOOLS.md"):
            raw = cody.local_file(name).read_text()
            for link in ("(AIR.md)","(EPOCH.md)"):
                self.assertIn(link,raw)
        for name in ("AIR.html","CANON.html","index.html"):
            self.assertIn('href="EPOCH.html"',cody.local_file(name).read_text())
        self.assertIn('href="AIR.html"',cody.local_file("EPOCH.html").read_text())
        self.assertIn('href="index.html#air"',cody.local_file("EPOCH.html").read_text())


class LaneTests(unittest.TestCase):
    def test_lane(self):
        photos = cody.lane()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "The deep end"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["lane"]["cover"], photos)
        ages = sorted({p["age"] for p in photos.values()})
        self.assertEqual(cody.DATA["history"]["lane"]["age"], ages[0] if len(ages) == 1 else ages)
        guide = cody.local_file("LANE.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in ("PAIR.html", "pair-06.webp", "reunion-close.png", "index.html#lane"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertEqual(photo["age"], 10)
            self.assertIn("at " + str(photo["age"]) + " ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_lane_context(self):
        shots = cody.gallery("the deep end")["matches"]
        records = cody.lane()
        self.assertEqual([p["file"] for p in shots if p["category"] == "The deep end"],list(records))
        guide = cody.context("lane", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        cast = cody.DATA["history"]["lane"]["cast"]
        self.assertEqual(set(cast), {"Cody","Claudia"})
        for name, details in cast.items():
            self.assertIn("**" + name + ".** " + details, guide)
        self.assertIn("left eye", cast["Cody"])
        self.assertEqual(cody.DATA["history"]["lane"]["earlier_story"], "PAIR.md")
        for name in ["lane.json", "LANE.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_lane_pack(self):
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Lane.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.lane()) + 3)
            self.assertEqual(json.loads(pack.read("lane.json")), cody.read_json("lane.json"))
            self.assertEqual(hashlib.sha256(pack.read("CREDITS.md")).hexdigest(), "73efcac05878b5f44ed2ef17215c1987b77933c15e48b0cc12997169e531c97b")
            for photo in cody.lane().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("Cody, age " + str(photo["age"]) + "."))
                self.assertIn(photo["alt"], caption)

    def test_lane_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("lane-../private", "lane-/tmp/test", "after-dock", "lane-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="The deep end")
                for index in ("gallery.json", "lane.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.lane()
                self.assertEqual(mcp.photo_resources("lane"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_lane_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.lane()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        source = photo["refs"][0]
        wrong_age = "wheel-nape.webp"
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "lane" else orig(k)):
            cody.check_location("lane", items, manifest)
            for refs in ([wrong_age], ["sky-mid.webp"], ["crumb-duck.webp"], [name], [], ["angle-front.webp"], ["fin-fuel.webp"], ["thunder-01.webp"], [source, source],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("lane", items, manifest)
            for age in (45, 70, 28, 18, 9, "10", 10.0, None, False):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("lane", items, manifest)

    def test_lane_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "lane", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "LANE.md")
        index = mcp.resource("cody://kit/lane.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("lane.json"))
        hero = cody.DATA["history"]["lane"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())

    def test_lane_entry_points(self):
        from html import escape
        from zipfile import ZipFile
        record = cody.DATA["history"]["lane"]
        self.assertEqual(record["story"], "LANE.md")
        self.assertEqual(record["photographs"], "lane.json")
        self.assertEqual(record["pack"], "Cody-Lane.zip")
        address = "https://weidu-cody.gzed9.chatgpt.site/"
        cover = cody.lane()[record["cover"]]
        home = cody.local_file("index.html").read_text()
        self.assertIn('aria-labelledby="lane-title"', home)
        self.assertIn('id="lane-title">' + escape(record["title"]), home)
        self.assertIn('href="#picture=' + cover["file"] + '"', home)
        self.assertIn('alt="' + escape(cover["alt"]) + '"', home)
        guide = cody.local_file("LANE.html").read_text()
        self.assertIn('property="og:image" content="' + address + cover["file"] + '"', guide)
        self.assertIn('content="' + escape(record["scope"]), guide)
        for text in (home, guide):
            self.assertIn('href="Cody-Lane.zip"', text)
        self.assertIn(address + "#lane", cody.local_file("README.md").read_text())
        with ZipFile(cody.local_file(record["pack"])) as pack:
            instructions = pack.read("Read me.txt").decode()
            for filename in ("PAIR.html", "LANE.html"):
                self.assertIn(address + filename, instructions)
                self.assertTrue(cody.local_file(filename).is_file())

    def test_lane_reference_links(self):
        guide = cody.local_file("LANE.html").read_text()
        self.assertNotIn('href="angles.html#left~right"', guide)
        self.assertIn('href="#choosing-a-reference"', guide)
        records = cody.lane()
        earlier = {"reunion.png", "reunion-close.png"} | {f"pair-{n:02d}.webp" for n in range(1, 13)}
        for record in records.values():
            fragment = guide.split('<span id="' + record["id"] + '"></span>', 1)[1].split('<span id="lane-', 1)[0]
            self.assertIn('href="index.html#picture=' + record["file"] + '"', fragment)
            pos = 0
            for ref in record["refs"]:
                target = 'href="' + ref + '"'
                self.assertIn(target, fragment[pos:])
                pos = fragment.find(target, pos) + len(target)
                self.assertTrue(cody.local_file(ref).is_file())
                self.assertIn(ref, earlier)
                self.assertEqual(mcp.RESOURCES["cody://kit/" + ref], ref)
            earlier.add(record["file"])

    def test_lane_separate_from_performance(self):
        childhood = set(cody.lane()) | {f"pair-{n:02d}.webp" for n in range(1, 13)}
        for age in [None, *cody.STUDIO_SHOTS]:
            for angle in cody.ANGLES:
                for framing in ("close", "wide"):
                    self.assertTrue(childhood.isdisjoint(cody.studio_refs(age, angle, framing)))
            for look in cody.DATA["looks"]:
                shot = cody.shot("Two taps at the table", look, age=age, duo=True, memory_age=10)
                self.assertTrue(childhood.isdisjoint(shot["references"]))
                self.assertIn("adult", shot["prompt"])
        with self.assertRaises(ValueError):
            cody.shot("Two taps", age=10)
        with self.assertRaises(ValueError):
            cody.studio_refs(age=10)

    def test_lane_only_earlier_photographs(self):
        batch = cody.lane()
        names = list(batch)
        items = cody.read_json("gallery.json")
        manifest = cody.read_json("manifest.json")
        with patch.object(cody, "photographs", return_value=batch):
            first = batch[names[0]]
            for source in ("pair-01.webp", "pair-12.webp", "reunion.png", "reunion-close.png"):
                with patch.dict(first,refs=[source]):
                    cody.check_location("lane",items,manifest)
                with patch.dict(first,refs=[source]), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("lane",items,{k:v for k,v in manifest.items() if k!=source})
            if len(names) > 1:
                with patch.dict(batch[names[-1]],refs=[names[0]]):
                    cody.check_location("lane",items,manifest)
                with patch.dict(first,refs=[names[-1]]), self.assertRaisesRegex(ValueError,"references"):
                    cody.check_location("lane",items,manifest)


class FinTests(unittest.TestCase):
    def test_fin(self):
        photos = cody.fin()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "Low bridge"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["fin"]["cover"], photos)
        ages = sorted({p["age"] for p in photos.values()})
        self.assertEqual(cody.DATA["history"]["fin"]["age"], ages[0] if len(ages) == 1 else ages)
        guide = cody.local_file("FIN.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in ("fitting.html", "angles.html", "index.html#fin"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertEqual(photo["age"], 28)
            self.assertIn("at " + str(photo["age"]) + " ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_fin_context(self):
        shots = cody.gallery("low bridge")["matches"]
        records = cody.fin()
        self.assertEqual([p["file"] for p in shots if p["category"] == "Low bridge"],list(records))
        guide = cody.context("fin", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        for name in ["fin.json", "FIN.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_fin_pack(self):
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Fin.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.fin()) + 3)
            self.assertEqual(json.loads(pack.read("fin.json")), cody.read_json("fin.json"))
            self.assertEqual(hashlib.sha256(pack.read("CREDITS.md")).hexdigest(), "7c188d0a1f25572ae5bcf8e2ff3b0d3f572cae920ffda1d8d6bf27474ef8471f")
            for photo in cody.fin().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("Cody, age " + str(photo["age"]) + "."))
                self.assertIn(photo["alt"], caption)

    def test_fin_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("fin-../private", "fin-/tmp/test", "after-dock", "fin-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="Low bridge")
                for index in ("gallery.json", "fin.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.fin()
                self.assertEqual(mcp.photo_resources("fin"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_fin_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.fin()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        source = photo["refs"][0]
        wrong_age = "wheel-nape.webp" if photo["age"] != 70 else "angle-left.webp"
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "fin" else orig(k)):
            cody.check_location("fin", items, manifest)
            for refs in ([wrong_age], ["sky-mid.webp"], ["crumb-duck.webp"], [name], [], ["pair-06.webp"], [source, source],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("fin", items, manifest)
            for age in (45, 70, 18, 9, "28", 28.0, None, False):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("fin", items, manifest)

    def test_fin_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "fin", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "FIN.md")
        index = mcp.resource("cody://kit/fin.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("fin.json"))
        hero = cody.DATA["history"]["fin"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())

    def test_fin_entry_points(self):
        from html import escape
        from zipfile import ZipFile
        record = cody.DATA["history"]["fin"]
        self.assertEqual(record["story"], "FIN.md")
        self.assertEqual(record["photographs"], "fin.json")
        self.assertEqual(record["pack"], "Cody-Fin.zip")
        address = "https://weidu-cody.gzed9.chatgpt.site/"
        cover = cody.fin()[record["cover"]]
        home = cody.local_file("index.html").read_text()
        self.assertIn('aria-labelledby="fin-title"', home)
        self.assertIn('id="fin-title">' + escape(record["title"]), home)
        self.assertIn('href="#picture=' + cover["file"] + '"', home)
        self.assertIn('alt="' + escape(cover["alt"]) + '"', home)
        guide = cody.local_file("FIN.html").read_text()
        self.assertIn('property="og:image" content="' + address + cover["file"] + '"', guide)
        self.assertIn('content="' + escape(record["scope"]), guide)
        for text in (home, guide):
            self.assertIn('href="Cody-Fin.zip"', text)
        self.assertIn(address + "#fin", cody.local_file("README.md").read_text())
        with ZipFile(cody.local_file(record["pack"])) as pack:
            instructions = pack.read("Read me.txt").decode()
            for filename in ("Cody-Studio.zip", "FIN.html"):
                self.assertIn(address + filename, instructions)
                self.assertTrue(cody.local_file(filename).is_file())

    def test_fin_reference_links(self):
        guide = cody.local_file("FIN.html").read_text()
        self.assertIn('href="angles.html#left~right"', guide)
        self.assertIn('href="#choosing-a-reference"', guide)
        records = cody.fin()
        for record in records.values():
            fragment = guide.split('<span id="' + record["id"] + '"></span>', 1)[1].split('<span id="fin-', 1)[0]
            self.assertIn('href="index.html#picture=' + record["file"] + '"', fragment)
            pos = 0
            for ref in record["refs"]:
                target = 'href="' + ref + '"'
                self.assertIn(target, fragment[pos:])
                pos = fragment.find(target, pos) + len(target)
                self.assertTrue(cody.local_file(ref).is_file())
                self.assertNotIn(ref, records)


class CrumbTests(unittest.TestCase):
    def test_crumb(self):
        photos = cody.crumb()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "Class 17"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["crumb"]["cover"], photos)
        ages = sorted({p["age"] for p in photos.values()})
        self.assertEqual(cody.DATA["history"]["crumb"]["age"], ages[0] if len(ages) == 1 else ages)
        guide = cody.local_file("CRUMB.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in ("fitting.html", "SKY.html#photographing-cody-at-forty-five", "index.html#crumb"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertEqual(photo["age"], 45)
            self.assertIn("at " + str(photo["age"]) + " ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_crumb_context(self):
        shots = cody.gallery("class 17")["matches"]
        records = cody.crumb()
        self.assertEqual([p["file"] for p in shots if p["category"] == "Class 17"],list(records))
        guide = cody.context("crumb", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        for name in ["crumb.json", "CRUMB.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_crumb_pack(self):
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Crumb.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.crumb()) + 3)
            self.assertEqual(json.loads(pack.read("crumb.json")), cody.read_json("crumb.json"))
            self.assertEqual(hashlib.sha256(pack.read("CREDITS.md")).hexdigest(), "3db31f6fd881837a3d649d9aefdc9237611398a9adb68f0fa931c38f028504de")
            for photo in cody.crumb().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("Cody, age " + str(photo["age"]) + "."))
                self.assertIn(photo["alt"], caption)

    def test_crumb_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("crumb-../private", "crumb-/tmp/test", "after-dock", "crumb-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="Class 17")
                for index in ("gallery.json", "crumb.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.crumb()
                self.assertEqual(mcp.photo_resources("crumb"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_crumb_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.crumb()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        source = photo["refs"][0]
        wrong_age = "wheel-nape.webp" if photo["age"] != 70 else "angle-left.webp"
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "crumb" else orig(k)):
            cody.check_location("crumb", items, manifest)
            for refs in ([wrong_age], ["angle-left.webp"], ["trot-stairs.webp"], [name], [], ["pair-06.webp"], [source, source],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("crumb", items, manifest)
            for age in (28, 70, 18, 9, "45", 45.0, None, False):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("crumb", items, manifest)

    def test_crumb_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "crumb", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "CRUMB.md")
        index = mcp.resource("cody://kit/crumb.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("crumb.json"))
        hero = cody.DATA["history"]["crumb"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())

    def test_crumb_entry_points(self):
        from html import escape
        from zipfile import ZipFile
        record = cody.DATA["history"]["crumb"]
        self.assertEqual(record["story"], "CRUMB.md")
        self.assertEqual(record["photographs"], "crumb.json")
        self.assertEqual(record["pack"], "Cody-Crumb.zip")
        address = "https://weidu-cody.gzed9.chatgpt.site/"
        cover = cody.crumb()[record["cover"]]
        home = cody.local_file("index.html").read_text()
        self.assertIn('aria-labelledby="crumb-title"', home)
        self.assertIn('id="crumb-title">' + escape(record["title"]), home)
        self.assertIn('href="#picture=' + cover["file"] + '"', home)
        self.assertIn('alt="' + escape(cover["alt"]) + '"', home)
        guide = cody.local_file("CRUMB.html").read_text()
        self.assertIn('property="og:image" content="' + address + cover["file"] + '"', guide)
        self.assertIn('content="' + escape(record["scope"]), guide)
        for text in (home, guide):
            self.assertIn('href="Cody-Crumb.zip"', text)
        self.assertIn(address + "#crumb", cody.local_file("README.md").read_text())
        with ZipFile(cody.local_file(record["pack"])) as pack:
            instructions = pack.read("Read me.txt").decode()
            for filename in ("Cody-Sky.zip", "CRUMB.html"):
                self.assertIn(address + filename, instructions)
                self.assertTrue(cody.local_file(filename).is_file())


class TrotTests(unittest.TestCase):
    def test_trot(self):
        photos = cody.trot()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "The back half"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["trot"]["cover"], photos)
        ages = sorted({p["age"] for p in photos.values()})
        self.assertEqual(cody.DATA["history"]["trot"]["age"], ages[0] if len(ages) == 1 else ages)
        guide = cody.local_file("TROT.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in ("fitting.html", "angles.html", "index.html#trot"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertEqual(photo["age"], 28)
            self.assertIn("at " + str(photo["age"]) + " ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_trot_context(self):
        shots = cody.gallery("the back half")["matches"]
        records = cody.trot()
        self.assertEqual([p["file"] for p in shots if p["category"] == "The back half"],list(records))
        guide = cody.context("trot", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        for name in ["trot.json", "TROT.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_trot_pack(self):
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Trot.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.trot()) + 3)
            self.assertEqual(json.loads(pack.read("trot.json")), cody.read_json("trot.json"))
            self.assertEqual(hashlib.sha256(pack.read("CREDITS.md")).hexdigest(), "372c34605bc7757a27f76b7e1d027d5ceeabc950ce800bd49217c25ec823d45e")
            for photo in cody.trot().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("Cody, age " + str(photo["age"]) + "."))
                self.assertIn(photo["alt"], caption)

    def test_trot_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("trot-../private", "trot-/tmp/test", "after-dock", "trot-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="The back half")
                for index in ("gallery.json", "trot.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.trot()
                self.assertEqual(mcp.photo_resources("trot"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_trot_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.trot()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        source = photo["refs"][0]
        wrong_age = "wheel-nape.webp" if photo["age"] != 70 else "angle-left.webp"
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "trot" else orig(k)):
            cody.check_location("trot", items, manifest)
            for refs in ([wrong_age], [name], [], ["pair-06.webp"], [source, source],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("trot", items, manifest)
            for age in (45, 70, 18, 9, "28", 28.0, None, False):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("trot", items, manifest)

    def test_trot_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "trot", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "TROT.md")
        index = mcp.resource("cody://kit/trot.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("trot.json"))
        hero = cody.DATA["history"]["trot"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())

    def test_trot_entry_points(self):
        from html import escape
        from zipfile import ZipFile
        record = cody.DATA["history"]["trot"]
        self.assertEqual(record["story"], "TROT.md")
        self.assertEqual(record["photographs"], "trot.json")
        self.assertEqual(record["pack"], "Cody-Trot.zip")
        address = "https://weidu-cody.gzed9.chatgpt.site/"
        cover = cody.trot()[record["cover"]]
        home = cody.local_file("index.html").read_text()
        self.assertIn('aria-labelledby="trot-title"', home)
        self.assertIn('id="trot-title">' + escape(record["title"]), home)
        self.assertIn('href="#picture=' + cover["file"] + '"', home)
        self.assertIn('alt="' + escape(cover["alt"]) + '"', home)
        guide = cody.local_file("TROT.html").read_text()
        self.assertIn('property="og:image" content="' + address + cover["file"] + '"', guide)
        self.assertIn('content="' + escape(record["scope"]), guide)
        for text in (home, guide):
            self.assertIn('href="Cody-Trot.zip"', text)
        self.assertIn(address + "#trot", cody.local_file("README.md").read_text())
        with ZipFile(cody.local_file(record["pack"])) as pack:
            instructions = pack.read("Read me.txt").decode()
            for filename in ("Cody-Studio.zip", "TROT.html"):
                self.assertIn(address + filename, instructions)
                self.assertTrue(cody.local_file(filename).is_file())


class AisleTests(unittest.TestCase):
    def test_aisle(self):
        photos = cody.aisle()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "The back row"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["aisle"]["cover"], photos)
        ages = sorted({p["age"] for p in photos.values()})
        self.assertEqual(cody.DATA["history"]["aisle"]["age"], ages[0] if len(ages) == 1 else ages)
        guide = cody.local_file("AISLE.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in ("fitting.html", "angles.html", "index.html#aisle"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertEqual(photo["age"], 28)
            self.assertIn("at " + str(photo["age"]) + " ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_aisle_context(self):
        shots = cody.gallery("the back row")["matches"]
        records = cody.aisle()
        self.assertEqual([p["file"] for p in shots if p["category"] == "The back row"],list(records))
        guide = cody.context("aisle", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        for name in ["aisle.json", "AISLE.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_aisle_pack(self):
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Aisle.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.aisle()) + 3)
            self.assertEqual(json.loads(pack.read("aisle.json")), cody.read_json("aisle.json"))
            self.assertEqual(hashlib.sha256(pack.read("CREDITS.md")).hexdigest(), "b650b0ad238e0ea4dfbc122a94dd497957efa70a895e54b4ce37621d7a4ddc8a")
            for photo in cody.aisle().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("Cody, age " + str(photo["age"]) + "."))
                self.assertIn(photo["alt"], caption)

    def test_aisle_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("aisle-../private", "aisle-/tmp/test", "after-dock", "aisle-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="The back row")
                for index in ("gallery.json", "aisle.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.aisle()
                self.assertEqual(mcp.photo_resources("aisle"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_aisle_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.aisle()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        source = photo["refs"][0]
        wrong_age = "wheel-nape.webp" if photo["age"] != 70 else "angle-left.webp"
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "aisle" else orig(k)):
            cody.check_location("aisle", items, manifest)
            for refs in ([wrong_age], [name], [], ["pair-06.webp"], [source, source],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("aisle", items, manifest)
            for age in (45, 70, 18, 9, "28", 28.0, None, False):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("aisle", items, manifest)

    def test_aisle_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "aisle", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "AISLE.md")
        index = mcp.resource("cody://kit/aisle.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("aisle.json"))
        hero = cody.DATA["history"]["aisle"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())


class TideTests(unittest.TestCase):
    def test_tide(self):
        photos = cody.tide()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "The high board"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["tide"]["cover"], photos)
        ages = sorted({p["age"] for p in photos.values()})
        self.assertEqual(cody.DATA["history"]["tide"]["age"], ages[0] if len(ages) == 1 else ages)
        guide = cody.local_file("TIDE.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in ("fitting.html", "angles.html", "index.html#tide"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertIn(photo["age"], (28, 45, 70))
            self.assertIn("at " + str(photo["age"]) + " ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_tide_context(self):
        shots = cody.gallery("the high board")["matches"]
        records = cody.tide()
        self.assertEqual([p["file"] for p in shots if p["category"] == "The high board"],list(records))
        guide = cody.context("tide", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        for name in ["tide.json", "TIDE.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_tide_pack(self):
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Tide.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.tide()) + 3)
            self.assertEqual(json.loads(pack.read("tide.json")), cody.read_json("tide.json"))
            self.assertEqual(hashlib.sha256(pack.read("CREDITS.md")).hexdigest(), "c8708f1af2ab899775547c1b4a86235b3812833afe0cb354494d765d8fb05065")
            for photo in cody.tide().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("Cody, age " + str(photo["age"]) + "."))
                self.assertIn(photo["alt"], caption)

    def test_tide_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("tide-../private", "tide-/tmp/test", "after-dock", "tide-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="The high board")
                for index in ("gallery.json", "tide.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.tide()
                self.assertEqual(mcp.photo_resources("tide"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_tide_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.tide()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        source = photo["refs"][0]
        wrong_age = "wheel-nape.webp" if photo["age"] != 70 else "angle-left.webp"
        with patch.object(cody, "photographs", side_effect=lambda k, orig=cody.photographs: batch if k == "tide" else orig(k)):
            cody.check_location("tide", items, manifest)
            for refs in ([wrong_age], [name], [], ["pair-06.webp"], [source, source],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("tide", items, manifest)
            for age in (18, 9, "28", 28.0, None, False):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("tide", items, manifest)

    def test_tide_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "tide", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "TIDE.md")
        index = mcp.resource("cody://kit/tide.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("tide.json"))
        hero = cody.DATA["history"]["tide"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())


class SpinTests(unittest.TestCase):
    def test_spin(self):
        photos = cody.spin()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "Spin cycle"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["spin"]["cover"], photos)
        self.assertEqual(cody.DATA["history"]["spin"]["age"], 28)
        guide = cody.local_file("SPIN.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for href in ("fitting.html", "angles.html", "index.html#spin"):
            self.assertIn('href="' + href + '"', guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertEqual(photo["age"], 28)
            self.assertIn("at " + str(photo["age"]) + " ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_spin_context(self):
        shots = cody.gallery("spin cycle")["matches"]
        records = cody.spin()
        self.assertEqual([p["file"] for p in shots if p["category"] == "Spin cycle"],list(records))
        guide = cody.context("spin", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        for name in ["spin.json", "SPIN.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_spin_pack(self):
        from zipfile import ZipFile
        archive = cody.local_file("Cody-Spin.zip")
        self.assertLess(archive.stat().st_size, 16_000_000)
        with ZipFile(archive) as pack:
            self.assertEqual(len(pack.namelist()), 2 * len(cody.spin()) + 3)
            self.assertEqual(json.loads(pack.read("spin.json")), cody.read_json("spin.json"))
            self.assertEqual(video_permissions(pack.read("CREDITS.md")), video_permissions(cody.local_file("CREDITS.md").read_bytes()))
            for photo in cody.spin().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("Cody, age " + str(photo["age"]) + "."))
                self.assertIn(photo["alt"], caption)

    def test_spin_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("spin-../private", "spin-/tmp/test", "after-dock", "spin-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="Spin cycle")
                for index in ("gallery.json", "spin.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.spin()
                self.assertEqual(mcp.photo_resources("spin"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_spin_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.spin()
        manifest = cody.read_json("manifest.json")
        name, photo = next(iter(batch.items()))
        allowed = ["angle-front.webp", "move-playback.webp", "bird-company.webp"]
        with patch.object(cody, "photographs", return_value=batch):
            with patch.dict(photo, refs=allowed):
                cody.check_location("spin", items, manifest)
            for refs in (["wheel-radio.webp"], ["sky-mid.webp"], [name], [], ["pair-06.webp"],
                         ["move-suit.webp"], [*allowed, "move-rent.webp"], [*allowed, allowed[0]],
                         [42], "angle-front.webp", list(batch)[1:2]):
                with patch.dict(photo, refs=refs), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("spin", items, manifest)
            for age in (18, 70, "28", 28.0, None, 45):
                with patch.dict(photo, age=age), self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("spin", items, manifest)

    def test_spin_mcp(self):
        import base64
        result = mcp.call({"name": "cody_context", "arguments": {
            "topic": "spin", "section": "Choosing a reference"}})
        self.assertFalse(result["isError"])
        self.assertEqual(json.loads(result["content"][0]["text"])["file"], "SPIN.md")
        index = mcp.resource("cody://kit/spin.json", read=True)
        self.assertEqual(json.loads(index["text"]), cody.read_json("spin.json"))
        hero = cody.DATA["history"]["spin"]["cover"]
        art = mcp.resource("cody://kit/" + hero, read=True)
        self.assertEqual(art["mimeType"], "image/webp")
        self.assertEqual(base64.b64decode(art["blob"]), cody.local_file(hero).read_bytes())


class MoveTests(unittest.TestCase):
    def test_move(self):
        photos = cody.move()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "Saturday rate"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["move"]["cover"], photos)
        self.assertEqual(cody.DATA["history"]["move"]["ages"], sorted({p["age"] for p in photos.values()}))
        guide = cody.local_file("MOVE.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for item in items:
            photo = photos[item["file"]]
            self.assertIn(photo["age"], (28, 45))
            self.assertIn("at " + str(photo["age"]) + " ·", item["source"])
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_move_context(self):
        shots = cody.gallery("saturday rate")["matches"]
        records = cody.move()
        self.assertEqual([p["file"] for p in shots if p["category"] == "Saturday rate"],list(records))
        guide = cody.context("move", "Choosing a reference")["markdown"]
        self.assertIn("angle", guide)
        for name in ["move.json", "MOVE.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_move_pack(self):
        from zipfile import ZipFile
        with ZipFile(cody.local_file("Cody-Move.zip")) as pack:
            self.assertEqual(json.loads(pack.read("move.json")), cody.read_json("move.json"))
            self.assertEqual(video_permissions(pack.read("CREDITS.md")), video_permissions(cody.local_file("CREDITS.md").read_bytes()))
            for photo in cody.move().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                caption = pack.read(photo["id"] + ".txt").decode()
                self.assertTrue(caption.startswith("Cody, age " + str(photo["age"]) + "."))
                self.assertIn(photo["alt"], caption)

    def test_move_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("move-../private", "move-/tmp/test", "after-dock", "move-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="Saturday rate")
                for index in ("gallery.json", "move.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.move()
                self.assertEqual(mcp.photo_resources("move"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_move_bad_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.move()
        manifest = cody.read_json("manifest.json")
        for name, p in batch.items():
            with patch.object(cody, "photographs", return_value=batch):
                old_refs = p["refs"]
                other = "angle-front.webp" if p["age"] == 45 else "sky-mid.webp"
                other_moves = [n for n, shot in batch.items() if shot["age"] != p["age"]]
                for refs in (["wheel-radio.webp"], ["sky-visitor.webp"], [name], [], ["pair-06.webp"],
                             [other], [*old_refs, other], other_moves):
                    p["refs"] = refs
                    with self.assertRaisesRegex(ValueError, "references"):
                        cody.check_location("move", items, manifest)
                p["refs"] = old_refs
                age = p["age"]
                for bad in (18, 70, str(age), None, 28 if age == 45 else 45):
                    p["age"] = bad
                    with self.assertRaisesRegex(ValueError, "references"):
                        cody.check_location("move", items, manifest)
                p["age"] = age

    def test_move_circular(self):
        items = cody.read_json("gallery.json")
        batch = cody.move()
        manifest = cody.read_json("manifest.json")
        for age in (45, 28):
            same = [n for n, p in batch.items() if p["age"] == age]
            if len(same) > 1:
                first, second = same[:2]
                with patch.object(cody, "photographs", return_value=batch):
                    batch[first]["refs"] = [second]
                    batch[second]["refs"] = [first]
                    with self.assertRaisesRegex(ValueError, "Circular"):
                        cody.check_location("move", items, manifest)
                break

    def test_fitting(self):
        live = "comparison" in cody.DATA["history"]["move"]
        for suffix in ("html", "js", "css"):
            self.assertEqual((cody.ROOT / ("fitting." + suffix)).is_file(), live)
        for name in ("MOVE.html", "index.html", "README.md"):
            self.assertEqual("fitting.html" in cody.local_file(name).read_text(), live)
        if live:
            page = cody.local_file("fitting.html").read_text()
            for name in ("fitting.css", "fitting.js"):
                self.assertIn(name, page)
            from zipfile import ZipFile
            self.assertIn("Cody-Fitting.zip", page)
            with ZipFile(cody.local_file("Cody-Fitting.zip")) as pack:
                index=json.loads(pack.read("index.json"))
                self.assertEqual(len(index),16)
                self.assertEqual(len(set(p["sha256"] for p in index)),16)
                self.assertEqual({p["file"] for p in index},
                    {f"age-{a}/{frame}/{side}.webp" for a in (28,45)
                     for frame in ("head","full-length") for side in ("front","left","right","back")})
                for p in index:
                    self.assertEqual(pack.read(p["file"]),cody.local_file(p["source"]).read_bytes())
                    self.assertEqual(pack.read(p["file"][:-5]+".txt").decode().strip(),p["caption"])
            for pose in ("tall", "port", "starboard", "away"):
                self.assertEqual(cody.move()["move-" + pose + ".webp"]["age"], 45)


class SkyTests(unittest.TestCase):
    def test_sky(self):
        photos = cody.sky()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "Fixed point"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["sky"]["cover"], photos)
        self.assertEqual(cody.DATA["history"]["sky"]["age"], 45)
        guide = cody.local_file("SKY.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for item in items:
            photo = photos[item["file"]]
            self.assertEqual(photo["age"], 45)
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_sky_context(self):
        shots = cody.gallery("fixed point")["matches"]
        records = cody.sky()
        self.assertEqual([p["file"] for p in shots if p["category"] == "Fixed point"],list(records))
        guide = cody.context("sky", "Photographing Cody at forty-five")["markdown"]
        self.assertIn("angle", guide)
        for name in ["sky.json", "SKY.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_sky_pack(self):
        from zipfile import ZipFile
        with ZipFile(cody.local_file("Cody-Sky.zip")) as pack:
            self.assertEqual(json.loads(pack.read("sky.json")), cody.read_json("sky.json"))
            self.assertEqual(video_permissions(pack.read("CREDITS.md")), video_permissions(cody.local_file("CREDITS.md").read_bytes()))
            for photo in cody.sky().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                self.assertIn(photo["alt"], pack.read(photo["id"] + ".txt").decode())

    def test_sky_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("sky-../private", "sky-/tmp/test", "after-dock", "sky-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="Fixed point")
                for index in ("gallery.json", "sky.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.sky()
                self.assertEqual(mcp.photo_resources("sky"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_sky_bad_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.sky()
        manifest = cody.read_json("manifest.json")
        first = next(iter(batch))
        with patch.object(cody, "photographs", return_value=batch):
            for refs in (["wheel-radio.webp"], ["bird-pier.webp"], [first], [], ["pair-06.webp"]):
                batch[first]["refs"] = refs
                with self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("sky", items, manifest)
            if len(batch)>1:
                second = list(batch)[1]
                batch[first]["refs"] = [second]
                batch[second]["refs"] = [first]
                with self.assertRaisesRegex(ValueError, "Circular"):
                    cody.check_location("sky", items, manifest)

    def test_three_ages(self):
        viewer = cody.ROOT / "turn.js"
        active = viewer.is_file()
        self.assertEqual(active, (cody.ROOT / "turn.css").is_file())
        for page in cody.ROOT.glob("*.html"):
            raw = page.read_text()
            for tag in ('src="turn.js"', 'href="turn.css"'):
                self.assertEqual(raw.count(tag), int(active and page.name == "SKY.html"), page.name)
        if active:
            raw = cody.local_file("SKY.html").read_text()
            self.assertEqual(raw.count('id="three-ages"') + raw.count("id='three-ages'"), 1)
            for name in ("angle-front", "angle-left", "angle-right", "angle-rear",
                         "sky-mid", "sky-blue", "sky-lock", "sky-neck",
                         "wheel-seventy", "wheel-near", "wheel-far", "wheel-nape"):
                self.assertIn(name, viewer.read_text())
                cody.local_file(name + ".webp")

    def test_matched_views(self):
        from zipfile import ZipFile
        if not (cody.ROOT / 'turn.js').exists():
            self.skipTest('No comparison in this draft')
        with ZipFile(cody.local_file("Cody-Three-Ages.zip")) as pack:
            photos=json.loads(pack.read('views.json'))
            self.assertEqual(len(photos),12)
            self.assertEqual({(p["age"],p["view"]) for p in photos},
                             {(a,v) for a in (28,45,70) for v in ('front','left','right','back')})
            for p in photos:
                self.assertEqual(p["path"],str(p["age"])+'/'+p["view"]+'.webp')
                self.assertEqual(pack.read(p["path"]),cody.local_file(p["source"]).read_bytes())
                self.assertEqual(pack.read(p["path"][:-5]+".txt").decode().strip(),p["description"])
                self.assertEqual(hashlib.sha256(pack.read(p["path"])).hexdigest(),p["sha256"])



class BirdTests(unittest.TestCase):
    def test_bird(self):
        photos = cody.bird()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "Bird fare"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertIn(cody.DATA["history"]["bird"]["cover"], photos)
        self.assertEqual(cody.DATA["history"]["bird"]["age"], 28)
        guide = cody.local_file("BIRD.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for item in items:
            photo = photos[item["file"]]
            self.assertEqual(photo["age"], 28)
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertGreaterEqual(min(photo["width"], photo["height"]), 1024)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_bird_context(self):
        shots = cody.gallery("bird fare")["matches"]
        records = cody.bird()
        self.assertEqual([p["file"] for p in shots if p["category"] == "Bird fare"],list(records))
        guide = cody.context("bird", "Photographing Cody in motion")["markdown"]
        self.assertIn("angle", guide)
        for name in ["bird.json", "BIRD.md", *records]:
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)
        for record in records.values():
            self.assertIn("(#" + record["id"] + ")", guide)

    def test_bird_pack(self):
        from zipfile import ZipFile
        with ZipFile(cody.local_file("Cody-Bird.zip")) as pack:
            self.assertEqual(json.loads(pack.read("bird.json")), cody.read_json("bird.json"))
            self.assertEqual(video_permissions(pack.read("CREDITS.md")), video_permissions(cody.local_file("CREDITS.md").read_bytes()))
            for photo in cody.bird().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                self.assertIn(photo["alt"], pack.read(photo["id"] + ".txt").decode())

    def test_bird_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("bird-../private", "bird-/tmp/test", "after-dock", "bird-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="Bird fare")
                for index in ("gallery.json", "bird.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.bird()
                self.assertEqual(mcp.photo_resources("bird"), {})
            self.assertEqual(mcp.photo_resources("../unknown"), {})
            with self.assertRaises(ValueError):
                cody.photographs("../unknown")

    def test_bird_bad_references(self):
        items = cody.read_json("gallery.json")
        batch = cody.bird()
        manifest = cody.read_json("manifest.json")
        first = next(iter(batch))
        with patch.object(cody, "photographs", return_value=batch):
            for refs in (["wheel-seventy.webp"], [first], [], ["pair-06.webp"]):
                batch[first]["refs"] = refs
                with self.assertRaisesRegex(ValueError, "references"):
                    cody.check_location("bird", items, manifest)
            if len(batch)>1:
                second = list(batch)[1]
                batch[first]["refs"] = [second]
                batch[second]["refs"] = [first]
                with self.assertRaisesRegex(ValueError, "Circular"):
                    cody.check_location("bird", items, manifest)


class FreewheelTests(unittest.TestCase):
    def test_freewheel(self):
        photos = cody.freewheel()
        items = [g for g in cody.read_json("gallery.json") if g["category"] == "Freewheel"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        self.assertEqual(next(iter(photos)), cody.DATA["history"]["freewheel"]["portrait"])
        self.assertEqual(cody.DATA["history"]["freewheel"]["age"], 70)
        guide = cody.local_file("FREEWHEEL.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'), len(photos))
        for item in items:
            photo = photos[item["file"]]
            self.assertEqual(photo["age"], 70)
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertEqual(guide.count('id="' + photo["id"] + '"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertEqual(mcp.RESOURCES["cody://kit/" + photo["file"]], photo["file"])

    def test_freewheel_context(self):
        shots = cody.gallery("freewheel seventy")["matches"]
        age = next(p for p in shots if p.get("id") == "wheel-seventy")
        self.assertIn("angle-front.webp", age["refs"])
        self.assertIn(age["file"], cody.context("freewheel", "Photographing Cody")["markdown"])
        for name in ("freewheel.json", "FREEWHEEL.md", age["file"]):
            self.assertEqual(mcp.RESOURCES["cody://kit/" + name], name)

    def test_freewheel_pack(self):
        from zipfile import ZipFile
        with ZipFile(cody.local_file("Cody-Freewheel.zip")) as pack:
            self.assertEqual(json.loads(pack.read("freewheel.json")), cody.read_json("freewheel.json"))
            self.assertEqual(video_permissions(pack.read("CREDITS.md")), video_permissions(cody.local_file("CREDITS.md").read_bytes()))
            for photo in cody.freewheel().values():
                self.assertEqual(hashlib.sha256(pack.read(photo["file"])).hexdigest(), photo["sha256"])
                self.assertIn(photo["alt"], pack.read(photo["id"] + ".txt").decode())

    def test_freewheel_bad_names(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            for key in ("wheel-../private", "wheel-/tmp/test", "after-dock", "wheel-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="Freewheel")
                for index in ("gallery.json", "freewheel.json"):
                    (Path(tmp) / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.freewheel()
                self.assertEqual(mcp.freewheel_resources(), {})


class EditorialTests(unittest.TestCase):
    def test_location_set(self):
        photos = cody.editorial()
        old = {p["file"] for p in cody.read_json("angles.json")}
        self.assertEqual(len(old), 18)
        self.assertTrue(old.isdisjoint(photos))
        items = [p for p in cody.read_json("gallery.json") if p["category"] == "After the show"]
        self.assertEqual(list(photos), [p["file"] for p in items])
        guide = cody.local_file("AFTER.html").read_text()
        self.assertEqual(guide.count('class="shot-prompt"'),len(items))
        self.assertIn("Claude Fable", guide)
        self.assertIn("Gemini", guide)
        for item in items:
            photo = photos[item["file"]]
            self.assertEqual(photo["caption"], item["line"])
            self.assertEqual(photo["alt"], item["alt"])
            self.assertEqual(photo["title"], item["title"])
            self.assertGreater(min(photo["width"], photo["height"]), 0)
            self.assertEqual(guide.count('id="'+photo["id"]+'"'), 1)
            self.assertIn('src="%s" width="%d" height="%d"' % (
                photo["file"], photo["width"], photo["height"]), guide)
            self.assertEqual(cody.read_json("manifest.json")[item["file"]], photo["sha256"])

    def test_location_resources(self):
        shots = cody.gallery("vending spiral")["matches"]
        chips = next(p for p in shots if p.get("id") == "after-chips")
        self.assertIn("crimped", chips["prompt"].lower())
        self.assertIn("vending", cody.context("after", "One corner")["markdown"].lower())
        self.assertEqual(chips["refs"], ["angle-front.webp", "angle-left-turn.webp"])
        self.assertEqual(mcp.RESOURCES[chips["resource"]], chips["file"])
        self.assertEqual(mcp.RESOURCES["cody://kit/editorial.json"], "editorial.json")
        self.assertEqual(mcp.RESOURCES["cody://kit/AFTER.md"], "AFTER.md")

    def test_editorial_bad_filenames(self):
        with TemporaryDirectory() as tmp, patch.object(cody, "ROOT", Path(tmp)):
            tmp = Path(tmp)
            for key in ("after-../private", "after-/tmp/test", "angle-front", "after-"):
                shot = dict.fromkeys(["caption","title","alt","prompt","group","origin","angle"],"Test")
                shot.update(id=key, file=key+".webp", category="After the show")
                for index in ("gallery.json", "editorial.json"):
                    (tmp / index).write_text(json.dumps([shot]))
                with self.assertRaises(ValueError):
                    cody.editorial()
                self.assertEqual(mcp.editorial_resources(), {})


class StudioTests(unittest.TestCase):
    def test_download_permissions(self):
        from zipfile import ZipFile
        terms = cody.local_file("CREDITS.md").read_bytes()
        archives = sorted(cody.local_file("manifest.json").parent.glob("Cody-*.zip"))
        self.assertGreaterEqual(len(archives), 20)
        for archive in archives:
            with self.subTest(archive=archive.name), ZipFile(archive) as pack:
                if archive.name == "Cody-Studio.zip":
                    body = pack.read("README.txt")
                    credits = body[body.index(b"# Credits and use"):]
                else:
                    credits = pack.read("CREDITS.md")
                self.assertEqual(video_permissions(credits), video_permissions(terms))
                if archive.name == "Cody-Tide.zip":
                    self.assertEqual(hashlib.sha256(credits).hexdigest(), "c8708f1af2ab899775547c1b4a86235b3812833afe0cb354494d765d8fb05065")
                elif archive.name == "Cody-Aisle.zip":
                    self.assertEqual(hashlib.sha256(credits).hexdigest(), "b650b0ad238e0ea4dfbc122a94dd497957efa70a895e54b4ce37621d7a4ddc8a")
                elif archive.name == "Cody-Trot.zip":
                    self.assertEqual(hashlib.sha256(credits).hexdigest(), "372c34605bc7757a27f76b7e1d027d5ceeabc950ce800bd49217c25ec823d45e")
                elif archive.name == "Cody-Crumb.zip":
                    self.assertEqual(hashlib.sha256(credits).hexdigest(), "3db31f6fd881837a3d649d9aefdc9237611398a9adb68f0fa931c38f028504de")
                elif archive.name == "Cody-Fin.zip":
                    self.assertEqual(hashlib.sha256(credits).hexdigest(), "7c188d0a1f25572ae5bcf8e2ff3b0d3f572cae920ffda1d8d6bf27474ef8471f")
                elif archive.name == "Cody-Lane.zip":
                    self.assertEqual(hashlib.sha256(credits).hexdigest(), "73efcac05878b5f44ed2ef17215c1987b77933c15e48b0cc12997169e531c97b")
                elif archive.name == "Cody-Air.zip":
                    self.assertEqual(hashlib.sha256(credits).hexdigest(), "a778be509d793f4846f0277bfa6c94cb81ef5fb67a6661941714b71de142273c")
                elif archive.name == "Cody-Shift.zip":
                    self.assertEqual(hashlib.sha256(credits).hexdigest(), "7bdadeeede05c66ed7ae610a99f46fb69f16d0efee1351909f1331ddec83ccb5")
                elif archive.name == "Cody-Kite.zip":
                    self.assertEqual(hashlib.sha256(credits).hexdigest(), "769a2fc05576f09639fc2d622172398eb876a042189cd6dc82f3045b341b1b85")
                elif archive.name == "Cody-Bowl.zip":
                    self.assertEqual(hashlib.sha256(credits).hexdigest(), "b11117d6e6e5b556df5618fe0b218cb7d7285a623cac74c175877958b43739ee")
                elif archive.name == "Cody-Lamp.zip":
                    self.assertEqual(credits, terms)
                else:
                    self.assertEqual(hashlib.sha256(credits).hexdigest(), "a9ccf25c919ff98e99f1f1120b6a78ffed93679b79fb27985496e26f4695c467")

    def test_studio_assets(self):
        import hashlib
        from pathlib import Path
        root = Path(__file__).parent
        studio = cody.read_json("angles.json")
        self.assertTrue({"left","right","front","rear","whole-front","whole-left","whole-right","whole-rear"} <= {p["id"] for p in studio})
        self.assertEqual({p['file'] for p in studio},{p['file'] for p in cody.read_json('gallery.json') if p['category']=='Studio'})
        self.assertEqual(len(studio),len({p['sha256'] for p in studio}))
        for p in studio:
            self.assertEqual(hashlib.sha256((root / p['file']).read_bytes()).hexdigest(),p['sha256'])

    def test_studio_caption_files(self):
        import zipfile
        from pathlib import Path
        root = Path(__file__).parent
        with zipfile.ZipFile(root/'Cody-Studio.zip') as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.read('angles.json'),(root/'angles.json').read_bytes())
            for p in cody.read_json('angles.json'):
                self.assertEqual(z.read(p['file']),(root/p['file']).read_bytes())
                self.assertEqual(z.read(p['file'].replace('.webp','.txt')).decode().strip(),p['caption'])

if __name__ == "__main__":
    unittest.main()
