const host = new URLSearchParams(location.search).get("host");
document.getElementById("host").textContent = host;
document.getElementById("yes").onclick = async () => {
  if (await chrome.permissions.request({origins: [`https://${host}/*`]})) close();
};
document.getElementById("no").onclick = () => close();
