# Finish a music video on your computer

[Open the browser editor](maker.html) · [Direct a performance](DIRECT.md) · [Camera references](STUDIO.md) · [Credits and use](CREDITS.md)

Start with a recording you can use. The editor and the Python tools work locally. You can cut a whole video from the supplied silent reels, replace a single shot with a new performance or bring your own footage for every shot.

## Make the Signal cut

Download the [complete kit](https://github.com/weidufanling/cody/archive/refs/heads/main.zip) and unpack it. Open a terminal in the folder containing film.py. Use Python 3.9 or newer and [FFmpeg](https://ffmpeg.org/download.html) with libx264 and AAC. The only executable you need alongside Python is ffmpeg. Put it on PATH or set the environment variable FF to its full filename. On Windows you can use py -3 in place of python3.

Run these commands in the kit directory. They create a new project called signal-cut.

~~~sh
mkdir signal-cut
python3 -c "import shutil; shutil.copyfile('signal.json','signal-cut/plan.json')"
python3 -B film.py check signal-cut --song signal.mp3
python3 -B film.py render signal-cut --song signal.mp3 --format both --size 720
~~~

Open **signal-cut/landscape.mp4** and **signal-cut/portrait.mp4**. Watch how the glance at the start leads to the leap, then to the headset changing hands. Pause the vertical edit on the exchange. Can you see who lets go? Switch on subtitles to see the opening title. The example uses the same nine decisions as the browser demo. The two renderers handle typography, colour, scaling and fractional frames differently.

To export a browser edit, save the downloaded board as plan.json in a new project directory. Put any local takes there under their original filenames. Give check and render the same song you heard in the browser using --song. Browser downloads identify the recording by name and duration, so verify the version by ear.

## Cut your own song

~~~sh
python3 -B film.py plan my-song.wav --out first-cut
python3 -B film.py check first-cut
python3 -B film.py render first-cut --size 360
~~~

The plan command copies the master and optional vocal into an audio folder inside the project. Use a new project directory for a different arrangement. Here’s an example for two performers, a known first beat and a separate lead vocal.

~~~sh
python3 -B film.py plan my-song.wav --out second-cut --duo --age 28 --bpm 118 --first 0.42 --lyrics lines.srt --vocal lead.wav
python3 -B film.py windows second-cut --handles 0.5
~~~

The planner decodes the audio, measures rises in energy every 10 milliseconds and estimates the pulse by comparing those attacks at different time intervals. The board includes the estimated beats and onsets in seconds, a quarter-second energy trace, and an edit built around changes in intensity, timed lines and the shape of the action. A low or ambiguous pulse correlation, a live tempo change or a half-time groove can put the grid in the wrong place. Listen to a repeated section, then set --bpm and --first yourself. For Signal, try --bpm 120 --first 0. You can always set individual cuts by hand. The grid uses one tempo throughout.

Supply timed words as UTF-8 SRT or line-synchronised LRC. For LRC, a line starts at a tag such as [00:03.50] and ends at the next timestamp. A time tag on a line by itself ends the previous phrase before an instrumental. Keep cues in song time, without overlaps. Words and vocals are optional. The planner uses your timings and your recordings. Supply an isolated vocal with the same start and length as the final mix if you want clean phrase guides.

## Direct the next pass

Open shots.csv as a contact list. Edit **plan.json** in a plain text editor. Running check refreshes the CSV from the JSON. Work on a copy if you want to preserve the first cut.

- **start and end** are seconds from the beginning of the mix. Number shots from 1. Match each end exactly to the next start. The final end equals duration. The renderer rounds absolute boundaries to the nearest frame at 24 fps.
- **file and offset** select a [silent reel](MOTION.md) and source time in seconds. **speed** controls that reel’s playback. A value of 0.5 plays at half speed. Long songs revisit some material. Replace repeats to make the story develop.
- **take** selects an original performance instead. Set it to a quoted filename such as "take-03.mp4" beside the board. **takeOffset** is where playback starts within the file, in seconds. Takes play at normal speed. Every take must cover its shot. Allow a little extra at both ends. Audio from the picture files is muted for export.
- **fit** set to true keeps the whole shot over a soft background. With false, **anchor** sets the horizontal crop. Zero holds the left edge, 0.5 centres the crop, and one holds the right. Check a profile and a two-shot in both formats.
- **caption** replaces the lyric cue for that shot. The opening title, shot captions and timed lyrics become one selectable subtitle track in the MP4. Some social apps drop selectable captions. Use the browser export when you need text drawn directly on the picture.
- **angle, refs, action, beats and prompt** help you shoot new material. In each shot the beats are relative to the start of that shot. Select --age 28, 45 or 70 to choose a set of adult reference pictures. Age and written prompts guide new takes. They cannot change the actor or action in existing footage.

For new takes, study the framing and light in [Cody in detail](STUDIO.md). Use the first and last frame of the preceding action to match direction. Check the blue temple on Cody’s left, the long pale lock on the right, each earring and the side of the cheek marks. Ask your collaborator to describe the gesture before showing them the brief.

## Check a sung shot

The archive is a montage source. For visible singing you need a performed or vocal-driven take. The [performance guide](DIRECT.md) walks through a worked example.

The windows command writes one 48 kHz WAV per shot, such as windows/003.wav. It uses the isolated vocal when present, otherwise the mix. With --handles 0.5 each window extends half a second on both sides, clipped at the song boundaries. For a take recorded exactly against that excerpt, begin with takeOffset set to the smaller of 0.5 and the shot start. Run windows again after moving cuts and keep any recordings under different names.

After setting take for shot 3, try the following command if the video contains a copy of the guide audio.

~~~sh
python3 -B film.py sync second-cut 3
~~~

The tool compares transients across shifts of up to 350 milliseconds. A positive delay means the guide in the take arrives late. Confirm the match by ear before trying suggested_takeOffset. Repeated pulses can give false matches. This test measures soundtrack alignment only. For visible lip sync, step through the video and mark corresponding consonants yourself.

For a shot starting at 12 seconds with takeOffset set to 0.5, save the following as marks.csv. The first column is absolute time on the song. The second is time inside the untrimmed take.

~~~csv
song_seconds,take_seconds
12.250,0.875
13.500,2.125
14.750,3.375
~~~

~~~sh
python3 -B film.py sync second-cut 3 --marks marks.csv
~~~

In this example every release is three frames late. Moving takeOffset to 0.625 seconds lines up the releases. Check that the last frame is still available. If the error grows from cue to cue, a single trim will leave drift. Try a shorter take. Neither check rewrites the board.

## Deliver

~~~sh
python3 -B film.py check second-cut
python3 -B film.py render second-cut --format both --size 1080
~~~

Choose landscape, portrait or both. The short edge can be 360, 540, 720 or 1080 pixels. A larger export can upscale the archive. MP4 files use H.264 and stereo AAC. Keep space for a temporary copy of the picture stream during assembly. Move older exports before rendering again. A 360 preview is useful for pacing. Inspect your final master at full size.

Use trusted local plans and media. Check filenames before running a plan from someone else. A project can include local paths, prompts, unreleased lyrics and artist names. Review what you share. Report the recording, visual credits and AI assistance as described in [Credits and use](CREDITS.md).
