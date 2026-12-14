import assert from "node:assert/strict";
import test from "node:test";
import { apiClient, boxPercent, read } from "./index.ts";

test("evidence rectangles scale with the oriented image", () => {
  const box = boxPercent([0.125, 0.25, 0.625, 0.75]);
  assert.deepEqual(box, { left: "12.5%", top: "25%", width: "50%", height: "50%" });
  for (const [width, height] of [[640, 480], [492, 480], [300, 700]]) {
    assert.equal(parseFloat(box.left) * width / 100, width / 8);
    assert.equal(parseFloat(box.height) * height / 100, height / 2);
  }
});

test("refresh replays the original bearer request and preserves the body and key", async (t) => {
  const sent: { token: string | null; key: string | null; body: unknown }[] = [];
  t.mock.method(globalThis, "fetch", async (request: Request) => {
    sent.push({
      token: request.headers.get("Authorization"),
      key: request.headers.get("Idempotency-Key"),
      body: await request.json(),
    });
    return Response.json(sent.length === 1 ? {} : { status: "CREATED" }, {
      status: sent.length === 1 ? 401 : 201,
    });
  });
  const client = apiClient("http://127.0.0.1:8000", {
    accessToken: async () => "old",
    refresh: async () => "fresh",
  });
  const body = { shelf_id: "shelf", image: {
    content_type: "image/jpeg" as const, sha256: "a".repeat(64), size_bytes: 1,
  } };
  await read(client.POST("/v1/stores/{store_id}/scans", {
    params: { path: { store_id: "store" }, header: { "Idempotency-Key": "the-same-key" } },
    body,
  }));
  assert.deepEqual(sent, [
    { token: "Bearer old", key: "the-same-key", body },
    { token: "Bearer fresh", key: "the-same-key", body },
  ]);
});
