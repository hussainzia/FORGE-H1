import * as T from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

export function twin(canvas, data) {
  const renderer = new T.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: true,
    preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.7));
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.18;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  const scene = new T.Scene(),
    cam = new T.PerspectiveCamera(34, 1, 0.008, 24);
  const pmrem = new T.PMREMGenerator(renderer),
    room = new RoomEnvironment();
  scene.environment = pmrem.fromScene(room, 0.04, 0.1, 100, {
    size: 64,
  }).texture;
  scene.environmentIntensity = 0.64;
  room.dispose();
  pmrem.dispose();
  const orbit = new OrbitControls(cam, canvas);
  orbit.minDistance = 0.13;
  orbit.maxDistance = 4;
  orbit.maxPolarAngle = Math.PI * 0.8;
  orbit.enablePan = true;
  const V = (...p) => new T.Vector3(...p);
  const base = (color, metalness = 0.25, roughness = 0.32) =>
    new T.MeshStandardMaterial({ color, metalness, roughness });
  const flat = (color) => new T.MeshBasicMaterial({ color, toneMapped: false });
  const shell = base(0xced6dc, 0.34, 0.26),
    trim = base(0x8694a0, 0.74, 0.29),
    al = base(0x99a9b7, 0.9, 0.22),
    graph = base(0x283039, 0.66),
    rubber = base(0x101419, 0.12, 0.56),
    black = base(0x090e14, 0.55, 0.18),
    orange = base(0xff5211, 0.26, 0.33),
    gold = base(0xf1a535, 0.63),
    eye = flat(0x57fff4),
    led = flat(0xd7ffff),
    under = base(0x38434d, 0.65, 0.46);
  function add(g, object, p = [0, 0, 0]) {
    object.position.set(...p);
    g.add(object);
    return object;
  }
  const group = (g, p) => add(g, new T.Group(), p);
  const rig = { world: scene };
  for (const j of data.rig) rig[j.name] = group(rig[j.parent], j.p);
  const cache = new Map();
  function geo(tag, fn) {
    if (!cache.has(tag)) cache.set(tag, fn());
    return cache.get(tag);
  }
  function mesh(g, mat, shape, p) {
    const o = add(g, new T.Mesh(shape, mat), p);
    o.castShadow = true;
    o.receiveShadow = true;
    return o;
  }
  // Generate bevels on a unit cube, then shift each corner to true metric dimensions.
  function housing(w, h, d, r) {
    r = Math.min(r, 0.495 * Math.min(w, h, d));
    const geometry = new RoundedBoxGeometry(1, 1, 1, r > 0.01 ? 4 : 2, 0.1);
    const pos = geometry.attributes.position,
      norm = geometry.attributes.normal;
    for (let i = 0; i < pos.count; i++)
      pos.setXYZ(
        i,
        Math.sign(pos.getX(i)) * (w * 0.5 - r) + norm.getX(i) * r,
        Math.sign(pos.getY(i)) * (h * 0.5 - r) + norm.getY(i) * r,
        Math.sign(pos.getZ(i)) * (d * 0.5 - r) + norm.getZ(i) * r,
      );
    return geometry;
  }
  const box = (g, m, p, w, h, d, r = 0.003) =>
    mesh(
      g,
      m,
      geo([w, h, d, r].join(), () =>
        r ? housing(w, h, d, r) : new T.BoxGeometry(w, h, d),
      ),
      p,
    );
  function disc(g, m, p, r, h, axis = "y", r2 = r, n = 40) {
    const a = mesh(
      g,
      m,
      geo([r, r2, h, n, "c"].join(), () => new T.CylinderGeometry(r, r2, h, n)),
      p,
    );
    if (axis === "x") a.rotation.z = -Math.PI / 2;
    if (axis === "z") a.rotation.x = Math.PI / 2;
    return a;
  }
  const ball = (g, m, p, r) =>
    mesh(
      g,
      m,
      geo("s" + r, () => new T.SphereGeometry(r, 32, 20)),
      p,
    );
  function cable(g, m, p, r) {
    return mesh(
      g,
      m,
      new T.TubeGeometry(
        new T.CatmullRomCurve3(p.map((t) => V(...t))),
        30,
        r,
        8,
      ),
      [0, 0, 0],
    );
  }
  function label(g, p, txt, w, h, col = "#20262b") {
    const c = document.createElement("canvas");
    c.width = 512;
    c.height = 128;
    const x = c.getContext("2d");
    x.fillStyle = col;
    x.font = "900 92px Arial";
    x.textAlign = "center";
    x.textBaseline = "middle";
    x.fillText(txt, 256, 70, 491);
    const tex = new T.CanvasTexture(c);
    tex.colorSpace = T.SRGBColorSpace;
    return add(
      g,
      new T.Mesh(
        new T.PlaneGeometry(w, h),
        new T.MeshBasicMaterial({
          map: tex,
          transparent: true,
          depthWrite: false,
        }),
      ),
      p,
    );
  }
  function bearing(g, p, r, axis, sign) {
    const hub = group(g, p);
    if (axis === "x") hub.rotation.y = (sign * Math.PI) / 2;
    for (const [rr, z, m] of [
      [1, 0, rubber],
      [0.91, 0.06, al],
      [0.83, 0.11, graph],
      [0.66, 0.13, black],
      [0.59, 0.15, trim],
      [0.51, 0.18, graph],
      [0.32, 0.2, black],
      [0.22, 0.23, al],
    ]) {
      disc(hub, m, [0, 0, z * r], rr * r, 0.075 * r, "z");
    }
    for (let i = 0; i < 6; i++)
      disc(
        hub,
        al,
        [
          0.745 * r * Math.cos((i * Math.PI) / 3),
          0.745 * r * Math.sin((i * Math.PI) / 3),
          0.18 * r,
        ],
        r * 0.055,
        r * 0.06,
        "z",
        r * 0.055,
        6,
      );
  }
  const { spine: b, head } = rig;
  box(scene, graph, [0, 0.36, 0], 0.28, 0.69, 0.245, 0.036);
  for (let i = 0; i < 7; i++)
    disc(b, i % 2 ? rubber : graph, [0, i * 0.034, 0], 0.117, 0.035);
  box(b, rubber, [0, 0.388, 0], 0.29, 0.405, 0.205, 0.072);
  box(b, under, [0, 0.555, 0], 0.45, 0.155, 0.17, 0.047);
  box(b, graph, [0, 0.587, 0], 0.398, 0.127, 0.226, 0.048);
  for (let i = 0; i < 3; i++)
    box(
      b,
      i === 2 ? shell : trim,
      [0, 0.254 + i * 0.051, 0.055],
      0.214 + i * 0.025,
      0.046,
      0.13,
      0.019,
    );
  box(b, shell, [0, 0.44, 0.033], 0.312, 0.189, 0.22, 0.046);
  box(b, shell, [0, 0.524, 0.053], 0.373, 0.18, 0.204, 0.042);
  box(b, graph, [0, 0.597, 0.128], 0.19, 0.028, 0.054, 0.012);
  box(b, orange, [0, 0.598, 0.156], 0.082, 0.006, 0.003);
  box(b, black, [0, 0.434, 0.137], 0.194, 0.095, 0.032, 0.014);
  for (let i = 0; i < 11; i++)
    box(
      b,
      under,
      [-0.075 + i * 0.015, 0.431, 0.153],
      0.006,
      0.06,
      0.004,
      0.001,
    ).rotation.z = -0.24;
  label(b, [0, 0.539, 0.156], "FORGE", 0.125, 0.035);
  for (let i = 0; i < 5; i++)
    disc(
      b,
      i === 2 ? orange : i % 2 ? al : graph,
      [0, 0.644 + i * 0.026, 0],
      i === 2 ? 0.077 : 0.07,
      0.025,
    );
  for (const s of [-1, 1]) {
    box(b, graph, [s * 0.128, 0.525, 0.148], 0.039, 0.05, 0.019, 0.008);
    for (let i = 0; i < 3; i++)
      box(b, trim, [s * 0.128, 0.512 + i * 0.012, 0.159], 0.026, 0.004, 0.002);
    box(
      b,
      orange,
      [s * 0.185, 0.53, 0.093],
      0.025,
      0.114,
      0.072,
      0.012,
    ).rotation.z = -s * 0.19;
    cable(
      b,
      graph,
      [
        [0.09 * s, 0.63, 0],
        [s * 0.182, 0.65, -0.05],
        [s * 0.25, 0.601, -0.045],
      ],
      0.017,
    );
    cable(
      b,
      rubber,
      [
        [s * 0.067, 0.215, 0.035],
        [s * 0.127, 0.255, 0.035],
        [s * 0.157, 0.439, 0.04],
      ],
      0.015,
    );
  }
  // Binocular head, carbon visor and a raised brow.
  box(head, graph, [0, 0.096, 0], 0.233, 0.192, 0.193, 0.068);
  box(head, shell, [0, 0.119, -0.007], 0.248, 0.176, 0.202, 0.062);
  box(head, shell, [0, 0.052, 0.036], 0.183, 0.1, 0.172, 0.036);
  box(head, graph, [0, 0.042, 0.114], 0.091, 0.046, 0.024, 0.012);
  for (let i = -2; i <= 2; i++)
    box(head, rubber, [i * 0.014, 0.039, 0.126], 0.006, 0.02, 0.002);
  box(head, black, [0, 0.111, 0.077], 0.245, 0.116, 0.12, 0.046);
  box(head, graph, [0, 0.111, 0.134], 0.158, 0.063, 0.015, 0.007);
  box(head, black, [0, 0.111, 0.142], 0.148, 0.053, 0.005, 0.003);
  for (let i = 0; i < 3; i++)
    box(head, graph, [(i - 1) * 0.018, 0.207, 0], 0.009, 0.002, 0.063, 0.001);
  for (const s of [-1, 1]) {
    disc(head, graph, [s * 0.12, 0.108, 0], 0.065, 0.026, "x");
    disc(head, shell, [s * 0.138, 0.108, 0], 0.057, 0.017, "x");
    disc(head, orange, [s * 0.148, 0.108, 0], 0.036, 0.005, "x");
    disc(head, graph, [s * 0.152, 0.108, 0], 0.027, 0.007, "x");
    disc(head, al, [s * 0.156, 0.108, 0], 0.015, 0.003, "x");
    for (const [z, r, m] of [
      [0.144, 0.023, al],
      [0.147, 0.021, graph],
      [0.15, 0.017, eye],
      [0.152, 0.014, black],
      [0.154, 0.008, eye],
      [0.156, 0.004, led],
    ])
      disc(head, m, [s * 0.042, 0.111, z], r, 0.004, "z");
    box(head, eye, [s * 0.09, 0.113, 0.132], 0.018, 0.005, 0.006);
    box(head, graph, [s * 0.1, 0.17, 0.081], 0.026, 0.012, 0.025, 0.005);
  }
  for (const [s, k] of [
    [-1, "R"],
    [1, "L"],
  ]) {
    const arm = rig[k + "Arm"],
      elbow = rig[k + "Elbow"],
      palm = rig[k + "Palm"];
    const a = group(b, [s * 0.25, 0.57, 0]);
    ball(a, graph, [0, 0, 0], 0.095);
    box(a, shell, [s * 0.014, 0.028, 0], 0.183, 0.155, 0.217, 0.055);
    bearing(a, [s * 0.106, 0.02, 0], 0.068, "x", s);
    box(a, orange, [s * 0.009, 0.025, 0.107], 0.106, 0.018, 0.009);
    label(a, [s * 0.009, 0.059, 0.109], k === "R" ? "H1" : "31", 0.065, 0.029);
    disc(arm, rubber, [0, -0.155, 0], 0.057, 0.28);
    disc(arm, trim, [0, -0.126, 0], 0.071, 0.052);
    disc(arm, shell, [0, -0.193, 0], 0.072, 0.112, "y", 0.06);
    for (let i = 0; i < 3; i++)
      disc(
        arm,
        i === 1 ? orange : graph,
        [0, -0.24 - i * 0.011, 0],
        0.061,
        0.009,
      );
    ball(elbow, graph, [0, 0, 0], 0.069);
    bearing(elbow, [s * 0.06, 0, 0], 0.054, "x", s);
    disc(elbow, graph, [0, -0.183, 0], 0.049, 0.234);
    disc(elbow, al, [0, -0.077, 0], 0.061, 0.014);
    disc(elbow, shell, [0, -0.149, 0], 0.065, 0.118, "y", 0.052);
    for (let i = 0; i < 3; i++)
      box(
        elbow,
        rubber,
        [s * 0.055, -0.125 - i * 0.014, 0.025],
        0.006,
        0.006,
        0.032,
      );
    box(
      elbow,
      graph,
      [0, -0.16, 0.054],
      0.055,
      0.104,
      0.012,
      0.005,
    ).rotation.x = 0.1;
    box(elbow, orange, [0, -0.162, 0.061], 0.012, 0.068, 0.003);
    for (const [y, r, h, m] of [
      [0.215, 0.052, 0.022, graph],
      [0.231, 0.048, 0.01, orange],
      [0.251, 0.047, 0.025, trim],
      [0.273, 0.044, 0.014, rubber],
    ])
      disc(elbow, m, [0, -y, 0], r, h);
    ball(palm, black, [0, 0, 0], 0.046);
    box(palm, graph, [-s * 0.019, 0, 0], 0.074, 0.102, 0.095, 0.018);
    box(palm, shell, [-s * 0.013, 0.005, 0.046], 0.066, 0.077, 0.021, 0.009);
    bearing(palm, [-s * 0.012, 0.005, 0.057], 0.024, "z", 1);
    for (let j = 0; j < 3; j++) {
      const up = j === 2 ? -1 : 1;
      const f = rig[k + j + "Base"],
        t = rig[k + j + "Tip"];
      for (const l of [f, t]) {
        const len = l === t ? 0.036 : 0.04;
        box(l, graph, [-s * len * 0.5, 0, 0], len + 0.005, 0.016, 0.016, 0.004);
        box(
          l,
          trim,
          [-s * len * 0.5, 0.008 * up, 0],
          len - 0.008,
          0.004,
          0.013,
          0.001,
        );
        disc(l, rubber, [0, 0, 0], 0.011, 0.019, "z");
        disc(l, al, [0, 0, 0.01], 0.006, 0.002, "z", 0.006, 6);
      }
      box(t, rubber, [-s * 0.021, -up * 0.008, 0], 0.028, 0.005, 0.015, 0.002);
    }
    // Housing grip between the opposed pads. Insertion axis is world X.
    const end = group(palm, [-s * 0.112, 0, 0]);
    box(end, k === "R" ? orange : under, [0, 0, 0], 0.044, 0.039, 0.055, 0.004);
    for (let i = -2; i <= 2; i++)
      box(end, graph, [i * 0.007, 0, 0.028], 0.003, 0.032, 0.002, 0.0005);
    if (k === "R") {
      box(end, rubber, [0.03, 0, 0], 0.022, 0.027, 0.04);
      for (let j = 0; j < 4; j++)
        disc(end, gold, [0.041, 0, (j - 1.5) * 0.009], 0.002, 0.012, "x");
      box(end, orange, [0.022, 0.022, 0], 0.042, 0.004, 0.011);
      box(end, orange, [0.04, 0.019, 0], 0.006, 0.006, 0.01);
    } else {
      box(end, orange, [0, 0, 0.029], 0.018, 0.014, 0.002);
      box(end, black, [-0.023, 0, 0], 0.003, 0.03, 0.044);
      box(end, trim, [-0.015, 0.022, 0], 0.013, 0.006, 0.017);
    }
    for (let j = 0; j < 4; j++) {
      const z = (j - 1.5) * 0.009;
      cable(
        end,
        [rubber, orange, under, base(0x246797)][j],
        [
          [s * 0.022, 0, z],
          [s * 0.048, 0, z],
          [s * 0.059, -0.05, z + 0.05],
          [s * 0.097, -0.09, z + 0.068],
          [s * 0.16, -0.076, z + 0.016],
          [s * 0.19, -0.039, z - 0.025],
        ],
        0.0038,
      );
    }
  }
  // Tooling plate and fixture, in the same world frame as the arms.
  const table = group(scene, [0, 0.777, 0.41]);
  box(table, graph, [0, -0.052, 0], 1.46, 0.095, 0.68, 0.022);
  box(table, under, [0, -0.006, 0], 1.45, 0.016, 0.673, 0.006);
  const deck = document.createElement("canvas");
  deck.width = deck.height = 128;
  const dx = deck.getContext("2d");
  dx.fillStyle = "#45505c";
  dx.fillRect(0, 0, 128, 128);
  for (const [r, col] of [
    [12, "#687482"],
    [10, "#252f37"],
    [7, "#10161d"],
  ]) {
    dx.beginPath();
    dx.arc(64, 64, r, 0, Math.PI * 2);
    dx.fillStyle = col;
    dx.fill();
  }
  const tex = new T.CanvasTexture(deck);
  tex.wrapS = tex.wrapT = T.RepeatWrapping;
  tex.repeat.set(24, 11);
  tex.colorSpace = T.SRGBColorSpace;
  const plane = mesh(
    table,
    new T.MeshStandardMaterial({ map: tex, metalness: 0.6, roughness: 0.48 }),
    new T.PlaneGeometry(1.44, 0.66),
    [0, 0.0022, 0],
  );
  plane.rotation.x = -Math.PI / 2;
  plane.castShadow = false;
  for (const s of [-1, 1]) {
    box(table, al, [s * 0.636, 0.02, 0], 0.045, 0.042, 0.632);
    for (let i = -3; i <= 3; i++)
      disc(
        table,
        black,
        [s * 0.636, 0.041, i * 0.086],
        0.008,
        0.004,
        "y",
        0.008,
        6,
      );
    box(table, rubber, [s * 0.49, 0.007, 0.06], 0.18, 0.011, 0.366);
    box(table, graph, [s * 0.49, 0.013, 0.06], 0.17, 0.008, 0.357);
    for (let i = -1; i < 2; i++) {
      box(table, black, [s * 0.49, 0.02, 0.06 + i * 0.106], 0.118, 0.01, 0.075);
      box(
        table,
        i === 0 ? orange : under,
        [s * 0.49, 0.037, 0.06 + i * 0.106],
        0.054,
        0.027,
        0.042,
      );
      for (let k = 0; k < 4; k++)
        box(
          table,
          al,
          [s * 0.49 + (k - 1.5) * 0.01, 0.037, 0.088 + i * 0.106],
          0.003,
          0.005,
          0.014,
        );
    }
    box(table, orange, [s * 0.5, -0.045, 0.34], 0.405, 0.011, 0.003);
  }
  box(table, black, [0, 0.009, 0], 0.612, 0.012, 0.342);
  box(table, graph, [0, 0.017, 0], 0.586, 0.013, 0.32);
  for (let s of [-1, 1])
    for (let a of [-1, 1]) {
      box(table, orange, [s * 0.246, 0.025, a * 0.136], 0.052, 0.002, 0.005);
      box(table, orange, [s * 0.27, 0.025, a * 0.113], 0.005, 0.002, 0.05);
    }
  for (let i = 0; i < 41; i++)
    box(
      table,
      trim,
      [(i - 20) * 0.01, 0.024, 0.123],
      0.001,
      0.001,
      i % 5 ? 0.006 : 0.016,
      0,
    );
  const blue = new T.DirectionalLight(0xbedbff, 2.1);
  add(scene, blue, [1.5, 3, -2.5]);
  const key = add(
    scene,
    new T.DirectionalLight(0xfff5e8, 2.25),
    [-2, 3.6, 3.5],
  );
  add(scene, key.target, [0, 1, 0.18]);
  key.castShadow = true;
  Object.assign(key.shadow.camera, {
    left: -1,
    right: 1,
    top: 1,
    bottom: -1,
    near: 0.1,
    far: 8,
  });
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.bias = -0.00035;
  key.shadow.normalBias = 0.0015;
  add(scene, new T.HemisphereLight(0xbcdfff, 0x393f51, 0.54));
  let dirty = true,
    view = "cell",
    last;
  function aim(choice) {
    view = choice;
    const [from, at] = {
      cell: [
        [0.76, 1.54, 1.99],
        [0, 1.17, 0.15],
      ],
      front: [
        [0, 1.21, 2.12],
        [0, 1.17, 0.14],
      ],
      tool: [
        [0.025, 1.16, 0.795],
        [-0.06, 1.032, 0.42],
      ],
      top: [
        [0, 2.9, 0.52],
        [0, 1, 0.28],
      ],
    }[choice];
    orbit.target.set(...at);
    cam.position.copy(orbit.target).add(
      V(...from)
        .sub(orbit.target)
        .multiplyScalar(Math.max(1, 1.08 / cam.aspect)),
    );
    orbit.update();
    dirty = true;
  }
  orbit.addEventListener("change", () => {
    dirty = true;
  });
  const fit = () => {
    const w = canvas.clientWidth,
      h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    cam.aspect = w / h;
    cam.updateProjectionMatrix();
    aim(view);
  };
  new ResizeObserver(fit).observe(canvas);
  fit();
  const axes = { x: V(1, 0, 0), y: V(0, 1, 0), z: V(0, 0, 1) };
  const channels = data.rig.map((b) => [
    rig[b.name],
    b.joints.map((key) => [axes[key.slice(-1)], data.joints.indexOf(key)]),
  ]);
  return {
    aim,
    draw(frame) {
      if (last !== frame) {
        for (const [body, keys] of channels) {
          body.quaternion.identity();
          for (const [axis, i] of keys) body.rotateOnAxis(axis, frame[9][i]);
        }
        last = frame;
        dirty = true;
      }
      if (dirty) {
        renderer.render(scene, cam);
        dirty = false;
      }
    },
  };
}
