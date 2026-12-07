import { strings } from "../copy";

export function LandingPage() {
  return (
    <div className="Page-reading">
      <h1 className="text-display">{strings.landing.heading}</h1>
      <p className="text-secondary">{strings.landing.status}</p>
    </div>
  );
}
