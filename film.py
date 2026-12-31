"""Cody Studio. A local edit from a recording, an editable board and real footage."""
import argparse
import array
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import tempfile

import cody

KIT = Path(__file__).resolve().parent
FPS = 24
REELS = {r['file']: r for r in json.loads((KIT / 'motion.json').read_text(encoding='utf-8'))}
RATE = 8000
HOP = RATE // 100


def require(condition, message):
    if not condition:
        raise ValueError(message)


def num(value, label):
    require(type(value) in (int, float) and math.isfinite(value), f'Expected a number for {label}')
    return value


def ff(*args):
    exe = os.environ.get('FF') or shutil.which('ffmpeg')
    require(exe, 'Install FFmpeg with libx264 and AAC, or set FF to its executable.')
    cmd = [exe, '-nostdin', '-hide_banner', '-loglevel', 'error', '-y', *map(str, args)]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise ValueError('FFmpeg failed. ' + result.stderr.decode(errors='replace')[-800:])
    return result.stdout


def source(p):
    p = Path(p).resolve()
    require(p.is_file(), f'File not found: {p}')
    return ['-protocol_whitelist', 'file,pipe', '-format_whitelist',
            'mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,ogg,mp3,flac,wav,aiff,aac,avi,asf,mpeg,mpegts,wv,opus,caf',
            '-i', p]


def project_file(folder, name):
    require(isinstance(name,str) and name and not Path(name).is_absolute(), 'Expected relative project filename')
    p = (folder/name).resolve()
    require(folder.resolve() in p.parents and p.is_file(), f'Expected an existing file inside the project: {name}')
    return p


def copy_audio(folder, original, key):
    target = Path('audio') / (key + original.suffix)
    require(not (folder/'audio').is_symlink(), 'Cannot use an audio folder symlink')
    (folder/'audio').mkdir(exist_ok=True)
    with original.open('rb') as source_file, (folder/target).open('xb') as dest:
        shutil.copyfileobj(source_file,dest)
    return target.as_posix()


def read_audio(path, start=0, span=None):
    # 10 ms mono envelopes for analysis only. The mix is read again at export.
    trim = ['-ss', start, '-t', span] if span is not None else []
    raw = ff(*source(path), *trim, '-map', '0:a:0', '-ac', 1, '-ar', RATE, '-f', 's16le', '-')
    samples = array.array('h', raw)
    if sys.byteorder != 'little':
        samples.byteswap()
    require(len(samples) > 0, 'No decoded audio')
    return samples


def envelopes(samples):
    energy, attacks = [], []
    prev, smooth = 0, 0
    for i in range(0, len(samples), HOP):
        block = samples[i:i+HOP]
        level = math.sqrt(sum(x*x for x in block) / len(block)) / 32768
        energy.append(level)
        rise = math.log1p(level * 150)
        attacks.append(max(0, rise - .55 * prev - .45 * smooth))
        smooth, prev = .68 * smooth + .32 * rise, rise
    return energy, attacks


def analyse(samples, bpm=None, downbeat=None):
    duration = round(len(samples) / RATE, 6)
    require(duration >= 1, 'Choose a recording at least one second long')
    energy, x = envelopes(samples)
    require(max(energy) > 0, 'The recording is silent or cancels in mono')
    # Estimate the broad pulse by onset autocorrelation, then refine the period.
    def corr(lag):
        return sum(v*w for v, w in zip(x[lag:], x))
    if bpm is None:
        # Reward pulses supported by pairs of beats and repeating bars.
        scores = {i: corr(i) + .5*corr(i*2) + .45*corr(i*4) + .3*corr(i*8)
                  for i in range(32, 94)}
        lag = max(range(33, 93), key=lambda i: scores[i] * (1 - .002*abs(i-50)))
        den = 2 * (2*scores[lag] - scores[lag-1] - scores[lag+1])
        delta = (scores[lag+1] - scores[lag-1]) / den if den > 0 else 0
        bpm = round(6000 / (lag + max(-.5, min(.5, delta))), 2) if scores[lag] else 120
        confidence = round(corr(lag) / max(1e-9, corr(0)), 3)
    else:
        require(30 <= num(bpm, 'tempo') <= 300, 'BPM must be between 30 and 300')
        confidence = None
    interval = 6000 / bpm
    pulse = [sum(x[max(0, i-2):i+3]) for i in range(len(x))]
    if downbeat is None:
        first = max(range(min(len(x), math.ceil(interval))),
                    key=lambda i: sum(pulse[round(i+k*interval)] for k in range(
                        max(0, math.ceil((len(x)-i-.51)/interval)))))
    else:
        require(0 <= downbeat < duration, 'Place first beat inside the song')
        first = 100 * downbeat
    beats = []
    while first < 100 * duration:
        beats.append(round(first/100, 5))
        first += interval
    floor = max(statistics.mean(x)*1.6, max(x)*.09)
    onsets = [i/100 for i, v in enumerate(x)
              if v > floor and v == max(x[max(0, i-7):i+8])]
    return dict(duration=duration, bpm=bpm, beats=beats, onsets=onsets,
                pulseCorrelation=confidence, energy=[round(statistics.mean(energy[i:i+25]), 5)
                                                    for i in range(0, len(x), 25)])


