"""HTTP adapters only. Domain changes go through owner-scoped services."""

import re
from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import RedirectResponse

from . import coach, cloud_coach, learning, plans
from . import schemas as s
from .common import Failure
from .dependencies import ACTION, CREATE, EDIT, Current, Identity, Pagination
from .sessions import COOKIE, unauthorized

router = APIRouter(prefix="/api/v1")


def browser(response, issued):
    raw, csrf, authenticated = issued
    response.set_cookie(
        COOKIE, raw, secure=True, httponly=True, samesite="lax", path="/"
    )
    return s.Browser(csrf_token=csrf, authenticated=authenticated)


@router.get("/auth/csrf", tags=["Identity"])
def bootstrap(identity: Identity, response: Response) -> s.Browser:
    return browser(response, identity.bootstrap())


@router.get("/auth/providers", tags=["Identity"])
def providers(request: Request) -> list[str]:
    if not request.app.state.settings.oauth_only:
        return []
    return request.app.state.provider.enabled_providers()


@router.post("/auth/github", tags=["Identity"])
def github_start(identity: Identity, data: s.OAuthStart) -> s.OAuthRedirect:
    return s.OAuthRedirect(url=identity.oauth_start(data.zone, "github"))


@router.post("/auth/google", tags=["Identity"])
def google_start(identity: Identity, data: s.OAuthStart) -> s.OAuthRedirect:
    if "google" not in identity.provider.enabled_providers():
        raise Failure(503, "provider_disabled", "Google sign-in unavailable")
    return s.OAuthRedirect(url=identity.oauth_start(data.zone, "google"))


@router.get("/auth/oauth/callback", tags=["Identity"], status_code=303)
def oauth_callback(identity: Identity, request: Request) -> RedirectResponse:
    codes = request.query_params.getlist("code")
    failure = RedirectResponse("/login/?signin=failed", status_code=303)
    if (
        "error" in request.query_params
        or len(codes) != 1
        or not re.fullmatch(r"[a-zA-Z0-9_-]{16,256}", codes[0])
    ):
        return failure
    try:
        issued, new_user = identity.oauth_finish(codes[0])
    except Failure:
        return failure
    response = RedirectResponse(
        "/onboarding/" if new_user else "/recommendations/", status_code=303
    )
    browser(response, issued)
    return response


@router.post("/auth/register", tags=["Identity"], status_code=202)
def register(identity: Identity, data: s.Registration) -> s.Challenge:
    identity.send(data.email, True, data.zone)
    return s.Challenge()


@router.post("/auth/login", tags=["Identity"], status_code=202)
def login(identity: Identity, data: s.Login) -> s.Challenge:
    identity.send(data.email, False, "UTC")
    return s.Challenge()


@router.post("/auth/verify", tags=["Identity"])
def verify(identity: Identity, data: s.Verify, response: Response) -> s.Browser:
    return browser(response, identity.verify(data.code))


@router.post("/auth/logout", tags=["Identity"], status_code=204)
def logout(identity: Identity, response: Response):
    identity.logout()
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="lax")


@router.get("/me", tags=["Account"])
def profile(api: Current) -> s.Profile:
    return api.profile()


@router.patch("/me", tags=["Account"], dependencies=EDIT)
def update_profile(api: Current, data: s.ProfileEdit) -> s.Profile:
    return api.profile(data)


@router.put("/me/consent/ml", tags=["Account"], dependencies=EDIT)
def consent(api: Current, data: s.Consent) -> s.Profile:
    return api.consent(data)


@router.get("/me/preferences", tags=["Account"])
def preferences(api: Current) -> s.Preferences:
    return api.preferences()


@router.post("/me/history/reset", tags=["Account"], dependencies=EDIT)
def reset_history(api: Current, data: s.ResetHistory) -> s.Profile:
    """Confirm RESET and use the profile ETag. Clear history and withdraw learning consent."""
    return api.reset_history()


@router.get("/insights/learning", tags=["Reports"])
def learning_report(api: Current) -> learning.LearningReport:
    """Owner-only descriptive associations, feedback, drift and walk-forward checks."""
    return learning.report(api.repo)


