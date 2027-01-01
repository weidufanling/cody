"""Read-only Cody tools and resources over MCP stdio. See TOOLS.md."""
import base64
import json
import sys

sys.dont_write_bytecode = True
import cody


VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")
MAX_REQUEST = 65536
# Requests only select an exact key. No URI is ever converted into a path.
RESOURCES = {
    "cody://kit/" + name: name for name in (
        "STUDIO.md", "DIRECT.md", "VIDEO.md", "FILM.md",
        "angles.json",
        "angle-front.webp",
        "angle-left-turn.webp",
        "angle-left.webp",
        "angle-left-rear.webp",
        "angle-rear.webp",
        "angle-right-rear.webp",
        "angle-right.webp",
        "angle-right-turn.webp",
        "angle-above.webp",
        "angle-below.webp",
        "angle-whole-front.webp",
        "angle-whole-left.webp",
        "angle-whole-rear.webp",
        "angle-whole-right.webp",
        "angle-laugh.webp",
        "angle-breath.webp",
        "angle-silver.webp",
        "angle-cuff.webp",
        "EPOCH.md", "PAIR.md", "RINK.md", "THUNDER.md", "STORY.md", "CANON.md", "MAKING.md", "CREDITS.md", "CONTRIBUTING.md",
        "CHANGELOG.md", "TOOLS.md", "cody.json", "gallery.json", "books.json",
        "cody-face-sheet.png", "cody-full-length-study.png", "front.png",
        "hood.png", "turn.png", "crystal-back.png", "reunion.png",
        "dream.jpeg", "laugh.jpg", "diner.jpg", "doors.jpg", "street.jpg",
        "handoff.jpg", "alley.jpg", "doorway.jpg", "walk.jpg", "television.jpg",
        "reply.jpg", "tap.jpg", "booth.jpg", "key.jpg", "stairwell.png",
        "city.png", "front106.png", "front124.png", "arrival.png", "nape.png",
        "reunion-close.png",
        "MOTION.md", "motion.json", "source.json", "PROMPTS.md", "SCENES.md",
        "eighty-three.png", "cloakroom.png", "third-knock.png", "doors-at-dawn.png",
        "the-menu.png", "late-shift.png", "three-hands.png", "no-mirror.png",
    )
}


def story_resources():
    """Allow only validated page IDs whose filenames are also in the public gallery."""
    try:
        pages = {p["file"] for b in cody.read_books() for p in b["pages"]}
        listed = {item["file"] for item in cody.read_json("gallery.json")
                  if item["category"] == "Stories"}
        return {"cody://kit/" + name: name for name in sorted(pages & listed)}
    except (KeyError, TypeError, ValueError, OSError):
        return {}  # Broken or incomplete indexes cannot grant additional file access.


def photo_resources(topic):
    """Only expose image names included in both validated public indexes."""
    if topic not in cody.PHOTO_SETS:
        return {}
    try:
        category = cody.PHOTO_SETS[topic]["category"]
        listed = {p["file"] for p in cody.read_json("gallery.json") if p["category"] == category}
        return {"cody://kit/" + name: name for name in cody.photographs(topic) if name in listed}
    except (KeyError, TypeError, ValueError, OSError):
        return {}


def editorial_resources():
    return photo_resources("after")


def freewheel_resources():
    return photo_resources("freewheel")


RESOURCES.update(story_resources())
for topic, group in cody.PHOTO_SETS.items():
    for name in (cody.GUIDES[topic], group["index"]):
        RESOURCES["cody://kit/" + name] = name
    RESOURCES.update(photo_resources(topic))
