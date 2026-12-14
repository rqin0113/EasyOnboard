import { useCallback, useEffect, useState } from "react";
import { BookOpen, Boxes, CheckSquare, Home, LoaderCircle, Sparkles, Wrench } from "lucide-react";
import { api, Health, Item, Message, Tool, TroubleResult } from "./api";
import { DraftModal, DraftContext } from "./components/DraftModal";
import { Overview } from "./pages/Overview";
import { Assistant } from "./pages/Assistant";
import { Troubleshoot } from "./pages/Troubleshoot";
import { Checklist } from "./pages/Checklist";
import { Tools } from "./pages/Tools";

export type Tab = "overview" | "assistant" | "troubleshoot" | "checklist" | "tools";
const NAV: { id: Tab; label: string; icon: typeof Home }[] = [
  { id: "overview", label: "Overview", icon: Home },
  { id: "assistant", label: "Assistant", icon: Sparkles },
  { id: "troubleshoot", label: "Troubleshoot", icon: Wrench },
  { id: "checklist", label: "Checklist", icon: CheckSquare },
  { id: "tools", label: "Tools", icon: Boxes },
];

export type TroubleState = { result: TroubleResult | null; messages: Message[]; issue: string };

export default function App() {
  const [tab, setTab] = useState<Tab>("overview");
  const [tools, setTools] = useState<Tool[]>([]);
  const [items, setItems] = useState<Item[]>([]);
  const [health, setHealth] = useState<Health | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [chat, setChat] = useState<Message[]>([]);
  const [chatBusy, setChatBusy] = useState(false);
  const [trouble, setTrouble] = useState<TroubleState>({ result: null, messages: [], issue: "" });
  const [troubleBusy, setTroubleBusy] = useState(false);
  const [draft, setDraft] = useState<DraftContext | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [t, o, h] = await Promise.all([api.tools(), api.onboarding(), api.health()]);
      setTools(t); setItems(o.items); setHealth(h); setError("");
    } catch {
      setError("Can't reach the API. Start the backend on localhost:8000, then retry.");
    } finally { setLoading(false); }
  }, []);
  useEffect(() => { void load(); }, [load]);

  async function ask(question: string) {
    setTab("assistant");
    setChat((all) => [...all, { role: "user", text: question }]);
    setChatBusy(true);
    try {
      const result = await api.chat(question);
      setChat((all) => [...all, { role: "assistant", text: result.answer, result }]);
    } catch { setError("The assistant request failed. Check that the backend is running."); }
    finally { setChatBusy(false); }
  }

  async function troubleSend(text: string) {
    setTab("troubleshoot");
    const session = trouble.result && trouble.result.status === "active" ? trouble.result.session_id : null;
    setTrouble((s) => ({ ...s, issue: session ? s.issue : text, messages: [...(session ? s.messages : []), { role: "user", text }] }));
    setTroubleBusy(true);
    try {
      const result = session ? await api.troubleReply(session, text) : await api.troubleStart(text);
      setTrouble((s) => ({ ...s, result, messages: [...s.messages, { role: "assistant", text: result.message, result: { citations: result.citations } }] }));
    } catch { setError("Couldn't reach the troubleshooting workflow."); }
    finally { setTroubleBusy(false); }
  }

  async function toggle(item: Item) {
    setItems((all) => all.map((row) => row.id === item.id ? { ...row, completed: !item.completed } : row));
    try { await api.setItem(item.id, !item.completed); }
    catch {
      setItems((all) => all.map((row) => row.id === item.id ? { ...row, completed: item.completed } : row));
      setError("Couldn't save checklist progress.");
    }
  }

  const remaining = items.filter((i) => !i.completed).length;

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="logo"><BookOpen size={16} /></div><span>EasyOnboard</span></div>
      <nav>
        {NAV.map(({ id, label, icon: Icon }) => <button key={id} className={tab === id ? "active" : ""} onClick={() => setTab(id)}>
          <Icon size={17} /><span>{label}</span>
          {id === "checklist" && remaining > 0 && <em>{remaining}</em>}
        </button>)}
      </nav>
      {health && <div className="mode">
        <span className={`dot ${health.mode}`} />
        <div><b>{health.mode === "openai" ? health.model : "Offline mode"}</b><small>{health.documents} docs indexed</small></div>
      </div>}
    </aside>
    <main>
      {error && <div className="banner">{error}<button onClick={() => void load()}>Retry</button></div>}
      {loading ? <div className="loading"><LoaderCircle className="spin" size={18} /> Loading…</div> : <>
        {tab === "overview" && <Overview tools={tools} items={items} toggle={toggle} setTab={setTab} ask={ask} troubleshoot={troubleSend} />}
        {tab === "assistant" && <Assistant messages={chat} busy={chatBusy} ask={ask} clear={() => setChat([])} tools={tools} health={health} />}
        {tab === "troubleshoot" && <Troubleshoot state={trouble} busy={troubleBusy} send={troubleSend}
          reset={() => setTrouble({ result: null, messages: [], issue: "" })}
          draft={(toolId) => setDraft({ toolId, issue: trouble.issue, steps: trouble.messages.filter((m) => m.role === "user").slice(1).map((m) => m.text) })} />}
        {tab === "checklist" && <Checklist tools={tools} items={items} toggle={toggle} ask={ask} />}
        {tab === "tools" && <Tools tools={tools} ask={ask} draft={(toolId) => setDraft({ toolId })} />}
      </>}
    </main>
    {draft && <DraftModal context={draft} tool={tools.find((t) => t.id === draft.toolId)} onClose={() => setDraft(null)} />}
  </div>;
}

export function PageHeader({ title, subtitle, children }: { title: string; subtitle?: string; children?: React.ReactNode }) {
  return <header className="page-header"><div><h1>{title}</h1>{subtitle && <p>{subtitle}</p>}</div>{children}</header>;
}
