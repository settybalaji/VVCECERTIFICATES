const $ = id => document.getElementById(id);
let eventId = null;
const verbs = {participation:"participated in", winner:"secured a winning position in",
  organizer:"served as an organizer of", volunteer:"volunteered at"};

function preview() {
  const kind = $("pKind").value;
  $("vKind").textContent = "Certificate of " + kind[0].toUpperCase() + kind.slice(1);
  $("vName").textContent = $("pName").value || "Participant Name";
  $("vUsn").textContent = "USN: " + ($("pUsn").value || "—");
  const role = $("pRole").value ? ` (${$("pRole").value})` : "";
  $("vBody").textContent = `has ${verbs[kind]} ${$("evTitle").value}${role}, held on ${$("evDate").value || "—"} at ${$("evVenue").value}.`;
}
["evTitle","evDate","evVenue","pName","pUsn","pKind","pRole"].forEach(i => $(i).addEventListener("input", preview));
preview();

async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
  return r;
}

$("btnEvent").onclick = async () => {
  try {
    const r = await api("/api/events", {method:"POST", headers:{"Content-Type":"application/json"},
      body: JSON.stringify({title:$("evTitle").value, date:$("evDate").value, venue:$("evVenue").value})});
    eventId = (await r.json()).id;
    $("evStatus").textContent = "Event saved. You can issue certificates now.";
  } catch (e) { $("evStatus").textContent = "Could not save event: " + e.message; }
};

$("btnIssue").onclick = async () => {
  if (!eventId) return alert("Save the event first.");
  try {
    const r = await api("/api/certificates", {method:"POST", headers:{"Content-Type":"application/json"},
      body: JSON.stringify({event_id:eventId, name:$("pName").value, usn:$("pUsn").value, kind:$("pKind").value, role:$("pRole").value})});
    const c = await r.json();
    const a = $("dlLink"); a.href = `/api/certificates/${c.cert_id}/pdf`; a.textContent = `Download ${c.cert_id}.pdf`; a.hidden = false;
  } catch (e) { alert(e.message); }
};

$("btnBulk").onclick = async () => {
  if (!eventId) return alert("Save the event first.");
  const f = $("csvFile").files[0];
  if (!f) return alert("Choose a CSV file first.");
  const fd = new FormData(); fd.append("file", f);
  try {
    const r = await api(`/api/events/${eventId}/bulk`, {method:"POST", body:fd});
    const url = URL.createObjectURL(await r.blob());
    const a = document.createElement("a"); a.href = url; a.download = "certificates.zip"; a.click();
  } catch (e) { alert(e.message); }
};
