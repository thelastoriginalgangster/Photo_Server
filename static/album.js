const modal_create = document.querySelector("#album_create_dialog");
const openBtn_create = document.querySelector("#open_album_create");
const closeBtn_create = document.querySelector("#close_album_create");
const modal_delete = document.querySelector("#album_delete_dialog");
const openBtn_delete = document.querySelector("#open_album_delete");
const closeBtn_delete = document.querySelector("#close_album_delete");
const modal_add = document.querySelector("#add_photos_dialog");
const openBtn_add = document.querySelector("#add_photos");
const cancelBtn_add = document.querySelector("#cancel_sel");

// open create as true modal
openBtn_create.addEventListener("click", () => {
  modal_create.showModal();
});

// close create dialog
closeBtn_create.addEventListener("click", () => {
  modal_create.close();
});

// open delete dialog
openBtn_delete.addEventListener("click", () => {
  modal_delete.showModal();
});

// close delete dialog
closeBtn_delete.addEventListener("click", () => {
  modal_delete.close();
});

// open add photos dialog
openBtn_add.addEventListener("click", () => {
  modal_add.showModal();
});

// close add photos dialog
cancelBtn_add.addEventListener("click", () => {
  modal_add.close();
});
