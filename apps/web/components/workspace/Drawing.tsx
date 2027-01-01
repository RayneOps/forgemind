import type { Board, Shell } from "@/lib/assembly";

export function Drawing({
  e,
  b,
  view = "Top",
}: {
  e: Shell;
  b: Board | null;
  view?: string;
}) {
  const top = view === "Top",
    side = view === "Side";
  const width = side ? e.width : e.length,
    height = top ? e.width : e.height;
  const scale = Math.min(410 / width, 235 / height),
    w = scale * width,
    h = scale * height;
  const bw = b ? scale * (side ? b.width : b.length) : 0,
    bh = b ? scale * (top ? b.width : b.height) : 0;
  const wall = scale * e.wall,
    base = scale * e.floor;
  return (
    <svg
      role="img"
      aria-label={view + " view in millimetres"}
      viewBox="0 0 560 360"
    >
      <g
        transform={"translate(" + (280 - w / 2) + " " + (185 - h / 2) + ")"}
        fill="#cad6e6"
        textAnchor="middle"
        fontSize="16"
      >
        <path
          d={"M0 -10v-12H" + w + "v12 M-10 0h-12V" + h + "h12"}
          fill="none"
          stroke="#8190a7"
        />
        <text x={w / 2} y={-32}>
          {width} mm
        </text>
        <text transform={"translate(-32 " + h / 2 + ") rotate(-90)"}>
          {height} mm
        </text>
        <rect width={w} height={h} fill="#657389" stroke="white" />
        <rect
          x={wall}
          y={top ? wall : 0}
          width={Math.max(0, w - 2 * wall)}
          height={Math.max(0, h - (top ? 2 * wall : base))}
          fill="#14181e"
        />
        {b && (
          <>
            <rect
              x={(w - bw) / 2}
              y={top ? (h - bh) / 2 : h - base - bh}
              width={bw}
              height={bh}
              fill="#2157a2"
              fillOpacity=".38"
              stroke="#75adff"
              strokeDasharray="6 3"
            />
            <text x={w / 2} y={h + 30}>
              Board · {side ? b.width : b.length} × {top ? b.width : b.height}{" "}
              mm
            </text>
          </>
        )}
      </g>
    </svg>
  );
}
