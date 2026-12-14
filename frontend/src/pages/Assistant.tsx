import { Health, Message, Tool } from "../api";
import { PageHeader } from "../App";
import { Composer, Thread } from "../components/Chat";

const SUGGESTIONS = ["How do I get started with LoadRunner?", "What should I check if the sandbox times out?", "What access do I need for Source Control?"];

export function Assistant({ messages, busy, ask, clear, tools, health }: {
  messages: Message[]; busy: boolean; ask: (q: string) => void; clear: () => void; tools: Tool[]; health: Health | null;
}) {
  const subtitle = health?.mode === "openai"
    ? `Grounded answers from the internal docs, generated with ${health.model}.`
    : "Grounded answers from the internal docs. Running offline: answers are extracted, not generated.";
  return <div className="page chat-page">
    <PageHeader title="Assistant" subtitle={subtitle}>
      {messages.length > 0 && <button className="btn ghost" onClick={clear}>New chat</button>}
    </PageHeader>
    <Thread messages={messages} busy={busy} busyLabel="Searching the docs…" empty={<div className="empty">
      <h2>What are you setting up?</h2>
      <p className="muted">Ask about setup steps, access prerequisites, or an error you're seeing.</p>
      <div className="suggestions">
        {SUGGESTIONS.map((s) => <button key={s} onClick={() => ask(s)}>{s}</button>)}
        {tools.map((t) => <button key={t.id} onClick={() => ask(`What are the prerequisites for ${t.name}?`)}>Prerequisites for {t.name}</button>)}
      </div>
    </div>} />
    <div className="composer-dock">
      <Composer placeholder="Ask about a tool, setup step, or error…" disabled={busy} onSubmit={ask} autoFocus />
      <small className="hint">Don't paste passwords or tokens. The docs are synthetic demo data.</small>
    </div>
  </div>;
}
