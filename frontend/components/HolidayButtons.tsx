"use client";
/** Header buttons for the holiday theme; hidden by CSS unless a theme is on. */
export default function HolidayButtons() {
  return (
    <span className="fx-head">
      <button type="button" className="fx-hbtn gift" aria-label="My holiday gifts" title="My gifts" onClick={() => window.dispatchEvent(new Event("fx:gifts"))}>
        <svg viewBox="0 0 24 24" aria-hidden><path d="M20 7h-2.2A3 3 0 0 0 12 4.2 3 3 0 0 0 6.2 7H4a1 1 0 0 0-1 1v3h8V8h2v3h8V8a1 1 0 0 0-1-1ZM9 7a1 1 0 1 1 1-1 1 1 0 0 1-1 1Zm6 0a1 1 0 1 1 1-1 1 1 0 0 1-1 1ZM4 13v7a1 1 0 0 0 1 1h6v-8Zm9 8h6a1 1 0 0 0 1-1v-7h-7Z" /></svg>
      </button>
      <button type="button" className="fx-hbtn music" aria-label="Holiday music" title="Music" onClick={() => window.dispatchEvent(new Event("fx:music"))}>
        <svg viewBox="0 0 24 24" aria-hidden><path d="M9 4v10.3A3.5 3.5 0 1 0 11 17.5V8h7v4.3A3.5 3.5 0 1 0 20 15.5V4Z" /></svg>
      </button>
    </span>
  );
}
