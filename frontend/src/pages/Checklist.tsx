import { Check, MessageSquare } from "lucide-react";
import { Item, Tool } from "../api";
import { PageHeader } from "../App";
import { ProgressBar } from "../components/Progress";
import { ToolIcon } from "../components/ToolIcon";

export function Checklist({ tools, items, toggle, ask }: { tools: Tool[]; items: Item[]; toggle: (i: Item) => void; ask: (q: string) => void }) {
  const done = items.filter((i) => i.completed).length;
  return <div className="page narrow">
    <PageHeader title="Checklist" subtitle="Your setup steps across every tool. Progress is saved automatically." />
    <section className="card"><ProgressBar done={done} total={items.length} /></section>
    {tools.map((tool) => {
      const rows = items.filter((i) => i.tool_id === tool.id);
      if (!rows.length) return null;
      return <section className="card" key={tool.id}>
        <div className="card-head"><div className="title-with-icon"><ToolIcon id={tool.id} /><h2>{tool.name}</h2></div><span className="muted small">{rows.filter((r) => r.completed).length}/{rows.length}</span></div>
        <div className="list">
          {rows.map((item) => <div className={`row ${item.completed ? "is-done" : ""}`} key={item.id}>
            <button className={`check ${item.completed ? "on" : ""}`} onClick={() => toggle(item)} aria-label={`Mark ${item.title} ${item.completed ? "incomplete" : "complete"}`}>{item.completed && <Check size={12} strokeWidth={3} />}</button>
            <div className="row-text"><b>{item.title}</b><small>{item.description}</small></div>
            <button className="btn ghost sm" onClick={() => ask(`How do I ${item.title.charAt(0).toLowerCase()}${item.title.slice(1)}?`)}><MessageSquare size={13} /> Ask</button>
          </div>)}
        </div>
      </section>;
    })}
  </div>;
}
