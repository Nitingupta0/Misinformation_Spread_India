/**
 * Tailwind build config for the NetSentry web frontend.
 *
 * The design tokens live in web/assets/js/tailwind-config.js (the original
 * "tailwind.config = {...}" browser snippet). We evaluate that file here so
 * there is exactly one source of truth and no runtime CDN dependency.
 *
 * Build:  npm run build:css
 */
const fs = require("fs");
const path = require("path");

const source = fs.readFileSync(
  path.join(__dirname, "web", "assets", "js", "tailwind-config.js"),
  "utf8"
);
const sandbox = {};
new Function("tailwind", source)(sandbox);

module.exports = {
  ...sandbox.config,
  content: ["./web/**/*.html", "./web/assets/js/main.js"],
  plugins: [
    require("@tailwindcss/forms"),
    require("@tailwindcss/container-queries"),
  ],
};
