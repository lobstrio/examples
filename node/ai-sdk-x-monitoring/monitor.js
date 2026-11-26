// What X says about a brand today: an AI SDK agent searches X with lobstr.io's tools, then sums it up.
//
//   node monitor.js "Tesla"
//
// Needs LOBSTR_API_KEY, ANTHROPIC_API_KEY, and an X account connected to lobstr.io (https://docs.lobstr.io/accounts).
import { pathToFileURL } from 'node:url';

import { anthropic } from '@ai-sdk/anthropic';
import { generateText, isStepCount } from 'ai';
import { lobstrTools } from 'lobstrio/ai-sdk';

/** Today in UTC, as X's `since:` reads it. */
const today = () => new Date().toISOString().slice(0, 10);

/** The agent's instructions: one search of today's tweets, a few pages at most, then a short summary. */
export function instructions(brand) {
  return `You watch what people say on X about ${brand}.

Search X with the x_tweets_search tool: the query \`"${brand}" since:${today()} lang:en\`, the tab "latest", and ask
only for the fields you read: text, url, created_at, like_count, retweet_count, author.handle, author.follower_count.
A page is 20 tweets and costs 20 credits: follow \`next\` (call the tool again with it, as it is) for 3 pages at most.

Then answer in a few lines: what people talk about, the overall tone, and the 3 to 5 tweets that matter most (the
most liked, or from the largest accounts), each with its link. If a search fails, say why in one line, with the
error's doc_url.`;
}

/**
 * Runs the agent for `brand`: Claude by default, or any AI SDK model (`fake.js` passes the AI SDK's mock model).
 * The tools: lobstr.io's three (find an operation, read it, run it) and one for x/tweets/search.
 */
export async function monitor(brand, { model = anthropic('claude-sonnet-5-5'), client } = {}) {
  const tools = await lobstrTools({ client, operations: ['x/tweets/search'] });
  return generateText({
    model,
    tools,
    stopWhen: isStepCount(8),
    instructions: instructions(brand),
    prompt: `What does X say about ${brand} today (${today()}, UTC)?`,
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const brand = process.argv[2] ?? 'Tesla';
  const result = await monitor(brand);
  console.log(result.text);
}