def stamp(s):
    parts = s.replace(',', '.').split(':')
    require(len(parts) in (2, 3), 'Expected mm:ss or hh:mm:ss')
    seconds = float(parts[-1])
    minutes = int(parts[-2])
    hours = int(parts[0]) if len(parts) == 3 else 0
    require(0 <= seconds < 60 and minutes >= 0 and hours >= 0, f'Invalid timestamp {s}')
    return round(3600 * hours + 60 * minutes + seconds, 4)


def parse_lyrics(path, duration):
    if not path:
        return []
    text = Path(path).read_text(encoding='utf-8-sig').strip()
    rows = []
    if Path(path).suffix.lower() == '.srt':
        for block in re.split(r'\n[ \t]*\n+', text):
            lines = block.strip().splitlines()
            if lines and lines[0].strip().isdigit():
                lines.pop(0)
            require(len(lines) >= 2 and '-->' in lines[0], f'Invalid SRT cue {block[:32]}')
            a, b = lines[0].split('-->', 1)
            rows.append(dict(start=stamp(a.strip()), end=stamp(b.strip()), text='\n'.join(lines[1:])))
    else:
        offset = 0
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            meta = re.fullmatch(r'\[([a-zA-Z]+):([^\]]*)\]', line)
            if meta:
                if meta[1].lower() == 'offset':
                    offset = int(meta[2]) / 1000
                continue
            m = re.fullmatch(r'((?:\[\d+:\d+(?:\.\d+)?\])+)(.*)', line)
            require(m, 'Use SRT or LRC, such as [00:02.50]First line')
            for t in re.findall(r'\[([^\]]+)\]', m[1]):
                rows.append(dict(start=stamp(t), text=m[2].strip()))
        rows.sort(key=lambda x: x['start'])
        for i, row in enumerate(rows):
            row['start'] = round(row['start'] - offset, 4)
            row['end'] = round(rows[i+1]['start'] - offset, 4) if i+1 < len(rows) else duration
        rows = [r for r in rows if r['text']]
    require(rows, 'No timed lyrics found')
    check_lyrics(rows, duration)
    return rows


def check_lyrics(rows, duration):
    last = 0
    require(isinstance(rows, list), 'lyrics must be a list')
    for r in rows:
        require(isinstance(r, dict) and isinstance(r.get('text'), str) and r['text'].strip(), 'Missing cue text')
        a, b = num(r.get('start'), 'cue start'), num(r.get('end'), 'cue end')
        require(last <= a < b <= duration + .001, f'Check cue order, overlap or song end near {a}s')
        last = b


