document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("upload-form");
    const folderForm = document.getElementById("folder-form");
    const input = document.getElementById("photo-input");
    const bar = document.getElementById("upload-progress");
    const statusText = document.getElementById("upload-status");
    const list = document.getElementById("upload-messages");
    const uploadBtn = form.querySelector("button[type='submit']");
    const folderBtn = folderForm.querySelector("button[type='submit']");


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
        uploadBtn.disabled = false;
        folderBtn.disabled = false;
        bar.hidden = true;
        bar.value = 0;
    }

// Browser upload
    form.addEventListener("submit", event => {
        event.preventDefault();

        const xhr = new XMLHttpRequest();
        xhr.open("POST", form.action);
        // Tells the server to answer with JSON instead of a redirect
        xhr.setRequestHeader("X-Requested-With", "XMLHttpRequest");

        uploadBtn.disabled = true;
        folderBtn.disabled = true;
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
            bar.removeAttribute("value");
            statusText.textContent = "Processing photos...";
        });

        xhr.addEventListener("load", () => {
            resetControls();
            if (xhr.status >= 500) {
                statusText.textContent = `Server error (${xhr.status}). Check logs for more details.`;
                return;
            }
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
// Folder upload
    folderForm.addEventListener("submit", async event => {
        event.preventDefault();

        uploadBtn.disabled = true;
        folderBtn.disabled = true;
        bar.hidden = false;
        bar.removeAttribute("value");
        list.innerHTML = "";
        statusText.textContent = "Importing photos from uploads folder...";

        try {
            const res = await fetch(folderForm.action, {
                method: "POST",
                headers: { "X-Requested-With": "XMLHttpRequest" }
                body: new FormData(folderForm)
            });
            resetControls();
            if (!res.ok) {
                statusText.textContent = `Server error (${res.status}). Check server logs for more details.`;
                return;
            }
            const data = await res.json();
            statusText.textContent = "";
            showMessages(data.messages);
        } catch (err) {
            console.error(err);
            resetControls();
            statusText.textContent = "Import failed. You may need to log in again.";
        }
    });
});
