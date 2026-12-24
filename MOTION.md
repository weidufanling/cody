# Cody in motion

[Character guide](CANON.md) · [Story](STORY.md) · [Motion index](motion.json) · [Still gallery](gallery.json) · [Creator tools](TOOLS.md)

**14 silent reels · 63 annotated passages · 5,121 frames**

Try [A joke between takes](missed-cue.mp4). Stop at frame 74, just as Cody pulls away. Cover one half of the screen. How long does it take to tell whether the joke landed? Now cover the other half.

For camera movement, compare [One coffee to go](coffee.mp4) with [Between signs](neon.mp4). One camera lets Cody walk out of the frame. The other travels with him. For a change of presentation, cut to [The Birthday Diner](booth.mp4) just before she laughs. Try to keep the same sense of mischief across all three shots.

## Find a frame

Use the filename and a zero-based frame number together. The first frame is 0. Both ends of each range in [motion.json](motion.json) are included. Each passage has a title and a note on what to look for. Reels use constant frame rates. A frame begins at `frame / fps` seconds. For playback software that rounds to a nearby boundary, aim for the middle at `(frame + 0.5) / fps`.

For instance, frame 207 of [The red arrives](change.mp4) corresponds to frame 3177 of *So Clean* at 105.9 seconds. [Compare the original still](front.png). To export this frame from the viewing copy with FFmpeg, run the following from the repository folder.

```sh
ffmpeg -i change.mp4 -vf "select=eq(n\,207)" -frames:v 1 cody-207.png
```

## From So Clean

Silicon Chimp’s 2025 performance is the reference for the original face and movement. These four reels contain **2,431 frames** at **30 fps**, displayed at **1080 × 720**. The [source record](source.json) explains how the squeezed portrait file was checked against landscape references. The whole picture is shown at 3:2, with its original screen direction.

| Reel | Frames | Original frame numbers in playback order |
| --- | ---: | --- |
| [The red arrives](change.mp4) | 300 | 2970–3269 |
| [The arch and the eye](through-the-arch.mp4) | 675 | 3270–3496, 3712–3831, 3889–4002, 4037–4250 |
| [The crossing](crossing.mp4) | 638 | 4251–4284, 4321–4443, 4479–4579, 4598–4635, 4651–4788, 4803–4906, 4919–5018 |
| [The reunion](together.mp4) | 818 | 5428–5487, 5567–6324 |

The ten-second transformation includes the original reaction shot of the crowd at frames 47–108. The camera leaves Cody briefly. The final reel shows the original scene partner in *So Clean*. The later duet with Claudia belongs to a different production.

## From Skeleton Key

The nine Cody and duet studies contain **1,970 frames**. The other **720 frames** give Claudia’s side of three exchanges. All are 1280 × 720 at 24 fps, except K04 at 16 fps. These are AI-assisted performance studies. Read differences in hair, age and costume alongside [the character guide](CANON.md). The names in the first column refer to the original production takes.

| Take | Reel | Source frames | Look for |
| --- | --- | --- | --- |
| A08 | [Before the smile](turn-to-camera.mp4) | 0–239 | Profile, eye movement and earrings |
| V2 | [The door in the dark](smoke.mp4) | 0–239 | Backlight, smoke and an approaching face |
| S1 | [One coffee to go](coffee.mp4) | 0–208 | A turn and a change of stride on a wet street |
| S3 | [Between signs](neon.mp4) | 0–239 | Younger adult styling and a moving camera |
| S2b | [The Birthday Diner](booth.mp4) | 0–239 | A laugh in three stages across a booth |
| A12 | [Your turn](handover.mp4) | 0–239 | Who carries the weight of the headset |
| A10 | [A joke between takes](missed-cue.mp4) | 0–239 | The pause between a whisper and a laugh |
| S4 | [The long way home](white-city.mp4) | 0–239 | Walking together from behind |
| K04 | [Who gets the key?](threshold.mp4) | 0–80 | A cool doorway, a warm key and a turn into profile |
| A02, S2, C02 | [Claudia’s side of the scene](other-side.mp4) | 0–239 from each take | Television at 0–239, diner at 240–479, key at 480–719 |

## How the count works

- The first 13 reels cover **4,401 frames** of Cody’s sequences, including their short reaction shots and transitions. The final reel contains **720** matching frames of Claudia. The still gallery is counted separately. The transformation clip is indexed once.
- Every selected source frame appears once at its original cadence. There is no interpolation, speed change, reversal, loop or padding. Cuts skip blank transitions, unrelated sequences and the empty street after Cody leaves. The *So Clean* pictures were re-encoded for display correction. The *Skeleton Key* video streams were copied without re-encoding.
- Each reel decoded from start to end. SHA-256 hashes of all 5,121 decoded frames gave **zero exact duplicates** across the 14 files. Adjacent frames can look very similar, especially during a held gaze. These are frames of moving performances, with multiple frames per pose.
- The 14 MP4s total 65,651,740 bytes. Each contains one H.264 video track and no audio. The music video’s historical launch material and the 1969 recording are excluded.

Cody and *So Clean* by Silicon Chimp. Claudia by [anabology](https://claudia.gallery/). See the [creator guide](TOOLS.md) for using a reference in a scene.
