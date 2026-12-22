import { Brand, Theme } from "@/components/brand";

export const metadata = { title: "Terms and Conditions · LifeSync" };

export default function TermsPage() {
  const pilot = process.env.NEXT_PUBLIC_LIFESYNC_PILOT === "1";
  return (
    <main className="mx-auto max-w-3xl px-6 pt-6 pb-16">
      <header className="row">
        <Brand />
        <Theme />
      </header>
      <article className="mt-12 space-y-8 text-base leading-7">
        <div>
          <p className="muted">
            {pilot ? "Hosted pilot" : "Local edition"} · Updated 22 December
            2026
          </p>
          <h1 className="mt-2 text-4xl font-semibold tracking-tight">
            Terms and Conditions
          </h1>
          <p className="mt-4">
            These terms cover LifeSync’s planner, Planify and the demo. Please
            read them before creating an account or using the app. If you
            disagree, please don’t use LifeSync.
          </p>
        </div>
        {pilot && (
          <section>
            <h2 className="mb-2 text-xl font-semibold">Hosted pilot</h2>
            <p>
              Use fictional planning records. Render serves the app. Supabase
              stores saved entries and verifies your identity through the
              sign-in provider you choose. The provider shares profile and email
              information with Supabase. LifeSync uses your Supabase account ID
              and requests no repository access. Selecting Cloud AI shares only
              the next message with Cloudflare through LifeSync. Otherwise
              unsaved Planify text stays in this browser. If you attach Study
              ratings, they are sent to the service for a comparison. Reviewed
              tasks and goals are sent when saved. The pilot can pause or lose
              data. Avoid sensitive information and keep a separate copy of
              anything important.
            </p>
          </section>
        )}
        <section className="rounded-2xl bg-[var(--mint)] p-5">
          <h2 className="mb-2 text-xl font-semibold">AI disclaimer</h2>
          <p>
            Planify can use AI, research models and planning rules. Any of them
            can miss context, suggest unrealistic workloads or give incorrect
            information. Check dates, deadlines and commitments against the
            original sources before saving or following a plan. You decide which
            suggestions to use.
          </p>
        </section>
        <section>
          <h2 className="mb-2 text-xl font-semibold">Planning and wellbeing</h2>
          <p>
            LifeSync helps you organize your time. It cannot diagnose or treat
            health conditions. Sleep, mood and energy insights are for personal
            reflection. Don’t rely on the app for emergencies or as a substitute
            for medical, mental health, legal or financial advice. Seek a
            qualified professional for those decisions.
          </p>
        </section>
        <section>
          <h2 className="mb-2 text-xl font-semibold">
            Your account and information
          </h2>
          <p>
            Keep sign-in codes private. Only enter information you have
            permission to use. Keep passwords, confidential documents and other
            people’s private details out of chat. Don’t access someone else’s
            account, interfere with the service or use it unlawfully. Follow
            your school’s or employer’s rules on AI use.
          </p>
        </section>
        <section>
          <h2 className="mb-2 text-xl font-semibold">
            Availability and results
          </h2>
          <p>
            LifeSync is provided as available. We can’t guarantee uninterrupted
            access, accurate forecasts, timely reminders or particular results
            at school, work or home. Keep a separate record of essential
            deadlines and back up important information. Leaving Planify clears
            the chat. Save any work you want to keep first.
          </p>
        </section>
        <section>
          <h2 className="mb-2 text-xl font-semibold">
            Liability and your rights
          </h2>
          <p>
            To the extent allowed by applicable law, the provider of LifeSync
            excludes liability for indirect losses arising from use of the app,
            including reliance on suggestions or service interruptions. Nothing
            in these terms limits any rights, remedies or liability that the law
            does not allow anyone to waive or exclude.
          </p>
        </section>
      </article>
    </main>
  );
}