@router.put("/me/preferences", tags=["Account"], dependencies=EDIT)
def replace_preferences(api: Current, data: s.Preferences) -> s.Preferences:
    return api.preferences(data)


def require_coach_session(identity: Identity) -> UUID:
    # Check the session before field validation, without a user transaction during inference.
    subject = identity.authenticate()
    if not subject:
        raise unauthorized()
    return subject


@router.post(
    "/coach",
    tags=["Goals"],
)
def chat(
    data: coach.Chat,
    identity: Identity,
    subject: Annotated[UUID, Depends(require_coach_session, scope="function")],
) -> coach.Reply:
    if data.cloud_consent:
        result = cloud_coach.generate(
            data.message,
            reserve=lambda: identity.reserve_cloud(subject),
            planning=data.mode == "plan",
            consent=data.cloud_consent,
        )
        return result.model_copy(
            update={"comparison": coach.study.compare(data.study_history)}
        )
    return coach.draft(data)


@router.get("/goals", tags=["Goals"])
def goals(api: Current, page: Pagination) -> list[s.Goal]:
    return api.listing("goals", page)


@router.post("/goals", tags=["Goals"], dependencies=CREATE, status_code=201)
def create_goal(api: Current, data: s.GoalCreate) -> s.Goal:
    """Save reviewed steps as open tasks. No time slots are booked."""
    return api.create_goal(data)


@router.get("/goals/{item}", tags=["Goals"])
def goal(api: Current, item: UUID) -> s.Goal:
    return api.get("goals", item)


@router.delete("/goals/{item}", tags=["Goals"], dependencies=EDIT, status_code=204)
def remove_goal(api: Current, item: UUID):
    """Remove the roadmap and keep its tasks, recorded work and calendar blocks."""
    api.delete("goals", item)


@router.get("/tasks", tags=["Tasks"])
def list_tasks(api: Current, page: Pagination) -> list[s.Task]:
    return api.listing("tasks", page)


@router.post("/tasks", tags=["Tasks"], dependencies=CREATE, status_code=201)
def create_task(api: Current, data: s.TaskCreate) -> s.Task:
    return api.command("tasks", data)


@router.get("/tasks/{item}", tags=["Tasks"])
def get_task(api: Current, item: UUID) -> s.Task:
    return api.get("tasks", item)


@router.delete("/tasks/{item}", tags=["Tasks"], dependencies=EDIT, status_code=204)
def delete_task(api: Current, item: UUID):
    api.delete("tasks", item)


@router.patch("/tasks/{item}", tags=["Tasks"], dependencies=EDIT)
def edit_task(api: Current, item: UUID, data: s.TaskEdit) -> s.Task:
    return api.edit("tasks", item, data)


@router.get("/commitments", tags=["Commitments"])
def list_commitments(api: Current, page: Pagination) -> list[s.Commitment]:
    return api.listing("commitments", page)


@router.post("/commitments", tags=["Commitments"], dependencies=CREATE, status_code=201)
def create_commitment(api: Current, data: s.Commit) -> s.Commitment:
    return api.command("commitments", data)


@router.get("/commitments/{item}", tags=["Commitments"])
def get_commitment(api: Current, item: UUID) -> s.Commitment:
    return api.get("commitments", item)


@router.delete(
    "/commitments/{item}", tags=["Commitments"], dependencies=EDIT, status_code=204
)
def delete_commitment(api: Current, item: UUID):
    api.delete("commitments", item)


@router.patch("/commitments/{item}", tags=["Commitments"], dependencies=EDIT)
def edit_commitment(api: Current, item: UUID, data: s.Correction) -> s.Commitment:
    return api.correct(item, data)


@router.get("/habits", tags=["Habits"])
def list_habits(api: Current, page: Pagination) -> list[s.Habit]:
    return api.listing("habits", page)


@router.post("/habits", tags=["Habits"], dependencies=CREATE, status_code=201)
def create_habit(api: Current, data: s.HabitCreate) -> s.Habit:
    return api.command("habits", data)


