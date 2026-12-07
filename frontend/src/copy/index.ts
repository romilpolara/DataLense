// All user-visible wording lives here (ARCHITECTURE 3.2, rule 6). Error and state wording
// keyed by backend error code is added in task P5.4.
export const strings = {
  appName: "DataLens",
  skipToContent: "Skip to main content",
  privacyNote: "Your data is used only to process your request and is deleted automatically.",
  landing: {
    heading: "Understand your data, and learn how it was cleaned.",
    status: "The project foundation is running. Features are added in later phases.",
  },
  notFound: {
    heading: "Page not found",
    body: "We could not find the page you were looking for.",
    action: "Go to home",
  },
} as const;
