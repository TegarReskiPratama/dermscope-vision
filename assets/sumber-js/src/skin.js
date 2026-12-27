// DermScope Vision · adegan kulit prosedural (Three.js). Seluruh geometri dibuat di sini, tanpa model pihak lain.
import {
  AdditiveBlending, BackSide, BufferAttribute, BufferGeometry, CatmullRomCurve3, Color, CylinderGeometry,
  DoubleSide, FrontSide, Group, IcosahedronGeometry, InstancedMesh, MathUtils, Matrix4, Mesh, NormalBlending,
  PerspectiveCamera, PlaneGeometry, Points, Quaternion, RingGeometry, Scene, ShaderMaterial, TorusGeometry,
  TubeGeometry, Vector2, Vector3, WebGLRenderer,
} from "three";

const R = 1.92;
const P = {
  navy: "#08162B", blue: "#2156CE", cyan: "#55DCEE", lav: "#B6A7FF", pink: "#FF9EC7", orange: "#FF985A", white: "#F3F7FF",
};
const c3 = (h) => new Color(h);

// acak tetap supaya bentuk selalu sama
function mulberry(seed) {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const NOISE = /* glsl */ `
float hash(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
vec2 hash2(vec2 p){ return vec2(hash(p),hash(p+17.17)); }
float noise(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*noise(p); p=p*2.03+vec2(7.1,3.7); a*=.5; } return s; }
vec2 voro(vec2 x){ vec2 n=floor(x),f=fract(x); float d1=8.,d2=8.;
  for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){ vec2 g=vec2(i,j); vec2 o=hash2(n+g)*.82+.09; float d=length(g+o-f);
    if(d<d1){d2=d1;d1=d;}else if(d<d2)d2=d; } return vec2(d1,d2-d1); }
`;

// permukaan atas dan bawah tiap lapisan
const wave = (x, z, a, f, s) => a * (Math.sin(x * f + s) * Math.cos(z * f * 0.9 - s * 1.7) + 0.5 * Math.sin((x + z) * f * 1.7 + s * 2.3));
const lesion = (x, z) => Math.exp(-(((x - 0.42) ** 2 + (z - 0.34) ** 2) / 0.16));
const H = {
  skin: (x, z) => 1.0 + wave(x, z, 0.03, 1.8, 0.4) + 0.085 * lesion(x, z),
  junction: (x, z) => 0.6 + 0.062 * Math.sin(x * 7.1 + 0.6) * Math.cos(z * 6.3 + 1.1) + 0.03 * Math.sin((x - z) * 9.0) - 0.05 * lesion(x, z),
  deep: (x, z) => -0.62 + wave(x, z, 0.055, 2.1, 1.3),
  base: () => -1.36,
};

function slab(top, bottom, seg = 128, rings = 26) {
  const pos = [], nor = [], uv = [], kind = [], idx = [];
  const push = (x, y, z, n, u, v, k) => { pos.push(x, y, z); nor.push(...n); uv.push(u, v); kind.push(k); return pos.length / 3 - 1; };
  const grad = (f, x, z) => { const e = 0.01, dx = (f(x + e, z) - f(x - e, z)) / (2 * e), dz = (f(x, z + e) - f(x, z - e)) / (2 * e); const v = new Vector3(-dx, 1, -dz).normalize(); return [v.x, v.y, v.z]; };
  for (const [f, k, s] of [[top, 0, 1], [bottom, 2, -1]]) {
    const start = pos.length / 3;
    for (let r = 0; r <= rings; r++) for (let a = 0; a <= seg; a++) {
      const rr = R * Math.sqrt(r / rings), t = (a / seg) * Math.PI * 2, x = rr * Math.cos(t), z = rr * Math.sin(t);
      const n = grad(f, x, z); push(x, f(x, z), z, s > 0 ? n : n.map((v) => -v), x, z, k);
    }
    for (let r = 0; r < rings; r++) for (let a = 0; a < seg; a++) {
      const p = start + r * (seg + 1) + a, q = p + seg + 1;
      s > 0 ? idx.push(p, p + 1, q, q, p + 1, q + 1) : idx.push(p, q, p + 1, q, q + 1, p + 1);
    }
  }
  const start = pos.length / 3, rows = 10;
  for (let j = 0; j <= rows; j++) for (let a = 0; a <= seg; a++) {
    const t = (a / seg) * Math.PI * 2, x = R * Math.cos(t), z = R * Math.sin(t), y = MathUtils.lerp(bottom(x, z), top(x, z), j / rows);
    push(x, y, z, [Math.cos(t), 0, Math.sin(t)], a / seg, j / rows, 1);
  }
  for (let j = 0; j < rows; j++) for (let a = 0; a < seg; a++) { const p = start + j * (seg + 1) + a, q = p + seg + 1; idx.push(p, q, p + 1, q, q + 1, p + 1); }
  const g = new BufferGeometry();
  g.setAttribute("position", new BufferAttribute(new Float32Array(pos), 3));
  g.setAttribute("normal", new BufferAttribute(new Float32Array(nor), 3));
  g.setAttribute("uv", new BufferAttribute(new Float32Array(uv), 2));
  g.setAttribute("kind", new BufferAttribute(new Float32Array(kind), 1));
  g.setIndex(idx);
  return g;
}

const VERT = /* glsl */ `
attribute float kind; varying vec3 vN,vV,vP; varying vec2 vUv; varying float vK;
void main(){ vUv=uv; vK=kind; vP=position; vec4 w=modelMatrix*vec4(position,1.); vN=normalize(mat3(modelMatrix)*normal); vV=normalize(cameraPosition-w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }`;

function layerMaterial(o, U) {
  return new ShaderMaterial({
    uniforms: { ...U, uA: { value: c3(o.a) }, uB: { value: c3(o.b) }, uRim: { value: c3(o.rim) }, uAlpha: { value: o.alpha }, uSkin: { value: o.skin ? 1 : 0 }, uHot: { value: 0 } },
    vertexShader: VERT, transparent: true, depthWrite: o.depth ?? false, side: o.side ?? FrontSide, blending: NormalBlending,
    fragmentShader: /* glsl */ `
varying vec3 vN,vV,vP; varying vec2 vUv; varying float vK; uniform vec3 uA,uB,uRim; uniform float uAlpha,uSkin,uTime,uScan,uHot; ${NOISE}
void main(){
  vec3 n=normalize(vN); float side=step(.5,vK)*step(vK,1.5); float top=step(vK,.5);
  vec3 col; float a=uAlpha;
  if(uSkin>.5 && top>.5){
    vec2 q=vUv*5.4; vec2 w=vec2(fbm(q*.55),fbm(q*.55+9.))*1.15; vec2 v1=voro(q+w); vec2 v2=voro(q*2.6+w*1.7);
    float fur=smoothstep(.0,.30,v1.y); float fine=smoothstep(.0,.34,v2.y);
    float hgt=.62*fur+.38*fine; vec3 dn=vec3(dFdx(hgt),0.,dFdy(hgt)); n=normalize(n-.55*dn);
    float d=length(vUv-vec2(.42,.34)); float les=1.-smoothstep(.14,.50,d+.16*(fbm(vUv*4.)-.5));
    float net=1.-smoothstep(.02,.30,voro(vUv*12.+w*.6).y);
    float diff=.5+.5*dot(n,normalize(vec3(-.35,.9,.4)));
    float irid=.5+.5*sin(vUv.x*1.5-vUv.y*1.1+fbm(vUv*1.3)*2.4+uTime*.12);
    vec3 pearl=mix(vec3(.60,.76,1.),mix(vec3(.80,.73,1.),vec3(1.,.74,.88),smoothstep(.55,1.,irid)),smoothstep(.15,.85,irid));
    col=mix(uB,pearl,diff*(.50+.50*hgt)); col*=.74+.34*hgt;
    vec3 pig=mix(vec3(1.,.66,.38),vec3(.62,.24,.17),net*.8); col=mix(col,pig*(.62+.55*diff),les*.9);
    float spec=pow(max(dot(reflect(-normalize(vec3(-.4,1.,.5)),n),normalize(vV)),0.),26.); col+=spec*.42*vec3(.85,.94,1.);
    a=.97;
  } else {
    float t=side>.5?vUv.y:.5; float grain=fbm(vec2(vUv.x*58.,vUv.y*5.)+vP.y*1.3);
    float lamina=side>.5?.5+.5*sin(vUv.y*46.+grain*7.):.5;
    col=mix(uB,uA,clamp(t*.85+.25*grain,0.,1.)); col+=side*.10*lamina*uRim; a*=side>.5?1.:.62; if(uSkin>.5){ vec2 cw=voro(vec2(vUv.x*64.,vUv.y*7.)); float cell=smoothstep(.0,.22,cw.y); col=mix(vec3(.20,.36,.86),vec3(.62,.80,1.),clamp(vUv.y*.9+.1,0.,1.))*(.72+.34*cell); a=.74+.16*vUv.y; }
  }
  float f=pow(1.-abs(dot(n,normalize(vV))),2.4); col+=uRim*f*(uSkin>.5?.55:.85); a=clamp(a+f*.42,0.,1.);
  float s=smoothstep(.10,.0,abs(vP.y-uScan)); col+=vec3(.33,.86,.94)*s*.55; a=clamp(a+s*.18,0.,1.);
  col+=uRim*uHot*.22; a=clamp(a+uHot*.12,0.,1.);
  gl_FragColor=vec4(col,a);
}` });
}

const TUBE_V = /* glsl */ `varying vec3 vN,vV; varying vec2 vUv; void main(){ vUv=uv; vec4 w=modelMatrix*vec4(position,1.); vN=normalize(mat3(modelMatrix)*normal); vV=normalize(cameraPosition-w.xyz); gl_Position=projectionMatrix*viewMatrix*w; }`;
function tubeMaterial(a, b, U, { alpha = 0.9, flow = 0, gloss = 0.35 } = {}) {
  return new ShaderMaterial({
    uniforms: { ...U, uA: { value: c3(a) }, uB: { value: c3(b) }, uAlpha: { value: alpha }, uFlow: { value: flow }, uGloss: { value: gloss } },
    vertexShader: TUBE_V, transparent: true, depthWrite: false,
    fragmentShader: /* glsl */ `varying vec3 vN,vV; varying vec2 vUv; uniform vec3 uA,uB; uniform float uAlpha,uFlow,uGloss,uTime;
void main(){ vec3 n=normalize(vN); float d=.5+.5*dot(n,normalize(vec3(-.3,.9,.35))); vec3 col=mix(uB,uA,d);
 float f=pow(1.-abs(dot(n,normalize(vV))),2.); col+=f*.35*uA; col+=pow(max(dot(reflect(-normalize(vec3(-.4,1.,.6)),n),normalize(vV)),0.),22.)*uGloss;
 if(uFlow>0.){ float p=fract(vUv.x*2.6-uTime*.32*uFlow); col+=vec3(1.,.86,.72)*smoothstep(.12,0.,abs(p-.5))*.75; }
 gl_FragColor=vec4(col,uAlpha); }` });
}

function bubbles(U, rnd) {
  const g = new IcosahedronGeometry(1, 3), m = new ShaderMaterial({
    uniforms: { ...U }, transparent: true, depthWrite: false,
    vertexShader: /* glsl */ `varying vec3 vN,vV; varying float vS; void main(){ vec4 w=modelMatrix*instanceMatrix*vec4(position,1.); vN=normalize(mat3(modelMatrix)*mat3(instanceMatrix)*normal); vV=normalize(cameraPosition-w.xyz); vS=instanceMatrix[3].x*3.1+instanceMatrix[3].z; gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: /* glsl */ `varying vec3 vN,vV; varying float vS; void main(){ vec3 n=normalize(vN),v=normalize(vV); float f=pow(1.-abs(dot(n,v)),1.7);
 vec3 warm=mix(vec3(1.,.76,.55),vec3(1.,.66,.80),.5+.5*sin(vS)); vec3 col=mix(warm*.86,vec3(1.,.95,.91),f); float sp=pow(max(dot(reflect(-normalize(vec3(-.5,1.,.6)),n),v),0.),40.);
 gl_FragColor=vec4(col+sp*.9,.24+.55*f+sp*.6); }` });
  const pts = [];
  for (let tries = 0; tries < 9000 && pts.length < 150; tries++) {
    const r = 0.11 + 0.13 * rnd(), rr = (R - r - 0.03) * Math.sqrt(rnd()), t = rnd() * Math.PI * 2, y = -1.28 + r * 0.8 + rnd() * 0.5;
    const p = new Vector3(rr * Math.cos(t), y, rr * Math.sin(t));
    if (p.y + r > H.deep(p.x, p.z) - 0.02) continue;
    if (pts.every((q) => q.p.distanceTo(p) > (q.r + r) * 0.88)) pts.push({ p, r });
  }
  const mesh = new InstancedMesh(g, m, pts.length), M = new Matrix4(), Q = new Quaternion();
  pts.forEach((q, i) => mesh.setMatrixAt(i, M.compose(q.p, Q, new Vector3(q.r, q.r * (0.86 + 0.2 * rnd()), q.r))));
  return mesh;
}

function dermisContent(U, rnd) {
  const g = new Group();
  const col = tubeMaterial("#E9DFFF", "#7E6BD8", U, { alpha: 0.74 }), col2 = tubeMaterial("#FFD3E6", "#C277B4", U, { alpha: 0.7 });
  for (let i = 0; i < 46; i++) {
    const t0 = rnd() * Math.PI * 2, off = (rnd() - 0.5) * 2 * R * 0.82, y = -0.46 + rnd() * 0.82, half = Math.sqrt(Math.max(0.05, (R - 0.06) ** 2 - off * off)), pts = [], ph = rnd() * 6;
    const n = 22; for (let k = 0; k <= n; k++) { const s = (k / n) * 2 - 1, w = 0.085 * Math.sin(s * 11 + ph) + 0.03 * Math.sin(s * 23 + ph * 3); pts.push(new Vector3(Math.cos(t0) * s * half - Math.sin(t0) * (off + w), y + 0.07 * Math.sin(s * 10 + ph * 2), Math.sin(t0) * s * half + Math.cos(t0) * (off + w))); }
    const m = new Mesh(new TubeGeometry(new CatmullRomCurve3(pts), 130, 0.011 + 0.019 * rnd(), 7, false), i % 3 ? col : col2);
    g.add(m);
  }
  const red = tubeMaterial("#FF9C86", "#D2405A", U, { alpha: 0.95, flow: 1, gloss: 0.5 });
  const loop = (x, z, h, w) => new CatmullRomCurve3([new Vector3(x - w, -0.5, z), new Vector3(x - w * 0.9, -0.1, z + 0.05), new Vector3(x - w * 0.55, 0.3, z), new Vector3(x, h, z + 0.02), new Vector3(x + w * 0.55, 0.28, z - 0.03), new Vector3(x + w * 0.95, -0.12, z), new Vector3(x + w, -0.5, z + 0.04)]);
  for (const [x, z, h, w] of [[0.42, 0.5, 0.52, 0.2], [-0.62, 0.9, 0.5, 0.17], [1.1, 0.7, 0.49, 0.16], [-1.15, 0.05, 0.5, 0.17], [0.1, -0.75, 0.5, 0.18], [-0.1, 1.32, 0.48, 0.14], [0.95, -0.45, 0.5, 0.15]]) g.add(new Mesh(new TubeGeometry(loop(x, z, h, w), 80, 0.026, 8), red));
  const plexus = []; for (let k = 0; k <= 14; k++) { const s = (k / 14) * 2 - 1; plexus.push(new Vector3(s * 1.62, -0.5 + 0.05 * Math.sin(s * 8), 0.55 + 0.3 * Math.sin(s * 3.1))); }
  g.add(new Mesh(new TubeGeometry(new CatmullRomCurve3(plexus), 120, 0.042, 9), red));
  const blue = tubeMaterial("#9DB7FF", "#2D57D6", U, { alpha: 0.9, flow: 0.6 });
  const plex2 = plexus.map((v) => new Vector3(v.x, v.y - 0.02, v.z - 0.5 + 0.1 * Math.sin(v.x * 4)));
  g.add(new Mesh(new TubeGeometry(new CatmullRomCurve3(plex2), 120, 0.046, 9), blue));
  return g;
}

function appendages(U) {
  const g = new Group();
  const sheath = tubeMaterial("#D8CCFF", "#6B57C9", U, { alpha: 0.5 }), hair = tubeMaterial("#F6F2FF", "#20305F", U, { alpha: 1, gloss: 0.7 }), sweat = tubeMaterial("#B9F6FF", "#1C8FB4", U, { alpha: 0.92, gloss: 0.6 });
  for (const [x, z, lean, h] of [[-0.95, 0.72, 0.42, 0.95], [-0.42, -0.72, 0.36, 0.8], [1.22, -0.12, 0.3, 0.7]]) {
    const pts = [new Vector3(x + lean * 0.9, -0.42, z), new Vector3(x + lean * 0.55, 0.05, z), new Vector3(x + lean * 0.18, 0.6, z), new Vector3(x, 1.03, z), new Vector3(x - lean * 0.45, 1.03 + h * 0.6, z + 0.03), new Vector3(x - lean * 1.15, 1.03 + h, z + 0.08)];
    g.add(new Mesh(new TubeGeometry(new CatmullRomCurve3(pts), 90, 0.017, 8), hair));
    g.add(new Mesh(new TubeGeometry(new CatmullRomCurve3(pts.slice(0, 4)), 60, 0.052, 10), sheath));
    const bulb = new Mesh(new IcosahedronGeometry(0.095, 3), sheath); bulb.position.copy(pts[0]); g.add(bulb);
  }
  const coil = []; const cx = 0.62, cz = 1.12; for (let k = 0; k <= 60; k++) { const t = k / 60; coil.push(new Vector3(cx + 0.13 * Math.cos(t * 26) * (0.7 + 0.3 * Math.sin(t * 9)), -0.46 + 0.22 * t, cz + 0.13 * Math.sin(t * 26))); }
  for (const [x, y, z] of [[cx + 0.06, -0.05, cz], [cx + 0.0, 0.25, cz + 0.02], [cx + 0.07, 0.55, cz], [cx + 0.02, 0.8, cz], [cx + 0.05, 1.01, cz]]) coil.push(new Vector3(x, y, z));
  g.add(new Mesh(new TubeGeometry(new CatmullRomCurve3(coil), 320, 0.027, 8), sweat));
  return g;
}

function sparks(U, rnd, n, box, size, color) {
  const g = new BufferGeometry(), p = new Float32Array(n * 3), s = new Float32Array(n);
  for (let i = 0; i < n; i++) { const [x, y, z] = box(rnd); p.set([x, y, z], i * 3); s[i] = rnd(); }
  g.setAttribute("position", new BufferAttribute(p, 3)); g.setAttribute("seed", new BufferAttribute(s, 1));
  return new Points(g, new ShaderMaterial({ uniforms: { ...U, uC: { value: c3(color) }, uS: { value: size } }, transparent: true, depthWrite: false, blending: AdditiveBlending,
    vertexShader: /* glsl */ `attribute float seed; uniform float uTime,uS,uDpr; varying float vA; void main(){ vec3 p=position; p.y+=.12*sin(uTime*.5+seed*40.); p.x+=.08*sin(uTime*.33+seed*70.); vA=.35+.65*abs(sin(uTime*.7+seed*30.)); vec4 m=viewMatrix*modelMatrix*vec4(p,1.); gl_PointSize=uS*uDpr*(.5+seed)*(9./-m.z); gl_Position=projectionMatrix*m; }`,
    fragmentShader: /* glsl */ `uniform vec3 uC; varying float vA; void main(){ float d=length(gl_PointCoord-.5); float a=smoothstep(.5,.0,d); gl_FragColor=vec4(uC,a*a*vA); }` }));
}

function lens(U) {
  const g = new Group(), rr = 0.86;
  const metal = tubeMaterial("#EAF6FF", "#2E68E0", U, { alpha: 1, gloss: 0.9 }), ring = new Mesh(new TorusGeometry(rr, 0.046, 20, 140), metal), ring2 = new Mesh(new TorusGeometry(rr * 0.9, 0.012, 10, 120), tubeMaterial("#CFFBFF", "#55DCEE", U, { alpha: 0.9 }));
  ring.rotation.x = ring2.rotation.x = Math.PI / 2; g.add(ring, ring2);
  const glass = new Mesh(new CylinderGeometry(rr * 0.98, rr * 0.98, 0.05, 90, 1), new ShaderMaterial({ uniforms: { ...U }, transparent: true, depthWrite: false, vertexShader: TUBE_V, fragmentShader: /* glsl */ `varying vec3 vN,vV; varying vec2 vUv; uniform float uTime; void main(){ float f=pow(1.-abs(dot(normalize(vN),normalize(vV))),1.6); float g=smoothstep(.16,0.,abs(fract((vUv.x+vUv.y)*.5-uTime*.045)-.5))*.22; gl_FragColor=vec4(vec3(.42,.80,1.),.10+.34*f+g*1.3); }` }));
  glass.material.blending=AdditiveBlending; g.add(glass);
  const cone = new Mesh(new CylinderGeometry(rr * 0.92, rr * 0.62, 1, 90, 1, true), new ShaderMaterial({ uniforms: { ...U }, transparent: true, depthWrite: false, side: DoubleSide, blending: AdditiveBlending, vertexShader: TUBE_V, fragmentShader: /* glsl */ `varying vec3 vN,vV; varying vec2 vUv; void main(){ float f=1.-abs(dot(normalize(vN),normalize(vV))); gl_FragColor=vec4(.33,.80,1.,(.05+.30*f*f)*smoothstep(0.,.9,vUv.y)); }` }));
  cone.name = "cone"; g.add(cone);
  const ticks = new Group(); for (let i = 0; i < 24; i++) { const t = (i / 24) * Math.PI * 2, L = i % 6 ? 0.05 : 0.11, m = new Mesh(new PlaneGeometry(0.012, L), new ShaderMaterial({ transparent: true, side: DoubleSide, depthWrite: false, vertexShader: "void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}", fragmentShader: "void main(){gl_FragColor=vec4(.75,.95,1.,.85);}" })); m.position.set(Math.cos(t) * (rr * 0.8), 0.03, Math.sin(t) * (rr * 0.8)); m.rotation.set(-Math.PI / 2, 0, -t + Math.PI / 2); ticks.add(m); }
  g.add(ticks); g.userData = { cone, ticks };
  return g;
}

function backdrop(U) {
  const m = new Mesh(new PlaneGeometry(2, 2), new ShaderMaterial({ uniforms: { ...U }, depthTest: false, depthWrite: false,
    vertexShader: "varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,1.,1.); }",
    fragmentShader: /* glsl */ `varying vec2 vUv; uniform float uTime,uAspect,uFade; uniform vec2 uFocus; ${NOISE}
void main(){ vec2 p=(vUv-uFocus)*vec2(uAspect,1.); float r=length(p),a=atan(p.y,p.x); float t=uTime*.05;
 vec2 q=vec2(a*1.6+r*3.2-t*2.2,r*2.6-t); vec2 cs=vec2(cos(a+r*3.4-t*3.),sin(a+r*3.4-t*3.))*(.6+r*1.5);
 float n=fbm(cs*1.7+t); float m=fbm(cs*2.6+n*2.2-t*1.4); float band=smoothstep(.38,.86,n*.55+m*.62);
 float ring=exp(-pow((r-.46)*2.7,2.));
 vec3 navy=vec3(.031,.086,.169),deep=vec3(.016,.043,.094),blue=vec3(.129,.337,.808),cyan=vec3(.333,.863,.933),lav=vec3(.714,.655,1.),org=vec3(1.,.52,.25);
 vec3 col=mix(deep,navy,smoothstep(1.3,.1,r)); col+=blue*band*ring*.82; col+=cyan*pow(band,3.)*ring*.42; col+=lav*smoothstep(.55,.95,m)*ring*.18;
 float ember=exp(-length((p-vec2(-.30,-.50))*vec2(1.,1.7))*2.7); col+=org*ember*.62*(.62+.55*n); float core=exp(-length((p-vec2(.0,-.46))*vec2(.9,2.6))*4.2); col+=org*core*.34;
 float rose=exp(-length((p-vec2(.62,.36))*vec2(1.2,1.4))*3.0); col+=vec3(.86,.36,.62)*rose*.16;
 col=mix(col,navy*.9,uFade*smoothstep(.62,.0,vUv.x)); col+=(hash(vUv*913.+uTime*.01)-.5)*.014; gl_FragColor=vec4(col,1.); }` }));
  m.frustumCulled = false; m.renderOrder = -10; return m;
}

export function webglReady() {
  try { const c = document.createElement("canvas"); return !!(c.getContext("webgl2") || c.getContext("webgl")); } catch { return false; }
}

export function mountSkin(canvas, opt = {}) {
  const host = opt.host || canvas.parentElement, rnd = mulberry(7);
  const renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance", alpha: false });
  const scene = new Scene(), cam = new PerspectiveCamera(29, 1, 0.1, 60);
  const U = { uTime: { value: 0 }, uScan: { value: 9 }, uDpr: { value: 1 }, uAspect: { value: 1 }, uFade: { value: 1 }, uFocus: { value: new Vector2(0.7, 0.5) } };
  scene.add(backdrop(U));
  const rig = new Group(); scene.add(rig);
  const L = { epidermis: new Group(), dermis: new Group(), hipodermis: new Group(), lensa: lens(U) };
  const mats = {
    epidermis: layerMaterial({ a: "#9FC4FF", b: "#3D5FD9", rim: "#A8ECFF", alpha: 0.72, skin: true, depth: true }, U),
    dermis: layerMaterial({ a: "#F0A9D6", b: "#7A5BD6", rim: "#D9C8FF", alpha: 0.2 }, U),
    hipodermis: layerMaterial({ a: "#FFC9A0", b: "#FF8FB4", rim: "#FFE7D6", alpha: 0.2 }, U),
  };
  const back = (o) => { const m = layerMaterial(o, U); m.side = BackSide; return m; };
  const gE = slab(H.skin, H.junction), gD = slab(H.junction, H.deep), gH = slab(H.deep, H.base, 128, 20);
  const add = (grp, geo, front, bk, order) => { const b = new Mesh(geo, bk), f = new Mesh(geo, front); b.renderOrder = order; f.renderOrder = order + 5; grp.add(b, f); };
  add(L.hipodermis, gH, mats.hipodermis, back({ a: "#FFB98A", b: "#D8689A", rim: "#FFE3CF", alpha: 0.3 }), 0);
  const bub = bubbles(U, rnd); bub.renderOrder = 2; L.hipodermis.add(bub);
  add(L.dermis, gD, mats.dermis, back({ a: "#D98BC4", b: "#5A42B5", rim: "#C9B6FF", alpha: 0.34 }), 6);
  const inner = dermisContent(U, rnd); inner.children.forEach((m) => (m.renderOrder = 8)); L.dermis.add(inner);
  const app = appendages(U); app.children.forEach((m) => (m.renderOrder = 9)); L.dermis.add(app);
  add(L.epidermis, gE, mats.epidermis, back({ a: "#6E93F5", b: "#2A45B8", rim: "#9BE6FF", alpha: 0.5, skin: false }), 14);
  const mel = sparks(U, rnd, 70, (r) => { const a = r() * 6.28, d = 0.42 * Math.sqrt(r()); return [0.42 + d * Math.cos(a), 0.62 + r() * 0.12, 0.34 + d * Math.sin(a)]; }, 4.2, P.orange); mel.renderOrder = 22; L.epidermis.add(mel);
  L.lensa.traverse((m) => (m.renderOrder = 30)); L.lensa.position.set(0.42, 1.78, 0.34);
  rig.add(L.hipodermis, L.dermis, L.epidermis, L.lensa);
  const dust = sparks(U, rnd, 150, (r) => { const a = r() * 6.28, d = 2.1 + r() * 2.4; return [d * Math.cos(a), (r() - 0.5) * 4.6, d * Math.sin(a)]; }, 2.2, "#8FDFFF"); dust.renderOrder = 40; scene.add(dust);

  const S = { open: 0, openTo: 0, playing: !opt.still, yaw: -0.5, yawV: 0, pitch: 0.42, pitchTo: 0.42, drag: false, hot: null, t: 6, w: 0, h: 0, compact: false, visible: true, dead: false };
  const anchors = { lensa: new Vector3(0.86, 0.02, 0), epidermis: new Vector3(R * 0.98, 0.82, 0), dermis: new Vector3(R * 0.98, 0.0, 0), hipodermis: new Vector3(R * 0.98, -1.0, 0) };
  const v = new Vector3();

  function layout() {
    const r = host.getBoundingClientRect(); S.w = Math.max(1, Math.round(r.width)); S.h = Math.max(1, Math.round(r.height)); S.compact = S.w < 760;
    const dpr = Math.min(window.devicePixelRatio || 1, S.compact ? 1.6 : 1.75); renderer.setPixelRatio(dpr); renderer.setSize(S.w, S.h, false); U.uDpr.value = dpr;
    const fx = opt.focus ? opt.focus[0] : S.compact ? 0.5 : 0.71, fy = opt.focus ? opt.focus[1] : S.compact ? 0.74 : 0.5;
    U.uFocus.value.set(fx, 1 - fy); U.uAspect.value = S.w / S.h; U.uFade.value = S.compact || opt.focus ? 0 : 1;
    cam.aspect = S.w / S.h; const span = opt.span || (S.compact ? 5.3 : 6.15); const need = S.compact ? (span * S.h) / Math.min(S.w, S.h * 0.54) : span;
    cam.userData = { dist: need / (2 * Math.tan(MathUtils.degToRad(cam.fov / 2))) };
    cam.setViewOffset(S.w, S.h, (0.5 - fx) * S.w, (0.5 - fy) * S.h, S.w, S.h); cam.updateProjectionMatrix();
  }
  function pose() {
    const o = S.open, e = o * o * (3 - 2 * o);
    L.lensa.position.y = 1.78 + e * 1.0 + 0.05 * Math.sin(S.t * 0.9); L.epidermis.position.y = e * 0.92; L.hipodermis.position.y = -e * 0.86;
    const sway = S.playing ? 1 : 0.4; L.lensa.position.x = 0.42 + 0.17 * Math.sin(S.t * 0.42) * sway; L.lensa.position.z = 0.34 + 0.13 * Math.cos(S.t * 0.36) * sway;
    const { cone, ticks } = L.lensa.userData, gap = L.lensa.position.y - (1.06 + e * 0.92); cone.scale.y = gap; cone.position.y = -gap / 2; ticks.rotation.y = S.t * 0.12;
    U.uScan.value = 1.25 - 2.9 * ((S.t * 0.085) % 1.25); U.uTime.value = S.t;
    rig.rotation.y = S.yaw; rig.position.y = -0.18 + 0.045 * Math.sin(S.t * 0.6);
    const d = cam.userData.dist * (1 + 0.24 * e); cam.position.set(0, Math.sin(S.pitch) * d, Math.cos(S.pitch) * d); cam.lookAt(0, 0.12 + 0.1 * e, 0);
    for (const k of ["epidermis", "dermis", "hipodermis"]) mats[k].uniforms.uHot.value += ((S.hot === k ? 1 : 0) - mats[k].uniforms.uHot.value) * 0.2;
  }
  function project() {
    if (!opt.onLabels) return; const out = {};
    for (const k of Object.keys(anchors)) {
      // titik jangkar selalu di tepi kanan blok menurut kamera
      v.copy(anchors[k]); if (k !== "lensa") v.applyAxisAngle(new Vector3(0, 1, 0), -S.yaw + 0.25); else v.applyAxisAngle(new Vector3(0, 1, 0), -S.yaw + 0.15);
      L[k].localToWorld(v); v.project(cam); out[k] = [((v.x + 1) / 2) * S.w, ((1 - v.y) / 2) * S.h];
    }
    opt.onLabels(out, S);
  }
  function draw() { pose(); renderer.render(scene, cam); project(); }
  let last = 0, raf = 0;
  function frame(now) {
    raf = 0; if (S.dead) return; const dt = Math.min(0.05, (now - last) / 1000 || 0.016); last = now;
    if (S.playing) { S.t += dt; if (!S.drag) S.yaw += dt * 0.12; }
    S.yaw += S.yawV; S.yawV *= 0.92; S.open += (S.openTo - S.open) * Math.min(1, dt * 3.4); S.pitch += (S.pitchTo - S.pitch) * 0.1;
    draw(); if (busy()) next();
  }
  const busy = () => S.visible && (S.playing || S.drag || Math.abs(S.openTo - S.open) > 0.002 || Math.abs(S.yawV) > 0.0005 || Math.abs(S.pitchTo - S.pitch) > 0.002);
  function next() { if (!raf && !S.dead) { raf = requestAnimationFrame(frame); } }
  function wake() { last = performance.now(); next(); }

  const ro = new ResizeObserver(() => { layout(); draw(); wake(); }); ro.observe(host);
  const io = new IntersectionObserver((e) => { S.visible = e[0].isIntersecting && !document.hidden; if (S.visible) wake(); }); io.observe(host);
  const onVis = () => { S.visible = !document.hidden; if (S.visible) wake(); }; document.addEventListener("visibilitychange", onVis);
  let px = 0, py = 0;
  const down = (e) => { S.drag = true; px = e.clientX; py = e.clientY; canvas.setPointerCapture?.(e.pointerId); canvas.style.cursor = "grabbing"; wake(); };
  const move = (e) => { if (!S.drag) return; const dx = e.clientX - px, dy = e.clientY - py; px = e.clientX; py = e.clientY; S.yaw += dx * 0.0065; S.yawV = dx * 0.0012; S.pitchTo = MathUtils.clamp(S.pitchTo + dy * 0.004, 0.12, 1.05); wake(); };
  const up = () => { S.drag = false; canvas.style.cursor = "grab"; };
  canvas.style.cursor = "grab"; canvas.style.touchAction = "pan-y"; canvas.addEventListener("pointerdown", down); canvas.addEventListener("pointermove", move); canvas.addEventListener("pointerup", up); canvas.addEventListener("pointercancel", up);
  layout(); draw(); wake();
  return {
    state: S, open(on) { S.openTo = on ? 1 : 0; if (opt.still) { S.open = S.openTo; draw(); } wake(); }, play(on) { S.playing = on; wake(); }, highlight(k) { S.hot = k; for (let i = 0; i < 12; i++) pose(); draw(); wake(); },
    turn(a) { S.yaw += a; draw(); wake(); }, still(t, open, yaw) { S.playing = false; S.t = t; S.open = S.openTo = open; if (yaw !== undefined) S.yaw = yaw; layout(); draw(); },
    dispose() { S.dead = true; cancelAnimationFrame(raf); ro.disconnect(); io.disconnect(); document.removeEventListener("visibilitychange", onVis); scene.traverse((o) => { o.geometry?.dispose(); o.material?.dispose?.(); }); renderer.dispose(); renderer.forceContextLoss?.(); },
  };
}
