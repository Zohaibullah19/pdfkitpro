const TOOLS = {
  merge:  {label:"Merge PDFs", accept:"application/pdf", multiple:true,
           drop:"Drop PDF files here", hint:"Add two or more PDFs, drag to reorder, then merge.", min:2},
  split:  {label:"Split into ZIP", accept:"application/pdf", multiple:false,
           drop:"Drop a PDF here", hint:"One output PDF per range, delivered as a ZIP.", min:1, ranges:true},
  extract:{label:"Extract pages", accept:"application/pdf", multiple:false,
           drop:"Drop a PDF here", hint:"Pick the pages you want in one new PDF.", min:1, ranges:true},
  rotate: {label:"Rotate pages", accept:"application/pdf", multiple:false,
           drop:"Drop a PDF here", hint:"Fix sideways scans — all pages or just some.", min:1, ranges:true, angle:true},
  images: {label:"Create PDF", accept:"image/*", multiple:true,
           drop:"Drop images here", hint:"Each image becomes one page, in the order shown.", min:1},
};
let tool = "merge", files = [];

const $ = id => document.getElementById(id);
const fmtSize = b => b < 1024 ? b+" B" : b < 1048576 ? (b/1024).toFixed(1)+" KB" : (b/1048576).toFixed(1)+" MB";

document.querySelectorAll("#tools button").forEach(btn =>
  btn.addEventListener("click", () => { tool = btn.dataset.tool; files = []; render(); }));

const drop = $("drop"), picker = $("picker");
drop.addEventListener("click", () => picker.click());
["dragover","dragenter"].forEach(e => drop.addEventListener(e, ev => { ev.preventDefault(); drop.classList.add("over"); }));
["dragleave","drop"].forEach(e => drop.addEventListener(e, ev => { ev.preventDefault(); drop.classList.remove("over"); }));
drop.addEventListener("drop", ev => addFiles(ev.dataTransfer.files));
picker.addEventListener("change", () => { addFiles(picker.files); picker.value = ""; });

function addFiles(list) {
  const incoming = [...list];
  if (!incoming.length) return;
  files = TOOLS[tool].multiple ? files.concat(incoming) : incoming.slice(0, 1);
  render();
  if (!TOOLS[tool].multiple && files.length && tool !== "images") loadPreview(files[0]);
}

async function loadPreview(file) {
  const fd = new FormData(); fd.append("file", file);
  try {
    const r = await fetch("/api/info", {method:"POST", body:fd});
    const data = await r.json();
    if (!r.ok) return setStatus(data.error, "err");
    $("preview").hidden = false;
    $("previewTitle").textContent = `${data.name} — ${data.page_count} pages · ${fmtSize(data.size_bytes)}`;
    $("thumbs").innerHTML = data.pages.map(p =>
      `<div class="thumb"><img src="${p.thumbnail}" alt="Page ${p.page}"><span>Page ${p.page} · ${p.width_pt}×${p.height_pt} pt</span></div>`).join("");
  } catch { setStatus("Could not read that PDF.", "err"); }
}

function render() {
  const cfg = TOOLS[tool];
  document.querySelectorAll("#tools button").forEach(b => b.classList.toggle("active", b.dataset.tool === tool));
  $("dropText").innerHTML = `<strong>${cfg.drop}</strong> or click to browse`;
  $("dropHint").textContent = cfg.hint;
  picker.accept = cfg.accept; picker.multiple = cfg.multiple;
  $("preview").hidden = true; setStatus("");
  $("filelist").innerHTML = files.map((f, i) =>
    `<li draggable="true" data-i="${i}"><span class="grip">⠿</span>
     <span class="name">${f.name}</span><span class="meta">${fmtSize(f.size)}</span>
     <button class="x" data-x="${i}" aria-label="Remove">✕</button></li>`).join("");
  document.querySelectorAll("[data-x]").forEach(b =>
    b.addEventListener("click", () => { files.splice(+b.dataset.x, 1); render(); }));
  document.querySelectorAll("#filelist li").forEach(li => {
    li.addEventListener("dragstart", e => e.dataTransfer.setData("text/plain", li.dataset.i));
    li.addEventListener("dragover", e => e.preventDefault());
    li.addEventListener("drop", e => {
      e.preventDefault();
      const from = +e.dataTransfer.getData("text/plain"), to = +li.dataset.i;
      files.splice(to, 0, files.splice(from, 1)[0]); render();
    });
  });
  let opts = "";
  if (cfg.ranges) opts += `<label>Pages (e.g. 1-3, 5${tool==="rotate" ? ", or all" : ""})
    <input id="ranges" placeholder="${tool==="rotate" ? "all" : "1-3, 5"}"></label>`;
  if (cfg.angle) opts += `<label>Rotate by
    <select id="angle"><option>90</option><option>180</option><option>270</option></select></label>`;
  $("options").innerHTML = opts;
  $("go").textContent = cfg.label;
  $("go").disabled = files.length < cfg.min;
}

function setStatus(msg, cls="") { const s = $("status"); s.textContent = msg; s.className = "status " + cls; }

$("go").addEventListener("click", async () => {
  const fd = new FormData();
  if (TOOLS[tool].multiple) files.forEach(f => fd.append("files", f));
  else fd.append("file", files[0]);
  if ($("ranges")) fd.append("ranges", $("ranges").value || ($("ranges").placeholder === "all" ? "all" : ""));
  if ($("angle")) fd.append("angle", $("angle").value);
  const url = {merge:"/api/merge", split:"/api/split", extract:"/api/extract",
               rotate:"/api/rotate", images:"/api/images-to-pdf"}[tool];
  $("go").disabled = true; setStatus("Working…");
  try {
    const r = await fetch(url, {method:"POST", body:fd});
    if (!r.ok) { const d = await r.json().catch(() => ({})); throw new Error(d.error || "Something went wrong."); }
    const blob = await r.blob();
    const name = (r.headers.get("Content-Disposition") || "").match(/filename="?([^"]+)"?/)?.[1] || "result.pdf";
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = name; a.click();
    URL.revokeObjectURL(a.href);
    setStatus(`Done — ${name} downloaded (${fmtSize(blob.size)}). Your files were not stored.`, "ok");
  } catch (err) { setStatus(err.message, "err"); }
  $("go").disabled = files.length < TOOLS[tool].min;
});

render();
