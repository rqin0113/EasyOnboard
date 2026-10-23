import { useEffect, useState } from "react";
import { Activity, ArrowUpRight, BookOpen, Boxes, Check, ChevronRight, CircleHelp, ClipboardCheck, Copy, FileText, Gauge, LifeBuoy, LoaderCircle, MessageCircle, Network, Search, Send, ShieldCheck, Sparkles, Wrench } from "lucide-react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";
type Tool = { id: string; name: string; category: string; description: string; prerequisites: string[]; support_route: string };
type Item = { id: string; tool_id: string; title: string; description: string; document_id: string; completed: boolean };
type Citation = { document_id: string; title: string; section: string; path: string; excerpt: string };
type Chat = { role: "assistant" | "user"; text: string; citations?: Citation[]; abstained?: boolean; uncertain?: boolean };
const icons = [Gauge, Network, Boxes];

export default function App() {
  const [tools, setTools] = useState<Tool[]>([]);
  const [items, setItems] = useState<Item[]>([]);
  const [tab, setTab] = useState("Overview");
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Chat[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [troubleId, setTroubleId] = useState("");
  const [draft, setDraft] = useState("");
  const [copied, setCopied] = useState(false);
  const [loading, setLoading] = useState(true);

  async function refresh() {
    try {
      const [toolRes, itemRes] = await Promise.all([fetch(`${API}/api/tools`), fetch(`${API}/api/onboarding`)]);
      if (!toolRes.ok || !itemRes.ok) throw new Error("Could not load demo data");
      setTools(await toolRes.json());
      setItems((await itemRes.json()).items);
      setError("");
    } catch { setError("Can't reach the demo API. Start the backend at localhost:8000 and refresh."); }
    finally { setLoading(false); }
  }
  useEffect(() => { void refresh(); }, []);

  async function ask(text = question) {
    if (!text.trim()) return;
    setMessages((all) => [...all, { role: "user", text }]);
    setQuestion("");
    setBusy(true); setError("");
    try {
      const response = await fetch(`${API}/api/chat`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ question: text }) });
      if (!response.ok) throw new Error("Assistant request failed");
      const result = await response.json();
      setMessages((all) => [...all, { role: "assistant", text: result.answer, citations: result.citations, abstained: result.abstained, uncertain: result.uncertain }]);
    } catch { setError("The assistant couldn't reach the backend. Your question is still available to retry."); }
    finally { setBusy(false); }
  }
  async function toggle(item: Item) {
    try {
      const response = await fetch(`${API}/api/onboarding/${item.id}`, { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ completed: !item.completed }) });
      if (!response.ok) throw new Error();
      setItems((all) => all.map((row) => row.id === item.id ? { ...row, completed: !item.completed } : row));
    } catch { setError("Couldn't save checklist progress. Please try again."); }
  }
  async function startTrouble(message: string) {
    try {
      const response = await fetch(`${API}/api/troubleshooting/start`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message }) });
      const result = await response.json();
      if (!response.ok) throw new Error();
      setTroubleId(result.session_id); setTab("Troubleshooting");
      setMessages([{ role: "assistant", text: `**${result.message}**` }]);
    } catch { setError("Couldn't start troubleshooting. Check that the API is running."); }
  }
  async function replyTrouble(text = question) {
    if (!text.trim() || !troubleId) return;
    setQuestion(""); setMessages((all) => [...all, { role: "user", text }]); setBusy(true);
    try {
      const response = await fetch(`${API}/api/troubleshooting/${troubleId}/message`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: text }) });
      const result = await response.json();
      if (!response.ok) throw new Error();
      setMessages((all) => [...all, { role: "assistant", text: `**Step ${result.step}/${result.max_steps} · ${result.status}**\n\n${result.message}`, citations: result.citations }]);
    } catch { setError("Couldn't send your troubleshooting response."); }
    finally { setBusy(false); }
  }
  async function createDraft(toolId: string) {
    try {
      const response = await fetch(`${API}/api/access-requests/draft`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ tool_id: toolId, environment: "Sandbox Alpha", problem_summary: "Unable to access the documented demo environment", error_message: "Describe the observed error here", steps_attempted: ["Checked VPN indicator", "Confirmed sandbox selection"], requested_access: "Please review the minimum required demo access" }) });
      const result = await response.json();
      if (!response.ok) throw new Error();
      setDraft(result.draft);
    } catch { setError("Couldn't create an access request draft."); }
  }
  async function copyText(text: string) {
    try { await navigator.clipboard.writeText(text); setCopied(true); window.setTimeout(() => setCopied(false), 1600); }
    catch { setError("Clipboard access isn't available in this browser."); }
  }

  const completed = items.filter((item) => item.completed).length;
  const progress = items.length ? Math.round(100 * completed / items.length) : 0;
  const filtered = tools.filter((tool) => `${tool.name} ${tool.category}`.toLowerCase().includes(query.toLowerCase()));
  const nav = [
    { label: "Overview", icon: Activity }, { label: "AI Assistant", icon: Sparkles },
    { label: "Troubleshooting", icon: Wrench }, { label: "My Onboarding", icon: ClipboardCheck }, { label: "Tool Directory", icon: Boxes },
  ];

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Sparkles size={19} /></div><div><strong>EasyOnboard</strong><span>ENGINEERING ENABLEMENT</span></div></div>
      <div className="workspace-label">WORKSPACE</div>
      <div className="workspace"><div className="workspace-avatar">D</div><div><strong>Demo Workspace</strong><small>Synthetic environment</small></div><ChevronRight size={15} /></div>
      <nav>{nav.map(({ label, icon: Icon }) => <button key={label} className={`nav-item ${tab === label ? "active" : ""}`} onClick={() => setTab(label)}><Icon size={17} />{label}{label === "My Onboarding" && <span className="nav-count">{items.length - completed}</span>}</button>)}</nav>
      <div className="sidebar-bottom"><div className="safe-note"><ShieldCheck size={16} /><span>Fictional demo data<br />No real systems connected</span></div><div className="profile"><div className="profile-avatar">JD</div><div><strong>Jordan Demo</strong><small>New engineer</small></div><ChevronRight size={15} /></div></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><div className="breadcrumb">Workspace <ChevronRight size={14} /> <strong>{tab}</strong></div><div className="top-actions"><span className="demo-pill"><span /> Demo mode</span><button className="icon-button" aria-label="Help"><CircleHelp size={18} /></button><div className="mini-avatar">JD</div></div></header>
      <div className="content">
        {error && <div className="error-banner">{error}<button onClick={() => void refresh()}>Retry</button></div>}
        {loading ? <div className="loading"><LoaderCircle className="spin" /> Loading your workspace…</div> : <>
          {tab === "Overview" && <Overview tools={tools} items={items} completed={completed} progress={progress} setTab={setTab} startTrouble={startTrouble} toggle={toggle} />}
          {tab === "AI Assistant" && <section className="page"><PageTitle eyebrow="KNOWLEDGE ASSISTANT" title="Ask your onboarding guide" subtitle="Get answers grounded in synthetic documentation, with source references you can follow." /><div className="assistant-layout"><div className="chat-panel"><div className="chat-head"><div className="assistant-orb"><Sparkles size={17} /></div><div><b>EasyOnboard Assistant</b><small><span className="online-dot" /> Documentation-backed · Demo mode</small></div><button className="text-button" onClick={() => setMessages([])}>Clear chat</button></div><div className="messages">{messages.length === 0 ? <div className="empty-chat"><div className="empty-icon"><MessageCircle size={23} /></div><h3>What are you trying to do?</h3><p>Ask about setup, access prerequisites, or a documented troubleshooting step.</p><div className="suggestion-list">{["How do I get started with LoadRunner?", "What should I check if the sandbox times out?", "What access do I need for Source Control?"].map((s) => <button key={s} onClick={() => void ask(s)}>{s}<ArrowUpRight size={14} /></button>)}</div></div> : messages.map((message, i) => <ChatMessage key={i} message={message} />)}{busy && <div className="typing"><LoaderCircle className="spin" size={15} /> Looking through the demo docs…</div>}</div><form className="composer" onSubmit={(e) => { e.preventDefault(); void ask(); }}><input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask about a tool, setup step, or error…" /><button disabled={busy || !question.trim()} aria-label="Send"><Send size={17} /></button></form><div className="composer-note"><ShieldCheck size={13} /> Answers use fictional documentation. Don't enter credentials or confidential data.</div></div><aside className="right-rail"><div className="rail-card"><span className="rail-label">HOW IT WORKS</span><h3>Grounded in your guide</h3><p>Responses come from locally indexed synthetic docs and include clickable source references.</p><div className="rail-feature"><BookOpen size={15} /> Source-backed answers</div><div className="rail-feature"><ShieldCheck size={15} /> Abstains when evidence is weak</div><div className="rail-feature"><Sparkles size={15} /> Deterministic demo mode</div></div><div className="rail-card muted-card"><span className="rail-label">TRY A TOOL</span>{tools.map((tool) => <button className="quick-tool" key={tool.id} onClick={() => void ask(`What are the setup prerequisites for ${tool.name}?`)}>{tool.name}<ArrowUpRight size={14} /></button>)}</div></aside></div></section>}
          {tab === "Troubleshooting" && <section className="page"><PageTitle eyebrow="GUIDED DIAGNOSTICS" title="Let's get you unstuck" subtitle="One documented check at a time. EasyOnboard does not inspect your account or network." /><div className="trouble-layout"><div className="trouble-main"><div className="workflow-banner"><div className="workflow-icon"><Wrench size={18} /></div><div><b>Guided troubleshooting</b><small>Bounded workflow · Up to 3 diagnostic steps</small></div><span className="active-tag">READY</span></div>{messages.length > 0 && <div className="messages trouble-messages">{messages.map((message, i) => <ChatMessage key={i} message={message} />)}{busy && <div className="typing"><LoaderCircle className="spin" size={15} /> Checking documented steps…</div>}</div>}<form className="composer" onSubmit={(e) => { e.preventDefault(); troubleId ? void replyTrouble() : void startTrouble(question); }}><input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder={troubleId ? "Tell me what happened…" : "Describe the tool and problem…"} /><button disabled={busy || !question.trim()} aria-label="Send"><Send size={17} /></button></form><div className="quick-issues"><span>COMMON ISSUES</span>{["Can't connect to the test environment", "LoadRunner controller unavailable", "Source Control permission denied"].map((s) => <button key={s} onClick={() => { setQuestion(""); void startTrouble(s); }}>{s}<ChevronRight size={14} /></button>)}</div>{troubleId && <button className="text-button restart" onClick={() => { setTroubleId(""); setMessages([]); }}>＋ Restart workflow</button>}</div><aside className="rail-card"><span className="rail-label">WHAT TO EXPECT</span><div className="timeline"><div><i>1</i><b>Identify the tool</b><small>We use your description only</small></div><div><i>2</i><b>Try documented checks</b><small>One step at a time, with citations</small></div><div><i>3</i><b>Route if still blocked</b><small>Copy a draft; nothing is submitted</small></div></div><div className="privacy-note"><ShieldCheck size={16} /> We won't claim your VPN, access, or system state was verified.</div></aside></div></section>}
          {tab === "My Onboarding" && <section className="page"><PageTitle eyebrow="YOUR PROGRESS" title="My onboarding checklist" subtitle="Track your setup across the demo tools. Progress saves automatically in the local demo backend." /><ProgressCard progress={progress} completed={completed} total={items.length} /><div className="checklist">{tools.map((tool, index) => { const toolItems = items.filter((item) => item.tool_id === tool.id); return <div className="checklist-group" key={tool.id}><div className="group-title"><div className={`tool-icon icon-${index}`}><ToolIcon index={index} /></div><div><b>{tool.name}</b><small>{toolItems.filter((i) => i.completed).length} of {toolItems.length} steps complete</small></div><ChevronRight size={16} /></div>{toolItems.map((item) => <label className={`check-row ${item.completed ? "is-done" : ""}`} key={item.id}><button className={`checkbox ${item.completed ? "checked" : ""}`} onClick={() => void toggle(item)} aria-label={`Mark ${item.title} ${item.completed ? "incomplete" : "complete"}`}>{item.completed && <Check size={13} />}</button><span><b>{item.title}</b><small>{item.description}</small></span><button className="doc-link" onClick={() => { setTab("AI Assistant"); void ask(`Explain the ${item.title} step from ${tool.name}.`); }}><FileText size={14} /> Guide</button></label>)}</div>; })}</div></section>}
          {tab === "Tool Directory" && <section className="page"><PageTitle eyebrow="DEMO CATALOG" title="Tool directory" subtitle="Explore fictional tools, prerequisites, and their documented support routes." /><div className="directory-search"><Search size={17} /><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search tools or categories…" /></div><div className="tool-grid">{filtered.map((tool) => { const index = tools.findIndex((t) => t.id === tool.id); return <article className="tool-card" key={tool.id}><div className="tool-card-head"><div className={`tool-icon icon-${index}`}><ToolIcon index={index} /></div><span className="fictional-tag">SYNTHETIC</span></div><h3>{tool.name}</h3><span className="category">{tool.category}</span><p>{tool.description}</p><div className="tool-details"><b>Prerequisites</b>{tool.prerequisites.map((p) => <div key={p}><Check size={13} />{p}</div>)}</div><div className="tool-route"><LifeBuoy size={15} /><span><small>SUPPORT ROUTE</small><b>{tool.support_route}</b></span></div><div className="tool-card-actions"><button onClick={() => { setTab("AI Assistant"); void ask(`How do I set up ${tool.name}?`); }}>Ask guide<ArrowUpRight size={14} /></button><button className="secondary-button" onClick={() => void createDraft(tool.id)}>Draft request</button></div></article>; })}{filtered.length === 0 && <div className="empty-state">No demo tools match “{query}”.</div>}</div></section>}
        </>}
      </div>
    </main>
    {draft && <div className="modal-backdrop" onClick={() => setDraft("")}><div className="draft-modal" onClick={(e) => e.stopPropagation()}><div className="modal-top"><div><span className="rail-label">COPYABLE DRAFT</span><h2>Access request</h2></div><button className="icon-button" onClick={() => setDraft("")}>×</button></div><p>Review and edit before sharing. This draft has not been submitted.</p><pre>{draft}</pre><button className="primary-button" onClick={() => void copyText(draft)}><Copy size={15} />{copied ? "Copied" : "Copy draft"}</button></div></div>}
  </div>;
}

function ToolIcon({ index }: { index: number }) { const Icon = icons[index] || Boxes; return <Icon size={19} />; }
function PageTitle({ eyebrow, title, subtitle }: { eyebrow: string; title: string; subtitle: string }) { return <div className="page-title"><span className="eyebrow">{eyebrow}</span><h1>{title}</h1><p>{subtitle}</p></div>; }
function ProgressCard({ progress, completed, total }: { progress: number; completed: number; total: number }) { return <div className="progress-card"><div className="progress-main"><div className="progress-ring" style={{ background: `conic-gradient(#6d5ce8 ${progress}%, #e9eaf2 ${progress}% 100%)` }}><div><b>{progress}%</b><small>done</small></div></div><div><span className="rail-label">ONBOARDING PROGRESS</span><h3>{progress === 100 ? "You're all set" : "A few steps closer"}</h3><p>{completed} of {total} setup steps completed across your demo tools.</p></div></div><div className="progress-stat"><b>{total - completed}</b><small>steps remaining</small></div></div>; }
function Overview({ tools, items, completed, progress, setTab, startTrouble, toggle }: { tools: Tool[]; items: Item[]; completed: number; progress: number; setTab: (tab: string) => void; startTrouble: (message: string) => Promise<void>; toggle: (item: Item) => Promise<void> }) {
  const dateLabel = new Intl.DateTimeFormat("en-US", { weekday: "long", month: "long", day: "2-digit" }).format(new Date()).toUpperCase();
  return <section className="page overview-page"><div className="welcome"><div><span className="eyebrow">{dateLabel}</span><h1>Good morning, Jordan <span>✦</span></h1><p>Your onboarding, tools, and answers — all in one place.</p></div><div className="welcome-art"><div className="art-orbit orbit-one" /><div className="art-orbit orbit-two" /><Sparkles size={35} /></div></div><div className="overview-grid"><div className="overview-left"><ProgressCard progress={progress} completed={completed} total={items.length} /><div className="section-heading"><div><span className="eyebrow">YOUR SETUP</span><h2>Pick up where you left off</h2></div><button className="link-button" onClick={() => setTab("My Onboarding")}>View checklist <ArrowUpRight size={14} /></button></div><div className="next-steps">{items.filter((item) => !item.completed).slice(0, 3).map((item) => { const tool = tools.find((t) => t.id === item.tool_id); return <div className="next-row" key={item.id}><button className="checkbox" onClick={() => void toggle(item)} aria-label={`Complete ${item.title}`} /><div className="next-copy"><b>{item.title}</b><small>{tool?.name} · {item.description}</small></div><button className="arrow-button" onClick={() => setTab("My Onboarding")}><ChevronRight size={16} /></button></div>; })}{completed === items.length && <div className="all-done"><Check size={17} /> All demo onboarding steps are complete.</div>}</div><div className="section-heading tools-heading"><div><span className="eyebrow">EXPLORE</span><h2>Recently used tools</h2></div><button className="link-button" onClick={() => setTab("Tool Directory")}>All tools <ArrowUpRight size={14} /></button></div><div className="recent-tools">{tools.slice(0, 3).map((tool, index) => <button className="recent-tool" key={tool.id} onClick={() => setTab("Tool Directory")}><div className={`tool-icon icon-${index}`}><ToolIcon index={index} /></div><div><b>{tool.name}</b><small>{tool.category}</small></div><ArrowUpRight size={15} /></button>)}</div></div><aside className="overview-right"><div className="assistant-promo"><div className="promo-top"><div className="assistant-orb"><Sparkles size={17} /></div><span>AI ASSISTANT</span></div><h3>Need a hand?</h3><p>Ask a setup question and get an answer grounded in the demo guides.</p><button onClick={() => setTab("AI Assistant")}>Ask the assistant <ArrowUpRight size={15} /></button><div className="promo-glow" /></div><div className="shortcut-card"><div className="card-header"><div className="shortcut-icon"><Wrench size={15} /></div><b>Quick troubleshooting</b></div><p>Start with a common blocker.</p>{["Can't connect to the test environment", "LoadRunner controller unavailable", "Source Control permission denied"].map((issue) => <button className="shortcut-row" key={issue} onClick={() => void startTrouble(issue)}>{issue}<ChevronRight size={14} /></button>)}</div><div className="activity-card"><div className="card-header"><div className="activity-icon"><Activity size={15} /></div><b>Recent activity</b></div><div className="activity-row"><span className="activity-dot" /><div><b>Demo workspace ready</b><small>Fictional tools and docs loaded</small></div><time>Now</time></div><div className="activity-row"><span className="activity-dot purple" /><div><b>Onboarding checklist</b><small>{completed} of {items.length} steps completed</small></div><time>Today</time></div></div></aside></div></section>;
}
function ChatMessage({ message }: { message: Chat }) { const [copied, setCopied] = useState(false); return <div className={`message ${message.role}`}><div className="message-avatar">{message.role === "assistant" ? <Sparkles size={15} /> : "JD"}</div><div className="message-body">{message.abstained && <div className="uncertain"><ShieldCheck size={13} /> Insufficient documentation</div>}{message.uncertain && <div className="uncertain"><ShieldCheck size={13} /> Conflicting documentation — verify before proceeding</div>}<div className="message-text">{message.text.split("\n").map((line, i) => line ? <p key={i}>{line.replace(/\*\*/g, "")}</p> : <br key={i} />)}</div>{message.citations?.length ? <div className="citation-list"><span className="citation-heading"><BookOpen size={13} /> SOURCES</span>{message.citations.map((cite) => <details className="citation" key={cite.document_id}><summary><FileText size={14} /><span><b>{cite.title}</b><small>{cite.section}</small></span><ArrowUpRight size={13} /></summary><p>{cite.excerpt}</p><a className="citation-path" href={`${API}/api/documents/${cite.document_id}`} target="_blank" rel="noreferrer">Open source document ↗</a></details>)}</div> : null}{message.role === "assistant" && <button className="copy-answer" onClick={() => { void navigator.clipboard.writeText(message.text).then(() => { setCopied(true); window.setTimeout(() => setCopied(false), 1500); }); }}>{copied ? <Check size={13} /> : <Copy size={13} />}{copied ? "Copied" : "Copy answer"}</button>}</div></div>; }
