import { useState } from "react";
import { Check, LifeBuoy, Search } from "lucide-react";
import { Tool } from "../api";
import { PageHeader } from "../App";
import { ToolIcon } from "../components/ToolIcon";

export function Tools({ tools, ask, draft }: { tools: Tool[]; ask: (q: string) => void; draft: (toolId: string) => void }) {
  const [query, setQuery] = useState("");
  const shown = tools.filter((t) => `${t.name} ${t.category} ${t.description}`.toLowerCase().includes(query.toLowerCase()));
  return <div className="page">
    <PageHeader title="Tools" subtitle="Each tool's documented prerequisites and support route.">
      <label className="search"><Search size={15} /><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search tools" /></label>
    </PageHeader>
    <div className="tool-grid">
      {shown.map((tool) => <article className="card tool-card" key={tool.id}>
        <div className="title-with-icon"><ToolIcon id={tool.id} /><div><h2>{tool.name}</h2><small className="muted">{tool.category}</small></div></div>
        <p className="muted">{tool.description}</p>
        <div className="prereq-list">
          <span className="label">Prerequisites</span>
          {tool.prerequisites.map((p) => <div key={p}><Check size={14} />{p}</div>)}
        </div>
        <div className="support"><LifeBuoy size={14} />{tool.support_route}</div>
        <div className="actions">
          <button className="btn primary" onClick={() => ask(`How do I set up ${tool.name}?`)}>Setup guide</button>
          <button className="btn ghost" onClick={() => draft(tool.id)}>Request access</button>
        </div>
      </article>)}
      {shown.length === 0 && <p className="muted">No tools match “{query}”.</p>}
    </div>
  </div>;
}
