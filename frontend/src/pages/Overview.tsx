import { ArrowRight, Check, ChevronRight } from "lucide-react";
import { Item, Tool } from "../api";
import type { Tab } from "../App";
import { Composer } from "../components/Chat";
import { ProgressBar } from "../components/Progress";
import { ToolIcon } from "../components/ToolIcon";

const ISSUES = ["Can't connect to the test environment", "LoadRunner controller unavailable", "Source Control permission denied"];

export function Overview({ tools, items, toggle, setTab, ask, troubleshoot }: {
  tools: Tool[]; items: Item[]; toggle: (i: Item) => void; setTab: (t: Tab) => void; ask: (q: string) => void; troubleshoot: (m: string) => void;
}) {
  const done = items.filter((i) => i.completed).length;
  const next = items.filter((i) => !i.completed).slice(0, 3);
  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";

  return <div className="page">
    <header className="page-header"><div><h1>{greeting}</h1><p>Here's where your onboarding stands.</p></div></header>
    <div className="overview">
      <div className="col">
        <section className="card">
          <div className="card-head"><h2>Onboarding progress</h2><button className="link" onClick={() => setTab("checklist")}>Checklist <ArrowRight size={14} /></button></div>
          <ProgressBar done={done} total={items.length} />
          <div className="list">
            {next.map((item) => <div className="row" key={item.id}>
              <button className="check" onClick={() => toggle(item)} aria-label={`Mark ${item.title} complete`} />
              <div className="row-text"><b>{item.title}</b><small>{tools.find((t) => t.id === item.tool_id)?.name} · {item.description}</small></div>
            </div>)}
            {next.length === 0 && <div className="row done-row"><Check size={16} /> All setup steps are complete.</div>}
          </div>
        </section>
        <section className="card">
          <div className="card-head"><h2>Your tools</h2><button className="link" onClick={() => setTab("tools")}>All tools <ArrowRight size={14} /></button></div>
          <div className="tool-row">
            {tools.map((tool) => <button key={tool.id} className="tool-chip" onClick={() => setTab("tools")}>
              <ToolIcon id={tool.id} /><span><b>{tool.name}</b><small>{tool.category}</small></span>
            </button>)}
          </div>
        </section>
      </div>
      <div className="col">
        <section className="card accent">
          <h2>Ask the assistant</h2>
          <p className="muted">Answers come from the onboarding docs, with citations.</p>
          <Composer placeholder="How do I get access to LoadRunner?" onSubmit={ask} />
        </section>
        <section className="card">
          <h2>Stuck on something?</h2>
          <div className="list compact">
            {ISSUES.map((issue) => <button key={issue} className="row link-row" onClick={() => troubleshoot(issue)}>{issue}<ChevronRight size={15} /></button>)}
          </div>
        </section>
      </div>
    </div>
  </div>;
}
