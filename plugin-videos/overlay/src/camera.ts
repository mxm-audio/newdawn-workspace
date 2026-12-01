import { Easing } from "remotion";
import type { CameraKey, Rect } from "./model";

export type View = { scale: number; tx: number; ty: number };

const ease = Easing.inOut(Easing.cubic);

// The camera at `t`: each key eases from where the camera was to its own view over its seconds.
export function cameraAt(keys: CameraKey[], t: number): View {
  if (keys.length === 0) return { scale: 1, tx: 0, ty: 0 };
  let view: View = { scale: keys[0].scale, tx: keys[0].tx, ty: keys[0].ty };
  for (const k of keys) {
    if (t < k.t) break;
    const p = k.seconds > 0 ? Math.min(1, (t - k.t) / k.seconds) : 1;
    const e = ease(p);
    view = {
      scale: view.scale + (k.scale - view.scale) * e,
      tx: view.tx + (k.tx - view.tx) * e,
      ty: view.ty + (k.ty - view.ty) * e,
    };
  }
  return view;
}

export function toFrame(v: View, r: Rect): Rect {
  return [r[0] * v.scale + v.tx, r[1] * v.scale + v.ty, r[2] * v.scale + v.tx, r[3] * v.scale + v.ty];
}

export function pointToFrame(v: View, x: number, y: number): [number, number] {
  return [x * v.scale + v.tx, y * v.scale + v.ty];
}

// How strongly something shown from `start` to `end` is on screen at `t`, fading over `fade`.
export function presence(t: number, start: number, end: number, fade = 0.25): number {
  if (t < start - fade || t > end + fade) return 0;
  if (t < start) return ease((t - (start - fade)) / fade);
  if (t > end) return ease(1 - (t - end) / fade);
  return 1;
}
