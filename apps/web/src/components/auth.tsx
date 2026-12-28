"use client";
import Link from "next/link";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Mail } from "lucide-react";
import { ApiError, createApi } from "@/lib/api";
import { errorText } from "@/lib/model";
import { Brand, Theme } from "./brand";
import { TermsLink } from "./terms";
import { Button } from "./ui/button";
type Provider = "google" | "github";
const hosted = process.env.NEXT_PUBLIC_LIFESYNC_PILOT === "1";
const localMail = process.env.NEXT_PUBLIC_LIFESYNC_LOCAL_MAIL === "1";
export function Auth({ register }: { register: boolean }) {
  const router = useRouter();
  const [api, setApi] = useState(createApi);
  const [signedIn, setSignedIn] = useState<boolean | null>(null);
  const [providers, setProviders] = useState<Provider[] | null>(null);
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [sent, setSent] = useState(false);
  const [cooldown, setCooldown] = useState(0);
  useEffect(() => {
    if (!cooldown) return;
    const timer = setTimeout(
      () => setCooldown((c) => Math.max(0, c - 1)),
      1000,
    );
    return () => clearTimeout(timer);
  }, [cooldown]);
  const [busy, setBusy] = useState(false);
  const [opening, setOpening] = useState<Provider>();
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    api.signedIn().then(
      (value) => {
        if (active) {
          setSignedIn(value);
          if (value) setError("");
          else if (
            hosted &&
            new URLSearchParams(window.location.search).has("signin")
          ) {
            setError("Sign-in didn’t finish. Try again in this browser.");
            window.history.replaceState(null, "", window.location.pathname);
          }
        }
      },
      (e) => {
        if (active) {
          setSignedIn(false);
          setError(errorText(e));
        }
      },
    );
    return () => {
      active = false;
    };
  }, [api]);

  useEffect(() => {
    if (!hosted || signedIn !== false) return;
    let active = true;
    api.read<Provider[]>("/auth/providers").then(
      (items) => {
        if (active) setProviders(items);
      },
      () => {
        if (active) setProviders([]);
      },
    );
    return () => {
      active = false;
    };
  }, [api, signedIn]);

  // Only the sign-in screen may start fresh. Never replay an old code,
  // logout request or workspace edit against a different browser session.
  function restart(message = "") {
    setSent(false);
    setCode("");
    setCooldown(0);
    setError(message);
    setSignedIn(null);
    setApi(createApi());
  }
  function handleFailure(e: unknown) {
    if (
      e instanceof ApiError &&
      (e.code === "session_required" || e.code === "csrf")
    ) {
      restart(
        hosted
          ? "Your sign-in session expired. Choose a sign-in method again."
          : "The sign-in session changed or expired. Request a new code to continue.",
      );
    } else {
      setError(errorText(e));
    }
  }
  async function switchAccount() {
    setBusy(true);
    try {
      await api.write("POST", "/auth/logout");
      setEmail("");
      restart();
    } catch (e) {
      handleFailure(e);
    } finally {
      setBusy(false);
    }
  }
  async function signIn(provider: Provider) {
    if (busy || signedIn !== false) return;
    setBusy(true);
    setOpening(provider);
    setError("");
    try {
      const { url } = await api.write<{ url: string }>(
        "POST",
        "/auth/" + provider,
        {
          zone: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
        },
      );
      window.location.assign(url);
    } catch (e) {
      setOpening(undefined);
      handleFailure(e);
      setBusy(false);
    }
  }
  async function submit(verify: boolean) {
    if (busy || signedIn !== false) return;
    setBusy(true);
    setError("");
    try {
      if (verify) {
        await api.write("POST", "/auth/verify", { code });
        router.replace(register ? "/onboarding/" : "/recommendations/");
        return;
      }
      await api.write(
        "POST",
        register ? "/auth/register" : "/auth/login",
        register
          ? { email, zone: Intl.DateTimeFormat().resolvedOptions().timeZone }
          : { email },
      );
      setCode("");
      setSent(true);
      setCooldown(60);
    } catch (e) {
      handleFailure(e);
    }
    setBusy(false);
  }
  return (
    <main className="auth">
      <header className="row">
        <Brand />
        <Theme />
      </header>
      <div className="auth-art" aria-hidden="true">
        <p>
          A little space
          <br />
          for what matters.
        </p>
      </div>
      <div className="sheet">
        <div className="badge">{hosted ? <ArrowRight /> : <Mail />}</div>
        {signedIn === null ? (
          <p role="status">Checking your session…</p>
        ) : signedIn ? (
          <div className="stack">
            <h1>You’re already signed in</h1>
            <p>
              Continue with the account open in this browser, or sign out to use
              a different one.
            </p>
            {error && <p role="alert">{error}</p>}
            <Button
              disabled={busy}
              onClick={() => window.location.replace("/recommendations/")}
            >
              Open Planify <ArrowRight />
            </Button>
            <Button variant="outline" disabled={busy} onClick={switchAccount}>
              Sign out and switch accounts
            </Button>
          </div>
        ) : hosted ? (
          <div className="stack">
            <h1>{register ? "Join LifeSync" : "Welcome back"}</h1>
            <p>Your first sign-in creates a LifeSync account.</p>
            {providers === null ? (
              <p role="status">Checking sign-in options…</p>
            ) : (
              <>
                {providers.includes("google") && (
                  <Button disabled={busy} onClick={() => signIn("google")}>
                    Continue with Google <ArrowRight />
                  </Button>
                )}
                {providers.includes("github") && (
                  <Button
                    variant={providers.includes("google") ? "ghost" : "outline"}
                    disabled={busy}
                    onClick={() => signIn("github")}
                  >
                    Continue with GitHub
                  </Button>
                )}
                {opening && (
                  <small role="status">
                    Opening {opening === "github" ? "GitHub" : "Google"}{" "}
                    sign-in…
                  </small>
                )}
                {!providers.length && (
                  <>
                    <p role="alert">
                      Sign-in options are unavailable. Try again or explore the
                      demo below.
                    </p>
                    <Button disabled={busy} onClick={() => restart()}>
                      Retry
                    </Button>
                  </>
                )}
                {providers.includes("google") && (
                  <small>
                    Use your Google account, including Gmail. Returning users
                    can keep their original sign-in method.
                  </small>
                )}
              </>
            )}
            {error && <p role="alert">{error}</p>}
            <small>
              By continuing, you agree to the <TermsLink />.{" "}
              <Link
                href="/privacy/"
                target="_blank"
                rel="noopener noreferrer"
                className="underline"
              >
                Privacy Policy
              </Link>
            </small>
            <p>
              Hosted pilot · Use fictional records. Saved entries are stored
              online.
            </p>
          </div>
        ) : (
          <>
            <h1>
              {sent
                ? localMail
                  ? "Get your local code"
                  : "Check your inbox"
                : register
                  ? "Create your account"
                  : "Welcome back"}
            </h1>
            <p>
              {localMail ? (
                sent ? (
                  <>
                    Run <code>python local.py code</code> in the LifeSync
                    terminal, then enter the code for {email}. No email leaves
                    this computer.
                  </>
                ) : (
                  <>
                    Use the same email each time. This local installation keeps
                    your records on this computer and delivers codes to the
                    LifeSync terminal.
                  </>
                )
              ) : sent ? (
                `Enter the one-time code sent to ${email}.`
              ) : (
                "We’ll email you a one-time code to " +
                (register ? "create your LifeSync account." : "sign you in.")
              )}
            </p>
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                void submit(sent);
              }}
            >
              {sent ? (
                <label>
                  Verification code
                  <input
                    autoComplete="one-time-code"
                    maxLength={10}
                    disabled={busy}
                    inputMode="numeric"
                    pattern="[0-9]{6,10}"
                    required
                    value={code}
                    onChange={(e) => setCode(e.target.value)}
                  />
                </label>
              ) : (
                <label>
                  Email address
                  <input
                    type="email"
                    disabled={busy}
                    autoComplete="email"
                    placeholder="you@example.com"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </label>
              )}
              {error && <p role="alert">{error}</p>}
              {register && !sent && (
                <small>
                  By selecting Send code, you agree to the <TermsLink />.
                </small>
              )}
              <Button disabled={busy}>
                {busy ? "Please wait…" : sent ? "Verify code" : "Send code"}
                <ArrowRight />
              </Button>
            </form>
            {sent ? (
              <div className="row">
                <Button
                  variant="ghost"
                  disabled={busy}
                  onClick={() => {
                    setSent(false);
                    setError("");
                  }}
                >
                  Change email
                </Button>
                <Button
                  variant="ghost"
                  disabled={busy || cooldown > 0}
                  onClick={() => submit(false)}
                >
                  Resend code{cooldown > 0 ? " (" + cooldown + "s)" : ""}
                </Button>
              </div>
            ) : (
              <p>
                {register ? "Already registered? " : "New to LifeSync? "}
                <Link href={register ? "/login/" : "/register/"}>
                  {register ? "Log in" : "Create account"}
                </Link>
              </p>
            )}
          </>
        )}
        <Link href="/demo/recommendations/">Explore the demo →</Link>
        {((!hosted && (!register || sent)) || signedIn !== false) && (
          <small className="mt-4 block">
            <TermsLink />
          </small>
        )}
      </div>
    </main>
  );
}
