import assert from "node:assert/strict";
import { createHash, randomUUID } from "node:crypto";
import { readFileSync } from "node:fs";
import test from "node:test";
import { runInNewContext } from "node:vm";
import ts from "typescript";

const limit = 8 * 1024 * 1024;
const fixtures = new URL("../../../contracts/fixtures/", import.meta.url);
const source = readFileSync(new URL("../scan-upload.ts", import.meta.url), "utf8");
const { outputText } = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
});

function runtime() {
  const files = new Map();
  const drafts = new Map();
  const state = { failSave: false, readLimit: 0, closes: 0 };
  class File {
    constructor(uri, name) { this.uri = name ? `${uri}/${name}` : uri; }
    get exists() { return files.has(this.uri); }
    open() {
      return {
        readBytes: async (length) => {
          state.readLimit = length;
          return files.get(this.uri).slice(0, length);
        },
        close: () => { state.closes++; },
      };
    }
    write(bytes) { files.set(this.uri, bytes); }
    delete() { files.delete(this.uri); }
  }
  const modules = {
    "@shelfpilot/client": { read: (value) => value },
    "expo-crypto": {
      CryptoDigestAlgorithm: { SHA256: "sha256" },
      digest: async (algorithm, bytes) => Uint8Array.from(createHash(algorithm).update(bytes).digest()).buffer,
      randomUUID,
    },
    "expo-file-system": { File, FileMode: { ReadOnly: "r" }, Paths: { document: "file:///private" } },
    "expo-file-system/legacy": {
      createUploadTask: (...args) => state.createUploadTask(...args),
      FileSystemUploadType: { BINARY_CONTENT: 0 },
    },
    "expo-secure-store": {
      setItemAsync: async (key, value) => {
        if (state.failSave) throw new Error("storage unavailable");
        drafts.set(key, value);
      },
      getItemAsync: async (key) => drafts.get(key),
    },
  };
  const exports = {};
  runInNewContext(outputText, { exports, require: (name) => modules[name] });
  return { ...exports, File, files, drafts, state };
}

test("bounded staging preserves the original fixture bytes and hashes", async () => {
  const { files, File, preparePhoto, state } = runtime();
  const manifest = JSON.parse(readFileSync(new URL("seed_manifest.json", fixtures), "utf8"));
  for (const fixture of manifest.images) {
    const original = readFileSync(new URL(fixture.file, fixtures));
    const uri = `content://downloads/${fixture.file}`;
    files.set(uri, original);
    const staged = await preparePhoto(new File(uri), "A1");
    assert.match(staged.uri, /^file:\/\/\/private\//);
    assert.deepEqual(files.get(staged.uri), original);
    assert.equal(staged.digest, fixture.sha256);
    assert.equal(staged.size, original.length);
  }
  const oversized = Buffer.alloc(limit + 100);
  oversized.set([255, 216, 255]);
  files.set("content://downloads/large", oversized);
  await assert.rejects(preparePhoto(new File("content://downloads/large"), "A1"), /too large/);
  assert.equal(state.readLimit, limit + 1);
  assert.equal(state.closes, manifest.images.length + 1);
  assert.equal([...files.keys()].filter((uri) => uri.startsWith("file:")).length, manifest.images.length);
});

test("a failed draft replacement preserves the previous record and removes the staged file", async () => {
  const { files, File, preparePhoto, rememberPhoto, restorePhoto, state } = runtime();
  const uri = "content://downloads/shelf";
  files.set(uri, readFileSync(new URL("fixture_good_full_shelf.jpg", fixtures)));
  const first = await preparePhoto(new File(uri), "A1");
  await rememberPhoto("draft", first, "");
  const next = await preparePhoto(new File(uri), "A1");
  state.failSave = true;
  await assert.rejects(rememberPhoto("draft", next, first.uri), /storage unavailable/);
  assert.equal((await restorePhoto("draft")).uri, first.uri);
  assert.equal(files.has(first.uri), true);
  assert.equal(files.has(next.uri), false);
});

test("pause and restart retain one scan and renew its expired PUT", async () => {
  const { File, files, state, preparePhoto, rememberPhoto, restorePhoto, uploadPhoto } = runtime();
  const source = "content://downloads/shelf";
  files.set(source, readFileSync(new URL("fixture_cropped.jpg", fixtures)));
  const draft = await preparePhoto(new File(source), "A1");
  const save = (value) => rememberPhoto("draft", value);
  await save(draft);
  const intent = {
    url: "http://test.invalid/photo",
    expires_at: new Date(Date.now() + 60_000).toISOString(),
    required_headers: { "Content-Type": "image/jpeg" },
  };
  const calls = [];
  const api = {
    GET: async () => ({ status: "CREATED" }),
    POST: async (route, request) => {
      calls.push([route.split("/").at(-1), request.params.header?.["Idempotency-Key"] ?? request.params.path.scan_id]);
      if (route.endsWith("/scans")) return { scan_id: "one-scan", upload: intent };
      if (route.endsWith("/upload-intent")) return intent;
      return { id: "one-scan", status: "QUEUED" };
    },
  };
  let paused;
  const started = new Promise((resolve) => {
    state.createUploadTask = () => ({
      uploadAsync: () => new Promise((done) => { paused = done; resolve(); }),
      cancelAsync: async () => paused(undefined),
    });
  });
  let pause;
  const first = uploadPhoto(api, "store", draft, save, () => {}, (cancel) => { pause = cancel; });
  const rejected = assert.rejects(first, /Upload paused/);
  await started;
  await pause();
  await rejected;

  state.createUploadTask = (url, uri, options, report) => {
    assert.equal(url, intent.url);
    assert.equal(uri, draft.uri);
    assert.equal(options.httpMethod, "PUT");
    assert.equal(options.headers, intent.required_headers);
    return {
      uploadAsync: async () => {
        report({ totalBytesSent: draft.size, totalBytesExpectedToSend: draft.size });
        return { status: 200 };
      },
    };
  };
  const resumed = await restorePhoto("draft");
  const result = await uploadPhoto(api, "store", resumed, save,
    (sent, total) => { assert.equal(sent, total); }, () => {});
  assert.equal(result.id, "one-scan");
  assert.deepEqual(calls, [
    ["scans", draft.key], ["upload-intent", "one-scan"], ["upload-complete", draft.key],
  ]);
});
