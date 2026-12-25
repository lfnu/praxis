// Run after make native studio-html. No model, network or desktop.
import {test} from "node:test";
import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";

const page = readFileSync("dist/Praxis-Studio.html","utf8");
const encoded = page.match(/atob\("([\w+/=]+)"\)/)[1];
const module = new WebAssembly.Module(Buffer.from(encoded,"base64"));
const api = new WebAssembly.Instance(module).exports;
function study(request) {
  const text = JSON.stringify(request);
  const bytes = new TextEncoder().encode(text);
  const start = api.input();
  new Uint8Array(api.memory.buffer,start,bytes.length).set(bytes);
  const out = api.run(bytes.length);
  const data = new TextDecoder().decode(new Uint8Array(api.memory.buffer,out,api.length()));
  return JSON.parse(data);
}

test("offline page allows only its bundled script and has no host imports",()=>{
  const script = page.split("<script>")[1].split("</script>")[0];
  const hash = createHash("sha256").update(script).digest("base64");
  assert.ok(page.includes("default-src 'none'"));
  assert.ok(page.includes("script-src 'wasm-unsafe-eval' 'sha256-"+hash+"'"));
  assert.deepEqual(WebAssembly.Module.imports(module),[]);
});

test("Wasm and the installed native engine agree at each revision",()=>{
  const inputs=[{}];
  const outputs=[study({})];
  for (const [kind,fields] of [
    ["hint",{case:1}],
    ["consult",{case:1,role:"research"}],
    ["attempt",{case:1,support:"ai",estimate:1200,note:"With a hint"}],
    ["attempt",{case:2,support:"solo",estimate:1470,note:"14 × 15 × 7"}],
    ["reflect",{target:4,note:"我的预测"}],
    ["challenge",{target:4,note:"Recheck"}],
    ["goal",{concept:"storage"}]
  ]) {
    const book=outputs.at(-1).book;
    const req={book,action:{kind,at:book.revision,concept:"load",...fields}};
    const result=study(req);
    assert.equal(result.book.revision,book.revision+1);
    inputs.push(req);
    outputs.push(result);
  }
  assert.equal(outputs.at(-1).next,"sun");
  const native=execFileSync(process.env.PRAXIS_PYTHON||".venv/bin/python",[
    "-c","import sys,json;from praxis.studio import evaluate; print(json.dumps([evaluate(json.dumps(x)) for x in json.load(sys.stdin)]))"
  ],{input:JSON.stringify(inputs)});
  assert.deepEqual(JSON.parse(native),outputs);
  assert.ok(study({book:{grade:100}}).error);
});
