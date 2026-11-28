import { api } from './client.js';

export async function streamChat({ sessionId, message }, signal, onEvent) {
  const response = await api.post('/ai/chat', { sessionId, message }, { stream: true, signal });
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) throw new Error('Luồng trả lời kết thúc sớm.');
      buffer += decoder.decode(value, { stream: true });

      // Một gói có thể chứa nhiều sự kiện hoặc chỉ chứa một phần sự kiện.
      let boundary;
      while ((boundary = /\r?\n\r?\n/.exec(buffer))) {
        const lines = buffer.slice(0, boundary.index).split(/\r?\n/);
        buffer = buffer.slice(boundary.index + boundary[0].length);
        const event = lines.find((line) => line.startsWith('event:'))?.slice('event:'.length).trim();
        const data = lines.filter((line) => line.startsWith('data:'))
          .map((line) => line.slice('data:'.length).replace(/^ /, '')).join('\n');
        if (!event || !data) continue;
        onEvent(event, JSON.parse(data));
        if (event === 'done') return;
      }
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}
