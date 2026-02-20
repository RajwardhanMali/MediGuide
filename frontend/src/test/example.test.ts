import { describe, it, expect } from "vitest";
import { useChatStore } from "@/stores/chatStore";

// simple sanity check for new chatStore fields
describe("example", () => {
  it("should pass basic truth", () => {
    expect(true).toBe(true);
  });

  it("chatStore defaults include interview state and response", () => {
    const store = useChatStore.getState();
    expect(store.interviewStates).toEqual({});
    expect(store.lastChatResponse).toBeNull();
    expect(typeof store.sendMessage).toBe("function");
    // ensure setter works
    const resp = {
      reply: "hi",
      blocks: [{ type: 'text', content: 'hello' }],
      updated_interview_state: { a: 1 },
      interview_complete: false,
      conditions: [],
      triage: null,
    };
    store.setLastChatResponse(resp);
    expect(useChatStore.getState().lastChatResponse).toEqual(resp);
  });
});
