document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("upload-form");
  const input = document.getElementById("photo-input");
  const bar = document.getElementById("upload-progress");
  const statusText = document.getElementById("upload-status");
  const list = document.getElementById("upload-messages");
  const button = form.querySelector("button[type='submit']");

  function showMessages(messages) {
    list.innerHTML = "";
    for (const m of messages) {
      const li = document.createElement("li");
      li.className = m.category;
      li.textContent = m.message;
      list.appendChild(li);
    }
  }

  function resetControls() {
    button.disabled = false;
    bar.hidden = true;
  }

  form.addEventListener("submit", event => {
    event.preventDefault();

    const xhr = new XMLHttpRequest();
    xhr.open("POST", form.action);
    // Tells the server to answer with JSON instead of a redirect
    xhr.setRequestHeader("X-Requested-With", "XMLHttpRequest");

    button.disabled = true;
    bar.hidden = false;
    bar.value = 0;
    list.innerHTML = "";
    statusText.textContent = "Uploading...";

    // Fires as bytes are written to the connection
    xhr.upload.addEventListener("progress", e => {
      if (!e.lengthComputable) return;
      const pct = Math.round((e.loaded / e.total) * 100);
      bar.value = pct;
      statusText.textContent = `Uploading... ${pct}%`;
    });

    // Fires once the whole body is sent; the server is still making thumbnails
    xhr.upload.addEventListener("load", () => {
      bar.value = 100;
      statusText.textContent = "Processing photos...";
    });

    xhr.addEventListener("load", () => {
      resetControls();
      try {
        const data = JSON.parse(xhr.responseText);
        statusText.textContent = "";
        showMessages(data.messages);
        input.value = "";
      } catch {
        // A login redirect or server error returns HTML, not JSON
        statusText.textContent = "Upload failed. You may need to log in again.";
      }
    });

    xhr.addEventListener("error", () => {
      resetControls();
      statusText.textContent = "Network error. The upload was not completed.";
    });

    xhr.send(new FormData(form));
  });
});
