const opsForm = document.querySelector("#ops-form");
const opsMessage = document.querySelector("#ops-message");
const opsTable = document.querySelector("#ops-table");
const opsRows = document.querySelector("#ops-rows");
const pager = document.querySelector("#ops-pagination");
const pageLabel = document.querySelector("#ops-page");
const previousButton = document.querySelector("#ops-previous");
const nextButton = document.querySelector("#ops-next");
const loadButton = opsForm.querySelector("button");

let busy = false;
let view = null;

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

function updateButtons() {
  loadButton.disabled = busy;
  previousButton.disabled = busy || !view?.history.length;
  nextButton.disabled = busy || !view?.nextCursor;
}

async function runOperation(work) {
  if (busy) return;

  busy = true;
  updateButtons();
  opsMessage.textContent = "Working…";

  try {
    await work();
  } catch (error) {
    opsMessage.textContent = error.message;
  } finally {
    busy = false;
    updateButtons();
  }
}

function flightRow(flight) {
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
  button.setAttribute("aria-label", `${button.textContent} for ${flight.number}`);

  button.addEventListener("click", () => runOperation(async () => {
    await opsRequest("/ops/flights/sales", view.key, "PATCH", {
      number: flight.number,
      departure_utc: flight.departure_utc,
      sales_status: nextStatus,
    });

    opsTable.hidden = true;
    pager.hidden = true;
    await refreshFlights(view);
    opsMessage.textContent = `${flight.number} sales status: ${nextStatus}`;
  }));

  const action = document.createElement("td");
  action.append(button);
  row.append(action);
  return row;
}

async function refreshFlights({ key, number, cursor, history }) {
  const params = new URLSearchParams({ limit: "50" });
  if (number) params.set("number", number);
  if (cursor) params.set("cursor", cursor);

  const data = await opsRequest(`/ops/flights?${params}`, key);
  view = { key, number, cursor, history, nextCursor: data.next_cursor };
  opsRows.replaceChildren(...data.flights.map(flightRow));
  opsTable.hidden = data.flights.length === 0;
  pager.hidden = data.flights.length === 0 && history.length === 0;
  pageLabel.textContent = `Page ${history.length + 1}`;
  opsMessage.textContent = data.flights.length
    ? `Flights on this page: ${data.flights.length}`
    : "No flights found.";
}

opsForm.addEventListener("submit", (event) => {
  event.preventDefault();

  runOperation(async () => {
    const key = opsForm.elements.key.value.trim() || view?.key;
    const number = opsForm.elements.number.value.trim();
    if (!key) throw new Error("Enter the operations key.");

    opsTable.hidden = true;
    pager.hidden = true;
    opsRows.replaceChildren();
    view = null;
    opsForm.elements.key.required = true;

    await refreshFlights({ key, number, cursor: null, history: [] });
    opsForm.elements.key.value = "";
    opsForm.elements.key.required = false;
  });
});

nextButton.addEventListener("click", () => runOperation(async () => {
  await refreshFlights({
    ...view,
    cursor: view.nextCursor,
    history: [...view.history, view.cursor],
  });
}));

previousButton.addEventListener("click", () => runOperation(async () => {
  await refreshFlights({
    ...view,
    cursor: view.history[view.history.length - 1],
    history: view.history.slice(0, -1),
  });
}));
