# Make a music video with Cody

[**Open Cody Studio**](maker.html) · [Watch the widescreen cut](signal-landscape.mp4) · [Watch the phone cut](signal-portrait.mp4)

You’ve got a song. Cody’s got the key to a door that opens onto the wrong side of town. Where should the two meet?

[![Cody turns towards Claudia’s signal](signal-cover.jpg)](maker.html)

## A first cut in five moves

1. Open the editor in a current desktop browser. Play **Signal** once. Click any picture in the strip to see where that cut starts.
2. Choose **Load a song** or drop in a recording you have permission to release. Try MP3 or WAV. Your audio and any extra footage stay in this browser. The editor downloads the picture reels it needs from this site.
3. Listen. Does the cut land on the kick or the note just before? Set the tempo by hand if the estimate follows a different pulse. Choose a story and a pace, then **Recut to beat**. Phrase mode cuts faster where the recording gets louder. A recut replaces the current shots. Undo restores the last edit.
4. Select **This shot** to change the source or move a cut. **Cut at** is a time in your song. **In point** is where the camera starts in that clip. Both use seconds. Drag the playhead into a shot to split it. For a phone cut, try **Fit** to keep two faces together, or **Fill** and move the focus slider to follow one face.
5. Choose **Export video**. Keep this tab visible while the song plays, then save the MP4 or WebM offered by your browser. Watch it through before release. For the other format, switch between **16:9** and **9:16** and export again. Check [what’s cleared](CREDITS.md#make-something).

The browser records the canvas and the song together, with a 720-pixel short edge. Decoding and recording support depend on the device. If a cut stutters, use [the desktop renderer](FILM.md) for precise 24 fps timing and a 1080-pixel option. Use it for long or memory-intensive projects too. In the browser, keep songs under 15 minutes and 200 MB. Try a short excerpt on a phone.

## What Claudia saw

In *Signal*, there are two dry clicks. The first time they happen, someone is listening. The second time, someone opens the door.

| Song time | Picture | The decision |
| --- | --- | --- |
| 0.000 | The turn | Leave room for a question before Cody sees the lens. |
| 2.875 | The screen | Cut to Claudia’s headset on the first pair of clicks. |
| 4.750 | The key | Catch the return of the chord. Stay until Cody has seen what she’s holding. |
| 8.000 | The doorway | Use the kick to get Cody through it. |
| 10.000 | The eye | A glance supplies a direction. The next shot has to move. |
| 12.000 | The run | Keep the whole coat in view. |
| 14.000 | The leap | Jump ahead in the same reel, past the run-up. |
| 16.000 | The handoff | Now they can hear each other. Keep the headset between them. |
| 20.000 | The missed cue | Let the joke land. They’ve come all this way and neither of them can keep a straight face. |

Download the [original instrumental](signal.mp3) and [nine-shot edit](signal.json). **Reset demo** recalls this sequence. A fresh automatic cut of the recording will differ. Try replacing the last shot with Cody alone at the diner. What happened to Claudia?

## Give Cody your words

Use **Load timed lyrics** for a matching LRC, SRT or WebVTT file. Use separate, non-overlapping lines. To override one line, select the shot, enter a caption and leave the field. **Save captions** gives you an SRT. Opening titles are separate.

The archive performances are silent. For a sung close-up, [direct a take](DIRECT.md) with your own voice or a consenting singer. Select the shot and **Load a take** with enough footage for that interval. The editor plays the song and discards the camera sound. Use the in point to bring the first lip closure onto the consonant. Check the end of the phrase as well. The [desktop tools](FILM.md) can cut vocal windows and measure timing errors. A new mouth performance needs a performer or a separate vocal-driven video tool.

## Keep your edit

**Save edit** writes plan.json with timings, references, captions and filenames. **Shot list** gives you a printable brief. Media stays separate. The editor keeps no copy after you close the tab. To resume, load the same song, reattach any custom takes under their original filenames, then choose **Open edit**. If the take is shorter than the current shot, it waits in **Source** until you select it or reopen the saved edit. For long custom projects, keep your plan and the matching takes in one folder and use the desktop renderer.

To use the browser editor offline, download the [whole kit](https://github.com/weidufanling/cody/archive/refs/heads/main.zip), unpack it and run this from the kit folder. It only listens on your computer.

~~~sh
python3 -m http.server 8080 --bind 127.0.0.1
~~~

Open http://127.0.0.1:8080/maker.html in a browser. Stop the local server with Control-C. Opening the editor by double-clicking the HTML file can block media access.

[Plan a new performance](index.html#make) · [Check the paint and hair](STUDIO.md) · [See the original edit notes](MAKING.md) · [Send a link to your film](CONTRIBUTING.md)
