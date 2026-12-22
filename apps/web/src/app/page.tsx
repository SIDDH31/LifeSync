"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { accountPath } from "@/lib/account";
import {
  ArrowRight,
  ChevronDown,
  CheckCircle2,
  Lock,
  CalendarDays,
  Sun,
  BookOpen,
  Timer,
  Target,
  RotateCcw,
  ListTodo,
  PanelLeft,
  MessageCircle,
  Moon,
  Leaf,
  Clock3,
} from "lucide-react";
import { Brand, Theme, PlanifyMark } from "@/components/brand";
import { PlanningNotice } from "@/components/terms";
import { Origin } from "@/components/ui/origin";
import "./landing.css";
function DayPreview() {
  return (
    <div
      className="day-preview"
      role="img"
      aria-label="Sample day with a morning schedule and focus timer"
    >
      <aside>
        <div>
          <PlanifyMark /> Planify <PanelLeft />
        </div>
        {(
          [
            ["Today", Sun],
            ["Planner", CalendarDays],
            ["Tasks", ListTodo],
            ["Goals", Target],
            ["Habits", Leaf],
            ["Focus", Timer],
          ] as const
        ).map(([label, Icon]) => (
          <div key={label}>
            <Icon />
            {label}
          </div>
        ))}
      </aside>
      <div className="day-main">
        <div className="row">
          <span className="dateline">Monday, June 8</span>
          <small>Sample day</small>
        </div>
        <div className="morning">Good morning, Alex.</div>
        <div className="day-grid">
          <div>
            <strong>Today’s plan</strong>
            {[
              "Review project notes",
              "Write first draft",
              "Team check-in",
              "Take a walk",
            ].map((task, i) => (
              <div key={task} className="preview-task">
                <time>{["08:30", "09:00", "10:30", "11:15"][i]}</time>
                {i === 0 ? <CheckCircle2 /> : <i />}
                <span>{task}</span>
              </div>
            ))}
          </div>
          <div>
            <strong>Focus</strong>
            <div className="sample-ring">25:00</div>
            <small>Write first draft</small>
          </div>
        </div>
      </div>
    </div>
  );
}
const chapters = ["Sort", "Planify", "Schedule"];
const clamp = (x: number) => Math.min(1, Math.max(0, x));
function Story({
  active,
  pinned,
  jump,
}: {
  active: number;
  pinned: boolean;
  jump: (i: number) => void;
}) {
  const [meeting, add] = useState(false);
  return (
    <section id="how" aria-label="Planning walkthrough" data-pin={pinned}>
      <div className="stage">
        {pinned && (
          <div className="steps">
            {chapters.map((title, i) => (
              <button
                key={title}
                aria-current={i === active ? "step" : undefined}
                onClick={() => jump(i)}
              >
                <span>0{i + 1}</span> {title}
              </button>
            ))}
          </div>
        )}
        <div className="slides">
          <article className="beat" inert={pinned && active !== 0}>
            <div>
              <span className="dateline">01 &nbsp; / &nbsp; Gather</span>
              <h2>
                Too much to do. <em>Where to begin?</em>
              </h2>
              <p>
                Put deadlines, ideas and the things you can’t move in one place.
              </p>
            </div>
            <div className="loose-papers">
              <small>Sample day</small>
              {[
                "Call the team",
                "Study Python for 90 minutes",
                "Finish Friday’s draft",
                "Read chapter four",
              ].map((line, i) => (
                <div key={line} className="paper-line">
                  <span>0{i + 1}</span>
                  {line}
                  <span>{["14:00", "Tonight", "Friday", "Later"][i]}</span>
                </div>
              ))}
            </div>
          </article>
          <article className="beat" inert={pinned && active !== 1}>
            <div>
              <span className="dateline">02 &nbsp; / &nbsp; Planify</span>
              <h2>
                Start with <em>your words.</em>
              </h2>
              <p>
                Tell Planify the goal, your starting point and the time you
                have. Edit each step before you save it.
              </p>
            </div>
            <div className="paper-scene">
              <small>Sample conversation</small>
              <div className="sample-question">
                I want to learn Python in 30 days. I know the basics and have 90
                minutes every evening.
              </div>
              <div className="sample-reply">
                <Origin kind="ai" />
                <h3>Build a Python reading log</h3>
                {[
                  "Read a small CSV file",
                  "Group entries by author",
                  "Print a weekly summary",
                ].map((label, i) => (
                  <div key={label} className="sample-step">
                    <span>{i + 1}</span>
                    {label}
                    <small>30 min</small>
                  </div>
                ))}
              </div>
            </div>
          </article>
          <article className="beat" inert={pinned && active !== 2}>
            <div>
              <span className="dateline">03 &nbsp; / &nbsp; Schedule</span>
              <h2>
                Make room for <em>real life.</em>
              </h2>
              <p>
                Try adding a meeting. Fixed commitments stay put. You decide
                whether to move the rest.
              </p>
            </div>
            <div className="paper-scene">
              <small>Sample schedule</small>
              <div className="sample-step fixed-block">
                <Lock />
                Lunch <time>12:30</time>
              </div>
              {meeting && (
                <div className="sample-step fixed-block">
                  <Lock />
                  Team meeting <time>14:00</time>
                </div>
              )}
              <div className="sample-step proposed">
                <BookOpen />
                {meeting ? "Reschedule reading" : "Read chapter four"}
                <time>{meeting ? "15:15" : "13:30"}</time>
              </div>
              <p>
                {meeting
                  ? "Reading moves past the meeting to keep a full hour free."
                  : "An open hour after lunch fits the whole chapter."}
              </p>
              <button
                className="text-link"
                aria-pressed={meeting}
                onClick={() => add(!meeting)}
              >
                {meeting ? "Remove meeting" : "Add a 14:00 meeting"}{" "}
                <ArrowRight />
              </button>
            </div>
          </article>
        </div>
      </div>
    </section>
  );
}
function Features({
  index,
  move,
}: {
  index: number;
  move: (i: number) => void;
}) {
  const [reviewed, review] = useState(false);
  return (
    <section id="rhythm">
      <div className="rail-pin">
        <div className="features-title">
          <span className="dateline">Daily rituals</span>
          <h2>
            Find your <em>rhythm.</em>
          </h2>
        </div>
        <div className="ritual-track">
          {[
            [
              "Goals",
              "See the next milestone on a longer journey.",
              <div key="goals" className="milestones">
                {["Choose a route", "Train for 5 km", "Run the race"].map(
                  (s, i) => (
                    <div key={s}>
                      {i === 0 ? (
                        <CheckCircle2 />
                      ) : i === 1 ? (
                        <Target />
                      ) : (
                        <i />
                      )}
                      {s}
                    </div>
                  ),
                )}
              </div>,
            ],
            [
              "Habits",
              "A little progress, one day at a time.",
              <div key="habits" className="dots">
                {["Walk", "Read", "Journal"].map((s, i) => (
                  <div key={s}>
                    {s}
                    <span>
                      {Array.from({ length: 7 }, (_, j) => (
                        <i key={j} data-done={(j + i * 3) % 4 !== 0} />
                      ))}
                    </span>
                  </div>
                ))}
              </div>,
            ],
            [
              "Focus",
              "Count the time you actually spent.",
              <div key="focus" className="sample-timer">
                <div className="sample-ring">{reviewed ? "47m" : "03:00"}</div>
                <button
                  onFocus={(e) => {
                    if (
                      e.currentTarget.matches(":focus-visible") &&
                      matchMedia(
                        "(min-width:881px) and (min-height:760px) and (prefers-reduced-motion:no-preference)",
                      ).matches
                    )
                      move(2);
                  }}
                  onClick={() => review(!reviewed)}
                >
                  {reviewed ? "Reset timer" : "Review 47m"}
                </button>
              </div>,
            ],
            [
              "Check-in",
              "Notice how sleep and energy change together.",
              <div key="check" className="sample-check">
                <Moon /> Sleep <time>7h 30m</time>
                <Sun /> Energy <time>4 / 5</time>
                <Clock3 /> Check-in <time>08:00</time>
              </div>,
            ],
          ].map(([name, desc, visual]) => (
            <article className="ritual" key={String(name)}>
              <small>Sample · {name}</small>
              {visual}
              <h3>{name}</h3>
              <p>{desc}</p>
            </article>
          ))}
        </div>
        <div className="rail-dots">
          {["Goals", "Habits", "Focus", "Check-in"].map((x, i) => (
            <button
              key={x}
              aria-label={"Show " + x}
              aria-pressed={index === i}
              onClick={() => move(i)}
            />
          ))}
        </div>
      </div>
    </section>
  );
}
function Clarity() {
  const [ml, toggle] = useState(false);
  return (
    <>
      <section className="editorial" id="intelligence">
        <span className="dateline">Behind the plan</span>
        <h2>
          Know where every <em>suggestion</em> comes from.
        </h2>
        <div className="origins">
          <article>
            <Origin kind="ai" />
            <h3>From your words</h3>
            <p>
              When available, local AI turns what you describe into steps. Check
              the details and change what doesn’t fit.
            </p>
          </article>
          <article>
            <Origin kind="ml" />
            <h3>From past outcomes</h3>
            <p>
              Personal estimates require permission, enough reviewed history and
              a validated model.
            </p>
            <button
              className="text-link"
              aria-expanded={ml}
              onClick={() => toggle(!ml)}
            >
              How ML works <ChevronDown />
            </button>
            {ml && (
              <p>
                Models compare known inputs with later outcomes. An estimate can
                be wrong. Optional Study tips use research comparisons
                separately.
              </p>
            )}
          </article>
          <article>
            <Origin kind="rule" />
            <h3>From your calendar</h3>
            <p>
              Rules use your deadlines, available time and breaks. You can still
              draft a plan when AI is unavailable.
            </p>
          </article>
        </div>
      </section>
      <section className="editorial" id="faq">
        <div>
          <span className="dateline">Privacy &amp; FAQ</span>
          <h2>
            Your day, <em>your data.</em>
          </h2>
          <p>
            Each account has its own records. Personal modeling is optional. You
            can turn it off and reset your behavioral history in settings.
          </p>
        </div>
        <div>
          {[
            [
              "Can I try LifeSync without an account?",
              "Yes. Explore the demo with sample records. Changes last only while the demo is open.",
            ],
            [
              "What does Planify remember?",
              "Your chat clears when you leave. Review your draft and save the steps you want to keep first.",
            ],
            [
              "Does LifeSync change my calendar?",
              "No. You review schedule suggestions before booking time. Fixed commitments stay in place.",
            ],
            [
              "What counts as productivity?",
              "Confirmed focus minutes and the share of commitments you kept are reported separately. There is no combined score.",
            ],
          ].map(([q, a]) => (
            <details key={q}>
              <summary>
                {q}
                <ChevronDown />
              </summary>
              <p>{a}</p>
            </details>
          ))}
        </div>
      </section>
    </>
  );
}
export default function Landing() {
  const main = useRef<HTMLElement>(null);
  const [run, restart] = useState(0);
  const [pin, setPin] = useState(false);
  const [step, setStep] = useState(0);
  const [feature, setFeature] = useState(0);
  useEffect(() => {
    const root = main.current!;
    const header = root.querySelector("header")!;
    const how = root.querySelector<HTMLElement>("#how")!;
    const rail = root.querySelector<HTMLElement>("#rhythm")!;
    const end = root.querySelector<HTMLElement>(".finale")!;
    const chapters = Array.from(root.querySelectorAll(":scope > section"));
    const counter = root.querySelector<HTMLElement>(".scene-count")!;
    const motion = matchMedia("(prefers-reduced-motion: no-preference)");
    const hasRoom = matchMedia(
      "(min-height: 740px), (min-width: 881px) and (min-height: 640px)",
    );
    let raf = 0,
      last = 0;
    function update() {
      raf = 0;
      const h = innerHeight,
        y = scrollY;
      const section = chapters.filter(
        (el) => el.getBoundingClientRect().top <= h * 0.45,
      ).length;
      const max = document.documentElement.scrollHeight - h;
      const rect = how.getBoundingClientRect(),
        row = rail.getBoundingClientRect(),
        closing = end.getBoundingClientRect();
      const pinned = motion.matches && hasRoom.matches;
      const position = clamp(-rect.top / Math.max(1, rect.height - h)) * 3;
      const i = Math.min(2, Math.floor(position));
      const progress = clamp((position - i) * 1.55);
      const track = clamp(-row.top / Math.max(1, row.height - h));
      const offset = Math.max(
        0,
        rail.querySelector(".ritual-track")!.scrollWidth - rail.clientWidth,
      );
      header.dataset.scrolled = String(y > 40);
      if (Math.abs(y - last) > 6 || !y) {
        header.dataset.hidden = String(motion.matches && y > 160 && y > last);
        last = y;
      }
      counter.textContent =
        "0" +
        Math.max(1, section + (section > 2 ? 2 : section === 2 ? i : 0)) +
        " / 08";
      counter.hidden = !pinned || y < h * 0.85 || section >= 6;
      root.style.setProperty("--read", String(clamp(y / Math.max(1, max))));
      root.style.setProperty(
        "--lift",
        String(motion.matches ? clamp(y / (h * 0.7)) : 0),
      );
      how.style.setProperty("--scatter", String(pinned ? 1 - progress : 0));
      how.style.setProperty(
        "--answer",
        String(pinned ? clamp((progress - 0.42) * 3) : 1),
      );
      how.style.setProperty(
        "--show",
        String(pinned ? clamp(progress * 2.3) : 1),
      );
      rail.style.setProperty("--offset", -track * offset + "px");
      end.style.setProperty(
        "--set",
        String(motion.matches ? clamp(1 - closing.top / h) : 1),
      );
      setStep(i);
      setPin(pinned);
      setFeature(Math.round(track * 3));
    }
    function queue() {
      if (!raf) raf = requestAnimationFrame(update);
    }
    update();
    window.addEventListener("scroll", queue, { passive: true });
    window.addEventListener("resize", queue);
    motion.addEventListener("change", queue);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", queue);
      window.removeEventListener("resize", queue);
      motion.removeEventListener("change", queue);
    };
  }, [run]);
  function seek(id: string, fraction: number) {
    const rect = document.getElementById(id)!.getBoundingClientRect();
    window.scrollTo({
      top: scrollY + rect.top + (rect.height - innerHeight) * fraction,
      behavior: "instant",
    });
  }
  function replay() {
    window.scrollTo({ top: 0, behavior: "instant" });
    main.current
      ?.querySelector<HTMLElement>("header a")
      ?.focus({ preventScroll: true });
    restart((v) => v + 1);
  }
  return (
    <main className="landing" ref={main}>
      <header data-scrolled="false">
        <div className="home-nav row">
          <Brand />
          <nav aria-label="Product">
            <a href="#how">How it works</a>
            <a href="#rhythm">Features</a>
            <a href="#faq">FAQ</a>
          </nav>
          <div className="row">
            <Theme />
            <Link href={accountPath("/login/")}>Sign in</Link>
            <Link className="ink-button" href={accountPath("/register/")}>
              Get started <ArrowRight />
            </Link>
          </div>
        </div>
      </header>
      <div className="reading-line" />
      <span className="scene-count" hidden />
      <section className="hero" key={"hero" + run}>
        <div className="landscape" aria-hidden="true" />
        <div className="hero-text">
          <h1>
            <span>
              <b>A calmer way to </b>
            </span>
            <span>
              <b>
                run <em>your day.</em>
              </b>
            </span>
          </h1>
          <p>
            Turn scattered tasks and big goals into a realistic daily plan, with
            time to breathe.
          </p>
          <div className="hero-buttons">
            <Link href={accountPath("/register/")} className="ember-button">
              Start free <ArrowRight />
            </Link>
            <Link href="/demo/recommendations/?mode=ask">
              <MessageCircle />
              Ask Planify
            </Link>
          </div>
        </div>
        <DayPreview />
      </section>
      <Story
        key={"story" + run}
        active={step}
        pinned={pin}
        jump={(i) => seek("how", (i + 0.51) / 3)}
      />
      <Features
        key={"features" + run}
        index={feature}
        move={(i) => seek("rhythm", i / 3)}
      />
      <Clarity key={"explain" + run} />
      <section className="finale">
        <div className="landscape" aria-hidden="true" />
        <h2>
          Start with one <em>honest plan.</em>
        </h2>
        <div className="hero-buttons">
          <Link className="ember-button" href={accountPath("/register/")}>
            Start free <ArrowRight />
          </Link>
          <Link href="/demo/recommendations/">Explore demo</Link>
        </div>
        <button onClick={replay}>
          <RotateCcw />
          Replay story
        </button>
      </section>
      <footer>
        <div className="row">
          <Brand />
          <Link href="/privacy/">Privacy Policy</Link>
          <Link href={accountPath("/login/")}>Sign in</Link>
        </div>
        <PlanningNotice />
      </footer>
    </main>
  );
}
