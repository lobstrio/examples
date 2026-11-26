// The agent's wiring, end to end, without an LLM key: the AI SDK's mock model stands in for Claude and calls
// lobstr.io's tools for real (the API, with LOBSTR_API_KEY), then writes its summary from what they answered.
// An X search needs a connected account and costs 20 credits a page, so the mock reads x/tweets/search's contract
// (free) and searches Google News instead (1 credit), through the same tools.
//
//   node fake.js "Tesla"
import { MockLanguageModelV4 } from 'ai/test';

import { monitor } from './monitor.js';

const brand = process.argv[2] ?? 'Tesla';

const usage = {
  inputTokens: { total: 0, noCache: 0, cacheRead: undefined, cacheWrite: undefined },
  outputTokens: { total: 0, text: 0, reasoning: undefined },
};

const toolCall = (step, toolName, input) => ({
  content: [{ type: 'tool-call', toolCallId: `call_${step}`, toolName, input: JSON.stringify(input) }],
  finishReason: { unified: 'tool-calls', raw: undefined },
  usage,
  warnings: [],
});

/** The answer of the last tool call, from the messages the model is given. */
function lastToolAnswer(prompt) {
  const message = prompt.filter((m) => m.role === 'tool').at(-1);
  const output = message?.content.at(-1)?.output;
  return JSON.parse(output?.value ?? 'null');
}

// What the mock model does at each step: the calls Claude would make, then a summary of what came back.
const steps = [
  () => toolCall(1, 'lobstr_find_operations', { query: 'tweets about a brand' }),
  () => toolCall(2, 'lobstr_get_operation', { operation: 'x/tweets/search' }),
  () =>
    toolCall(3, 'lobstr_run_operation', {
      operation: 'google_news/articles/search',
      options: { query: `"${brand}"`, when: '1d', edition: 'US:en' },
      fields: ['title', 'publisher.name', 'published_at', 'url'],
      limit: 5,
    }),
  ({ prompt }) => {
    const news = lastToolAnswer(prompt);
    const lines = (news?.results ?? []).map((a) => `- ${a.title} (${a.publisher?.name}) ${a.url}`);
    const text = news?.error
      ? `The search failed: ${news.error.message} ${news.error.doc_url ?? ''}`
      : `[mock summary] ${news.count} articles about ${brand} in the last day, ${news.cost.credits} credit(s):\n${lines.join('\n')}`;
    return { content: [{ type: 'text', text }], finishReason: { unified: 'stop', raw: undefined }, usage, warnings: [] };
  },
];

let step = 0;
const model = new MockLanguageModelV4({ doGenerate: async (options) => steps[Math.min(step++, steps.length - 1)](options) });

const result = await monitor(brand, { model });

const offered = model.doGenerateCalls[0].tools.map((tool) => tool.name);
console.log(`tools offered to the model: ${offered.join(', ')}`);
let credits = 0;
for (const [i, s] of result.steps.entries()) {
  for (const r of s.toolResults) {
    const answer = JSON.parse(r.output);
    credits += answer.cost?.credits ?? 0;
    console.log(`step ${i + 1}: ${r.toolName}(${JSON.stringify(r.input)})\n  -> ${r.output.slice(0, 300)}${r.output.length > 300 ? '...' : ''}`);
  }
}
console.log(`\n${result.text}\n\n${result.steps.length} steps, ${credits} credit(s) spent on lobstr.io`);
