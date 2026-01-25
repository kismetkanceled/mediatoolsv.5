/**
 * Impact Genie - Firefox Background Script
 * Handles background tasks and notifications
 */

// Use browser namespace (Firefox)
const browserAPI = typeof browser !== "undefined" ? browser : chrome;

// Listen for messages from popup/content scripts
browserAPI.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === "connectionUpdated") {
    console.log("Connection status updated");
    sendResponse({ success: true });
  }

  if (message.action === "showNotification") {
    browserAPI.notifications.create({
      type: "basic",
      iconUrl: browserAPI.runtime.getURL("icon48.png"),
      title: message.title || "Impact Genie",
      message: message.message || ""
    });
    sendResponse({ success: true });
  }

  if (message.action === "getCookies") {
    const domain = message.domain;
    browserAPI.cookies.getAll({ domain }).then((cookies) => {
      const cookieString = cookies.map((c) => `${c.name}=${c.value}`).join("; ");
      sendResponse({ cookies: cookieString });
    });
    return true; // Keep channel open for async response
  }

  return false;
});

// Handle installation
browserAPI.runtime.onInstalled.addListener((details) => {
  if (details.reason === "install") {
    console.log("Impact Genie installed");
    browserAPI.notifications.create({
      type: "basic",
      iconUrl: browserAPI.runtime.getURL("icon48.png"),
      title: "Welcome to Impact Genie!",
      message: "Click the extension icon to get started."
    });
  } else if (details.reason === "update") {
    console.log("Impact Genie updated to version", browserAPI.runtime.getManifest().version);
  }
});

console.log("Impact Genie background script loaded");
