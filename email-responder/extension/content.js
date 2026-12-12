(() => {
  let panel;

  function getOpenedEmailText() {
    const bodies = [...document.querySelectorAll(".a3s")];
    const visible = bodies.filter(
      (el) => el.getClientRects().length && el.innerText.trim()
    );
    if (!visible.length) return "";
    return visible[visible.length - 1].innerText.trim().slice(0, 12000);
  }

  function showPanel(message, isError = false) {
    if (!panel || !document.body.contains(panel)) {
      panel = document.createElement("section");
      panel.id = "hf-reply-panel";
      document.body.appendChild(panel);
    }
    panel.innerHTML = "";
    const heading = document.createElement("strong");
    heading.textContent = "AI Reply Suggestion";
    const content = document.createElement("p");
    content.textContent = message;
    if (isError) content.classList.add("hf-error");
    const close = document.createElement("button");
    close.textContent = "Close";
    close.onclick = () => panel.remove();
    panel.append(heading, content, close);
  }

  function requestSuggestion() {
    const emailText = getOpenedEmailText();
    if (!emailText) {
      showPanel("Pehle koi email open karein. Message text nahi mila.", true);
      return;
    }
    showPanel("Generating suggestion. Please wait...");
    chrome.runtime.sendMessage(
      { type: "SUGGEST", email_text: emailText, tone: "professional" },
      (res) => {
        if (chrome.runtime.lastError) {
          showPanel("Extension error: " + chrome.runtime.lastError.message, true);
          return;
        }
        if (!res || !res.ok) {
          showPanel("Could not contact the AI service: " + (res ? res.error : "no response"), true);
          return;
        }
        showPanel(res.reply || "No suggestion was returned.", !res.reply);
      }
    );
  }

  function addButton() {
    if (document.getElementById("hf-reply-button")) return;
    const button = document.createElement("button");
    button.id = "hf-reply-button";
    button.textContent = "Suggest AI Reply";
    button.addEventListener("click", requestSuggestion);
    document.body.appendChild(button);
  }

  addButton();
  new MutationObserver(addButton).observe(document.body, {
    childList: true,
    subtree: true
  });
})();

