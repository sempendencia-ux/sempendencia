// src/components/UI.jsx
import React from "react";

// ── Badge ─────────────────────────────────────────────────────────────────────
const B = {
  pendente:"badge-warning", paga:"badge-success", vencida:"badge-danger",
  recurso:"badge-info", cancelada:"badge-gray", ativa:"badge-success",
  inativa:"badge-gray", ativo:"badge-success", inativo:"badge-gray",
  baixo:"badge-success", medio:"badge-warning", alto:"badge-danger", critico:"badge-critico",
  deferido:"badge-success", indeferido:"badge-danger", em_analise:"badge-info",
  protocolado:"badge-info", defesa_previa:"badge-info", jari:"badge-warning", cetran:"badge-purple",
  admin:"badge-info", operador:"badge-success", consultor:"badge-gray",
  apto:"badge-success", inapto:"badge-danger", pendente_tox:"badge-warning",
  regular:"badge-success", suspensa:"badge-danger", cassada:"badge-critico",
};
const L = {
  pendente:"Pendente", paga:"Paga", vencida:"Vencida", recurso:"Em Recurso",
  cancelada:"Cancelada", ativa:"Ativa", inativa:"Inativa", ativo:"Ativo", inativo:"Inativo",
  baixo:"Baixo", medio:"Médio", alto:"Alto", critico:"Crítico",
  deferido:"Deferido", indeferido:"Indeferido", em_analise:"Em Análise",
  protocolado:"Protocolado", defesa_previa:"Defesa Prévia", jari:"JARI", cetran:"CETRAN",
  admin:"Admin", operador:"Gestor", consultor:"Consultor",
  apto:"Apto", inapto:"Inapto", regular:"Regular", suspensa:"Suspensa", cassada:"Cassada",
};
export function Badge({ status }) {
  const cls = B[status] || "badge-gray";
  const lbl = L[status] || status || "—";
  return <span className={`badge ${cls}`}>{lbl}</span>;
}

// ── Modal ─────────────────────────────────────────────────────────────────────
export function Modal({ open, onClose, title, children, size = "md" }) {
  if (!open) return null;
  const w = { sm:"380px", md:"540px", lg:"720px", xl:"900px" }[size];
  return (
    <div className="modal-overlay" onClick={e => e.target === e.currentTarget && onClose()}>
      <div className="modal" style={{ maxWidth: w }}>
        <div className="modal-header">
          <span className="modal-title">{title}</span>
          <button className="modal-close" onClick={onClose}>✕</button>
        </div>
        <div className="modal-body">{children}</div>
      </div>
    </div>
  );
}

// ── Form helpers ──────────────────────────────────────────────────────────────
export function FG({ label, error, hint, required, children }) {
  return (
    <div className="form-group">
      {label && <label className="form-label">{label}{required && <span style={{color:"#E24B4A"}}> *</span>}</label>}
      {children}
      {hint  && <div style={{fontSize:11,color:"var(--color-text-tertiary)",marginTop:3}}>{hint}</div>}
      {error && <div style={{fontSize:11,color:"#A32D2D",marginTop:3}}>{error}</div>}
    </div>
  );
}
export const Inp = ({ ...p }) => <input className="form-input" {...p} />;
export const Sel = ({ children, ...p }) => <select className="form-input" {...p}>{children}</select>;
export const Tex = ({ ...p }) => <textarea className="form-input" rows={3} {...p} />;

// ── Table ─────────────────────────────────────────────────────────────────────
export function Table({ cols, rows, loading, empty }) {
  if (loading) return <div style={{padding:40,textAlign:"center"}}><Spinner size={28}/></div>;
  if (!rows?.length) return empty || <EmptyState icon="📋" title="Nenhum registro" description="Nada encontrado." />;
  return (
    <div className="table-wrap">
      <table>
        <thead><tr>{cols.map(c => <th key={c.label} style={c.style}>{c.label}</th>)}</tr></thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={row.id || i}>
              {cols.map(c => (
                <td key={c.label} style={c.style}>
                  {c.render ? c.render(row) : row[c.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ── Toast ─────────────────────────────────────────────────────────────────────
export function ToastContainer({ toasts, dismiss }) {
  return (
    <div style={{position:"fixed",bottom:20,right:20,zIndex:9999,display:"flex",flexDirection:"column",gap:8}}>
      {toasts.map(t => (
        <div key={t.id} className={`toast toast-${t.type}`} onClick={() => dismiss(t.id)}>
          <div style={{fontWeight:500,fontSize:13}}>{t.title}</div>
          {t.description && <div style={{fontSize:12,opacity:.85,marginTop:2}}>{t.description}</div>}
        </div>
      ))}
    </div>
  );
}

// ── Confirm dialog ────────────────────────────────────────────────────────────
export function Confirm({ open, onClose, onConfirm, title, message, danger }) {
  return (
    <Modal open={open} onClose={onClose} title={title} size="sm">
      <p style={{fontSize:13,color:"var(--color-text-secondary)",marginBottom:20,lineHeight:1.5}}>{message}</p>
      <div style={{display:"flex",justifyContent:"flex-end",gap:8}}>
        <button className="btn" onClick={onClose}>Cancelar</button>
        <button className={`btn ${danger?"btn-danger":"btn-primary"}`}
          onClick={() => { onConfirm(); onClose(); }}>Confirmar</button>
      </div>
    </Modal>
  );
}

// ── Empty state ───────────────────────────────────────────────────────────────
export function EmptyState({ icon, title, description, action }) {
  return (
    <div style={{textAlign:"center",padding:"48px 20px"}}>
      <div style={{fontSize:32,marginBottom:12,opacity:.4}}>{icon}</div>
      <div style={{fontSize:15,fontWeight:500,color:"var(--color-text-primary)",marginBottom:6}}>{title}</div>
      <div style={{fontSize:13,color:"var(--color-text-secondary)",marginBottom:action?20:0}}>{description}</div>
      {action}
    </div>
  );
}

// ── Spinner ───────────────────────────────────────────────────────────────────
export function Spinner({ size = 20 }) {
  return <div style={{width:size,height:size,border:"2px solid var(--color-border-tertiary)",
    borderTopColor:"#185FA5",borderRadius:"50%",animation:"spin .7s linear infinite",display:"inline-block"}} />;
}

// ── Utils ─────────────────────────────────────────────────────────────────────
export const fmtR = v =>
  new Intl.NumberFormat("pt-BR", { style:"currency", currency:"BRL" }).format(v || 0);

export const fmtD = v => {
  if (!v) return "—";
  const d = typeof v === "string" ? new Date(v.includes("T") ? v : v + "T12:00:00") : v;
  return d.toLocaleDateString("pt-BR");
};

export const diasRestantes = v => {
  if (!v) return null;
  const d = new Date(v.includes("T") ? v : v + "T12:00:00");
  return Math.ceil((d - new Date()) / 86400000);
};

export const corPrazo = dias => {
  if (dias === null) return undefined;
  if (dias < 0)   return "#A32D2D";
  if (dias <= 5)  return "#A32D2D";
  if (dias <= 15) return "#854F0B";
  return undefined;
};
