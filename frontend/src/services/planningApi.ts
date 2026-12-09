import type { EventBriefInput, StreamEventPayload } from '../types/planning';

function parseSseBlock(block: string): StreamEventPayload | null {
  const dataLines: string[] = [];
  for (const rawLine of block.split(/\r?\n/)) {
    if (rawLine.startsWith('data:')) {
      dataLines.push(rawLine.slice(5).trimStart());
    }
  }
  if (dataLines.length === 0) return null;
  const rawJson = dataLines.join('\n');
  const parsed: unknown = JSON.parse(rawJson);
  if (!parsed || typeof parsed !== 'object' || !('event' in parsed)) {
    throw new Error('Malformed server stream event.');
  }
  return parsed as StreamEventPayload;
}

export async function streamEventPlan(
  brief: EventBriefInput,
  onEvent: (payload: StreamEventPayload) => void,
  signal: AbortSignal
): Promise<void> {
  const response = await fetch('/api/v1/plans/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    },
    body: JSON.stringify(brief),
    signal,
  });

  if (!response.ok) {
    let message = `Request failed with status ${response.status}.`;
    try {
      const errBody = (await response.json()) as { detail?: unknown };
      if (typeof errBody.detail === 'string') {
        message = errBody.detail;
      }
    } catch {
      // Keep status message
    }
    throw new Error(message);
  }

  if (!response.body) {
    throw new Error('Streaming response body is unavailable in this browser.');
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';
  let receivedTerminalEvent = false;

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const chunks = buffer.split(/\r?\n\r?\n/);
      buffer = chunks.pop() ?? '';

      for (const chunk of chunks) {
        if (!chunk.trim()) continue;
        const payload = parseSseBlock(chunk);
        if (payload) {
          if (payload.event === 'plan.completed' || payload.event === 'run.failed') {
            receivedTerminalEvent = true;
          }
          onEvent(payload);
        }
      }
    }

    if (buffer.trim()) {
      const trailing = parseSseBlock(buffer);
      if (trailing) {
        if (trailing.event === 'plan.completed' || trailing.event === 'run.failed') {
          receivedTerminalEvent = true;
        }
        onEvent(trailing);
      }
    }

    if (!receivedTerminalEvent && !signal.aborted) {
      throw new Error('Event stream closed unexpectedly before planning completed.');
    }
  } finally {
    reader.releaseLock();
  }
}
