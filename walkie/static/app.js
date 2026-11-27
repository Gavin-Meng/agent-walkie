import { Capture } from "./capture.js";

const $ = (id) => document.getElementById(id);
if (location.hash) {
  sessionStorage.setItem("walkie-token", location.hash.slice(1));
  history.replaceState(null, "", "/");
}
const token = sessionStorage.getItem("walkie-token");
const hidden = (id, value) => { $(id).hidden = value; };
const setNotice = (message = "") => { $("notice").textContent = message; };
const capture = new Capture();

let view = "";
let rows = [];
let selected = null;
let proposal = null;
let mode = "idle";
let processing = null;
let clipTimer = null;
let cursor = 0;
let connected = false;
let sending = false;
let draftVersion = 0;
let previewVersion = 0;
let captured = null;
let applied = null;
let suggestion = null;
let optimizing = null;
const runtime = new Map();

async function api(path, data, signal) {
  const headers = { "X-Walkie-Token": token };
  let body;
  if (data instanceof ArrayBuffer) {
    body = data;
    headers["Content-Type"] = "audio/wav";
  } else if (data !== undefined) {
    body = JSON.stringify(data);
    headers["Content-Type"] = "application/json";
  }
  const response = await fetch(path, { method: body ? "POST" : "GET", headers, body, signal });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Request failed.");
  return result;
}

function controls() {
  const idle = mode === "idle";
  $("record").disabled = !idle && mode !== "recording";
  $("record").firstChild.nodeValue = mode === "recording" ? "Stop " : "Record ";
  $("refresh").disabled = !idle || Boolean(proposal);
  $("preview").disabled = !idle || !connected || !view;
  $("confirm").disabled = !idle || !connected || !proposal || sending;
  $("audio-file").disabled = !idle;
  $("transcript").disabled = !idle;
  $("optimizer-mode").disabled = !idle;
  $("apply-edit").disabled = !idle;
  for (const button of $("sessions").querySelectorAll("button")) button.disabled = !idle;
}

function connection(value) {
  connected = value;
  $("connection").textContent = value ? "Codex connected" : "Codex disconnected";
  $("connection").dataset.connected = value;
  hidden("reconnect", value);
  controls();
}

function setMode(value) {
  mode = value;
  controls();
}

function sessionState(row) {
  const current = runtime.get(row.id) || row;
  if (current.status === "active") {
    if (current.flags?.includes("waitingOnApproval")) return "Awaiting approval";
    if (current.flags?.includes("waitingOnUserInput")) return "Awaiting input";
    return "Active";
  }
  return { idle: "Idle", notLoaded: "Stored", systemError: "Server error" }[current.status] || "Unknown";
}

function drawRows() {
  const list = $("sessions");
  const focusedThread = list.contains(document.activeElement) ? document.activeElement.dataset.threadId : null;
  list.replaceChildren();
  for (const [i, row] of rows.entries()) {
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "session";
    button.title = row.id;
    button.dataset.threadId = row.id;
    button.setAttribute("aria-pressed", row.id === selected);
    for (const [name, label] of [["index", i + 1], ["title", row.name], ["state", sessionState(row)]]) {
      const span = document.createElement("span");
      span.className = `session-${name}`;
      span.textContent = label;
      button.append(span);
    }
    button.addEventListener("click", async () => {
      try {
        clearProposal();
        setMode("querying");
        const result = await api("/api/select", { view, thread_id: row.id });
        selected = result.target.id;
        setNotice(`Selected ${result.target.name}.`);
        drawRows();
      } catch (error) {
        setNotice(error.message);
      } finally {
        setMode("idle");
      }
    });
    item.append(button);
    list.append(item);
    if (row.id === focusedThread) button.focus();
  }
  hidden("session-note", rows.length > 0);
  controls();
}

function newView(value) {
  if (value.project) $("project").textContent = value.project;
  view = value.view;
  rows = value.sessions;
  selected = value.selected;
  runtime.clear();
  $("session-note").textContent = rows.length ? "" : "No stored Codex sessions in this project.";
  drawRows();
}

async function refresh(reconnect = false) {
  setMode("querying");
  try {
    newView(await api(reconnect ? "/api/reconnect" : "/api/sessions", reconnect ? {} : undefined));
    connection(true);
    setNotice();
  } catch (error) {
    $("session-note").textContent = error.message;
    hidden("session-note", false);
    setNotice(error.message);
  } finally {
    setMode("idle");
  }
}

function clearProposal() {
  proposal = null;
  hidden("proposal", true);
  controls();
}

function invalidateProposal() {
  const stale = proposal;
  previewVersion += 1;
  clearProposal();
  if (stale) void api("/api/discard", { token: stale.token }).catch(() => {});
}

