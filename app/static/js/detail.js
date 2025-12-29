function copyToClipboard() {
  var copyText = document.getElementById("shareUrl");
  copyText.select();
  copyText.setSelectionRange(0, 99999);
  navigator.clipboard.writeText(copyText.value);

  Swal.fire({
    icon: "success",
    title: "Link Disalin!",
    text: "Link telah disalin ke clipboard",
    timer: 2000,
    showConfirmButton: false,
  });
}
