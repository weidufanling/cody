# Give Cody a song

[Open Cody Studio](maker.html) · [Plan and render a film](FILM.md) · [Studio views](STUDIO.md) · [Credits and use](CREDITS.md)

Try one line before you shoot the lot. Who does Cody hope will hear it? How will we know they did?

For a montage, cut the [silent performances](MOTION.md) to your track. Try the [diner edit](MAKING.md). To see Cody sing your words, shoot or generate a fresh performance with your own vocal. The archive shows you how Cody moves.

## The seat by the window

> Last bus out of Perth. Cody’s saved the window seat for somebody. The driver’s about to pull out. We never see the friend’s face.

Borrow this brief. Put the actual times from your recording beside the shots.

| Cue | Picture | Action |
| --- | --- | --- |
| First bass note | Wide across the aisle | Cody sits down and puts his jacket on the window seat. |
| Verse | Close, rain on the glass | He rehearses the invitation under his breath. |
| First refrain | Looking down the aisle | Cody taps the seat twice. The doors hiss shut. |
| Refrain returns | Same close shot | Halfway through singing the line, his eyes go to the door. |
| Breath | Floor level | The jacket lifts. Two wet boots squeeze past his. |

Watch on mute. If it looks like somebody getting **off** the bus, hold until the boots turn round and settle beside Cody’s.

## Find the voice

Try a warm, close speaking register with a bit of grain when the volume rises. Sing the line like a joke meant for one person. Try it again in the same key with enough air to reach the front of the bus.

Play both against the same close-up. Pick the one where you can hear Cody trying to sound casual. Save that take, the key and the mic distance for pickups. Sing it yourself, cast a willing singer or use a voice you have permission to use. Leave other people’s voices out of any cloning process.

## Three prompts to try

Use [Cody at 28](angle-front.webp) and [the left three-quarter view](angle-left-turn.webp). Study [frames 63–104](motion.html#reel=turn-to-camera.mp4&frame=63) for the moment the eyes lead the shoulders. Check the boots against the [standing view](angle-whole-front.webp).

**First frame**

> Cody, 28, dark petrol hoodie, hood down. Left cheek nearest us. Short blue left temple, broken red paint around the left eye, separate slash on the lower cheek. Silver disc suspended inside a hoop. Wet bus window behind him. Warm aisle light across the mouth. Eye level, chest up, lips relaxed. Leave room for a turn towards frame left.

**Singing take**

> Hold the camera still for four seconds. Sing only the supplied lead vocal. Breathe in the quiet lead-in. Halfway through the phrase, spot somebody at the door. Eyes first, then a small lift of the chin. Keep the mouth visible. Save the smile until the voice stops.

**Cutaway**

> From under the seat opposite, Cody’s scuffed boots keep time, left heel on alternate beats. The jacket lifts out of frame. Another pair of boots steps past, pivots and comes to rest, toes facing the same way. Cody misses a beat.

Check the first frame, turn and last frame against the [reference pair](angles.html#front~left-turn). Watch for paint swapping cheeks or a jacket sneaking back onto Cody’s shoulders.

## Put the lips on the line

1. Lock the finished mix at zero. Export the isolated lead vocal from the same zero, including the silence before the first word.
2. Say the line runs from 12.50 to 15.50 seconds. Cut the vocal from 12.00 up to 16.00. Supply that excerpt, the first frame and the singing prompt to an audio-driven video tool. For a live take, play the excerpt into an earpiece and record a guide track.
3. Align the take’s first sample of playback with 12.00 on the master timeline. Mute the take. Watch the lips against the isolated lead, then the mix. Matching audio alone tells you nothing about the mouth.
4. Check three clear cues. On a **p** or **b**, listen for the release and look for the lips parting. Mark the sound on the waveform. Step through the picture to find the opening. Skip a cue if the mouth is hidden.

For this example, count from frame zero of the four-second take at 24 fps. Subtract the sound frame from the picture frame. Positive means the picture is late.

| Cue | Sound | Lips part | Frames late |
| --- | ---: | ---: | ---: |
| First | 18 | 21 | 3 |
| Middle | 48 | 51 | 3 |
| Last | 78 | 81 | 3 |

Move the picture three frames earlier, an eighth of a second. Trim into the spare half-second at each end. Leave the song in place.

If the gaps grow from zero to three to six, check the playback frame rate and vocal version. Reshoot a shorter phrase if the drift remains. For one bad syllable, cut to the boots. Aim for a frame either way in this test, then judge at normal speed.

## Share the work

Try these handovers with a collaborator or an assistant.

- Give **Claude** the brief and cue times. Ask for one row per shot with start, end, action, reference, visible singing and the change the next shot inherits.
- Show **Gemini** the muted cut without the brief. Ask who the seat is for, when that became clear and which frame broke the illusion.
- Give **Codex** the [edit plan](FILM.md) and local files. Ask it to flag gaps, overlaps, missing takes and visible singing still awaiting a lip check.
- On a **local GPU**, open a ComfyUI image-to-video workflow for a model you already run. Load the approved frame, set duration and frame rate, enter the prompt and preview a short take. Singing needs a workflow that drives the mouth from the vocal or a separate lip-sync pass. Save the workflow, model, seed and input filenames with the take.

Check consent before sharing performances or vocals with a service. Price one test and agree a limit for retries before queuing a whole song.

## Watch the export

Play both landscape and vertical cuts on a phone. Can you see the spare seat, read the captions and catch both pairs of boots? Listen for a doubled voice. Check the first and last sung lines again. Keep the agreed credits, AI disclosure and [permissions](CREDITS.md) with the master.
