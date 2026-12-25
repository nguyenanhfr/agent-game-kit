// Reusable impact effects, painted entirely by code: soft shockwaves, dust, cracked floor, stone teeth,
// windup tendrils, telegraphs and a trail that follows the real blade. No image files.
import * as T from "three";

const PI = Math.PI;
let seed = 7;
const rand = (a = 0, b = 1) => a + ((seed = (seed * 16807) % 2147483647) / 2147483647) * (b - a);
const NOISE = `float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f*=f*(3.-2.*f);
return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);}
float fbm(vec2 p){return .55*noise(p)+.3*noise(p*2.3+7.)+.15*noise(p*5.1+3.);}
`;

function canvas(size, draw) {
  const c = document.createElement("canvas");
  c.width = c.height = size;
  draw(c.getContext("2d"), size);
  const map = new T.CanvasTexture(c);
  map.colorSpace = T.SRGBColorSpace;
  return map;
}
let puffMap, glowMap, crackMap;
// a lumpy cloud: many soft discs of different weight inside one circle
const puff = () => (puffMap ??= canvas(256, (g, s) => {
  for (let i = 0; i < 90; i++) {
    const a = rand(0, PI * 2), d = Math.sqrt(rand()) * s * 0.28, r = rand(0.07, 0.19) * s;
    const x = s / 2 + Math.cos(a) * d, y = s / 2 + Math.sin(a) * d, v = rand(150, 255) | 0;
    const fill = g.createRadialGradient(x, y, 0, x, y, r);
    fill.addColorStop(0, `rgba(${v},${v},${v},0.2)`);
    fill.addColorStop(1, `rgba(${v},${v},${v},0)`);
    g.fillStyle = fill;
    g.fillRect(x - r, y - r, r * 2, r * 2);
  }
}));
const glow = () => (glowMap ??= canvas(256, (g, s) => {
  const fill = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
  for (const [at, a] of [[0, 1], [0.14, 0.8], [0.4, 0.2], [1, 0]]) fill.addColorStop(at, `rgba(255,255,255,${a})`);
  g.fillStyle = fill;
  g.fillRect(0, 0, s, s);
}));
const cracks = () => (crackMap ??= canvas(1024, (g, s) => {
  g.strokeStyle = "#fff";
  g.lineCap = "round";
  function split(x, y, angle, width, length) {
    for (let k = 0; k < 7 && width > 0.8; k++) {
      angle += rand(-0.55, 0.55);
      const nx = x + Math.cos(angle) * length, ny = y + Math.sin(angle) * length;
      if (Math.hypot(nx - s / 2, ny - s / 2) > s * 0.47) break;
      g.lineWidth = width;
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(nx, ny);
      g.stroke();
      x = nx;
      y = ny;
      width *= 0.76;
      if (rand() < 0.34) split(x, y, angle + (rand() < 0.5 ? -1 : 1) * rand(0.6, 1.2), width * 0.7, length * 0.8);
    }
  }
  for (let i = 0; i < 13; i++) split(s / 2, s / 2, (i / 13) * PI * 2 + rand(-0.2, 0.2), rand(9, 19), rand(52, 84));
}));

