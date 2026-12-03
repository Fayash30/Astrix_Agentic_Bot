
import { Orbit } from "lucide-react";

export default function App() {
  return (
    <main
      style={{
        height: "100dvh",
        display: "grid",
        placeItems: "center",
      }}
    >
      <div style={{ textAlign: "center" }}>
        <Orbit size={64} color="var(--accent-primary)" />

        <h1 style={{ fontSize: "48px", margin: "16px 0" }}>
          astrix.
        </h1>

        <p style={{ color: "var(--text-secondary)" }}>
          Enterprise IT Support & Knowledge Intelligence
        </p>

        <p style={{ color: "var(--accent-primary)" }}>
          React initialized successfully.
        </p>
      </div>
    </main>
  );
}
