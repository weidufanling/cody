# Direct a scene

[Story](STORY.md) · [Character guide](CANON.md) · [Gallery data](gallery.json) · [Make a music video](VIDEO.md) · [Credits](CREDITS.md)

Try the diner scene from [A table for two](STORY.md#the-birthday-diner). Cody chooses eighty-three. Claudia chooses seven. Both actors are adults. Where would you put the camera to make the table feel enormous?

Download and unpack the [Cody repository](https://github.com/weidufanling/cody) or clone it. Open a terminal in the folder containing `cody.py`. Python 3.9 or newer is all you need. On Windows, `py -3` can stand in for `python3`.

```sh
python3 cody.py --duo --place diner --age 83 --claudia-memory-age 7 "Cody ducks under the table to check for monsters."
```

The result is a JSON shot brief. Read the `prompt`, open the images under `references`, then decide which details your scene needs. Every review question starts with a blank result. Copy the brief into your own project and mark those after watching a take. The shot planner works offline without an API key. For an editable sequence and a rendered video, use the [film guide](FILM.md).

## Find a page from a picture story

Use the short list to pick a story. Ask for a whole chapter or a single image and its original prompt.

```sh
python3 cody.py --book
python3 cody.py --book pair
python3 cody.py --context pair --section "the bend"
python3 cody.py --context rink
python3 cody.py --book thunder
python3 cody.py --book thunder-01
```

[Open the illustrated reader](https://weidu-cody.gzed9.chatgpt.site/books.html#thunder-01) · [All pages and captions](books.json)

## Try three different shots

**Keep the original performance look.** See how much the person outside the frame can change the scene.

```sh
python3 cody.py --place jam "Cody slides the spare chair towards a sound on the stairs."
```

**Give them matching disguises.** Decide how long the audience needs to work out who’s who.

```sh
python3 cody.py --duo --place coat --appearance "silver curls and a red thumbnail" --claudia-appearance "silver curls and a red thumbnail" "One checks a chip for heat. The other has already eaten three."
```

**Change the scale.** Try this as a wide shot, then run it again with `--framing close`.

```sh
python3 cody.py --place doors --look city --framing wide --memory-age 6 "Cody reaches for the handle with both hands."
```

| Choice | What changes |
| --- | --- |
| `--place windows`, `diner`, `coat`, `doors`, `jam` | One detail from the setting. Leave this out to invent a place. |
| `--look performance`, `city`, `reunion` | Clothes and relevant visual references. The default is the performance jacket. |
| `--framing close`, `wide` | The default is close. Wide shots use a standing view when one is available. |
| `--age 45` | Cody’s visible adult age, 18 or above. The sittings at 28, 45 and 70 have their own photographs. |
| `--angle left` | Which side of Cody faces the lens. The default is `auto`. |
| `--appearance "…"` | Replace Cody’s source portrait. Describe a fictional face or work with a consenting collaborator. |
| `--duo` | Add Claudia. Use `--claudia-appearance "…"` for a disguise. |
| `--memory-age 6`, `--claudia-memory-age 7` | The age each person experiences, from zero up. Play it through gesture, props or scale. Claudia’s options require `--duo`. |

## Match a face to the camera

In the [scene workshop](index.html#make), choose **Age 28 · original**, **Age 45** or **Age 70** under Appearance. Set the camera angle or let the workshop choose from the action. The preview shows the first reference. Open the links below the brief to see full-size photographs. Copy or save the brief to keep the links.

~~~sh
python3 -B cody.py --age 28 "Cody sings the last line and turns left."
python3 -B cody.py --age 45 --framing wide --angle right "Cody stops on the last stair."
python3 -B cody.py --age 70 --angle rear "Cody waits for the crowd to go quiet."
~~~

The first brief gives you the [left profile](angle-left.webp), a [front view](angle-front.webp) and [a singing pose](after-echo.webp). Keep the same blue temple and red paint through the turn. Use the third photograph for the movement. For a view of the other cheek, specify `--angle right`.

- `auto` reads English cues like “left profile”, “turns right” and “from behind”. With no cue, the front portrait comes first in a close shot. A specific angle wins over the text. For a moving camera, plan each end of the move separately.
- Choose `front`, `left`, `right`, `rear`, `left-turn`, `right-turn`, `left-rear`, `right-rear`, `above` or `below`. A turn means a three-quarter view. The older sittings use neighbouring views when an exact angle is missing. At seventy, use the location photographs for scale and check the face against the studio portrait.
- The command returns the resolved `angle` and the ordered `studio_refs`. These age-matched files also come first in `references`. `studio` mode uses the requested sitting. Omitting the age gives `source` mode, with the 28-year-old sitting followed by the original film and study references.
- Another age or a custom `--appearance` gives `variation` mode. Choose your own portrait. Any film stills are for wardrobe. A remembered age only changes the direction of the scene. The on-screen performer stays adult.

Keep the pause after the two taps long enough for someone else to decide what happens.

## Find a picture

```sh
python3 cody.py --search "doors grass"
python3 cody.py --search "silver"
```

Every word must match somewhere in the title, description, category, filename or source. For Stories, After the show, Freewheel, Bird fare, Fixed point, Saturday rate, Spin cycle, The high board, The back row, The back half, Class 17, Low bridge, The deep end, Dead Air, The relief, Ground crew, The away game and House lights, the search includes captions and prompts. The first search finds [The field at dawn](doors.jpg). Each result includes a local filename and alt text. Check [credits and reuse](CREDITS.md) before publishing.

## Find a shot or a single frame

Try to catch the moment the red paint settles. Search the [motion index](MOTION.md) first, then take a closer look fifteen frames into that passage.

```sh
python3 cody.py --motion "silver temple"
python3 cody.py --motion "change.mp4:207"
```

The first result starts at [frame 192](https://weidu-cody.gzed9.chatgpt.site/motion.html#reel=change.mp4&frame=192). The second lands on [frame 207](https://weidu-cody.gzed9.chatgpt.site/motion.html#reel=change.mp4&frame=207), 6.9 seconds into the same reel. The returned `id` pairs a filename with a zero-based frame number. The `url` can be pasted back into a search in quotes. The tool constructs the link locally and reads only the bundled index.

Each text search tests all words against the reel and passage names, descriptions, filename and source. Every matching passage has its own inclusive `start` and `end` frames. Compare `missed-cue.mp4:74` and `booth.mp4:74` to see why a frame number needs its reel.

## Read a recipe and check a prompt

```sh
python3 cody.py --context thunder --section "same hall"
python3 cody.py --context making --section "two clocks"
python3 cody.py --context prompts --section "third knock"
python3 cody.py --context story --section "the coat check"
python3 cody.py --check-prompt "Close shot. Cody taps twice."
```

Choose `direct`, `video`, `film`, `credits`, `lamp`, `bowl`, `kite`, `shift`, `air`, `epoch`, `lane`, `fin`, `crumb`, `trot`, `aisle`, `tide`, `spin`, `move`, `sky`, `bird`, `freewheel`, `after`, `pair`, `rink`, `thunder`, `canon`, `story`, `motion`, `making`, `scenes` or `prompts`. Omit `--section` for the entire guide and a list of headings. A few words from a unique heading select just that passage. The [production prompts](PROMPTS.md) describe the studio pictures. The [editing guide](MAKING.md) takes you through the decisions behind the music video.

The last command asks where the reply goes. Try adding “Cody waits until the kettle stops whistling.” The checker uses English word patterns to flag details such as a missing camera cue, a reversed temple mark or a pause left out of the action. An empty list of notes only means those patterns raised no questions. Watch the performance before deciding whether the shot works.

## Connect a local assistant

The included [MCP server](cody_mcp.py) runs as a local subprocess. Point a client that supports [standard input and output](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports#stdio) to the Python executable and the full path of `cody_mcp.py`. Find both in a terminal from the kit folder.

```sh
python3 -c "import sys, pathlib; print(sys.executable); print(pathlib.Path('cody_mcp.py').resolve())"
```

For clients that use an `mcpServers` block, substitute the two paths in this example. Each path stays one string, including any spaces.

```json
{
  "mcpServers": {
    "cody": {
      "command": "/absolute/path/to/python3",
      "args": ["-B", "/absolute/path/to/cody_mcp.py"]
    }
  }
}
```

Restart or reconnect the client. Try asking it to find a picture of doors in wet grass, read the diner story, then plan the moment just before Cody crawls under the table.

| [Tool](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) | Example arguments |
| --- | --- |
| `cody_book` | `{"query":"thunder-01"}` |
| `cody_gallery` | `{"query":"doors grass"}` |
| `cody_shot` | `{"action":"Cody sings the last line.","place":"jam","age":28,"angle":"left"}` |
| `cody_motion` | `{"query":"change.mp4:207"}` |
| `cody_context` | `{"topic":"prompts","section":"third knock"}` |
| `cody_check_prompt` | `{"prompt":"Close shot. Cody taps twice."}` |

For `cody_shot`, use the terminal option names with underscores in place of hyphens. Pass an entry from `studio_refs` to the resource reader by adding the prefix `cody://kit/`, for example `cody://kit/angle-left.webp`. All six tools return JSON as text. A host with [resource support](https://modelcontextprotocol.io/specification/2025-11-25/server/resources) can read `cody://kit/STORY.md`, `cody://kit/CANON.md`, `cody://kit/books.json`, `cody://kit/motion.json` and `cody://kit/gallery.json`. Append a gallery filename to `cody://kit/` to request an image, for example `cody://kit/doors.jpg`. Request images individually to keep replies small. Motion searches return reference links. The server leaves the video files on disk.

The server exposes only the text and images named in `RESOURCES`. It rejects symlinks, arbitrary paths and unknown resource names. It has no upload, shell or editing functions. Your chosen client may send results to its model provider. Use the terminal directly if you want everything kept offline.

The server supports the [MCP initialization handshake](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) for 2025-11-25, 2025-06-18 and 2025-03-26. It accepts one JSON-RPC message per line, up to 64 KiB including the newline, and exits when the client closes standard input. Running it by hand waits quietly for a client.

## Check your copy

```sh
python3 cody.py --check
python3 -B -m unittest -v test_cody
```

The first command compares the files listed in [the manifest](manifest.json) to their SHA-256 digests, checks the frame ranges for gaps and exercises the shot combinations. Compare any changed file with the same release. The tests exercise both ends of every motion passage, character variations, guide lookup, prompt review and an actual stdio exchange, including error recovery. For visual continuity, check the source frame, the moment of the turn and the last frame yourself.

## Updating the site

The HTML files are ready to read. To change the guide, edit the Markdown sources. Edit the homepage in `home.in`, and edit the still records in `gallery.json`. Keep story art in sync with `books.json` and edit the reader in `books.in`. A maintainer rebuilding the HTML, display previews and manifest needs Python with the Markdown package and FFmpeg with WebP support. Run `python3 build.py` in a clean copy containing only files you intend to share, then run the two checks above. The gallery retains the original image files. Updating the film reels also requires refreshing the embedded motion index and contact sheets in motion.html.

## Adult reference photos

Open [Cody in detail](angles.html) or load [angles.json](angles.json). The local MCP server exposes the index at `cody://kit/angles.json` and the individual studio images by filename. For example, `cody://kit/angle-left.webp` shows the blue temple. Use [these camera notes](STUDIO.md) when you turn the subject.

## After the show

[Open the photographs and prompts](AFTER.md) or read [editorial.json](editorial.json). Each entry carries a filename, dimensions, SHA-256 checksum, caption, angle, origin, prompt and ordered public image references. The two private camera studies are described in the origin notes.

~~~sh
python3 -B cody.py --search "vending spiral"
python3 -B cody.py --context after --section "One corner"
~~~

In MCP, use the same words with cody_gallery or ask cody_context for the topic *after*. The index is at cody://kit/editorial.json. A result such as cody://kit/after-chips.webp opens the full photograph. Start with the matching image in [angles.json](angles.json) for a strict profile.

## Freewheel

Read [the story](FREEWHEEL.md) or use [freewheel.json](freewheel.json) for Cody at age 70. The entries include dimensions, angle, full prompt, public reference filenames in input order, caption, image description, provenance and a SHA-256 checksum for each WebP. In the [pack](Cody-Freewheel.zip), match each photo to the text file with the same name.

~~~sh
python3 -B cody.py --search "freewheel seventy"
python3 -B cody.py --context freewheel --section "Photographing Cody"
~~~

In MCP, use the topic *freewheel* with cody_context. For images, use cody_gallery or open cody://kit/freewheel.json and cody://kit/wheel-seventy.webp.

## Bird fare

Read [the story](BIRD.md) or use [bird.json](bird.json) for Cody at age 28. Each record includes the angle, dimensions, prompt, references, caption, image description, provenance and a SHA-256 checksum. In the [pack](Cody-Bird.zip), match each WebP to its text file.

~~~sh
python3 -B cody.py --search "bird fare"
python3 -B cody.py --context bird --section "Photographing Cody in motion"
~~~

Use *bird* with cody_context. Search with cody_gallery or open cody://kit/bird.json and cody://kit/bird-company.webp.

## Fixed point

Read [the story](SKY.md) or use [sky.json](sky.json) for Cody at age 45. Each record includes the angle, dimensions, prompt, ordered references, caption, image description, provenance and a SHA-256 checksum. In the [pack](Cody-Sky.zip), match each WebP to its text file.

~~~sh
python3 -B cody.py --search "fixed point"
python3 -B cody.py --context sky --section "Photographing Cody at forty-five"
~~~

Use *sky* with cody_context. Search with cody_gallery or open cody://kit/sky.json and cody://kit/sky-signal.webp.

## Saturday rate

Read [the story](MOVE.md) or filter [move.json](move.json) by age for the two sittings. The [pack](Cody-Move.zip) pairs each WebP with a text description. Each entry in the index includes the original prompt, reference filenames, dimensions, image description, caption and SHA-256 checksum.

~~~sh
python3 -B cody.py --search "saturday rate 45"
python3 -B cody.py --context move --section "Choosing a reference"
~~~

Use *move* with cody_context. Search with cody_gallery or open cody://kit/move.json and cody://kit/move-suit.webp.

## Spin cycle

Read [One red sock](SPIN.md) and try a prompt. Each entry in [spin.json](spin.json) includes the references, angle, prompt, dimensions, description, story caption and SHA-256 checksum. The [pack](Cody-Spin.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "spin cycle"
python3 -B cody.py --context spin --section "Choosing a reference"
~~~

Use *spin* with cody_context. Search with cody_gallery or open cody://kit/spin.json and cody://kit/spin-porthole.webp.

## The high board

Read [Points for getting there](TIDE.md) and try a prompt. Each entry in [tide.json](tide.json) includes age, angle, references, prompt, dimensions, description, story caption and SHA-256 checksum. The [pack](Cody-Tide.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "the high board"
python3 -B cody.py --context tide --section "Choosing a reference"
~~~

Use *tide* with cody_context. Search with cody_gallery or open cody://kit/tide.json and cody://kit/tide-squall.webp.

## The back row

Read [Going up](AISLE.md) and try a prompt. Each entry in [aisle.json](aisle.json) includes age, angle, references, prompt, dimensions, description, story caption and SHA-256 checksum. The [pack](Cody-Aisle.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "the back row"
python3 -B cody.py --context aisle --section "Choosing a reference"
~~~

Use *aisle* with cody_context. Search with cody_gallery or open cody://kit/aisle.json and cody://kit/aisle-pair.webp.

## The back half

Read [Four left feet](TROT.md) and try a prompt. Each entry in [trot.json](trot.json) includes age, angle, references, prompt, dimensions, description, story caption and SHA-256 checksum. The [pack](Cody-Trot.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "the back half"
python3 -B cody.py --context trot --section "Choosing a reference"
~~~

Use *trot* with cody_context. Search with cody_gallery or open cody://kit/trot.json and cody://kit/trot-partners.webp.

## Class 17

Read [I’ll bring it round on Monday](CRUMB.md) and try a prompt. Each entry in [crumb.json](crumb.json) includes age, angle, references, prompt, dimensions, description, story caption and SHA-256 checksum. The [pack](Cody-Crumb.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "class 17"
python3 -B cody.py --context crumb --section "Choosing a reference"
~~~

Use *crumb* with cody_context. Search with cody_gallery or open cody://kit/crumb.json and cody://kit/crumb-swallow.webp.

## Low bridge

Read [The 8.16](FIN.md) and try a prompt. Each entry in [fin.json](fin.json) includes age, angle, references, prompt, dimensions, description, story caption and SHA-256 checksum. The [pack](Cody-Fin.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "low bridge"
python3 -B cody.py --context fin --section "Choosing a reference"
~~~

Use *fin* with cody_context. Search with cody_gallery or open cody://kit/fin.json and cody://kit/fin-fuel.webp.

## The deep end

Read [Can you describe it?](LANE.md) and try a prompt. Each entry in [lane.json](lane.json) includes age, angle, references, prompt, dimensions, description, story caption and SHA-256 checksum. The [pack](Cody-Lane.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "the deep end"
python3 -B cody.py --context lane --section "Choosing a reference"
~~~

Use *lane* with cody_context. The children in this story have their own references. The shot builder stays with the adult performer. Search with cody_gallery or open cody://kit/lane.json and cody://kit/lane-peg.webp.

## Dead Air

[Read the story](AIR.md) or [explore the new epoch](EPOCH.md). Each entry in [air.json](air.json) includes age, angle, references, prompt, dimensions, description, caption and SHA-256 checksum. The [pack](Cody-Air.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "dead air"
python3 -B cody.py --context air --section "Choosing a reference"
python3 -B cody.py --context epoch
~~~

Use *air* or *epoch* with cody_context. Search with cody_gallery or open cody://kit/air.json and cody://kit/air-names.webp. The singer’s face sheet is an external reference. The MCP server reads only local kit files.

## The relief

[Read the story](SHIFT.md) or [go back to the listening station](EPOCH.md#on-the-other-end). Each entry in [shift.json](shift.json) includes age, angle, references, prompt, dimensions, description, caption and SHA-256 checksum. The [pack](Cody-Shift.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "the relief"
python3 -B cody.py --context shift --section "Choosing a reference"
python3 -B cody.py --context epoch --section "On the other end"
~~~

Use *shift* or *epoch* with cody_context. Search with cody_gallery or open cody://kit/shift.json and cody://kit/shift-clock.webp.

## Ground crew

[Read the story](KITE.md) or [go back to the platform](SHIFT.md). Each entry in [kite.json](kite.json) includes age, angle, references, prompt, dimensions, description, caption and SHA-256 checksum. The [pack](Cody-Kite.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "ground crew"
python3 -B cody.py --context kite --section "Choosing a reference"
python3 -B cody.py --context epoch --section "On the other end"
~~~

Use *kite* or *epoch* with cody_context. Search with cody_gallery or open cody://kit/kite.json and cody://kit/kite-lesson.webp.

## The away game

[Read the story](BOWL.md) or [go back to the beach](KITE.md). Each entry in [bowl.json](bowl.json) includes age, angle, references, prompt, dimensions, description, caption and SHA-256 checksum. The [pack](Cody-Bowl.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "the away game"
python3 -B cody.py --context bowl --section "Choosing a reference"
python3 -B cody.py --context epoch --section "On the other end"
~~~

Use *bowl* or *epoch* with cody_context. Search with cody_gallery or open cody://kit/bowl.json and cody://kit/bowl-dot.webp.

## House lights

[Read the story](LAMP.md) or [return to the rink](BOWL.md). Each entry in [lamp.json](lamp.json) includes age, angle, references, prompt, dimensions, description, caption and SHA-256 checksum. The [pack](Cody-Lamp.zip) pairs each WebP with its own text file.

~~~sh
python3 -B cody.py --search "house lights"
python3 -B cody.py --context lamp --section "Choosing a reference"
python3 -B cody.py --context epoch --section "On the other end"
~~~

Use *lamp* or *epoch* with cody_context. Search with cody_gallery or open cody://kit/lamp.json and cody://kit/lamp-stowaway.webp.
