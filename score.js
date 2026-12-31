/* Lumen Trail • original OpenAI Sound recordings. Loaded after the game's mixer.
   Keep the synth for offline play, slow networks and unsupported codecs. */
(function () {
  'use strict';
  const A = Audio2;
  const synth = {...A};
  const themes = ['temple','factory','sky','core','crystal','frost','marsh','clock'];
  const effects = {
    jump: ['jump', .32], spin: ['spin', .31], gem: ['gem', .14],
    crate: ['break', .38], crateSmash: ['break', .45],
    checkpoint: ['check', .34], complete: ['win', .49]
  };
  const clips = new Map(), last = new Map();
  let chain = 0, cached, current, paused, wanted;

  async function load(key, signal) {
    const response = await fetch('assets/audio/' + key + '.mp3', {signal});
    if (!response.ok) throw Error('audio ' + response.status);
    const bytes = await response.arrayBuffer();
    if (signal.aborted) throw Error('cancelled');
    return A.ctx.decodeAudioData(bytes);
  }

  function preload() {
    for (const [key] of Object.values(effects)) {
      if (clips.has(key)) continue;
      clips.set(key, null);
      const request = new AbortController();
      const timer = setTimeout(() => request.abort(), 8000);
      load(key, request.signal).then(buffer => clips.set(key, buffer))
        .catch(() => clips.delete(key)).finally(() => clearTimeout(timer));
    }
  }
  A.init = function () {
    synth.init.call(A);
    if (A.started && S.sfx) preload();
  };

  function voice(buffer, bus, volume) {
    const src = A.ctx.createBufferSource(), gain = A.ctx.createGain();
    src.buffer = buffer;
    gain.gain.value = volume;
    src.connect(gain);
    gain.connect(bus);
    src.onended = () => { src.disconnect(); gain.disconnect(); };
    return {src, gain: gain.gain};
  }

  for (const [event, [key, volume]] of Object.entries(effects)) {
    A[event] = function (...args) {
      if (!A.started || !S.sfx || A.ctx.state === 'suspended') return;
      const buffer = clips.get(key);
      if (!buffer) return synth[event].apply(A, args);
      const t = A.ctx.currentTime, gap = t - (last.get(key) ?? -1);
      if (gap < (key === 'gem' ? .055 : .035)) return;
      last.set(key, t);
      let rate = 1;
      if (key === 'gem') {
        chain = gap < .65 ? Math.min(5, chain + 1) : 0;
        rate = 2 ** ([0,2,4,5,7,9][chain] / 12);
      } else if (event === 'crateSmash') rate = .82;
      else if (key === 'jump' || key === 'spin' || key === 'break')
        rate = .96 + Math.random() * .08;
      const {src} = voice(buffer, A.sfxGain, volume);
      src.playbackRate.value = rate;
      src.start();
    };
  }

  function stop(save) {
    const run = current;
    current = null;
    synth.stopMusic.call(A);
    if (!run) return;
    clearTimeout(run.timeout);
    run.request.abort();
    if (!run.src) return;
    clearInterval(run.timer);
    const t = A.ctx.currentTime;
    run.advance(t);
    if (save) paused = {level: run.level, key: run.key, offset: run.offset};
    run.gain.cancelScheduledValues(t);
    run.gain.setTargetAtTime(0, t, .015);
    run.src.stop(t + .09);
  }
  A.stopMusic = function () {
    paused = wanted = null;
    stop(Game.state === 'pause');
  };

  function play(run, buffer, offset) {
    const {src, gain} = voice(buffer, A.musicGain, 0);
    run.src = src;
    run.gain = gain;
    src.loop = true;
    A.musicSend.gain.value = .035;
    let prev = A.ctx.currentTime;
    run.offset = offset;
    run.advance = t => {
      run.offset = (run.offset + (t - prev) * src.playbackRate.value) % buffer.duration;
      prev = t;
    };
    // Smooth changes over several beats. The soundtrack stays close to concert pitch.
    function pace() {
      const t = A.ctx.currentTime;
      run.advance(t);
      const speed = Math.min(1.2, Math.hypot(Player.vel.x, Player.vel.z) / TUNE.maxSpeed);
      const target = .974 + speed * .032 + run.lift;
      src.playbackRate.setTargetAtTime(target, t, 1.2);
      gain.setTargetAtTime(.36 + .13 * speed, t, .32);
    }
    src.start(0, offset);
    pace();
    run.timer = setInterval(pace, 250);
  }

  A.startMusic = function (theme) {
    stop(false);
    wanted = theme;
    if (!A.started || !S.music) return;
    if (S.sfx) preload();
    const level = Game.levelIdx, L = LEVELS[level] || {};
    const boss = L.boss || L.arena || L.kind === 'boss' || theme === 'citadel';
    const key = boss ? 'boss' : themes.includes(theme) ? theme : 'trail';
    const lift = boss ? .016 : /-3\b/.test(L.name) ? .012 : /-2\b/.test(L.name) ? .006 : 0;
    const run = current = {level, key, lift, request: new AbortController()};
    const offset = paused && paused.level === level && paused.key === key ? paused.offset : 0;
    paused = null;
    if (cached && cached.key === key) return play(run, cached.buffer, offset);
    cached = null;
    function fallback() {
      if (current !== run) return;
      // The original sequencer calls this.stopMusic() before scheduling.
      A.musicSend.gain.value = .22;
      synth.startMusic.call(A, theme);
      wanted = theme;
    }
    run.timeout = setTimeout(fallback, 4500);
    load(key, run.request.signal).then(buffer => {
      if (current !== run) return;
      clearTimeout(run.timeout);
      cached = {key, buffer};
      play(run, buffer, offset);
    }).catch(fallback);
  };
  A.apply = function () {
    synth.apply.call(A);
    if (!A.started) return;
    if (S.sfx) preload();
    if (!S.music && (current || A.musicTimer)) stop(true);
    if (S.music && wanted != null && !current && !A.musicTimer && Game.state === 'play')
      A.startMusic(wanted);
  };
})();
