const form = document.querySelector("#flight-search");
const message = document.querySelector("#search-message");
const results = document.querySelector("#flight-results");
const button = form.querySelector("button");
const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const params = new URLSearchParams(new FormData(form));

  if (!params.get("date")) {
    params.delete("date");
  }

  button.disabled = true;
  results.replaceChildren();
  message.textContent = "Searching…";

  try {
    const response = await fetch(`/flights?${params}`);
    if (!response.ok) {
      throw new Error(`Search failed (HTTP ${response.status}).`);
    }

    const data = await response.json();
    for (const flight of data.flights) {
      const item = document.createElement("li");
      const fare = usd.format(flight.fare_cents / 100);
      item.textContent =
        `${flight.number} · ${flight.origin} → ${flight.destination} · ` +
        `${flight.departure_utc} · ${flight.seats_available} seats · ${fare} per traveler`;
      const bookButton = document.createElement("button");
      bookButton.type = "button";
      bookButton.textContent = "Book";

      const travelers = Number(params.get("passengers"));
      bookButton.addEventListener("click", () => selectFlight(flight, travelers));

      item.append(" ", bookButton);
      results.append(item);
    }

    message.textContent = data.count === 1 ? "1 flight found." : `${data.count} flights found.`;
  } catch (error) {
    message.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});


const bookingPanel = document.querySelector("#booking-panel");
const bookingForm = document.querySelector("#booking-form");
const bookingSummary = document.querySelector("#booking-summary");
const bookingMessage = document.querySelector("#booking-message");
const bookingButton = bookingForm.querySelector("button");

let selection = null;
let submittingBooking = false;

function selectFlight(flight, passengers) {
  if (submittingBooking) return;

  selection = {
    number: flight.number,
    departure_utc: flight.departure_utc,
    passengers,
  };

  const total = usd.format(flight.fare_cents * passengers / 100);
  bookingSummary.textContent =
    `${flight.number} · ${flight.origin} → ${flight.destination} · ` +
    `${flight.departure_utc} · Travelers: ${passengers} · Estimated total: ${total}`;

  bookingForm.reset();
  bookingButton.disabled = false;
  bookingMessage.textContent = "";
  bookingPanel.hidden = false;
  bookingForm.elements.email.focus();
}

bookingForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selection || submittingBooking) return;

  submittingBooking = true;
  bookingButton.disabled = true;
  bookingMessage.textContent = "Confirming your booking…";

  try {
    const response = await fetch("/bookings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...selection,
        email: bookingForm.elements.email.value.trim(),
      }),
    });

    const data = await response.json();

    if (!response.ok) {
      const detail = typeof data.detail === "string"
        ? data.detail
        : "Check your booking details.";
      throw new Error(`Booking failed (${response.status}). ${detail}`);
    }

    bookingMessage.textContent = `Booking confirmed. Reference: ${data.reference}`;
    selection = null;
    results.replaceChildren();
    message.textContent = "Search again to see the updated seat availability.";
  } catch (error) {
    bookingMessage.textContent = error.message;
  } finally {
    submittingBooking = false;
    bookingButton.disabled = selection === null;
  }
});