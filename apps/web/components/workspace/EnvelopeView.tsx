import type { Board, Layout, Shell } from "@/lib/assembly";

// Orthographic projection. z=0 is the cavity floor. Positive y points towards the viewer.
export function EnvelopeView({
  b,
  e,
  layout,
  zoom,
}: {
  b: Board;
  e: Shell;
  layout: Layout;
  zoom: number;
}) {
  const origin = [(e.length - b.length) / 2, (e.width - b.width) / 2];
  const p = (x: number, y: number, z: number) =>
    [x - 0.48 * y, 0.3 * x + 0.62 * y - z].join(",");
  function block(
    key: string,
    x: number,
    y: number,
    z: number,
    l: number,
    w: number,
    h: number,
    fill: string,
  ) {
    const face = (a: number, b: number, c: number, d: number) =>
      [p(a, b, z), p(c, d, z), p(c, d, z + h), p(a, b, z + h)].join(" ");
    const top = [
      p(x, y, z + h),
      p(x + l, y, z + h),
      p(x + l, y + w, z + h),
      p(x, y + w, z + h),
    ].join(" ");
    return (
      <g key={key} stroke="var(--ink)" strokeWidth=".13">
        <polygon points={face(x + l, y, x + l, y + w)} fill="#537591" />
        <polygon points={face(x, y + w, x + l, y + w)} fill="#7b9ebd" />
        <polygon points={top} fill={fill} />
        {key !== "substrate" && (
          <text
            transform={"translate(" + p(x + l / 2, y + w / 2, z + h) + ")"}
            fontSize="1.45"
            stroke="none"
            textAnchor="middle"
            fill="var(--ink)"
          >
            {key}
          </text>
        )}
      </g>
    );
  }
  const width = e.length + 0.48 * e.width,
    height = 0.3 * e.length + 0.62 * e.width;
  const rim = (z: number) =>
    [
      p(0, 0, z),
      p(e.length, 0, z),
      p(e.length, e.width, z),
      p(0, e.width, z),
    ].join(" ");
  return (
    <svg
      aria-label="Assembly envelope projection"
      viewBox={[
        -0.48 * e.width - 2,
        -e.height - 2,
        width + 4,
        height + e.height + 4,
      ].join(" ")}
      style={{ width: zoom * 100 + "%", maxWidth: "none" }}
    >
      <polygon
        points={rim(0)}
        fill="var(--tint)"
        stroke="var(--link)"
        strokeWidth=".2"
      />
      {block(
        "substrate",
        origin[0],
        origin[1],
        0,
        b.length,
        b.width,
        layout.thickness,
        "#6cbba6",
      )}
      {[...layout.places]
        .sort((a, b) => a.y - b.y || a.x - b.x)
        .map((q) => {
          const w = q.angle % 180 ? 4 : 8,
            h = 12 - w;
          return block(
            q.ref,
            origin[0] + q.x - w / 2,
            origin[1] + q.y - h / 2,
            layout.thickness,
            w,
            h,
            4,
            "var(--paper)",
          );
        })}
      <g
        fill="none"
        stroke="var(--link)"
        strokeDasharray="1 1"
        strokeWidth=".2"
      >
        <polygon points={rim(e.height - e.floor)} />
        {[
          [0, 0],
          [e.length, 0],
          [0, e.width],
          [e.length, e.width],
        ].map(([x, y]) => (
          <polyline
            key={x + "-" + y}
            points={p(x, y, 0) + " " + p(x, y, e.height - e.floor)}
          />
        ))}
      </g>
    </svg>
  );
}
