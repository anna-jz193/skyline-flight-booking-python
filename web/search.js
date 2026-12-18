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
      results.append(item);
    }

    message.textContent = data.count === 1 ? "1 flight found." : `${data.count} flights found.`;
  } catch (error) {
    message.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});