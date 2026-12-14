import { useEffect, useState } from "react";
import { Check, Copy, X } from "lucide-react";
import { api, Tool } from "../api";

export type DraftContext = { toolId: string; issue?: string; steps?: string[] };

export function DraftModal({ context, tool, onClose }: { context: DraftContext; tool?: Tool; onClose: () => void }) {
  const [environment, setEnvironment] = useState("Sandbox Alpha");
  const [error, setError] = useState("");
  const [text, setText] = useState("");
  const [copied, setCopied] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  useEffect(() => {
    const timer = setTimeout(() => {
      api.draft({
        tool_id: context.toolId,
        environment: environment || "Not specified",
        problem_summary: context.issue || `Need access to ${tool?.name ?? "this tool"} for onboarding`,
        error_message: error,
        steps_attempted: context.steps ?? [],
        requested_access: tool?.prerequisites[0] ?? "Minimum documented access",
      }).then((r) => { setText(r.draft); setFailed(false); }).catch(() => setFailed(true));
    }, 250);
    return () => clearTimeout(timer);
  }, [context, tool, environment, error]);

  return <div className="overlay" onClick={onClose}>
    <div className="modal" role="dialog" aria-modal="true" aria-labelledby="draft-title" onClick={(e) => e.stopPropagation()}>
      <div className="modal-head">
        <div><h2 id="draft-title">Access request draft</h2><p>{tool?.name} · {tool?.support_route}</p></div>
        <button className="icon-btn" onClick={onClose} aria-label="Close"><X size={18} /></button>
      </div>
      <div className="fields">
        <label>Environment<input value={environment} onChange={(e) => setEnvironment(e.target.value)} /></label>
        <label>Exact error<input value={error} onChange={(e) => setError(e.target.value)} placeholder="e.g. Controller unavailable" /></label>
      </div>
      {failed ? <p className="muted">Couldn't generate the draft. Check the backend.</p> : <textarea value={text} onChange={(e) => setText(e.target.value)} rows={11} />}
      <div className="modal-foot">
        <small>Nothing is submitted. Copy it and send it yourself.</small>
        <button className="btn primary" disabled={!text} onClick={() => void navigator.clipboard.writeText(text).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1500); })}>
          {copied ? <Check size={15} /> : <Copy size={15} />}{copied ? "Copied" : "Copy draft"}
        </button>
      </div>
    </div>
  </div>;
}
