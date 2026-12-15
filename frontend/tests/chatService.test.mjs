import assert from "node:assert/strict";
import { test } from "node:test";
import { ChatApiError, sendChatMessage } from "../src/services/chatService.ts";

test("sends the message and conversation ID and returns the validated response", async (t) => {
  const request = { message: "Hello", conversation_id: "conversation-1" };
  const expected = {
    conversation_id: "conversation-1",
    message: "How can I help?",
    qualification_status: "pending",
    lead_information: {
      requirement: null,
      budget: null,
      currency: null,
      location: null,
      timeline_days: null,
    },
    missing_fields: ["requirement", "budget", "currency", "location", "timeline_days"],
    qualification_reasons: [],
  };
  t.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(url, "/api/v1/chat");
    assert.equal(options.method, "POST");
    assert.equal(options.headers["Content-Type"], "application/json");
    assert.deepEqual(JSON.parse(options.body), request);
    return Response.json(expected);
  });

  assert.deepEqual(await sendChatMessage(request), expected);
});

test("reports backend errors and network failures", async (t) => {
  const fetchMock = t.mock.method(globalThis, "fetch", async () => new Response(null, {
    status: 404,
  }));
  await assert.rejects(sendChatMessage({ message: "Hello" }), (error) => {
    assert.ok(error instanceof ChatApiError);
    assert.equal(error.status, 404);
    assert.match(error.message, /start a new conversation/i);
    return true;
  });

  for (const [status, message] of [
    [422, /invalid message/i],
    [502, /could not process/i],
  ]) {
    fetchMock.mock.mockImplementation(async () => new Response(null, { status }));
    await assert.rejects(sendChatMessage({ message: "Hello" }), (error) => {
      assert.ok(error instanceof ChatApiError);
      assert.equal(error.status, status);
      assert.match(error.message, message);
      return true;
    });
  }

  fetchMock.mock.mockImplementation(async () => {
    throw new TypeError("fetch failed");
  });
  await assert.rejects(sendChatMessage({ message: "Hello" }), /check the backend connection/i);
});

test("rejects malformed or invalid successful responses", async (t) => {
  const valid = {
    conversation_id: "conversation-1",
    message: "Hello",
    qualification_status: "pending",
    lead_information: {
      requirement: "3 BHK",
      budget: "8500000",
      currency: "INR",
      location: "Whitefield",
      timeline_days: null,
    },
    missing_fields: ["timeline_days"],
    qualification_reasons: [],
  };
  const fetchMock = t.mock.method(globalThis, "fetch", async () => Response.json({
    ...valid,
    qualification_status: "unknown",
  }));
  await assert.rejects(sendChatMessage({ message: "Hello" }), /invalid response/i);

  for (const invalid of [
    { ...valid, lead_information: null },
    { ...valid, lead_information: { ...valid.lead_information, budget: 8500000 } },
    { ...valid, lead_information: { ...valid.lead_information, timeline_days: -1 } },
    { ...valid, missing_fields: [123] },
    { ...valid, qualification_reasons: null },
  ]) {
    fetchMock.mock.mockImplementation(async () => Response.json(invalid));
    await assert.rejects(sendChatMessage({ message: "Hello" }), /invalid response/i);
  }

  fetchMock.mock.mockImplementation(async () => new Response("not JSON"));
  await assert.rejects(sendChatMessage({ message: "Hello" }), /invalid response/i);
});