# Reel, segment, camera, framing, horizontal crop anchor. First act to last.
SOLO = [
    ('turn-to-camera', 2, 'front', 'close', .5),
    ('coffee', 1, 'front', 'wide', .48),
    ('coffee', 2, 'right-turn', 'close', .5),
    ('neon', 0, 'left', 'wide', .49),
    ('neon', 2, 'left-turn', 'close', .5),
    ('smoke', 1, 'front', 'wide', .5),
    ('smoke', 2, 'front', 'close', .5),
    ('change', 2, 'front', 'close', .5),
    ('through-the-arch', 0, 'rear', 'wide', .5),
    ('through-the-arch', 1, 'left-turn', 'close', .5),
    ('through-the-arch', 3, 'front', 'wide', .5),
    ('crossing', 1, 'front', 'wide', .5),
    ('crossing', 2, 'rear', 'wide', .5),
    ('crossing', 4, 'above', 'wide', .5),
    ('crossing', 5, 'front', 'wide', .5),
    ('turn-to-camera', 3, 'front', 'close', .5)
]
DUO = [
    ('threshold', 0, 'front', 'close', .5),
    ('threshold', 1, 'left-turn', 'close', .5),
    ('threshold', 2, 'front', 'close', .5),
    ('handover', 0, 'front', 'wide', .5),
    ('handover', 1, 'right-turn', 'close', .5),
    ('handover', 3, 'front', 'close', .5),
    ('missed-cue', 1, 'left', 'close', .5),
    ('missed-cue', 2, 'front', 'close', .5),
    ('white-city', 0, 'rear', 'wide', .5),
    ('white-city', 1, 'right-turn', 'close', .5),
    ('white-city', 3, 'rear', 'wide', .5)
]


def sequence(count, duo):
    # Maintain the arc on short songs. Use additional performances on longer tracks.
    arc = DUO if duo else SOLO
    variations = [arc]
    if duo:
        variations += [DUO[3:8] + SOLO[2:5] + DUO[:3] + DUO[-3:]]
    else:
        variations += [[('booth', i, 'front', 'close', .5) for i in range(4)] +
                       [('coffee', 3, 'left', 'wide', .5), ('neon', 3, 'rear', 'wide', .5),
                        ('smoke', 3, 'front', 'close', .5), ('change', 3, 'left-turn', 'close', .5),
                        ('through-the-arch', 2, 'right-turn', 'close', .5),
                        ('through-the-arch', 4, 'rear', 'wide', .5),
                        ('crossing', 6, 'rear', 'close', .5), ('turn-to-camera', 1, 'right', 'close', .5)]]
    result = []
    cycle = 0
    while len(result) < count:
        strip = variations[cycle % len(variations)]
        cycle += 1
        n = min(count - len(result), len(strip))
        result.extend([strip[round(i * (len(strip)-1) / max(1, n-1))] for i in range(n)])
    if count > 1 and result[-2] != arc[-1]:
        result[-1] = arc[-1]
    return result


def cuts(info, lyrics):
    dur, beats = info['duration'], info['beats']
    cues = [r['start'] for r in lyrics]
    values = info['energy']
    middle = statistics.median(values)
    out = [0]
    while dur - out[-1] > 3.45:
        t = out[-1]
        local = statistics.mean(values[int(t*4):int(t*4)+7])
        target = 1.65 if local > middle*1.12 else (2.85 if local < middle*.88 else 2.3)
        aim = min(t+target, dur-.85)
        def nearest(pool, radius):
            return min((x for x in pool if abs(x-aim) <= radius and t+1.1 <= x <= dur-.8),
                       key=lambda x: abs(aim-x), default=None)
        end = nearest(cues, .42) or nearest(beats, .55) or nearest(info['onsets'], .32) or aim
        out.append(round(end, 5))
    return out + [dur]


def at(t):
    return round(t * FPS)


def board(info, lyrics, age, duo):
    edges = cuts(info, lyrics)
    shots = []
    for i, ((start, end), entry) in enumerate(zip(zip(edges, edges[1:]), sequence(len(edges)-1, duo)), 1):
        name, part, angle, framing, anchor = entry
        file = name + '.mp4'
        reel = REELS[file]
        seg = reel['segments'][part]
        offset = round(seg['start']/reel['fps'], 6)
        available = (1+seg['end']-seg['start']) / reel['fps']
        speed = round(min(1, available / max(end-start, (at(end)-at(start))/FPS)), 6)
        refs = cody.studio_refs(age, angle, framing, seg['description'])
        phrases = [r['text'] for r in lyrics if r['start'] < end and start < r['end']]
        steps = [round(t-start, 3) for t in info['beats'] if start <= t < end]
        action = seg['description']
        timing = (f'Move at {steps[0]:.2f}s, settle at {steps[-1]:.2f}s.' if len(steps) >= 2
                  else 'Start in motion. Let the eyes land before the cut.')
        prompt = (f'Cody at {age}. Match the supplied {angle} view and the original side of each mark. '
                  f'One {framing} take, {end-start:.3f} seconds. {action} {timing} '
                  'Keep the same face, hair, light and wardrobe across the cut. ')
        if phrases:
            prompt += 'Match the supplied vocal window to the exact sung syllables. Cue sheet excerpt: ' + ' / '.join(phrases)
        else:
            prompt += 'Let the movement carry the beat. No sung mouth shapes.'
        shots.append(dict(id=i, start=start, end=end, file=file, offset=offset, speed=speed,
                          take=None, takeOffset=0, anchor=anchor, fit=duo or (name=='crossing' and part==4),
                          age=age, angle=angle, framing=framing, title=seg['title'], action=action,
                          beats=steps, refs=refs, prompt=prompt, caption='', lines=phrases))
    return shots


