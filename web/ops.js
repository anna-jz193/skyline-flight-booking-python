const opsForm = document.querySelector("#ops-form");
const opsMessage = document.querySelector("#ops-message");
const opsTable = document.querySelector("#ops-table");
const opsRows = document.querySelector("#ops-rows");
const loadButton = opsForm.querySelector("button");
let busy = false;

async function opsRequest(path, key, method = "GET", body) {
  const headers = { "X-Ops-Key": key };
  const options = { method, headers };

  if (body) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  const response = await fetch(path, options);
  const data = await response.json();

  if (!response.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "Request failed.");
  }

  return data;
}

async function runOperation(work) {
  if (busy) return;

  busy = true;
  loadButton.disabled = true;
  opsMessage.textContent = "Working…";

  try {
    await work();
  } catch (error) {
    opsMessage.textContent = error.message;
  } finally {
    busy = false;
    loadButton.disabled = false;
  }
}

function flightRow(flight, key) {
  const row = document.createElement("tr");
  const values = [
    `${flight.number} · ${flight.origin} → ${flight.destination}`,
    flight.departure_utc,
    `${flight.seats_available}/${flight.capacity}`,
    flight.sales_status,
  ];

  for (const value of values) {
    const cell = document.createElement("td");
    cell.textContent = value;
    row.append(cell);
  }

  const nextStatus = flight.sales_status === "OPEN" ? "PAUSED" : "OPEN";
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = nextStatus === "PAUSED" ? "Pause sales" : "Resume sales";

  button.addEventListener("click", () => runOperation(async () => {
    await opsRequest("/ops/flights/sales", key, "PATCH", {
      number: flight.number,
      departure_utc: flight.departure_utc,
      sales_status: nextStatus,
    });

    opsTable.hidden = true;
    await refreshFlights(key);
    opsMessage.textContent = `${flight.number} sales status: ${nextStatus}`;
  }));

  const action = document.createElement("td");
  action.append(button);
  row.append(action);
  return row;
}

async function refreshFlights(key) {
  const data = await opsRequest("/ops/flights", key);
  opsRows.replaceChildren(...data.flights.map((flight) => flightRow(flight, key)));
  opsTable.hidden = false;
  return data.flights.length;
}

opsForm.addEventListener("submit", (event) => {
  event.preventDefault();

  runOperation(async () => {
    opsTable.hidden = true;
    opsRows.replaceChildren();
    const count = await refreshFlights(opsForm.elements.key.value.trim());
    opsForm.reset();
    opsMessage.textContent = `Flights loaded: ${count}`;
  });
});