function stopSuggestions() {
  optimizing?.abort();
  optimizing = null;
  suggestion = null;
  hidden("suggestion", true);
}

function resetDraft() {
  draftVersion += 1;
  captured = null;
  applied = null;
  $("transcript").value = "";
  $("original-text").textContent = "";
  hidden("original", true);
  stopSuggestions();
  invalidateProposal();
}

async function offerEdits(original, editing, revision) {
  stopSuggestions();
  if (editing === "Raw") return;
  const job = new AbortController();
  optimizing = job;
  try {
    const result = await api("/api/optimize", { text: original, mode: editing }, job.signal);
    if (optimizing !== job || job.signal.aborted || draftVersion !== revision) return;
    if (result.patches.length) {
      suggestion = result;
      $("suggestion-text").textContent = result.text;
      $("suggestion-note").textContent = result.patches.map((edit) => edit.evidence).join(" · ");
      hidden("suggestion", false);
    }
  } catch {
    // The editable transcript is already available.
  } finally {
    if (optimizing === job) optimizing = null;
  }
}

function renderPreview(result) {
  if (result.sessions) {
    newView(result);
    const active = result.sessions.filter((row) => row.status === "active").map((row) => row.name);
    if (result.kind === "list_active") {
      setNotice(active.length ? `Active (${active.length}): ${active.join(", ")}` : "No active sessions on this server.");
    } else {
      setNotice(`${result.count} sessions. ${active.length} active on this server.`);
    }
  } else if (result.kind === "select_session") {
    selected = result.target.id;
    drawRows();
    setNotice(`Selected ${result.target.name}.`);
  } else if (result.token) {
    proposal = result;
    $("action-title").textContent = {
      "resume_session": "Continue existing session",
      "interrupt_turn": "Interrupt active turn",
    }[result.kind] || "Send task";
    $("target").textContent = result.target.name;
    $("thread-id").textContent = result.turn_id ? `${result.target.id} / ${result.turn_id}` : result.target.id;
    $("workflow").textContent = [...(result.scenarios || []), ...(result.skills || [])].join(" · ");
    hidden("workflow", !$("workflow").textContent);
    $("payload").textContent = result.prompt;
    $("confirm").textContent = result.kind === "send_task" ? "Send" :
      result.kind === "interrupt_turn" ? "Confirm interrupt" : "Confirm and send";
    hidden("proposal", false);
    setNotice("Check the session and task before sending.");
  } else {
    setNotice(result.message);
  }
}

async function prepare(signal) {
  const version = ++previewVersion;
  const revision = draftVersion;
  const sessionView = view;
  clearProposal();
  const data = { text: $("transcript").value, view };
  if (applied && applied.text === data.text) {
    data.text = applied.original;
    data.mode = applied.mode;
    data.patches = applied.patches;
  }
  const result = await api("/api/preview", data, signal);
  if (!signal?.aborted && draftVersion === revision && version === previewVersion && view === sessionView) renderPreview(result);
}

async function manualPreview() {
  const job = new AbortController();
  processing = job;
  setMode("querying");
  try {
    await prepare(job.signal);
  } catch (error) {
    if (!job.signal.aborted) setNotice(error.message);
  } finally {
    if (processing === job) {
      processing = null;
      setMode("idle");
    }
  }
}

async function transcribe(bytes, job) {
  setMode("transcribing");
  setNotice("Transcribing on this computer…");
  try {
    const result = await api("/api/transcribe", bytes, job.signal);
    if (job.signal.aborted) return;
    captured = result.text;
    $("transcript").value = captured;
    $("original-text").textContent = captured;
    hidden("original", false);
    const revision = draftVersion;
    processing = null;
    setMode("idle");
    setNotice("Transcript ready.");
    void offerEdits(captured, $("optimizer-mode").value, revision);
    if (view && connected) {
      void prepare(job.signal).catch((error) => {
        if (draftVersion === revision) setNotice(error.message);
      });
    }
  } catch (error) {
    if (!job.signal.aborted) setNotice(error.message);
  } finally {
    if (processing === job) {
      processing = null;
      setMode("idle");
    }
  }
}

async function toggleRecord() {
  if (mode === "recording") {
    clearTimeout(clipTimer);
    await transcribe(capture.end(), processing);
    return;
  }
  if (mode !== "idle") return;
  const job = new AbortController();
  processing = job;
  resetDraft();
  setMode("requesting");
  setNotice("Opening microphone…");
  try {
    await api("/api/discard", {}, job.signal);
    await capture.start(job.signal);
    if (job.signal.aborted) return;
    setMode("recording");
    setNotice("Recording. Press F8 to stop or Esc to discard.");
    clipTimer = setTimeout(() => { if (mode === "recording") void toggleRecord(); }, 29500);
  } catch (error) {
    if (!job.signal.aborted) {
      processing = null;
      setMode("idle");
      setNotice(error.message);
    }
  }
}