def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(65536), b''):
            h.update(b)
    return h.hexdigest()


def save(p, data):
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')


def csv_sheet(folder, rows):
    require(not (folder/'shots.csv').is_symlink(), 'Invalid CSV symlink')
    with (folder/'shots.csv').open('w', newline='', encoding='utf-8') as f:
        out = csv.writer(f)
        keys = 'id start end file offset speed take angle title action refs caption prompt'.split()
        out.writerow(keys)
        for s in rows:
            cells = [str(s.get(k) or '') if s.get(k) is None else str(s.get(k,'')) for k in keys]
            out.writerow(["'"+v if v.lstrip().startswith(('=', '+', '@', '-')) else v for v in cells])


def video_length(path):
    raw = ff(*source(path), '-an', '-vf', 'fps=24', '-progress', 'pipe:1', '-f', 'null', '-')
    frames = re.findall(rb'frame=\s*(\d+)', raw)
    require(frames,'No readable video track')
    return int(frames[-1])/FPS


def inspect(plan, folder):
    require(isinstance(plan,dict) and plan.get('version',1)==1, 'Unsupported plan version')
    duration = num(plan['duration'], 'duration')
    check_lyrics(plan.get('lyrics', []), duration)
    require(isinstance(plan['shots'], list) and plan['shots'], 'No shots')
    last, takes, sources = 0, {}, []
    for i, s in enumerate(plan['shots'], 1):
        a, b = num(s['start'], 'start'), num(s['end'], 'end')
        require(type(s['id']) is int and s['id']==i and abs(a-last)<.001 and at(b)>at(a), f'Check numbering, gap, overlap or empty shot {i}')
        last = b
        n = at(b)-at(a)
        require(0 <= num(s.get('anchor',.5),'anchor') <= 1, 'Use a crop anchor between 0 and 1')
        require(type(s.get('fit',False)) is bool, 'fit must be true or false')
        if s.get('take'):
            path = project_file(folder,s['take'])
            if path not in takes:
                takes[path] = video_length(path)
            limit = takes[path]
            offset = num(s.get('takeOffset',0), 'takeOffset')
            speed = 1
        else:
            require(s['file'] in REELS, f'Unknown reel at shot {i}. Use take for your own footage.')
            path = KIT / s['file']
            r = REELS[s['file']]
            limit = r['frames']/r['fps']
            offset = num(s.get('offset',0), 'offset')
            speed = num(s.get('speed',min(1,(limit-offset)/(b-a))), 'speed')
        require(0 <= offset < limit and .05 <= speed <= 4, f'Bad offset or speed at shot {i}')
        require(offset+(b-a)*speed <= limit + (1/FPS if s.get('take') else .002), f'Shot {i} runs past its source. Shorten it or use a longer take.')
        for ref in s.get('refs',[]):
            cody.local_file(ref)
        sources.append((path,offset,speed,n))
    require(abs(last-duration)<.001, 'Last shot must end with the song')
    return sources


def plan_song(args):
    folder, song = args.out.resolve(), args.song.resolve()
    require(not folder.exists() or not any(folder.iterdir()), 'Choose a fresh folder to protect your edit')
    info = analyse(read_audio(song), args.bpm, args.first)
    lyrics = parse_lyrics(args.lyrics,info['duration'])
    info.update(version=1, song=song.name, songHash=digest(song), vocal=None,
                lyrics=lyrics, shots=board(info,lyrics,args.age,args.duo))
    if args.vocal:
        require(abs(len(read_audio(args.vocal))/RATE-info['duration']) < .08, 'Use a full-length aligned vocal')
    inspect(info, folder)
    folder.mkdir(parents=True,exist_ok=True)
    info['songPath']=copy_audio(folder,song,'master')
    if args.vocal:
        info['vocal']=copy_audio(folder,args.vocal,'lead')
    save(folder/'plan.json', info)
    csv_sheet(folder,info['shots'])
    print(f"{len(info['shots'])} shots · {info['duration']}s · {info['bpm']} BPM · {folder/'plan.json'}")


