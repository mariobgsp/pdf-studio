function formatBytes(bytes) {
  if (bytes === 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return (bytes / Math.pow(1024, i)).toFixed(1) + " " + units[i];
}

function toast(message, isError = false) {
  const el = document.createElement("div");
  el.className = "toast" + (isError ? " toast-error" : "");
  el.textContent = message;
  document.body.appendChild(el);
  setTimeout(() => el.classList.add("show"), 10);
  setTimeout(() => {
    el.classList.remove("show");
    setTimeout(() => el.remove(), 300);
  }, 3500);
}

async function fetchJSON(url, options) {
  const res = await fetch(url, options);
  let data = null;
  try { data = await res.json(); } catch (_) {}
  if (!res.ok) {
    const msg = (data && data.detail) ? data.detail : "Something went wrong";
    throw new Error(msg);
  }
  return data;
}

async function uploadFiles(files) {
  const results = [];
  for (const file of files) {
    const form = new FormData();
    form.append("file", file);
    const data = await fetchJSON("/api/upload", { method: "POST", body: form });
    results.push({ file_id: data.file.id, name: data.file.name, size: data.file.size, file });
  }
  return results;
}

async function processFiles(toolId, uploaded, options) {
  return fetchJSON("/api/process/" + toolId, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ file_ids: uploaded.map(u => u.file_id), options }),
  });
}
