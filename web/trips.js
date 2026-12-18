const tripForm = document.querySelector("#trip-form");
const tripMessage = document.querySelector("#trip-message");
const tripDetails = document.querySelector("#trip-details");
const tripStatus = document.querySelector("#trip-status");
const cancelButton = document.querySelector("#cancel-trip");
const findButton = tripForm.querySelector("button");

const usd = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

let credentials = null;

async function postTrip(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string" ? data.detail : "Check the reference and email."
    );
  }

  return data;
}

function showStatus(status) {
  tripStatus.textContent = `Status: ${status}`;
  cancelButton.hidden = status !== "CONFIRMED";
}

tripForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (findButton.disabled) return;

  findButton.disabled = true;
  credentials = null;
  cancelButton.hidden = true;
  tripDetails.textContent = "";
  tripStatus.textContent = "";
  tripMessage.textContent = "Looking up your booking…";

  const submitted = {
    reference: tripForm.elements.reference.value.trim(),
    email: tripForm.elements.email.value.trim(),
  };

  try {
    const booking = await postTrip("/bookings/lookup", submitted);
    credentials = submitted;

    tripDetails.textContent =
      `${booking.number} · ${booking.origin} → ${booking.destination} · ` +
      `${booking.departure_utc} · Travelers: ${booking.passengers} · ` +
      `Total: ${usd.format(booking.total_cents / 100)}`;

    showStatus(booking.status);
    tripMessage.textContent = "";
  } catch (error) {
    tripMessage.textContent = error.message;
  } finally {
    findButton.disabled = false;
  }
});

cancelButton.addEventListener("click", async () => {
  if (!credentials || cancelButton.hidden || cancelButton.disabled) return;
  if (!window.confirm("Cancel the booking shown above?")) return;

  cancelButton.disabled = true;
  findButton.disabled = true;
  tripMessage.textContent = "Cancelling your booking…";

  try {
    const result = await postTrip("/bookings/cancel", credentials);
    showStatus(result.status);
    tripMessage.textContent = result.changed
      ? "Booking cancelled. Seats restored."
      : "This booking was already cancelled.";
  } catch (error) {
    tripMessage.textContent = error.message;
  } finally {
    cancelButton.disabled = false;
    findButton.disabled = false;
  }
});