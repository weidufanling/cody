/* Call the race. A local Foley desk. The take stores pad numbers and times only. */
(() => {
  'use strict';
  const desk = document.getElementById('rink');
  const Engine = window.AudioContext || window.webkitAudioContext;
  if (!desk || !Engine) return;

  const pads = [
    ['A', 'Wind-up key', 'M20 19C6 21 6 7 14 7Q19 7 20 14Q21 7 26 7C34 7 34 21 20 19ZM18 20V32H22V20M14 32H26'],
    ['S', 'Skate wheel', 'M21 5a15 15 0 1 0 0 30a15 15 0 1 0 0-30M21 15a5 5 0 1 0 0 10a5 5 0 1 0 0-10M11 20Q12 12 20 10M30 21Q29 28 22 30'],
    ['D', 'Popcorn', 'M9 17H31L27 34H13ZM16 17L18 34M24 17L22 34M10 17C4 16 7 8 13 10C12 3 22 2 23 10C30 5 35 13 30 17M16 12L19 15L22 12'],
    ['F', 'Tin thunder', 'M4 10Q13 4 20 9T36 9L34 25Q27 30 19 25T5 26ZM10 16Q14 14 18 16T27 19M11 30L9 34M19 30L20 35M28 31L30 34']
  ];
  desk.innerHTML = `
    <div class="rink-head"><h2 id="rink-title">Call the race</h2><span aria-hidden="true"></span></div>
    <p>Give the brass tortoise a grand entrance. Play the sounds or record up to 12 seconds of taps. No microphone.</p>
    <div class="rink-pads">${pads.map(([key, title, shape]) => `
      <button type="button" aria-keyshortcuts="${key}">
        <svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true" fill="none"
          stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"><path d="${shape}"/></svg>
        ${title}<kbd aria-hidden="true">${key}</kbd>
      </button>`).join('')}</div>
    <div class="rink-strip" aria-hidden="true"><div></div><i></i></div>
    <div class="rink-transport">
      <button type="button" class="rink-record">Record taps</button>
      <button type="button" class="rink-replay" disabled>Replay</button>
      <button type="button" class="rink-stop" disabled>Stop</button>
      <span role="status">Ready</span>
    </div>`;
  desk.setAttribute('role', 'region');
  desk.setAttribute('aria-labelledby', 'rink-title');
  const buttons = [...desk.querySelectorAll('.rink-pads button')];
  const [record, replay, stop] = desk.querySelectorAll('.rink-transport button');
  const status = desk.querySelector('[role=status]');
  const tape = desk.querySelector('.rink-strip div');
  const cursor = desk.querySelector('.rink-strip i');
  const limit = 12;
  let audio, mix, bank, started, frame, mode = 'idle', take = [];
  const voices = new Set();
  const lights = [];

  // Short, unpitched impacts and rolling friction excite damped resonances.
  // Generate just once so every replay has the same texture and timing.
  function makeEffect(index) {
    const rate = audio.sampleRate;
    const buffer = audio.createBuffer(1, Math.ceil([1.18, 1.52, 1.08, 2.23][index] * rate), rate);
    const samples = buffer.getChannelData(0);
    const noise = () => Math.random() * 2 - 1;
    function burst(at, frequency, width, decay, level, shape = null) {
      const a = Math.exp(-Math.PI * width / rate);
      const b = 2 * a * Math.cos(2 * Math.PI * frequency / rate);
      const drive = Math.sqrt(1 - a * a) * Math.sin(2 * Math.PI * frequency / rate);
      let y1 = 0, y2 = 0;
      for (let i = Math.round(at * rate); i < samples.length; i++) {
        const t = i / rate - at;
        if (t > decay * 7) break;
        const y = drive * noise() + b * y1 - a * a * y2;
        y2 = y1;
        y1 = y;
        samples[i] += level * y * Math.exp(-t / decay) * (shape ? shape(t) : 1);
      }
    }
    if (index === 0) {
      // A ratchet pulled twice, then the little escapement running free.
      for (const start of [0, .24]) {
        for (let i = 0; i < 7; i++) {
          const t = start + .017 * i + .0015 * i * i;
          burst(t, 4700, 1550, .005, .32);
          burst(t, 1380, 85, .021, .26);
        }
      }
      for (let i = 0; i < 8; i++) {
        const t = .47 + i * .045 + i * i * .006;
        burst(t, i % 2 ? 1970 : 2720, 280, .012, .31);
        burst(t, 650, 148, .017, .18);
      }
    } else if (index === 1) {
      // The stone in the tread comes round faster, then rolls away.
      const pass = t => Math.exp(-6 * (t - .61) ** 2);
      burst(0, 176, 125, 2, .3, pass);
      burst(0, 1210, 940, 2, .08, pass);
      for (let t = .02; t < 1.45; t += .166 - .095 * pass(t)) {
        burst(t, 670, 220, .014, .41 * pass(t));
        burst(t + .007, 3010, 1620, .004, .31 * pass(t));
      }
    } else if (index === 2) {
      // Scattering kernels. A sharp crack gives way to a hollow pop.
      for (const t of [0, .127, .222, .253, .33, .382, .476, .50, .52, .59, .8]) {
        burst(t, 3700, 2000, .005, .22);
        burst(t, 410 + noise() * 195, 110, .029, .48);
      }
    } else {
      // Buckling sheet metal and the softer reflection from the back wall.
      for (const t of [0, .081, .242, .41, .65]) {
        const level = t === .081 ? 1.3 : .68;
        for (const f of [72, 119, 214, 344, 567, 910]) {
          burst(t, f + 15 * noise(), 15 + f * .18, 40 / (f + 41), level * 6 / Math.sqrt(f));
        }
        burst(t, 3030, 2410, .08, .064 * level);
        burst(t + .14, 105, 74, .34, .28);
      }
    }
    let peak = .001;
    for (const sample of samples) peak = Math.max(peak, Math.abs(sample));
    for (let i = 0; i < samples.length; i++) {
      samples[i] = .62 * samples[i] / peak * Math.min(1, i / 24, (samples.length - i) / 320);
    }
    return buffer;
  }

  function controls(next, message) {
    mode = next;
    desk.dataset.mode = mode;
    status.textContent = message;
    record.disabled = mode !== 'idle';
    replay.disabled = mode !== 'idle' || !take.length;
    stop.disabled = mode === 'idle' && !voices.size;
    buttons.forEach(button => { button.disabled = mode === 'play' || mode === 'error'; });
    if (mode === 'error') stop.disabled = true;
  }
  function mute() {
    cancelAnimationFrame(frame);
    for (const source of voices) source.stop();
    voices.clear();
    buttons.forEach((button, i) => {
      clearTimeout(lights[i]);
      button.classList.remove('lit');
    });
  }
  function failed() {
    mute();
    controls('error', 'Audio unavailable in this browser.');
  }
  function enable() {
    if (!audio) {
      audio = new Engine();
      mix = audio.createDynamicsCompressor();
      mix.connect(audio.destination);
    }
    if (audio.state !== 'running') audio.resume().catch(failed);
    if (!bank) bank = pads.map((_, i) => makeEffect(i));
  }
  function light(i) {
    buttons[i].classList.add('lit');
    clearTimeout(lights[i]);
    lights[i] = setTimeout(() => buttons[i].classList.remove('lit'), 180);
  }
  function sound(i, when) {
    const source = audio.createBufferSource();
    source.buffer = bank[i];
    source.connect(mix);
    voices.add(source);
    stop.disabled = false;
    source.onended = () => {
      voices.delete(source);
      source.disconnect();
      if (!voices.size && mode === 'idle') stop.disabled = true;
    };
    source.start(when);
  }
  function finish() {
    cancelAnimationFrame(frame);
    controls('idle', take.length ? 'Take ready' : 'Ready');
  }
  function progress(elapsed) {
    cursor.style.left = Math.min(100, 100 * elapsed / limit) + '%';
  }
  function track() {
    const t = audio.currentTime - started;
    progress(t);
    if (t >= limit) finish();
    else frame = requestAnimationFrame(track);
  }
  function tap(i) {
    if (mode === 'play' || mode === 'error') return;
    enable();
    const now = audio.currentTime;
    if (mode === 'armed') {
      tape.replaceChildren();
      take = [];
      started = now;
      controls('record', 'Recording');
      track();
    }
    if (mode === 'record' && now - started >= limit) finish();
    if (mode === 'record') {
      const offset = now - started;
      take.push({i, offset});
      const tick = document.createElement('b');
      tick.style.left = (100 * offset / limit) + '%';
      tick.style.height = (45 + i * 16) + '%';
      tape.appendChild(tick);
      if (take.length === 64) finish();
    }
    light(i);
    sound(i, now);
  }
  function listen() {
    enable();
    mute();
    started = audio.currentTime + .04;
    controls('play', 'Replaying');
    let end = 0, n = 0;
    for (const {i, offset} of take) {
      sound(i, started + offset);
      end = Math.max(end, offset + bank[i].duration);
    }
    function follow() {
      const t = Math.max(0, audio.currentTime - started);
      progress(t);
      while (n < take.length && take[n].offset <= t) light(take[n++].i);
      if (t >= end) finish();
      else frame = requestAnimationFrame(follow);
    }
    follow();
  }
  function halt() {
    mute();
    progress(0);
    finish();
  }
  buttons.forEach((button, i) => button.addEventListener('click', () => {
    try { tap(i); } catch { failed(); }
  }));
  record.addEventListener('click', () => {
    mute();
    progress(0);
    controls('armed', take.length ? 'Tap to replace take' : 'Tap a sound to start');
    buttons[0].focus({preventScroll:true});
  });
  replay.addEventListener('click', () => {
    try { listen(); stop.focus({preventScroll:true}); } catch { failed(); }
  });
  stop.addEventListener('click', halt);
  desk.addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.repeat) return;
    const i = pads.findIndex(([key]) => key === e.key.toUpperCase());
    if (i !== -1) buttons[i].click();
    if (e.key === 'Escape') stop.click();
  });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && mode !== 'error' && (voices.size || mode !== 'idle')) halt();
  });
  desk.hidden = false;
})();
