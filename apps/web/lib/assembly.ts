import type { Design } from "./core";
export type Box = { length: number; width: number; height: number };
export type Board = Box & { clearance: number };
export type Shell = Box & {
  features?: { pitch?: number | null; opening?: number | null };
  wall: number;
  floor: number;
};
export type Part = {
  rotation?: number;
  kind: string;
  ref: string;
  values: number[];
  tolerance: number;
  x: number;
  y: number;
};
export type Assembly = {
  thermal?: {
    ambient_C?: number | null;
    resistance_K_W?: number | null;
    limit_C?: number | null;
  } | null;
  layout?: Layout | null;
  dc_band?: { low: number; high: number } | null;
  linear?: boolean;
  duration_ms?: number | null;
  parts: Part[];
  pins: { pin: string; net: string }[];
  target: Record<string, number> | null;
  board: Board | null;
  enclosure: Shell | null;
};
export type Check = {
  job?: string;
  logs?: string;
  verdict?: string;
  numerical?: string;
  state: string;
  selected?: number;
  clearance_mm?: number[];
  cavity_mm?: number[];
  files?: { format: string }[];
};
export type Snapshot = {
  system?: {
    state: string;
    scope: string;
    rows: {
      name: string;
      state: string;
      required: boolean;
      detail: string;
      source?: string;
      unit: string;
      margin: number | null;
    }[];
  };
  id: string;
  number: number;
  assembly: Assembly;
  designs: Record<string, Design>;
  checks: Record<string, Check>;
  origins: Record<string, string>;
  placement: string;
};
export type Library = {
  current: Snapshot | null;
  history: { id: string; number: number }[];
  templates: Record<string, Assembly>;
  catalogue: Record<string, { unit: string; terminals: string[] }>;
  gateway: string;
};
export type Diff = Record<string, [unknown, unknown]>;
export type Draft = {
  assembly: Assembly;
  request: string;
  token: string;
  issued: number;
  diff: Diff;
  warning: string;
};
export type Editor = {
  a: Assembly;
  edit: (next: Assembly) => void;
  lib: Library;
  selected: string;
  select: (id: string) => void;
};
export const labels: Record<string, string> = {
  lower_V: "Minimum voltage (V)",
  upper_V: "Maximum voltage (V)",
  initial_V: "Initial voltage (V)",
  duration_ms: "Duration (ms)",
  at_ms: "Measure at (ms)",
};
export const round = (value: number) => Number(value.toPrecision(6));
export function download(file: Blob, name: string) {
  const url = URL.createObjectURL(file),
    link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

export type Place = {
  ref: string;
  x: number;
  y: number;
  angle: number;
  locked: boolean;
};
export type Track = { start: string; end: string; bend: string };
export type Layout = {
  version: string;
  gap: number;
  thickness: number;
  places: Place[];
  tracks: Track[];
  keepouts: number[][];
};
