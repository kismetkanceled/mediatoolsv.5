/**
 * Impact Genie - Firefox Content Script
 * Runs on supported creator platforms
 */

const browserAPI = typeof browser !== "undefined" ? browser : chrome;

// Detect current platform
function detectPlatform() {
  const hostname = window.location.hostname;

  if (hostname.includes("onlyfans.com")) return "onlyfans";
  if (hostname.includes("fansly.com")) return "fansly";
  if (hostname.includes("pornhub.com")) return "pornhub";
  if (hostname.includes("manyvids.com")) return "manyvids";

  return null;
}

// Get page context for the popup
function getPageContext() {
  const platform = detectPlatform();

  if (!platform) return null;

  return {
    platform,
    url: window.location.href,
    title: document.title,
    isPostPage: checkIfPostPage(platform)
  };
}

// Check if we're on a post creation page
function checkIfPostPage(platform) {
  const url = window.location.href;

  switch (platform) {
    case "onlyfans":
      return url.includes("/my/posts") || url.includes("/compose");
    case "fansly":
      return url.includes("/post") || url.includes("/create");
    case "pornhub":
      return url.includes("/upload") || url.includes("/video/upload");
    default:
      return false;
  }
}

// Listen for messages from popup
browserAPI.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === "getPageContext") {
    sendResponse(getPageContext());
  }

  if (message.action === "fillCaption") {
    fillCaption(message.caption, message.platform);
    sendResponse({ success: true });
  }

  if (message.action === "selectTags") {
    selectTags(message.tags, message.platform);
    sendResponse({ success: true });
  }

  return false;
});

// Fill caption into the page's textarea
function fillCaption(caption, platform) {
  let selector = "";

  switch (platform) {
    case "onlyfans":
      selector = "[data-test='compose-input'], textarea[name='caption'], .compose-message textarea";
      break;
    case "fansly":
      selector = "textarea[placeholder*='caption'], .post-caption textarea";
      break;
    case "pornhub":
      selector = "#description, textarea[name='description']";
      break;
    default:
      selector = "textarea";
  }

  const textarea = document.querySelector(selector);
  if (textarea) {
    textarea.value = caption;
    textarea.dispatchEvent(new Event("input", { bubbles: true }));
    textarea.dispatchEvent(new Event("change", { bubbles: true }));
  }
}

// Select tags on the page
function selectTags(tags, platform) {
  // Platform-specific tag selection logic
  switch (platform) {
    case "onlyfans":
      selectOnlyFansTags(tags);
      break;
    case "fansly":
      selectFanslyTags(tags);
      break;
    default:
      console.log("Tag selection not implemented for", platform);
  }
}

function selectOnlyFansTags(tags) {
  const tagButtons = document.querySelectorAll("[data-test='tag-button'], .tag-checkbox");
  tagButtons.forEach((btn) => {
    const tagText = btn.textContent.toLowerCase().trim();
    if (tags.some((t) => t.toLowerCase() === tagText)) {
      if (!btn.classList.contains("selected")) {
        btn.click();
      }
    }
  });
}

function selectFanslyTags(tags) {
  const tagInput = document.querySelector("input[placeholder*='tag']");
  if (tagInput) {
    tags.forEach((tag) => {
      tagInput.value = tag;
      tagInput.dispatchEvent(new Event("input", { bubbles: true }));
      tagInput.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter" }));
    });
  }
}

// Initialize
const platform = detectPlatform();
if (platform) {
  console.log(`Impact Genie loaded on ${platform}`);
}
