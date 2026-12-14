import { FileText, RotateCcw } from "lucide-react";
import type { TroubleState } from "../App";
import { PageHeader } from "../App";
import { Composer, Thread } from "../components/Chat";

const ISSUES = ["Can't connect to the test environment", "LoadRunner controller unavailable", "Source Control permission denied"];
const STATUS = { active: "In progress", resolved: "Resolved", escalated: "Escalated" };

export function Troubleshoot({ state, busy, send, reset, draft }: {
  state: TroubleState; busy: boolean; send: (m: string) => void; reset: () => void; draft: (toolId: string) => void;
}) {
  const r = state.result;
  const ended = r && r.status !== "active";
  return <div className="page chat-page">
    <PageHeader title="Troubleshoot" subtitle="A guided, documented check at a time, at most three steps before routing you to support.">
      {r && <button className="btn ghost" onClick={reset}><RotateCcw size={14} /> Start over</button>}
    </PageHeader>
    {r && <div className="stepper">
      <span className="stepper-tool">{r.tool_name}</span>
      <div className="steps">{Array.from({ length: r.max_steps }, (_, i) => <span key={i} className={i < r.step ? "on" : ""} />)}</div>
      <span className={`status ${r.status}`}>{STATUS[r.status]}</span>
    </div>}
    <Thread messages={state.messages} busy={busy} busyLabel="Checking the guides…" empty={<div className="empty">
      <h2>What's blocking you?</h2>
      <p className="muted">Describe the tool and what went wrong, or pick a common issue. I can't inspect your account or network. I only follow the documented checks.</p>
      <div className="suggestions">{ISSUES.map((s) => <button key={s} onClick={() => send(s)}>{s}</button>)}</div>
    </div>} />
    <div className="composer-dock">
      {r?.escalated && <div className="escalate">
        <div><b>Hand off to {r.tool_name} support</b><small>Prefilled with your issue and the steps you tried.</small></div>
        <button className="btn primary" onClick={() => draft(r.tool_id)}><FileText size={15} /> Draft request</button>
      </div>}
      {ended ? <button className="btn ghost wide" onClick={reset}><RotateCcw size={14} /> Start a new session</button>
        : <Composer placeholder={r ? "Tell me what happened…" : "e.g. LoadRunner says controller unavailable"} disabled={busy} onSubmit={send} />}
    </div>
  </div>;
}
