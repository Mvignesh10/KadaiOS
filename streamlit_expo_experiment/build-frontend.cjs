const { spawnSync } = require("node:child_process");
const { copyFileSync, readFileSync, readdirSync, renameSync, unlinkSync, writeFileSync } = require("node:fs");
const path = require("node:path");

const mount = "/component/kadaios_expo_component.kadaios";
const mobile = path.resolve(__dirname, "../mobile");
const frontend = path.join(__dirname, "frontend");
const config = path.join(mobile, "app.config.js");
const cli = path.join(mobile, "node_modules/expo/bin/cli");

// Apply the component's mount prefix only while building the experimental export.
writeFileSync(config, `module.exports = ({ config }) => ({
  ...config, experiments: { ...config.experiments, baseUrl: ${JSON.stringify(mount)} },
});\n`, { flag: "wx" });
try {
  const result = spawnSync(process.execPath, [cli, "export", "--platform", "web", "--output-dir", frontend], {
    cwd: mobile,
    stdio: "inherit",
    env: { ...process.env, EXPO_NO_DOTENV: "1", EXPO_NO_TELEMETRY: "1", EXPO_PUBLIC_SAME_ORIGIN: "true" },
  });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exitCode = result.status ?? 1;
} finally {
  unlinkSync(config);
}
if (!process.exitCode) {
  const entry = path.join(frontend, "index.html");
  const html = readFileSync(entry, "utf8");
  if (!html.includes("</head>") || !html.includes(`${mount}/_expo/`)) {
    throw new Error("Expo export did not produce the expected component mount.");
  }
  const scripts = `<script src="${mount}/bridge.js"></script>\n`;
  writeFileSync(entry, html.replace("</head>", scripts + "</head>"));
  // Expo labels its exported font and icon copies with their package source path.
  const assets = path.join(frontend, "assets");
  renameSync(path.join(assets, "node_modules"), path.join(assets, "vendor"));
  const bundles = path.join(frontend, "_expo", "static", "js", "web");
  for (const name of readdirSync(bundles)) {
    if (!name.endsWith(".js")) continue;
    const file = path.join(bundles, name);
    const source = readFileSync(file, "utf8");
    const rewritten = source.replaceAll(`${mount}/assets/node_modules/`, `${mount}/assets/vendor/`);
    if (source !== rewritten) writeFileSync(file, rewritten);
  }
  for (const name of ["bridge.js", "navigation-worker.js"]) {
    copyFileSync(path.join(__dirname, "component", name), path.join(frontend, name));
  }
}
