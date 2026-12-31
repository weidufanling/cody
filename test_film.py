"""Run with python3 -B -m unittest test_film from the kit directory."""
from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
import wave

import film


class BoardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.demo = json.loads((film.KIT/'signal.json').read_text(encoding='utf-8'))

    def test_beat_and_energy(self):
        samples = [0]*(film.RATE*8)
        for i in range(16):
            samples[i*film.RATE//2] = 30000
        result = film.analyse(samples)
        self.assertAlmostEqual(result['bpm'],120,delta=.2)
        self.assertEqual(len(result['onsets']),16)
        self.assertEqual(len(result['energy']),32)
        self.assertEqual(film.analyse(samples,90,.25)['beats'][0],.25)
        with self.assertRaises(ValueError):
            film.analyse([0]*film.RATE)

    def test_board_coverage_and_photos(self):
        for duration in [1.2, 24.1, 89, 208.48]:
            for age in (28,45,70):
                for duo in (False,True):
                    info=dict(duration=duration,beats=[i*.5 for i in range(int(duration*2))],
                              energy=[1]*(int(duration*4)+1),onsets=[])
                    rows=film.board(info,[],age,duo)
                    self.assertTrue(all(s['refs'] for s in rows))
                    sources=film.inspect(dict(**info,shots=rows),self.root)
                    self.assertEqual(sum(n for _,_,_,n in sources),film.at(duration))

    def test_srt_and_lrc(self):
        lrc=self.root/'a.lrc'
        lrc.write_text('[offset:+100]\n[00:00.10][00:04.10]One\n[00:02.10]\n',encoding='utf-8')
        self.assertEqual(film.parse_lyrics(lrc,5),[dict(start=0,end=2,text='One'),dict(start=4,end=5,text='One')])
        srt=self.root/'b.srt'
        srt.write_text('1\n00:00:01,025 --> 00:00:04,100\nTwo\nlines\n',encoding='utf-8')
        self.assertEqual(film.parse_lyrics(srt,5)[0],dict(start=1.025,end=4.1,text='Two\nlines'))
        with self.assertRaises(ValueError):
            film.parse_lyrics(srt,4)

    def test_local_media_only(self):
        inner = self.root/'project'
        inner.mkdir()
        outside = self.root/'not-a-take.mp4'
        outside.touch()
        for name in ('../not-a-take.mp4', str(outside), 'https://example.org/x.mp4'):
            with self.assertRaises(ValueError):
                film.project_file(inner,name)

    def test_browser_captions(self):
        p=self.demo
        p['shots'][0]['caption']='A'
        p['lyrics']=[dict(start=.8,end=4.0,text='B')]
        cues=film.subtitles(p)
        self.assertIn('A',cues[0]['text'])
        self.assertIn('B',cues[1]['text'])
        film.check_lyrics(cues,24)

    def test_browser_and_bad_plans(self):
        film.inspect(self.demo,self.root)
        for key,value in [('file','../unsafe.mp4'),('start',1),('id',4),('speed',0),('end',-1),
                          ('offset',1000),('fit',1),('anchor',float('nan'))]:
            bad=json.loads(json.dumps(self.demo))
            bad['shots'][0][key]=value
            with self.assertRaises(ValueError):
                film.inspect(bad,self.root)

    @unittest.skipUnless(os.environ.get('FF') or shutil.which('ffmpeg'), 'FFmpeg unavailable')
    def test_end_to_end(self):
        song=self.root/'demo.wav'
        film.ff(*film.source(film.KIT/'signal.mp3'),'-t',4,'-ar',48000,song)
        folder=self.root/'work space'
        with redirect_stdout(StringIO()):
            film.main(['plan',str(song),'--out',str(folder),'--vocal',str(song),'--bpm','120'])
            film.main(['windows',str(folder)])
        p=json.loads((folder/'plan.json').read_text())
        s=p['shots'][0]
        with wave.open(str(folder/'windows/001.wav')) as clip:
            self.assertAlmostEqual(clip.getnframes()/48000,s['end'],places=4)
        s.update(take='replace.mp4',caption='Test',fit=True)
        film.ff(*film.source(film.KIT/'smoke.mp4'),*film.source(song),'-t',4,
                '-c:v','copy','-c:a','aac',folder/s['take'])
        film.save(folder/'plan.json',p)
        marks=folder/'marks.csv'
        marks.write_text('song_seconds,take_seconds\n0.5,0.625\n1.0,1.125\n')
        with redirect_stdout(StringIO()) as response:
            film.main(['sync',str(folder),'1','--marks',str(marks)])
        self.assertEqual(json.loads(response.getvalue())['delay_ms'],125)
        with redirect_stdout(StringIO()) as response:
            film.main(['sync',str(folder),'1'])
        self.assertLessEqual(abs(json.loads(response.getvalue())['delay_ms']),10)
        with redirect_stdout(StringIO()):
            film.main(['check',str(folder)])
            film.main(['render',str(folder),'--size','360'])
        for name in ('portrait.mp4','landscape.mp4'):
            self.assertAlmostEqual(film.video_length(folder/name),4)
            self.assertAlmostEqual(len(film.read_audio(folder/name))/film.RATE,4,delta=.05)
            self.assertIn(b'Test',film.ff(*film.source(folder/name),'-map','0:s:0','-f','srt','-'))
        s['takeOffset']=3.99
        with self.assertRaises(ValueError):
            film.inspect(p,folder)


if __name__=='__main__':
    unittest.main()
