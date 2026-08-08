const params = new URLSearchParams(location.search);
const toolId = params.get("tool") || "merge";
const tool = TOOLS.find(t => t.id === toolId) || TOOLS[0];

document.title = tool.title + " — pdf-studio";
document.getElementById("tool-head").innerHTML =
  '<h1 class="hero-title">' + tool.icon + " " + tool.title + "</h1>" +
  '<p class="hero-sub">' + tool.desc + "</p>";
document.getElementById("dz-hint").textContent =
  "Drop " + (tool.multiple ? "one or more files" : "a file") + " to process it locally";

const input = document.getElementById("file-input");
input.accept = tool.accepts;
input.multiple = tool.multiple;

const dropzone = document.getElementById("dropzone");
const fileListEl = document.getElementById("file-list");
const processBtn = document.getElementById("process-btn");
let selected = [];

dropzone.addEventListener("click", () => input.click());
dropzone.addEventListener("dragover", e => { e.preventDefault(); dropzone.classList.add("drag"); });
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("drag"));
dropzone.addEventListener("drop", e => {
  e.preventDefault();
  dropzone.classList.remove("drag");
  addFiles(Array.from(e.dataTransfer.files));
});
input.addEventListener("change", () => { addFiles(Array.from(input.files)); input.value = ""; });

function addFiles(files) {
  const exts = tool.accepts.split(",").map(e => e.trim().toLowerCase());
  const accepted = files.filter(f => exts.some(e => f.name.toLowerCase().endsWith(e)));
  if (accepted.length === 0) {
    toast("No supported files — expected " + tool.accepts, true);
    return;
  }
  const next = tool.multiple ? selected.concat(accepted) : [accepted[0]];
  selected = next;
  renderFileList();
}

function renderFileList() {
  fileListEl.innerHTML = "";
  selected.forEach((f, i) => {
    const row = document.createElement("div");
    row.className = "file-row";
    const name = document.createElement("span");
    name.className = "file-name";
    name.textContent = f.name;
    const size = document.createElement("span");
    size.className = "file-size";
    size.textContent = formatBytes(f.size);
    const remove = document.createElement("button");
    remove.className = "file-remove";
    remove.textContent = "✕";
    remove.dataset.i = String(i);
    row.appendChild(name);
    row.appendChild(size);
    row.appendChild(remove);
    fileListEl.appendChild(row);
  });
  processBtn.disabled = selected.length === 0;
  document.querySelectorAll(".file-remove").forEach(btn => {
    btn.addEventListener("click", () => {
      selected.splice(Number(btn.dataset.i), 1);
      renderFileList();
    });
  });
}

const optionsEl = document.getElementById("options");
if (tool.options.length) {
  optionsEl.innerHTML = tool.options.map(o => {
    if (o.kind === "select") {
      return '<div class="option" data-name="' + o.name + '">' +
        '<label>' + o.label + '</label><select id="opt-' + o.name + '">' +
        o.values.map(v => '<option value="' + v[0] + '"' + (v[0] === o.default ? " selected" : "") + ">" + v[1] + "</option>").join("") +
        "</select></div>";
    }
    return '<div class="option" data-name="' + o.name + '"' + (o.depends ? ' data-depends="' + o.depends + '"' : "") + ">" +
      "<label>" + o.label + '</label><input id="opt-' + o.name + '" type="' + (o.kind === "password" ? "password" : "text") + '" placeholder="' + (o.placeholder || "") + '"></div>';
  }).join("");
}

function syncDepends() {
  document.querySelectorAll("[data-depends]").forEach(el => {
    const [depName, depValue] = el.dataset.depends.split("=");
    const depSel = document.getElementById("opt-" + depName);
    const show = depSel && depSel.value === depValue;
    el.style.display = show ? "" : "none";
    if (!show) el.querySelector("input").value = "";
  });
}
document.querySelectorAll("select").forEach(s => s.addEventListener("change", syncDepends));
syncDepends();

processBtn.addEventListener("click", async () => {
  const options = {};
  tool.options.forEach(o => {
    const el = document.getElementById("opt-" + o.name);
    if (el) options[o.name] = el.value;
  });
  const overlay = document.getElementById("overlay");
  overlay.classList.remove("hidden");
  try {
    const uploaded = await uploadFiles(selected);
    const result = await processFiles(toolId, uploaded, options);
    const files = result.files.map(f => ({ file_id: f.file_id, name: f.name }));
    location.href = "/result.html?tool=" + toolId + "&files=" + encodeURIComponent(JSON.stringify(files));
  } catch (err) {
    toast(err.message, true);
  } finally {
    overlay.classList.add("hidden");
  }
});
