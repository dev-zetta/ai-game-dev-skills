# V8 hot-path, TypedArray, and Worker patterns

## 1. Zero-allocation scratch & SoA update loop

Avoid per-frame temporary objects and `.map`/`.filter` chains:

```ts
// Bad: allocates objects and closures every tick
function stepBad(bodies: { x: number; y: number; vx: number; vy: number }[], dt: number) {
  return bodies.map((b) => ({ ...b, x: b.x + b.vx * dt, y: b.y + b.vy * dt }));
}

// Good: flat TypedArray SoA, zero heap allocations
class BodyStore {
  readonly x: Float32Array;
  readonly y: Float32Array;
  readonly vx: Float32Array;
  readonly vy: Float32Array;
  count = 0;

  constructor(capacity: number) {
    this.x = new Float32Array(capacity);
    this.y = new Float32Array(capacity);
    this.vx = new Float32Array(capacity);
    this.vy = new Float32Array(capacity);
  }

  step(dt: number): void {
    const { x, y, vx, vy, count } = this;
    for (let i = 0; i < count; i++) {
      x[i] += vx[i] * dt;
      y[i] += vy[i] * dt;
    }
  }
}
```

## 2. Bitmask + AABB dirty gating

For localized mutations (e.g., mesh deformation, tile dirtying, visibility updates), avoid scanning full arrays when nothing changed:

```ts
// 32-bit mask per chunk/stamp; skip entire sub-object if (mask & dirtyMask) === 0
const dirtyMask = computeDirtyMask(events);
if (dirtyMask === 0) return;
for (let i = 0; i < submeshCount; i++) {
  if ((submeshMasks[i] & dirtyMask) === 0) continue;
  updateSubmeshRange(i);
}
```

## 3. Worker Transferable ping-pong buffer

Avoid structured-cloning nested objects between simulation and renderer workers:

```ts
// Simulation worker: fill owned Float32Array, transfer it, receive recycled buffer back
let outbound: ArrayBuffer | null = new ArrayBuffer(16 * 1024);

function publishSnapshot(writeSnapshot: (view: Float32Array) => number): void {
  if (!outbound) return; // renderer hasn't returned buffer yet; skip or use double-buffer
  const view = new Float32Array(outbound);
  const floatCount = writeSnapshot(view);
  const buf = outbound;
  outbound = null;
  self.postMessage({ type: "snapshot", floatCount, buf }, [buf]);
}

self.onmessage = (ev: MessageEvent) => {
  if (ev.data?.type === "recycle" && ev.data.buf instanceof ArrayBuffer) {
    outbound = ev.data.buf;
  }
};
```

## 4. Dirty-checked, quantized HUD bridge

Do not push raw floats into React/Ember/DOM every render frame:

```ts
let lastSpeedKmh = -1;
let lastHudPushMs = 0;

function maybePushHud(nowMs: number, speedMps: number, setHud: (kmh: number) => void): void {
  if (nowMs - lastHudPushMs < 50) return; // 20 Hz cap
  const kmh = Math.round(speedMps * 3.6);
  if (kmh === lastSpeedKmh) return;
  lastSpeedKmh = kmh;
  lastHudPushMs = nowMs;
  setHud(kmh);
}
```

## 5. V8 CPU & GC profiling checklist

- **Capture a `.cpuprofile`** after warmup (never include cold startup or shader compile in steady-state hot-path attribution).
- **Read Self Time vs Total Time separately:** high Self Time pinpoints the actual hot function; high Total Time reveals high-level callers or fan-out multipliers.
- **Check `(garbage collector)` and Minor/Major GC time:** if GC appears in top samples or frame spikes align with sawtooth heap drops, audit allocation sites with the DevTools Allocation Sampling profiler rather than micro-optimizing arithmetic.
- **Watch hidden-class/IC regressions:** if a simple property read or loop shows unexpectedly high self-time, verify object shapes are initialized consistently and no `delete` or mixed-type array writes occur on that path.