def frame_filter(w,h,s,speed,n):
    pre = f'setpts=(PTS-STARTPTS)/{speed},fps={FPS},tpad=stop_mode=clone:stop_duration=1,trim=end_frame={n},setsar=1,'
    if s.get('fit'):
        return (pre+f'split=2[a][b];[a]scale={w//3}:{h//3}:force_original_aspect_ratio=increase,'
                f'crop={w//3}:{h//3},boxblur=16:2,eq=brightness=-0.06,scale={w}:{h},setsar=1[bg];'
                f'[b]scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1[fg];'
                '[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1,setsar=1')
    return pre+f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}:(iw-ow)*{s.get('anchor',.5)}:(ih-oh)/2,setsar=1"


def ts(sec):
    t = round(sec*1000)
    return f'{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02},{t%1000:03}'


def subtitles(plan):
    """Turn layered browser text into selectable, non-overlapping captions."""
    lyrics = plan.get('lyrics', [])
    shots = plan['shots']
    title = (plan.get('openTitle') or '').strip()
    stop = min(3.5, shots[0]['end'])
    cuts = {s[k] for s in shots+lyrics for k in ('start','end')}
    times = sorted(cuts | {stop})
    cues = []
    for a,b in zip(times,times[1:]):
        t = (a+b)/2
        line = next((s.get('caption') for s in shots if s['start'] <= t < s['end']), '')
        line = line or next((r['text'] for r in lyrics if r['start'] <= t < r['end']), '')
        text = '\n'.join(x for x in (title if t<stop else '', line) if x)
        if not text or round(a*1000)==round(b*1000):
            continue
        if cues and cues[-1]['text']==text and cues[-1]['end']==a:
            cues[-1]['end']=b
        else:
            cues.append(dict(start=a,end=b,text=text))
    return cues


