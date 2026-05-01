from __future__ import annotations

from datetime import date, datetime, timedelta
from io import BytesIO
from typing import Iterable

from icalendar import Calendar, Event
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def make_markdown(itinerary_text: str) -> bytes:
    text = itinerary_text or ""
    return text.encode("utf-8")


def make_pdf(itinerary_text: str, *, title: str = "Itinerary") -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    width, height = letter

    y = height - 48
    c.setFont("Helvetica-Bold", 16)
    c.drawString(48, y, title)
    y -= 28

    c.setFont("Helvetica", 10)
    for line in (itinerary_text or "").splitlines():
        if y < 48:
            c.showPage()
            y = height - 48
            c.setFont("Helvetica", 10)
        c.drawString(48, y, line[:120])
        y -= 14

    c.save()
    return buf.getvalue()


def make_ics(
    *,
    origin: str | None,
    destination: str | None,
    start_date_iso: str | None,
    days: int | None,
    itinerary_text: str | None = None,
) -> bytes:
    """
    Minimal calendar export: one all-day event per trip day.
    (We avoid brittle parsing of the generated itinerary text.)
    """
    cal = Calendar()
    cal.add("prodid", "-//AI Travel Planner//")
    cal.add("version", "2.0")

    if not start_date_iso or not days:
        # nothing to export
        return cal.to_ical()

    start = date.fromisoformat(start_date_iso)
    route = "Trip"
    if origin and destination:
        route = f"{origin} → {destination}"

    for i in range(int(days)):
        d = start + timedelta(days=i)
        ev = Event()
        ev.add("uid", f"{route}-{d.isoformat()}@ai-travel-planner")
        ev.add("summary", f"Day {i+1}: {route}")
        ev.add("dtstart", d)
        ev.add("dtend", d + timedelta(days=1))
        ev.add("dtstamp", datetime.utcnow())
        cal.add_component(ev)

    return cal.to_ical()

