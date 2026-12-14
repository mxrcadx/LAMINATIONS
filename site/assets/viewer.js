// Laminations: assembly animation viewer and timeline.
//
// A project page has one .timeline. It drives either
//   .stage[data-glb]   a glTF model (animation.glb) shown with three.js, orbit + zoom, or
//   video.stage-video  an exported video.
// Beat markers come from data-beats (animation-beats.json). Accepted shapes:
//   [{"time": 1.2, "label": "Explode"}, ...]                 seconds
//   {"fps": 24, "markers": [{"frame": 30, "name": "Explode"}]} frames
//   {"beats": [...]} with either of the above inside
// three.js loads from a CDN only when a model is on the page.

const THREE_URL = "https://esm.sh/three@0.170.0";
const ADDONS = "https://esm.sh/three@0.170.0/examples/jsm";

const fmt = (t) => `${t.toFixed(1)} s`;

async function loadBeats(url) {
  if (!url) return [];
  try {
    let data = await (await fetch(url)).json();
    const fps = data.fps || data.frame_rate || 24;
    let list = Array.isArray(data) ? data : data.markers || data.beats || [];
    if (!Array.isArray(list) && list.markers) list = list.markers;
    return list.map((b) => ({
      t: b.time ?? b.t ?? b.seconds ?? (b.frame != null ? b.frame / (b.fps || fps) : 0),
      label: b.label ?? b.name ?? "",
    })).filter((b) => Number.isFinite(b.t)).sort((a, b) => a.t - b.t);
  } catch (e) {
    console.warn("beats", e);
    return [];
  }
}

// ---------------------------------------------------------------- timeline

function timeline(el, player, beats) {
  const btn = el.querySelector(".tl-play");
  const range = el.querySelector("input[type=range]");
  const marks = el.querySelector(".tl-marks");
  const time = el.querySelector(".tl-time");
  const dur = player.duration || 1;
  btn.disabled = range.disabled = false;
  el.classList.remove("off");

  marks.innerHTML = "";
  for (const b of beats) {
    const m = document.createElement("button");
    m.type = "button";
    m.className = "tl-mark";
    m.style.left = `${(100 * b.t) / dur}%`;
    m.title = `${b.label} · ${fmt(b.t)}`;
    m.innerHTML = `<span>${b.label}</span>`;
    m.addEventListener("click", () => { player.pause(); player.seek(b.t); sync(); });
    marks.appendChild(m);
  }

  function sync() {
    const t = player.time;
    range.value = String(Math.round((1000 * t) / dur));
    time.textContent = fmt(t);
    btn.textContent = player.playing ? "Pause" : "Play";
    btn.setAttribute("aria-label", btn.textContent);
    marks.querySelectorAll(".tl-mark").forEach((m, i) => m.classList.toggle("past", beats[i].t <= t + 1e-3));
  }
  btn.addEventListener("click", () => { player.playing ? player.pause() : player.play(); sync(); });
  range.addEventListener("input", () => { player.pause(); player.seek((range.value / 1000) * dur); sync(); });
  player.onTick = sync;
  sync();
}

// ---------------------------------------------------------------- video

function videoPlayer(v) {
  const p = {
    get duration() { return v.duration || 0; },
    get time() { return v.currentTime; },
    get playing() { return !v.paused; },
    play() { v.play(); }, pause() { v.pause(); },
    seek(t) { v.currentTime = t; },
    onTick: null,
  };
  v.addEventListener("timeupdate", () => p.onTick && p.onTick());
  return p;
}

// ---------------------------------------------------------------- 3D model

async function modelPlayer(stage) {
  const THREE = await import(THREE_URL);
  const { GLTFLoader } = await import(`${ADDONS}/loaders/GLTFLoader.js`);
  const { OrbitControls } = await import(`${ADDONS}/controls/OrbitControls.js`);

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;
  stage.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0xd9d9d9, 1.6));
  const sun = new THREE.DirectionalLight(0xffffff, 2.2);
  sun.position.set(4, 8, 6);
  scene.add(sun);

  const camera = new THREE.PerspectiveCamera(30, 1, 0.01, 1000);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.screenSpacePanning = true;

  const gltf = await new GLTFLoader().loadAsync(stage.dataset.glb);
  const root = gltf.scene;
  scene.add(root);

  const mixer = new THREE.AnimationMixer(root);
  let duration = 0;
  for (const clip of gltf.animations) {
    const a = mixer.clipAction(clip);
    a.play();
    duration = Math.max(duration, clip.duration);
  }

  // Frame the model across the whole animation (assembled and exploded), seen from an isometric angle.
  const box = new THREE.Box3();
  const samples = duration ? 9 : 1;
  for (let i = 0; i < samples; i++) {
    mixer.setTime((duration * i) / Math.max(1, samples - 1));
    root.updateMatrixWorld(true);
    box.expandByObject(root);
  }
  mixer.setTime(0);
  const size = box.getSize(new THREE.Vector3()).length() || 1;
  const center = box.getCenter(new THREE.Vector3());
  const dir = new THREE.Vector3(1, 0.8, 1).normalize();
  controls.target.copy(center);
  camera.near = size / 100; camera.far = size * 100;
  controls.minDistance = size * 0.2; controls.maxDistance = size * 5;
  let framed = false;

  // Fit the whole bounding sphere (assembled to fully exploded) in the narrower of the two view angles.
  function fit() {
    const v = THREE.MathUtils.degToRad(camera.fov) / 2;
    const hz = Math.atan(Math.tan(v) * camera.aspect);
    const dist = (size / 2) / Math.sin(Math.min(v, hz)) * 1.05;
    camera.position.copy(center).addScaledVector(dir, dist);
  }

  function resize() {
    const w = stage.clientWidth, h = stage.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    if (!framed) fit();
  }
  controls.addEventListener("start", () => { framed = true; });
  new ResizeObserver(resize).observe(stage);
  resize();

  let t = 0, playing = false, visible = true, last = performance.now();
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; }).observe(stage);

  const player = {
    duration,
    get time() { return t; },
    get playing() { return playing; },
    play() { playing = true; last = performance.now(); },
    pause() { playing = false; },
    seek(x) { t = Math.min(Math.max(0, x), duration); mixer.setTime(t); },
    onTick: null,
  };

  renderer.setAnimationLoop((now) => {
    if (!visible) { last = now; return; }
    if (playing && duration) {
      t = (t + (now - last) / 1000) % duration;
      mixer.setTime(t);
      player.onTick && player.onTick();
    }
    last = now;
    controls.update();
    renderer.render(scene, camera);
  });
  stage.classList.add("ready");
  return player;
}

// ---------------------------------------------------------------- start

for (const tl of document.querySelectorAll(".timeline")) {
  const page = tl.closest(".project") || document;
  const stage = page.querySelector(".stage[data-glb]");
  const video = page.querySelector("video.stage-video");
  const src = stage || video;
  if (!src) continue;
  const beatsUrl = src.dataset.beats;
  (async () => {
    try {
      const player = stage ? await modelPlayer(stage) : videoPlayer(video);
      if (video && !video.duration) await new Promise((r) => video.addEventListener("loadedmetadata", r, { once: true }));
      timeline(tl, player, await loadBeats(beatsUrl));
      player.play();
    } catch (e) {
      console.error(e);
      if (stage) stage.classList.add("failed");
    }
  })();
}