export function impactEffects(scene, { height = () => 0, stone = null } = {}) {
  let live = [];
  function add(object, ticks, frame) {
    object.traverse((o) => (o.frustumCulled = false));
    scene.add(object);
    frame(0, 0);
    live.push({ object, ticks, age: 0, frame });
  }
  function drop(item) {
    scene.remove(item.object);
    item.object.traverse((o) => {
      if (!o.isSprite) o.geometry?.dispose();
      o.material?.dispose();
    });
  }
  const floorAt = (p) => height(p.x, p.z);

  // A soft broken ring running over the floor instead of a flat hoop.
  function shock(at, radius, color, ticks, strength = 0.5, from = 0.3, linear = false) {
    const material = new T.ShaderMaterial({
      transparent: true, depthWrite: false, blending: T.AdditiveBlending,
      uniforms: { tint: { value: new T.Color(color) }, fade: { value: 1 }, time: { value: 0 }, seed: { value: rand(0, 50) } },
      vertexShader: "varying vec2 p; void main(){ p=position.xz; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }",
      fragmentShader: `uniform vec3 tint; uniform float fade,time,seed; varying vec2 p;${NOISE}
        void main(){
          float d=length(p); if(d>1.) discard;
          float a=atan(p.y,p.x);
          float n=fbm(vec2(a*7.+seed,d*5.-time*3.));
          float band=smoothstep(.55,.93,d)*(1.-smoothstep(.93,1.,d));
          float lip=smoothstep(.88,.93,d)*(1.-smoothstep(.93,.97,d));
          float v=(band*band*smoothstep(.25,.75,n)*1.5+lip*(.35+n))*fade;
          gl_FragColor=vec4(mix(tint,vec3(1.),lip*.25)*v,v);
        }`,
    });
    const mesh = new T.Mesh(new T.PlaneGeometry(2, 2).rotateX(-PI / 2), material);
    mesh.position.set(at.x, floorAt(at) + 0.07, at.z);
    add(mesh, ticks, (u, t) => {
      mesh.scale.setScalar(from + radius * (linear ? u : 1 - (1 - u) ** 3));
      material.uniforms.fade.value = Math.min(1, strength * 1.7) * (1 - u ** (linear ? 3 : 1)) ** 1.5;
      material.uniforms.time.value = t / 60;
    });
  }
  // Billowing stone dust: thrown out, slowed by the air, lifting and thinning.
  function dust(at, count, { spread = 1.2, speed = 3.4, rise = 0.9, size = 1, ticks = 70, color = 0xa89c90, opacity = 0.62, dir = null } = {}) {
    const group = new T.Group(), bits = [];
    for (let i = 0; i < count; i++) {
      const sprite = new T.Sprite(new T.SpriteMaterial({ map: puff(), color, transparent: true, depthWrite: false }));
      const a = dir === null ? (i / count) * PI * 2 + rand(-0.3, 0.3) : dir + rand(-0.6, 0.6);
      const r = dir === null ? rand(0, spread * 0.4) : rand(0, 0.3), v = speed * rand(0.35, 1);
      bits.push({ sprite, x: at.x + Math.sin(a) * r, z: at.z + Math.cos(a) * r, vx: Math.sin(a) * v, vz: Math.cos(a) * v,
        vy: rise * rand(0.3, 1.3), size: size * rand(0.6, 1.3), turn: rand(-1, 1), angle: rand(0, 6), late: rand(0, 5) });
      group.add(sprite);
    }
    const floor = floorAt(at);
    add(group, ticks, (u, age) => {
      for (const b of bits) {
        const t = Math.max(0, age - b.late) / 60, travel = (1 - Math.exp(-3.4 * t)) / 3.4;
        const grow = b.size * (0.45 + 1.85 * (1 - Math.exp(-4.5 * t)));
        b.sprite.position.set(b.x + b.vx * travel, floor + 0.12 + grow * 0.24 + b.vy * t * (1 - u * 0.4), b.z + b.vz * travel);
        b.sprite.scale.setScalar(grow);
        b.sprite.material.rotation = b.angle + b.turn * t;
        b.sprite.material.opacity = opacity * Math.min(1, t * 14) * (1 - u) ** 1.6;
      }
    });
  }
  // A hot point that blooms and collapses.
  function flare(at, color, size, ticks = 12, y = 0) {
    const sprite = new T.Sprite(new T.SpriteMaterial({ map: glow(), color, transparent: true, depthWrite: false, blending: T.AdditiveBlending }));
    sprite.position.set(at.x, y || floorAt(at) + 0.5, at.z);
    add(sprite, ticks, (u) => {
      sprite.scale.set(size * (0.5 + u), size * (0.5 + u) * (1 - u * 0.55), 1);
      sprite.material.opacity = (1 - u) ** 2;
    });
  }
  // Split flagstones: a dark fracture that stays, with light in it that cools.
  function fracture(at, radius, color, ticks = 130) {
    const group = new T.Group(), turn = rand(0, 6);
    const plane = (tint, blending) => {
      const mesh = new T.Mesh(new T.PlaneGeometry(2, 2).rotateX(-PI / 2),
        new T.MeshBasicMaterial({ map: cracks(), color: tint, transparent: true, depthWrite: false, blending }));
      group.add(mesh);
      return mesh;
    };
    const dark = plane(0x000000, T.NormalBlending), hot = plane(color, T.AdditiveBlending);
    hot.position.y = 0.006;
    group.position.set(at.x, floorAt(at) + 0.022, at.z);
    group.rotation.y = turn;
    add(group, ticks, (u, age) => {
      group.scale.setScalar(radius * (0.55 + 0.45 * Math.min(1, age / 6)));
      dark.material.opacity = 0.85 * (1 - Math.max(0, (u - 0.7) / 0.3));
      hot.material.opacity = Math.max(0, 1 - age / (ticks * 0.45)) ** 1.4;
    });
  }
  // Teeth of broken floor that punch up and sink again.
  function spikes(at, count, reach, tall, ticks = 74) {
    const group = new T.Group(), teeth = [];
    const material = new T.MeshStandardMaterial({ map: stone, color: 0x6e6a76, roughness: 1, flatShading: true });
    for (let i = 0; i < count * 3; i++) {
      // one tall tooth with two broken shards leaning at its foot
      const small = i >= count, h = tall * (small ? rand(0.18, 0.45) : rand(0.55, 1.2)), geometry = new T.ConeGeometry(h * rand(0.2, small ? 0.5 : 0.34), h, 4 + (i % 3), 3);
      const p = geometry.attributes.position;
      for (let k = 0; k < p.count; k++) if (p.getY(k) < h / 2 - 0.01) p.setXYZ(k, p.getX(k) * (1 + 0.5 * Math.sin(k * 7.3 + i)) + 0.07 * h * Math.sin(k * 3.1 + i), p.getY(k) + 0.06 * h * Math.sin(k * 2.7 + i), p.getZ(k) * (1 + 0.5 * Math.cos(k * 5.1 + i)));
      geometry.translate(0, h / 2, 0);
      geometry.computeVertexNormals();
      const tooth = new T.Mesh(geometry, material);
      const a = ((i % count) / count) * PI * 2 + rand(-0.25, 0.25) + (small ? rand(-0.3, 0.3) : 0), r = reach * (small ? rand(0.35, 1.15) : rand(0.6, 1));
      tooth.position.set(at.x + Math.sin(a) * r, 0, at.z + Math.cos(a) * r);
      tooth.rotation.set(Math.cos(a) * rand(0.25, 0.6), rand(0, 6), -Math.sin(a) * rand(0.25, 0.6));
      tooth.castShadow = true;
      teeth.push({ tooth, h, late: rand(0, 4) });
      group.add(tooth);
    }
    const floor = floorAt(at);
    add(group, ticks, (u, age) => {
      for (const s of teeth) {
        const up = Math.max(0, Math.min(1, (age - s.late) / 5));
        const punch = 1 - (1 - up) ** 3 + Math.sin(up * PI) * 0.22;
        const sink = Math.max(0, (u - 0.68) / 0.32);
        s.tooth.visible = up > 0;
        s.tooth.scale.y = Math.max(0.01, punch);
        s.tooth.position.y = floor - 0.05 - sink * s.h;
      }
    });
  }
  // Black smoke ribbons with a spectral rim that coil up him while he gathers.
  function tendrils(at, color, count, ticks) {
    const group = new T.Group(), parts = [];
    const floor = floorAt(at);
    for (let i = 0; i < count; i++) {
      const start = (i / count) * PI * 2 + rand(-0.3, 0.3), turn = rand(2.2, 3.8), r = rand(0.85, 1.5), top = rand(1.9, 3.4);
      const points = [];
      for (let k = 0; k <= 9; k++) {
        const u = k / 9, a = start + u * turn, out = r * (1 - 0.55 * u) + rand(-0.12, 0.12);
        points.push(new T.Vector3(Math.sin(a) * out, 0.1 + u * top + rand(-0.1, 0.1), Math.cos(a) * out));
      }
      const material = new T.ShaderMaterial({
        transparent: true, depthWrite: false,
        uniforms: { tint: { value: new T.Color(color) }, head: { value: 0 }, fade: { value: 1 }, time: { value: 0 } },
        vertexShader: `uniform float time; varying vec2 vUv; varying vec3 vN,vView;
          void main(){ vUv=uv; float thin=sin(uv.x*3.14159);
            vec3 at=position+normal*(thin*.05-.035)+vec3(sin(uv.x*17.+time*9.),0.,cos(uv.x*13.+time*7.))*.05*uv.x;
            vec4 p=modelViewMatrix*vec4(at,1.); vN=normalize(normalMatrix*normal); vView=-p.xyz; gl_Position=projectionMatrix*p; }`,
        fragmentShader: `uniform vec3 tint; uniform float head,fade,time; varying vec2 vUv; varying vec3 vN,vView;${NOISE}
          void main(){
            float body=smoothstep(head,head-.08,vUv.x)*smoothstep(head-.75,head-.25,vUv.x);
            float rim=pow(clamp(1.-abs(dot(normalize(vN),normalize(vView))),0.,1.),1.6);
            float n=fbm(vec2(vUv.x*18.-time*6.,vUv.y*3.));
            float a=body*fade*smoothstep(.15,.7,n+rim*.4);
            gl_FragColor=vec4(mix(vec3(.004,.02,.015),tint*1.7,smoothstep(.45,1.,rim*n*1.7)),a*.92);
          }`,
      });
      const mesh = new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(points), 48, 0.075, 7), material);
      parts.push({ material, late: rand(0, 0.25) });
      group.add(mesh);
    }
    group.position.set(at.x, floor, at.z);
    add(group, ticks, (u, age) => {
      for (const p of parts) {
        p.material.uniforms.head.value = Math.max(0, u - p.late) * 2.1;
        p.material.uniforms.fade.value = 1 - Math.max(0, (u - 0.82) / 0.18);
        p.material.uniforms.time.value = age / 60;
      }
    });
  }
  // Where a blow will land: a thin edge and a front that reaches the rim as it falls.
  function warn(at, yaw, reach, arc, ticks, lane = 0) {
    const material = new T.ShaderMaterial({
      transparent: true, depthWrite: false, blending: T.AdditiveBlending,
      uniforms: { arc: { value: arc }, lane: { value: lane }, fill: { value: 0 }, fade: { value: 1 }, time: { value: 0 } },
      vertexShader: "varying vec3 p; void main(){ p=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }",
      fragmentShader: `uniform float arc,lane,fill,fade,time; varying vec3 p;${NOISE}
        void main(){
          float d,edge,front;
          if(lane>0.){
            d=p.z/lane; float x=abs(p.x)/.9;
            edge=smoothstep(.82,.98,x)*(1.-smoothstep(.98,1.,x));
          } else {
            d=length(p.xz); float a=abs(atan(p.x,p.z));
            if(d>1.||a>arc) discard;
            edge=smoothstep(.95,.985,d)*(1.-smoothstep(.985,1.,d));
            if(arc<3.1) edge+=smoothstep(arc-.05/max(d,.1),arc,a)*.6;
          }
          front=smoothstep(fill-.16,fill,d)*(1.-smoothstep(fill,fill+.015,d));
          float n=fbm(p.xz*(lane>0.?3.:9.)-time*1.6);
          float v=(edge*.75+front*(.25+n*.55)+(1.-step(fill,d))*.05*n)*fade;
          gl_FragColor=vec4(vec3(1.,.2,.07)*v,v);
        }`,
    });
    const geometry = lane ? new T.PlaneGeometry(1.8, lane).rotateX(-PI / 2).translate(0, 0, lane / 2) : new T.PlaneGeometry(2, 2).rotateX(-PI / 2);
    const mesh = new T.Mesh(geometry, material);
    mesh.position.set(at.x, floorAt(at) + 0.05, at.z);
    mesh.rotation.y = yaw;
    if (!lane) mesh.scale.setScalar(reach);
    add(mesh, ticks, (u, age) => {
      material.uniforms.fill.value = u * u * (3 - 2 * u);
      material.uniforms.fade.value = Math.min(1, age / 8);
      material.uniforms.time.value = age / 60;
    });
  }
  function update(n) {
    live = live.filter((item) => {
      item.age += n;
      if (item.age >= item.ticks) {
        drop(item);
        return false;
      }
      item.frame(item.age / item.ticks, item.age);
      return true;
    });
  }
  function clear() {
    live.forEach(drop);
    live = [];
  }
  return { shock, dust, flare, fracture, spikes, tendrils, warn, update, clear };
}

