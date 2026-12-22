export function TermsLink() {
  return (
    <a
      href="/terms/"
      target="_blank"
      rel="noopener noreferrer"
      className="whitespace-nowrap font-semibold text-[var(--green)] underline underline-offset-2"
    >
      Terms and Conditions<span className="sr-only"> (opens in a new tab)</span>
    </a>
  );
}

export function PlanningNotice() {
  return (
    <small className="block text-center text-balance">
      AI can make mistakes. Check important details before acting. <TermsLink />
    </small>
  );
}
