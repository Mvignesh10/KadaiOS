const { spawnSync } = require("node:child_process");
const { createHash } = require("node:crypto");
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
  // Expo labels its exported font and icon copies with their package source path.
  const assets = path.join(frontend, "assets");
  renameSync(path.join(assets, "node_modules"), path.join(assets, "vendor"));

  // Streamlit controls the iframe mount. Community Cloud adds /~/+ in front of
  // the normal component path, so both Expo Router and Metro need the live base.
  const bundles = path.join(frontend, "_expo", "static", "js", "web");
  const revisionFor = (file) => createHash("sha256")
    .update(readFileSync(file, "utf8").replace(/\r\n/g, "\n")).digest("hex").slice(0, 8);
  const revision = revisionFor(__filename);
  const sources = new Map(readdirSync(bundles).filter(name => name.endsWith(".js"))
    .map(name => [name, readFileSync(path.join(bundles, name), "utf8")]));
  const renamedBundles = new Map([...sources]
    .filter(([, source]) => source.includes(mount))
    .map(([name]) => [name, name.replace(/\.js$/, `.${revision}.js`)]));
  const bundlePath = "/_expo/static/js/web/";
  const assetPath = (suffix) => {
    if (suffix.startsWith(bundlePath)) {
      const filename = suffix.slice(bundlePath.length);
      return bundlePath + (renamedBundles.get(filename) ?? filename);
    }
    return suffix.replace(/^\/assets\/node_modules\//, "/assets/vendor/");
  };
  const escapedMount = mount.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const literal = new RegExp(`"${escapedMount}(/[^"\\\\]*)?"`, "g");
  // Expo Constants also embeds its public configuration as a JSON string.
  const manifestBase = String.raw`\"baseUrl\":\"${mount}\"`;
  const liveManifestBase = manifestBase.replace(mount, '" + globalThis.__kadaiosComponentBase + "');
  for (const [name, updatedName] of renamedBundles) {
    const rewritten = sources.get(name)
      .replace(literal, (_, suffix = "") =>
        `(globalThis.__kadaiosComponentBase + ${JSON.stringify(assetPath(suffix))})`)
      .replaceAll(manifestBase, liveManifestBase);
    if (rewritten.includes(mount)) throw new Error(`Unresolved Expo mount literal in ${name}`);
    renameSync(path.join(bundles, name), path.join(bundles, updatedName));
    writeFileSync(path.join(bundles, updatedName), rewritten);
  }

  const bridge = path.join(__dirname, "component", "bridge.js");
  const bridgeRevision = revisionFor(bridge);
  const scripts = `<script src="./bridge.js?v=${bridgeRevision}"></script>\n`;
  const relativeHtml = html.replaceAll(`"${mount}/`, '"./').replace(
    /\.\/_expo\/static\/js\/web\/[^"]+\.js/g, (url) => "." + assetPath(url.slice(1)));
  writeFileSync(entry, relativeHtml.replace("</head>", scripts + "</head>"));
  for (const name of ["bridge.js", "navigation-worker.js"]) {
    copyFileSync(path.join(__dirname, "component", name), path.join(frontend, name));
  }
}