// A smear that follows the blade itself. Samples are keyed by the action's age, so slow
// motion and held frames draw the same arc as real time.
export function bladeTrail(scene) {
  const SPAN = 18, STEPS = 6, MAX = 720;
  // inner and outer edge as fractions from grip to tip, then the look of each layer
  const layers = [
    { from: 0.12, to: 1.16, color: 0x14d86c, hot: 0xb8ffc8, power: 1.5, life: 1 },
    { from: 1.24, to: 1.31, color: 0xff8a2a, hot: 0xffe0a0, power: 1.5, life: 0.75 },
  ].map((o) => {
    const geometry = new T.BufferGeometry();
    for (const [name, size] of [["position", 3], ["uv", 2], ["force", 1]])
      geometry.setAttribute(name, new T.BufferAttribute(new Float32Array(MAX * 2 * size), size));
    const index = [];
    for (let i = 0; i < MAX - 1; i++) index.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    geometry.setIndex(index);
    const material = new T.ShaderMaterial({
      transparent: true, depthWrite: false, side: T.DoubleSide, blending: T.AdditiveBlending,
      uniforms: { tint: { value: new T.Color(o.color) }, hot: { value: new T.Color(o.hot) }, power: { value: o.power } },
      vertexShader: "attribute float force; varying vec2 vUv; varying float vForce; void main(){ vUv=uv; vForce=force; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }",
      fragmentShader: `uniform vec3 tint,hot; uniform float power; varying vec2 vUv; varying float vForce;${NOISE}
        void main(){
          float age=clamp(vUv.x,0.,1.), across=clamp(vUv.y,0.,1.);
          float streak=fbm(vec2(age*5.,across*11.));
          float lip=smoothstep(.8,.97,across)*(1.-smoothstep(.97,1.,across));
          float body=pow(across,1.4)*smoothstep(.3,.68,streak+across*.18);
          float a=(body*.9+lip*.7)*pow(1.-age,1.2)*vForce;
          vec3 c=mix(tint,hot,lip*(1.-age));
          gl_FragColor=vec4(c*a*power,a);
        }`,
    });
    const mesh = new T.Mesh(geometry, material);
    mesh.frustumCulled = false;
    mesh.visible = false;
    scene.add(mesh);
    return { ...o, mesh, geometry };
  });
  let samples = [], act = -1;
  const catmull = (a, b, c, d, t, out) => out.set(0, 0, 0)
    .addScaledVector(a, -0.5 * t * t * t + t * t - 0.5 * t)
    .addScaledVector(b, 1.5 * t * t * t - 2.5 * t * t + 1)
    .addScaledVector(c, -1.5 * t * t * t + 2 * t * t + 0.5 * t)
    .addScaledVector(d, 0.5 * t * t * t - 0.5 * t * t);
  const grip = new T.Vector3(), tip = new T.Vector3(), v = new T.Vector3();
  function hide() {
    samples = [];
    for (const l of layers) l.mesh.visible = false;
  }
  function update(a, hand, contact, on) {
    if (!on) return hide();
    if (a.act !== act || (samples.length && a.age < samples.at(-1).age - 0.5)) hide();
    act = a.act;
    const last = samples.at(-1);
    if (!last || a.age > last.age + 0.12) {
      const sample = { age: a.age, grip: scene.worldToLocal(hand.getWorldPosition(new T.Vector3())), tip: scene.worldToLocal(contact.getWorldPosition(new T.Vector3())), force: 0 };
      if (last) {
        const speed = sample.tip.distanceTo(last.tip) / (sample.age - last.age);
        sample.force = Math.max(0, Math.min(1, (speed - 0.07) / 0.2));
      }
      samples.push(sample);
      while (samples.length > 2 && samples[1].age < a.age - SPAN) samples.shift();
    }
    if (samples.length < 2) return;
    const now = samples.at(-1).age;
    for (const layer of layers) {
      const { position, uv, force } = layer.geometry.attributes;
      let n = 0;
      for (let i = samples.length - 2; i >= 0 && n < MAX; i--) {
        const p0 = samples[Math.max(0, i - 1)], p1 = samples[i], p2 = samples[i + 1], p3 = samples[Math.min(samples.length - 1, i + 2)];
        const parts = Math.max(1, Math.ceil((p2.age - p1.age) * STEPS));
        for (let k = i === samples.length - 2 ? parts : parts - 1; k >= 0 && n < MAX; k--) {
          const f = k / parts, age = (now - (p1.age + (p2.age - p1.age) * f)) / (SPAN * layer.life);
          catmull(p0.grip, p1.grip, p2.grip, p3.grip, f, grip);
          catmull(p0.tip, p1.tip, p2.tip, p3.tip, f, tip);
          const strength = p1.force + (p2.force - p1.force) * f;
          for (const [edge, at] of [[0, layer.from], [1, layer.to]]) {
            v.copy(grip).lerp(tip, at);
            position.setXYZ(n * 2 + edge, v.x, v.y, v.z);
            uv.setXY(n * 2 + edge, Math.min(1, age), edge);
            force.setX(n * 2 + edge, strength);
          }
          n++;
        }
      }
      position.needsUpdate = uv.needsUpdate = force.needsUpdate = true;
      layer.geometry.setDrawRange(0, Math.max(0, n - 1) * 6);
      layer.mesh.visible = n > 1;
    }
  }
  function dispose() {
    for (const l of layers) {
      scene.remove(l.mesh);
      l.geometry.dispose();
      l.mesh.material.dispose();
    }
  }
  return { update, dispose };
}
