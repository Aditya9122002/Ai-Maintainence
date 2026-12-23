// All text from the server is shown with textContent, never innerHTML, so it can't run as code.
const $ = (id) => document.getElementById(id);
let key = sessionStorage.getItem("key") || ""; // forgotten when the tab closes

async function call(path, body) {
  const options = { headers: { "X-API-Key": key } };
  if (body) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Can't reach the server. Check that it is running.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof data.detail === "string" ? data.detail : "the input is not valid";
    throw new Error(`Refused (${response.status}): ${detail}`);
  }
  return data;
}

function say(id, text, bad = false) {
  $(id).textContent = text;
  $(id).classList.toggle("bad", bad);
}

function element(tag, text, className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

async function showDrafts() {
  const drafts = await call("/drafts");
  $("no-drafts").hidden = drafts.length > 0;
  $("drafts").replaceChildren(
    ...drafts.map((draft) => {
      const item = document.createElement("li");
      const buttons = element("div", "", "row");
      for (const [label, approve] of [["Approve", true], ["Reject", false]]) {
        const button = element("button", label, approve ? "" : "plain");
        // Shown to everyone on purpose: the server decides who may approve, not this page.
        button.onclick = () => decide(draft.draft_id, approve, buttons);
        buttons.append(button);
      }
      item.append(
        element("strong", `${draft.equipment_id}: ${draft.problem}`),
        element("div", `Work to do: ${draft.action}`),
        element("div", `Drafted by ${draft.created_by}`, "small muted"),
        buttons,
      );
      return item;
    }),
  );
}

async function decide(id, approve, buttons) {
  for (const button of buttons.children) button.disabled = true;
  try {
    const { status } = await call(`/drafts/${id}/decision`, { approve });
    say("decision-message", status === "approved" ? "Approved and saved as a work order." : "Rejected.");
  } catch (error) {
    say("decision-message", error.message, true);
  }
  await showDrafts().catch((error) => say("decision-message", error.message, true));
}

async function open() {
  const user = await call("/me");
  const machines = await call("/equipment");
  $("equipment").replaceChildren(...machines.map((m) => new Option(`${m.name} (${m.id})`, m.id)));
  $("user").textContent = `${user.name}, ${user.role}`;
  await showDrafts();
  $("login").hidden = true;
  $("app").hidden = $("who").hidden = false;
}

$("login-form").onsubmit = async (event) => {
  event.preventDefault();
  key = $("key").value.trim();
  try {
    await open();
    sessionStorage.setItem("key", key);
    $("key").value = "";
    say("login-message", "", true);
  } catch (error) {
    say("login-message", error.message, true);
  }
};

$("signout").onclick = () => {
  sessionStorage.removeItem("key");
  location.reload();
};

$("ask-form").onsubmit = async (event) => {
  event.preventDefault();
  const started = Date.now();
  const seconds = () => Math.round((Date.now() - started) / 1000);
  const tick = () => say("ask-status", `Looking for evidence, ${seconds()} s. This often takes 30 s or more.`);
  tick();
  const timer = setInterval(tick, 1000);
  $("ask-button").disabled = true;
  $("result").hidden = true;
  try {
    const result = await call("/ask", { question: $("question").value });
    $("answer").textContent = result.enough_evidence
      ? result.answer
      : "I don't have enough evidence to answer that.";
    $("answer").classList.toggle("warn", !result.enough_evidence);
    $("sources").textContent = result.sources.length
      ? `Sources: ${result.sources.join(", ")}`
      : "No source was given.";
    const names = {
      query_records: "Repair records",
      search_manuals: "Manuals",
      query_graph: "Knowledge graph",
    };
    const steps = result.steps.map((s) =>
      element("li", s.error ? "The model did not respond properly." : `${names[s.tool] || s.tool}: ${s.input}`),
    );
    $("steps").replaceChildren(...steps);
    $("steps-box").hidden = steps.length === 0;
    $("result").hidden = false;
    clearInterval(timer);
    say("ask-status", `Took ${seconds()} s.`);
  } catch (error) {
    clearInterval(timer);
    say("ask-status", error.message, true);
  }
  $("ask-button").disabled = false;
};

$("to-draft").onclick = () => {
  $("problem").value = $("question").value;
  $("problem").focus();
};

$("draft-form").onsubmit = async (event) => {
  event.preventDefault();
  try {
    await call("/drafts", {
      equipment_id: $("equipment").value,
      problem: $("problem").value,
      action: $("action").value,
    });
    $("problem").value = $("action").value = "";
    say("draft-message", "Sent. An approver has to accept it before it becomes a work order.");
    await showDrafts();
  } catch (error) {
    say("draft-message", error.message, true);
  }
};

if (key) open().catch(() => sessionStorage.removeItem("key"));
