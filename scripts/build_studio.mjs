// Bundle the same Rust engine into one offline page. No server or npm dependencies.
import {createHash} from "node:crypto";
import {readFileSync, writeFileSync, mkdirSync} from "node:fs";
const root = "src/praxis/studio/";
const source = file => readFileSync(root+file,"utf8");
const wasm = readFileSync("clients/target/wasm32-unknown-unknown/release/praxis_learning.wasm");
if (WebAssembly.Module.imports(new WebAssembly.Module(wasm)).length) throw Error("Unexpected host imports");
const script = `
(() => {
  const bytes = Uint8Array.from(atob("${wasm.toString("base64")}"), c=>c.charCodeAt(0));
  const ready = WebAssembly.instantiate(bytes);
  window.praxisLocal = async body => {
    const api = (await ready).instance.exports;
    const input = new TextEncoder().encode(body);
    if (input.length > 524288) throw Error("Maximum request size is 512 KiB.");
    const start = api.input();
    new Uint8Array(api.memory.buffer,start,input.length).set(input);
    const out = api.run(input.length);
    return JSON.parse(new TextDecoder().decode(new Uint8Array(api.memory.buffer,out,api.length())));
  };
})();
` + source("studio.js").replaceAll("\r\n","\n");
const hash = createHash("sha256").update(script).digest("base64");
const csp = `default-src 'none'; style-src 'unsafe-inline'; script-src 'wasm-unsafe-eval' 'sha256-${hash}'; base-uri 'none'; form-action 'none'`;
const page = source("index.html")
  .replace('<link rel="stylesheet" href="studio.css">', () =>
    `<meta http-equiv="Content-Security-Policy" content="${csp}"><style>${source("studio.css")}</style>`)
  .replace('<script defer src="studio.js"></script>',"")
  .replace("</body>", () => `<script>${script}</script></body>`);
mkdirSync("dist",{recursive:true});
writeFileSync("dist/Praxis-Studio.html",page);
console.log("Built dist/Praxis-Studio.html");