@router.get("/habits/{item}", tags=["Habits"])
def get_habit(api: Current, item: UUID) -> s.Habit:
    return api.get("habits", item)


@router.delete("/habits/{item}", tags=["Habits"], dependencies=EDIT, status_code=204)
def delete_habit(api: Current, item: UUID):
    api.delete("habits", item)


@router.patch("/habits/{item}", tags=["Habits"], dependencies=EDIT)
def edit_habit(api: Current, item: UUID, data: s.HabitEdit) -> s.Habit:
    return api.edit("habits", item, data)


@router.get("/sessions", tags=["Sessions"])
def list_sessions(api: Current, page: Pagination) -> list[s.Session]:
    return api.listing("focus_sessions", page)


@router.post("/sessions", tags=["Sessions"], dependencies=CREATE, status_code=201)
def create_session(api: Current, data: s.Start) -> s.Session:
    return api.command("focus_sessions", data)


@router.get("/sessions/{item}", tags=["Sessions"])
def get_session(api: Current, item: UUID) -> s.Session:
    return api.get("focus_sessions", item)


@router.delete(
    "/sessions/{item}", tags=["Sessions"], dependencies=EDIT, status_code=204
)
def delete_session(api: Current, item: UUID):
    api.delete("focus_sessions", item)


@router.get("/windows", tags=["Windows"])
def list_windows(api: Current, page: Pagination) -> list[s.Window]:
    return api.listing("time_windows", page)


@router.post("/windows", tags=["Windows"], dependencies=CREATE, status_code=201)
def create_window(api: Current, data: s.WindowCreate) -> s.Window:
    return api.command("time_windows", data)


@router.get("/windows/{item}", tags=["Windows"])
def get_window(api: Current, item: UUID) -> s.Window:
    return api.get("time_windows", item)


@router.delete("/windows/{item}", tags=["Windows"], dependencies=EDIT, status_code=204)
def delete_window(api: Current, item: UUID):
    api.delete("time_windows", item)


@router.put("/windows/{item}", tags=["Windows"], dependencies=EDIT)
def edit_window(api: Current, item: UUID, data: s.WindowCreate) -> s.Window:
    return api.edit("time_windows", item, data)


@router.post("/tasks/{item}/events", tags=["Tasks"], dependencies=ACTION)
def task_event(api: Current, item: UUID, data: s.TaskEvent) -> s.Task:
    return api.command("tasks", data, item)


@router.post("/sessions/{item}/actions", tags=["Sessions"], dependencies=ACTION)
def timer_action(api: Current, item: UUID, data: s.Action) -> s.Session:
    return api.command("focus_sessions", data, item)


@router.put("/sessions/{item}/review", tags=["Sessions"], dependencies=EDIT)
def review(api: Current, item: UUID, data: s.Review) -> s.Session:
    """Omit intervals to confirm recorded time. An empty array means zero."""
    return api.review(item, data)


@router.get("/habit-activity/{day}", tags=["Habits"])
def habit_activity(api: Current, day: date, page: Pagination) -> list[s.HabitActivity]:
    """Daily status, individual edit token and up to 30 consecutive days per active habit."""
    return api.habit_activity(day, page)


@router.get("/habits/{item}/logs/{day}", tags=["Habits"])
def habit_status(api: Current, item: UUID, day: date) -> s.HabitLog:
    return api.habit_log(item, day)


@router.put("/habits/{item}/logs/{day}", tags=["Habits"], dependencies=EDIT)
def log_habit(api: Current, item: UUID, day: date, data: s.HabitStatus) -> s.HabitLog:
    return api.habit_log(item, day, data)


@router.delete(
    "/habits/{item}/logs/{day}", tags=["Habits"], dependencies=EDIT, status_code=204
)
def remove_habit_log(api: Current, item: UUID, day: date):
    api.habit_log(item, day, delete=True)


@router.get("/check-ins/{day}", tags=["Wellbeing"])
def check_in(api: Current, day: date) -> s.Entry:
    return api.daily(day)


@router.put("/check-ins/{day}", tags=["Wellbeing"], dependencies=EDIT)
def replace_check_in(api: Current, day: date, data: s.Daily) -> s.Entry:
    """Replace all answers for a date. Omitted sleep, mood, energy or activity is cleared."""
    return api.daily(day, data)


