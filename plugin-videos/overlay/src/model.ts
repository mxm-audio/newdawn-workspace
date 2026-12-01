// What `render.py` hands the compositions (`--props`): everything in the capture's pixels, every
// time in seconds from the picture's first frame.

export type Rect = [number, number, number, number]; // x0, y0, x1, y1

export type CameraKey = {
  t: number; // when the move starts
  seconds: number; // how long it takes
  scale: number;
  tx: number; // frame = capture * scale + (tx, ty)
  ty: number;
};

export type Spot = {
  start: number;
  end: number;
  rect: Rect; // the control with its name and reading
  display?: Rect; // what the move changes, lit less
};

export type Card = {
  start: number;
  end: number;
  name: string;
  from: string;
  way: "up" | "down" | "";
  readings: [number, string][]; // the reading from each time on
  ring: Rect;
};

export type Cue = {
  start: number;
  end: number;
  ring: Rect;
  axis: "vertical" | "horizontal";
  way: "up" | "down" | "left" | "right";
};

export type Text = { start: number; end: number; text: string; kind: "callout" | "title" };

export type Props = {
  fps: number;
  frames: number;
  width: number; // the frame
  height: number;
  capture: { width: number; height: number };
  source: string; // the picture's file in the public folder
  style: { accent: string; backdrop: string; dim: number; font: string };
  camera: CameraKey[];
  spots: Spot[];
  cards: Card[];
  cues: Cue[];
  presses: [number, number, number][]; // t, x, y
  pointer: [number, number, number, number][]; // t, x, y, pressed (0/1)
  texts: Text[];
};
