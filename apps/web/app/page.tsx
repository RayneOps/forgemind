import Link from "next/link";
import { Brand } from "@/components/workspace/AppShell";
import { Drawing } from "@/components/workspace/Drawing";

export default function Landing() {
  return (
    <main className="site">
      <header className="line">
        <Brand />
        <span className="push">Engineering workspace</span>
      </header>
      <div className="wrap">
        <section className="hero">
          <div className="stack">
            <small>CLASSROOM SENSOR / EXAMPLE</small>
            <h1>Check a design as it changes.</h1>
            <p>
              Connect a circuit, size its enclosure and keep the evidence behind
              each revision.
            </p>
            <Link className="primary" href="/auth">
              Open ForgeMind →
            </Link>
          </div>
          <figure className="panel">
            <Drawing
              e={{ length: 80, width: 50, height: 30, wall: 2, floor: 2 }}
              b={{ length: 70, width: 40, height: 12, clearance: 2 }}
            />
            <figcaption>Board envelope · Synthetic dimensions in mm</figcaption>
          </figure>
        </section>
        <div className="line spread">
          {[
            "01   Compare resistor choices",
            "02   Inspect enclosure clearance",
            "03   Replay a saved experiment",
          ].map((x) => (
            <strong key={x}>{x}</strong>
          ))}
        </div>
        <p className="pad">
          Ideal models and geometric checks only. Physical testing,
          manufacturing and certification are outside scope.
        </p>
      </div>
    </main>
  );
}
