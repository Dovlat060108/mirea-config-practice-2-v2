"use strict";

const { readFileSync } = require("node:fs");

/** Render a DOT document with Graphviz compiled to WebAssembly. */
async function main() {
    const { instance } = require("@viz-js/viz");
    const renderer = await instance();
    const source = readFileSync(0, "utf8");
    process.stdout.write(renderer.renderString(source, { format: "svg" }));
}

main().catch((error) => {
    const install = "Установите Graphviz или npm install @viz-js/viz";
    console.error(error.code === "MODULE_NOT_FOUND" ? install : error.message);
    process.exitCode = 1;
});
