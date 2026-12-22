import Link from "next/link";
import { Brand, Theme } from "@/components/brand";

export const metadata = { title: "Privacy Policy · LifeSync" };

export default function PrivacyPage() {
  return (
    <main className="mx-auto max-w-3xl px-6 pt-6 pb-16">
      <header className="row">
        <Brand />
        <Theme />
      </header>
      <article className="mt-12 space-y-8 text-base leading-7">
        <div>
          <p className="muted">Hosted pilot · 22 December 2026</p>
          <h1 className="mt-2 text-4xl font-semibold tracking-tight">
            Privacy Policy
          </h1>
          <p className="mt-4">
            LifeSync helps you plan tasks and track routines. The demo uses
            sample records and needs no account. During this pilot, use
            fictional planning data and avoid sensitive information.
          </p>
        </div>
        <section>
          <h2 className="mb-2 text-xl font-semibold">Your sign-in</h2>
          <p>
            When you choose Google or GitHub, Supabase Auth receives and stores
            your account identifier, email address and profile information to
            verify your identity. LifeSync uses the verified account ID to
            separate workspaces. Google sign-in does not grant access to Gmail
            messages, Drive files or calendar events. LifeSync does not use
            sign-in data for advertising or model training.
          </p>
        </section>
        <section>
          <h2 className="mb-2 text-xl font-semibold">
            Your records and sessions
          </h2>
          <p>
            Render serves the public site and runs the account service in
            Singapore. Supabase hosts authentication and the database in Mumbai.
            Tasks, goals, habits, check-ins, focus records and preferences that
            you save are stored online to provide your workspace. Personal
            learning is optional. The service keeps encrypted session tokens on
            the server and uses a secure browser cookie. Hosting providers may
            process network addresses and request logs for operation and
            security.
          </p>
        </section>
        <section>
          <h2 className="mb-2 text-xl font-semibold">Planify</h2>
          <p>
            When you select Cloud AI, LifeSync sends the next message through
            its server to Cloudflare Workers AI. Earlier chat and account
            records are excluded. Otherwise hosted chat uses browser rules and,
            when available, an on-device model. Unsaved conversations clear when
            you leave Planify. Attaching Study ratings sends those ratings to
            the account service for comparison. Saving a plan sends the entries
            you approve to your workspace.
          </p>
        </section>
        <section>
          <h2 className="mb-2 text-xl font-semibold">
            Retention and your choices
          </h2>
          <p>
            Signed-in records can remain until you delete them or the operator
            removes them. Sign out on shared devices. You can disconnect
            LifeSync in your Google or GitHub account. Disconnecting does not
            delete saved records. For questions or an account deletion request,
            use the support contact shown on the Google consent screen. Never
            send passwords or login codes.
          </p>
        </section>
        <Link className="font-semibold underline" href="/terms/">
          Terms and Conditions
        </Link>
      </article>
    </main>
  );
}