function cancel() {
  if (mode === "querying" && !processing) return;
  clearTimeout(clipTimer);
  processing?.abort();
  processing = null;
  capture.cancel();
  resetDraft();
  void api("/api/discard", {}).catch(() => {});
  setMode("idle");
  setNotice("Input discarded.");
}

async function confirm() {
  if (!proposal || mode !== "idle" || sending) return;
  const request = proposal;
  const revision = ++draftVersion;
  const sessionView = view;
  sending = true;
  stopSuggestions();
  clearProposal();
  try {
    const result = await api("/api/confirm", { token: request.token });
    if (revision === draftVersion && sessionView === view) {
      selected = result.selected;
      drawRows();
      setNotice(result.kind === "interrupt_turn" ? `Codex accepted interrupt for ${result.turn.id}.` :
        `Codex acknowledged turn ${result.turn.id}.`);
    }
  } catch (error) {
    if (revision === draftVersion) setNotice(error.message);
  } finally {
    sending = false;
    controls();
  }
}

function drawEvent(event) {
  const row = rows.find((candidate) => candidate.id === event.thread_id);
  if (event.type === "thread/status/changed") {
    runtime.set(event.thread_id, event);
    return true;
  }
  const label = row?.name || event.thread_id;
  const details = {
    "turn/started": "Turn started",
    "turn/completed": `Turn finished · ${event.status}`,
    "native_request": "Codex requires native input. Check the connected Codex client.",
    "item/completed": event.text,
    "error": event.will_retry ? "Codex reported an error and is retrying." : "Codex reported an error.",
  };
  if (details[event.type]) {
    const item = document.createElement("li");
    item.textContent = `${label} · ${details[event.type]}`;
    item.dataset.eventType = event.type;
    item.dataset.turnId = event.turn_id || "";
    $("activity").prepend(item);
    if ($("activity").childElementCount > 16) $("activity").lastElementChild.remove();
    hidden("activity-note", true);
  }
  return false;
}

async function poll() {
  try {
    const state = await api(`/api/state?after=${cursor}`);
    connection(state.connected);
    let changed = false;
    for (const event of state.events) {
      cursor = event.seq;
      changed = drawEvent(event) || changed;
    }
    if (changed) drawRows();
  } catch {
    connection(false);
  } finally {
    setTimeout(poll, 500);
  }
}

$("record").addEventListener("click", toggleRecord);
$("cancel").addEventListener("click", cancel);
$("refresh").addEventListener("click", () => refresh());
$("reconnect").addEventListener("click", () => { if (mode === "idle") void refresh(true); });
$("preview").addEventListener("click", manualPreview);
$("confirm").addEventListener("click", confirm);
$("transcript").addEventListener("input", () => {
  draftVersion += 1;
  applied = null;
  stopSuggestions();
  invalidateProposal();
  setNotice("Command changed. Review it before sending.");
});
$("optimizer-mode").addEventListener("change", () => {
  draftVersion += 1;
  stopSuggestions();
  if (applied) {
    $("transcript").value = applied.original;
    applied = null;
    invalidateProposal();
  }
  if (captured && $("transcript").value === captured) {
    void offerEdits(captured, $("optimizer-mode").value, draftVersion);
  }
});
$("apply-edit").addEventListener("click", () => {
  if (!suggestion || mode !== "idle" || suggestion.original !== $("transcript").value) return;
  applied = suggestion;
  draftVersion += 1;
  $("transcript").value = applied.text;
  stopSuggestions();
  invalidateProposal();
  if (view && connected) void manualPreview();
});
$("audio-file").addEventListener("change", async (event) => {
  if (!event.target.files.length || mode !== "idle") return;
  const file = event.target.files[0];
  event.target.value = "";
  if (file.size > 964096) {
    setNotice("Audio exceeds the 30-second limit.");
    return;
  }
  const job = new AbortController();
  processing = job;
  resetDraft();
  setMode("transcribing");
  try {
    await api("/api/discard", {}, job.signal);
    await transcribe(await file.arrayBuffer(), job);
  } catch (error) {
    if (processing === job) {
      processing = null;
      setMode("idle");
      setNotice(error.message);
    }
  }
});
window.addEventListener("keydown", (event) => {
  if (event.repeat || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
  if (event.key === "F8" || event.key === "Escape") {
    event.preventDefault();
    if (event.key === "F8") void toggleRecord();
    else cancel();
  }
});
window.addEventListener("pagehide", () => { processing?.abort(); capture.cancel(); stopSuggestions(); });

if (token) {
  await refresh();
  void poll();
} else {
  setMode("locked");
  $("connection").textContent = "Local access required";
  $("session-note").textContent = "Open the full URL shown in the Agent Walkie terminal.";
}
