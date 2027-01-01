import type { Design } from "./core";
export type Box = { length: number; width: number; height: number };
export type Board = Box & { clearance: number };
export type Shell = Box & { wall: number; floor: number };
export type Part = {
  kind: string;
  ref: string;
  values: number[];
  tolerance: number;
  x: number;
  y: number;
};
export type Assembly = {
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