@router.patch("/check-ins/{day}", tags=["Wellbeing"], dependencies=EDIT)
def log_check_in(api: Current, day: date, data: s.Daily) -> s.Entry:
    """Log sleep, mood, energy or activity independently. Null and omitted fields stay unchanged."""
    return api.daily(day, data, partial=True)


@router.delete(
    "/check-ins/{day}", tags=["Wellbeing"], dependencies=EDIT, status_code=204
)
def remove_check_in(api: Current, day: date):
    api.daily(day, delete=True)


@router.get("/sessions/{item}/forecast", tags=["Predictions"])
def productivity_forecast(api: Current, item: UUID) -> s.Forecast:
    """Expected confirmed focus minutes for the original session window."""
    return api.forecast(item, "focus")


@router.get("/commitments/{item}/forecast", tags=["Predictions"])
def completion_forecast(api: Current, item: UUID) -> s.Forecast:
    """Probability of finishing the task by the frozen local day boundary."""
    return api.forecast(item, "completion")


@router.put(
    "/sessions/{item}/forecast/feedback", tags=["Predictions"], dependencies=EDIT
)
def rate_focus(api: Current, item: UUID, data: s.ForecastFeedback) -> s.Forecast:
    """Rate the estimate using its current ETag. Null clears the rating."""
    return api.rate(item, "focus", data)


@router.put(
    "/commitments/{item}/forecast/feedback", tags=["Predictions"], dependencies=EDIT
)
def rate_completion(api: Current, item: UUID, data: s.ForecastFeedback) -> s.Forecast:
    return api.rate(item, "completion", data)


@router.get("/insights/patterns", tags=["Reports"])
def patterns(
    api: Current, period: Literal["week", "month"], start: date | None = None
) -> s.Patterns:
    """Recorded local start hours and forecast losses among observed outcomes."""
    return api.patterns(period, start)


@router.get("/dashboard", tags=["Reports"])
def dashboard(
    api: Current, day: Annotated[date | None, Query(alias="date")] = None
) -> s.Report:
    return api.report("day", day)


@router.get("/insights", tags=["Reports"])
def insights(
    api: Current, period: Literal["week", "month"], start: date | None = None
) -> s.Report:
    """Calendar period containing start, defaulting to the user's current local day."""
    return api.report(period, start)


@router.get("/recommendations", tags=["Planning"])
def recommendations(
    api: Current, task_id: Annotated[list[UUID], Query(min_length=1, max_length=50)]
) -> s.Recommendations:
    """Preview feasible work today. Repeat task_id for multiple tasks. Nothing is booked."""
    return plans.today(api, task_id)


@router.post("/plans/preview", tags=["Planning"])
def preview(api: Current, data: plans.Selection) -> plans.Preview:
    """Compare a day or seven days with priority first. No bookings are made."""
    return plans.Planner(api, data).preview()


@router.post(
    "/plans/decisions", tags=["Planning"], dependencies=CREATE, status_code=204
)
def decide(api: Current, data: plans.Decision):
    """Approve the selected times atomically. Omitting a suggestion rejects it."""
    plans.decide(api, data)


@router.get("/plans", tags=["Planning"])
def bookings(api: Current, page: Pagination) -> list[plans.Booking]:
    return api.listing("scheduled", page)


@router.get("/plans/{item}", tags=["Planning"])
def booking(api: Current, item: UUID) -> plans.Booking:
    return api.get("scheduled", item)


@router.delete("/plans/{item}", tags=["Planning"], dependencies=EDIT, status_code=204)
def release(api: Current, item: UUID):
    """Release a future block without changing its task, deadline or commitment."""
    plans.release(api, item)


@router.put("/plans/{item}/feedback", tags=["Planning"], dependencies=EDIT)
def rate_plan(api: Current, item: UUID, data: s.ForecastFeedback) -> plans.Booking:
    """Rate the chosen time or clear your rating. Use the booking ETag."""
    return api.rate_plan(item, data.rating)
