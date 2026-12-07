import { Link } from "react-router-dom";

import { strings } from "../copy";

export function NotFoundPage() {
  return (
    <div className="page-reading">
      <h1>{strings.notFound.heading}</h1>
      <p className="text-secondary">{strings.notFound.body}</p>
      <p>
        <Link to="/">{strings.notFound.action}</Link>
      </p>
    </div>
  );
}
