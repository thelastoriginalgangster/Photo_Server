const viewer = document.getElementById("viewer");
const viewerImg = document.getElementById("viewer-img");

document.querySelectorAll(".grid button[data-full]").forEach(btn => {
  btn.addEventListener("click", () => {
    viewerImg.src = "/photos/" + btn.dataset.full;
    viewer.showModal();
  });
});

viewer.querySelector(".close").addEventListener("click", () => viewer.close());

viewer.addEventListener("click", event => {
  if (event.target === viewer) viewer.close();
});

viewer.addEventListener("close", () => {
  viewerImg.src = "";
});
