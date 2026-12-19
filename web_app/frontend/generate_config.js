const fs = require("fs");
const path = require("path");

const raw = (
    process.env.MINDWATCH_API_BASE ||
    process.env.VITE_API_BASE ||
    process.env.NEXT_PUBLIC_API_BASE ||
    process.env.API_BASE_URL ||
    ""
).trim().replace(/\/+$/, "");

if (raw) {
    const outPath = path.join(__dirname, "js", "config.js");
    fs.writeFileSync(
        outPath,
        `// Auto-generated at build time from MINDWATCH_API_BASE\nwindow.MINDWATCH_API_BASE = ${JSON.stringify(raw)};\n`,
        "utf8"
    );
    console.log(`Configured MINDWATCH_API_BASE=${raw} in ${outPath}`);
} else {
    console.log("MINDWATCH_API_BASE not set; keeping existing js/config.js");
}