def render(folder,plan,sources,song,fmt,size):
    w,h = (size*16//9,size) if fmt=='landscape' else (size,size*16//9)
    target = folder / (fmt+'.mp4')
    require(not target.exists(), f'Move existing {target} before exporting')
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        tmp = Path(tmp)
        parts=[]
        for i,(s,(path,offset,speed,n)) in enumerate(zip(plan['shots'],sources)):
            clip = tmp/f'cut{i:04}.mp4'
            ff('-ss',offset,*source(path),'-t',n/FPS,'-an','-sn','-vf',frame_filter(w,h,s,speed,n),
               '-frames:v',n,'-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','17',
               '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
               '-bf','0','-video_track_timescale','24000',clip)
            parts.append(f"file '{clip.name}'\nduration {n/FPS:.8f}\n")
        cat=tmp/'parts.txt'
        cat.write_text(''.join(parts),encoding='utf-8')
        extra=[]
        cues=subtitles(plan)
        if cues:
            sub=tmp/'lyrics.srt'
            sub.write_text(''.join(f"{i}\n{ts(c['start'])} --> {ts(c['end'])}\n{c['text']}\n\n"
                                   for i,c in enumerate(cues,1)),encoding='utf-8')
            extra=['-i',sub,'-map','2:s:0','-c:s','mov_text']
        inputs=extra[:2]
        out=tmp/'film.mp4'
        ff('-f','concat','-safe','1','-i',cat,*source(song),*inputs,'-map','0:v:0','-map','1:a:0',*extra[2:],
           '-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac',2,'-map_metadata','-1','-movflags','+faststart',out)
        require(abs(video_length(out)-plan['duration']) < .06,'Check duration of rendered video')
        out.replace(target)
        print(target, flush=True)


def sync(args,plan,sources,audio):
    i=args.id
    require(1<=i<=len(sources),'Unknown shot')
    s = plan['shots'][i-1]
    require(s.get('take'), 'Set take to a new performance before testing sync')
    path,offset,_,_=sources[i-1]
    if args.marks:
        with args.marks.open(encoding='utf-8-sig') as f:
            errors=[float(r['take_seconds'])-offset-(float(r['song_seconds'])-s['start']) for r in csv.DictReader(f)]
        require(errors and all(math.isfinite(v) for v in errors),'Mark at least one visible consonant')
        result=dict(method='manual mouth landmarks',lag_ms=[round(d*1000) for d in errors],
                    max_error_frames=round(max(map(abs,errors))*FPS,2))
        delay=statistics.median(errors)
    else:
        length=s['end']-s['start']
        a,b=[envelopes(read_audio(p,t,length))[1] for p,t in ((audio,s['start']),(path,offset))]
        def score(lag):
            x,y=a[max(0,-lag):],b[max(0,lag):]
            n=min(len(x),len(y))
            x,y=x[:n],y[:n]
            return sum(u*v for u,v in zip(x,y))/max(1e-8,math.sqrt(sum(u*u for u in x)*sum(v*v for v in y)))
        require(min(len(a),len(b))>=80,'Use manual landmarks on short takes')
        scores={j:score(j) for j in range(-35,36)}
        best=max(scores,key=scores.get)
        require(scores[best]>.25 and abs(best)<35, 'Scratch audio is unreliable. Use manual landmarks.')
        delay=best/100
        result=dict(method='scratch audio only',correlation=round(scores[best],3))
    result.update(delay_ms=round(delay*1000),suggested_takeOffset=round(offset+delay,4))
    print(json.dumps(result,indent=2))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='task',required=True)
    p=sub.add_parser('plan',help='Analyse a song and make a storyboard')
    p.add_argument('song',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lyrics',type=Path)
    p.add_argument('--vocal',type=Path)
    p.add_argument('--age',type=int,choices=[28,45,70],default=28)
    p.add_argument('--bpm',type=float)
    p.add_argument('--first',type=float)
    p.add_argument('--duo',action='store_true')
    for cmd in ('check','render','windows','sync'):
        q=sub.add_parser(cmd)
        q.add_argument('project',type=Path)
        q.add_argument('--song',type=Path)
        if cmd=='render':
            q.add_argument('--format',choices=['both','landscape','portrait'],default='both')
            q.add_argument('--size',choices=[360,540,720,1080],type=int,default=720)
        if cmd=='windows':
            q.add_argument('--handles',type=float,default=0)
        if cmd=='sync':
            q.add_argument('id',type=int)
            q.add_argument('--marks',type=Path)
    args=parser.parse_args(argv)
    if args.task=='plan':
        return plan_song(args)
    folder=args.project.resolve()
    plan=json.loads((folder/'plan.json').read_text(encoding='utf-8-sig'))
    song=args.song or project_file(folder,plan.get('songPath',plan['song']))
    require(abs(len(read_audio(song))/RATE-plan['duration'])<.08,'Song length differs from the board')
    if plan.get('songHash'):
        require(digest(song)==plan['songHash'],'Song differs from the one analysed')
    sources=inspect(plan,folder)
    vocal=project_file(folder,plan['vocal']) if plan.get('vocal') else song
    if args.task=='check':
        csv_sheet(folder,plan['shots'])
        print(len(sources),'shots verified. Review lips, colour and framing before release.')
    if args.task=='render':
        for fmt in (['landscape','portrait'] if args.format=='both' else [args.format]):
            render(folder,plan,sources,song,fmt,args.size)
    if args.task=='windows':
        require(0 <= args.handles <= 5, 'Choose 0 to 5 seconds of handles')
        d=folder/'windows'
        require(not d.is_symlink(), 'Invalid windows folder symlink')
        d.mkdir(exist_ok=True)
        for s in plan['shots']:
            require(not (d/f"{s['id']:03}.wav").is_symlink(), 'Invalid window symlink')
            start=max(0,s['start']-args.handles)
            end=min(plan['duration'],s['end']+args.handles)
            ff(*source(vocal),'-ss',start,'-t',end-start,'-vn','-ar','48000','-c:a','pcm_s16le',d/f"{s['id']:03}.wav")
        print(d)
    if args.task=='sync':
        sync(args,plan,sources,vocal)


if __name__=='__main__':
    try:
        main()
    except (ValueError, OSError, TypeError, KeyError, IndexError) as error:
        sys.exit(f'Cody Studio · {error}')