MIME = {"md": "text/markdown", "json": "application/json", "png": "image/png",
        "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}
ANNOTATIONS = {"readOnlyHint": True, "destructiveHint": False,
               "idempotentHint": True, "openWorldHint": False}


def tool(name, description, properties, required):
    return {"name": name, "description": description, "annotations": ANNOTATIONS,
            "inputSchema": {"type": "object", "properties": properties,
                            "required": [required], "additionalProperties": False}}


TOOLS = [
    tool("cody_shot", "Plan one shot with references and review questions. "
         "Ages 28, 45 and 70 match studio views. An alternate face overrides the match.", {
             "action": {"type": "string", "minLength": 1, "maxLength": 1200},
             "look": {"type": "string", "enum": list(cody.DATA["looks"])},
             "framing": {"type": "string", "enum": list(cody.DATA["identity"])},
             "angle": {"type": "string", "enum": list(cody.ANGLES),
                       "description": "Cody’s visible side. Auto reads the action."},
             "duo": {"type": "boolean", "description": "Include Claudia."},
             "place": {"type": "string", "enum": list(cody.PLACES)},
             "age": {"type": "integer", "minimum": 18, "description": "Cody on screen."},
             "memory_age": {"type": "integer", "minimum": 0,
                            "description": "Age remembered by the adult performer."},
             "appearance": {"type": "string", "minLength": 1, "maxLength": 400},
             "claudia_memory_age": {"type": "integer", "minimum": 0,
                                    "description": "Age Claudia experiences. Requires duo."},
             "claudia_appearance": {"type": "string", "minLength": 1, "maxLength": 400,
                                    "description": "Adult disguise. Requires duo."},
         }, "action"),
    tool("cody_gallery", "Search artwork descriptions, story lines and art prompts "
         "for all query words. Pass a matching page ID to cody_book.", {
        "query": {"type": "string", "minLength": 1, "maxLength": 200},
    }, "query"),
    tool("cody_book", "Read illustrated stories with their artwork prompts. Use list "
         "for the index, a story ID for all pages, or a page ID for a single picture.", {
             "query": {"type": "string", "minLength": 1, "maxLength": 200,
                       "description": "Use list, a story ID like sea or a page ID like sea-01."},
         }, "query"),
    tool("cody_motion", "Search motion notes by words or exact frame ID such as "
         "change.mp4:207. Returns frame links without fetching video.", {
             "query": {"type": "string", "minLength": 1, "maxLength": 240},
         }, "query"),
    tool("cody_context", "Read a studio guide, story or production prompt. "
         "Use a section heading to narrow the result.", {
             "topic": {"type": "string", "enum": list(cody.GUIDES)},
             "section": {"type": "string", "minLength": 1, "maxLength": 120},
         }, "topic"),
    tool("cody_check_prompt", "Flag wording for manual shot review using English cues. "
         "No image inspection or approval.", {
             "prompt": {"type": "string", "minLength": 1, "maxLength": 6000},
         }, "prompt"),
]
HANDLERS = {"cody_shot": cody.shot, "cody_gallery": cody.gallery, "cody_book": cody.book,
            "cody_motion": cody.motion, "cody_context": cody.context,
            "cody_check_prompt": cody.check_prompt}


class ProtocolError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def resource(uri, read=False):
    if not isinstance(uri, str) or uri not in RESOURCES:
        raise ProtocolError(-32002, "Unknown resource.")
    name = RESOURCES[uri]
    try:
        path = cody.local_file(name)
        mime = MIME[path.suffix[1:]]
        result = {"uri": uri, "mimeType": mime}
        if not read:
            result["name"] = name
        elif mime.startswith("image/"):
            data = path.read_bytes()
            if mime == "image/webp" and (data[:4] != b"RIFF" or data[8:12] != b"WEBP"):
                raise ValueError("Invalid WebP header.")
            result["blob"] = base64.b64encode(data).decode("ascii")
        else:
            result["text"] = path.read_text(encoding="utf-8")
        return result
    except (ValueError, OSError):
        raise ProtocolError(-32002, "Resource unavailable.") from None


def call(params):
    name = params.get("name")
    spec = next((t for t in TOOLS if t["name"] == name), None)
    if not spec:
        raise ProtocolError(-32602, "Unknown tool.")
    args = params.get("arguments", {})
    schema = spec["inputSchema"]
    types = {"string": str, "integer": int, "boolean": bool}
    try:
        if not isinstance(args, dict) or not set(schema["required"]).issubset(args):
            raise ValueError("Supply " + ", ".join(schema["required"]) + ".")
        for key, value in args.items():
            prop = schema["properties"].get(key)
            if not prop or type(value) is not types[prop["type"]]:
                raise ValueError("Check argument names and types against tools/list.")
        result = HANDLERS[name](**args)
        return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
                "isError": False}
    except ValueError as exc:
        return {"content": [{"type": "text", "text": str(exc)}], "isError": True}


class Server:
    phase = "new"

    def dispatch(self, method, params):
        if method == "ping":
            return {}
        if method == "initialize":
            if self.phase != "new":
                raise ProtocolError(-32600, "Already initialized.")
            version = params.get("protocolVersion")
            if (not isinstance(version, str) or not isinstance(params.get("capabilities"), dict)
                    or not isinstance(params.get("clientInfo"), dict)):
                raise ProtocolError(-32602, "Expected protocolVersion, capabilities and clientInfo.")
            self.phase = "starting"
            return {
                "protocolVersion": version if version in VERSIONS else VERSIONS[0],
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": "cody-kit", "version": cody.DATA.get("version", "1.0.0")},
            }
        if self.phase != "ready":
            raise ProtocolError(-32000, "Complete initialization first.")
        if method == "tools/list":
            return {"tools": TOOLS}
        if method == "tools/call":
            return call(params)
        if method == "resources/list":
            items = []
            for uri in RESOURCES:
                try:
                    items.append(resource(uri))
                except ProtocolError:
                    continue  # A partial checkout can still serve the remaining files.
            return {"resources": items}
        if method == "resources/templates/list":
            return {"resourceTemplates": []}
        if method == "resources/read":
            return {"contents": [resource(params.get("uri"), read=True)]}
        raise ProtocolError(-32601, "Method not found.")

    def handle(self, msg):
        if (not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0"
                or not isinstance(msg.get("method"), str)
                or ("id" in msg and type(msg["id"]) not in (int, str))):
            return error(None, -32600, "Invalid request.")
        method = msg["method"]
        if "id" not in msg:
            if method == "notifications/initialized" and self.phase == "starting":
                self.phase = "ready"
            return None
        params = msg.get("params", {})
        try:
            if not isinstance(params, dict):
                raise ProtocolError(-32602, "Expected an object for params.")
            return {"jsonrpc": "2.0", "id": msg["id"], "result": self.dispatch(method, params)}
        except ProtocolError as exc:
            return error(msg["id"], exc.code, str(exc))
        except (OSError, ValueError, KeyError, TypeError):
            return error(msg["id"], -32603, "Check the installed kit with cody.py --check.")


def error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def main():
    server = Server()
    stream = sys.stdin.buffer
    while True:
        line = stream.readline(MAX_REQUEST + 1)
        if not line:
            return
        if len(line) > MAX_REQUEST:
            while line and not line.endswith(b"\n"):
                line = stream.readline(MAX_REQUEST + 1)
            response = error(None, -32600, "Request too large.")
        else:
            try:
                response = server.handle(json.loads(line.decode("utf-8")))
            except (ValueError, RecursionError):
                response = error(None, -32700, "Parse error.")
        if response is not None:
            print(json.dumps(response, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
