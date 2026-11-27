$("btnBulk").onclick = async () => {
  if (!eventId) return alert("Save the event first.");

  const f = $("csvFile").files[0];

  if (!f) return alert("Choose a CSV file first.");

  const fd = new FormData();
  fd.append("file", f);

  try {
    const r = await api(
      `/api/events/${eventId}/bulk`,
      {
        method: "POST",
        body: fd
      }
    );

    const url = URL.createObjectURL(await r.blob());

    const a = document.createElement("a");
    a.href = url;
    a.download = "certificates.zip";
    a.click();

  } catch (e) {
    alert(e.message);
  }
};