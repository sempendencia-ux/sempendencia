// src/pages/AssinaturaPage.jsx — Gerenciar plano e assinatura
import React, { useEffect, useState } from "react";
import { api } from "../lib/api";
import { PageLayout } from "../components/Layout";
import { Spinner, fmtD } from "../components/UI";
import { useToast } from "../hooks/useToast";

const PLANOS = [
  {
    id: "essencial",
    nome: "Essencial",
    preco: "R$ 147",
    desc: "1 usuária · até 30 veículos",
    itens: ["Monitoramento SENATRAN + RENAINF","Indicação automática de condutor","CNH e toxicológico","Alertas por e-mail","Painel jurídico"],
  },
  {
    id: "profissional",
    nome: "Profissional",
    preco: "R$ 347",
    desc: "3 usuárias · veículos ilimitados",
    destaque: true,
    itens: ["Tudo do Essencial","Multi-empresa ilimitada","ANTT automático","Alertas por WhatsApp","Procurações digitais","Relatório semanal"],
  },
  {
    id: "enterprise",
    nome: "Enterprise",
    preco: "R$ 897",
    desc: "Usuárias e veículos ilimitados",
    itens: ["Tudo do Profissional","API para integração","White-label disponível","Relatórios personalizados","Suporte prioritário"],
  },
];

const STATUS_LABEL = {
  trialing:  { txt: "Trial ativo",        cor: "#166534", bg: "#DCFCE7" },
  active:    { txt: "Assinante ativo",     cor: "#166534", bg: "#DCFCE7" },
  past_due:  { txt: "Pagamento pendente",  cor: "#92400E", bg: "#FEF3C7" },
  canceled:  { txt: "Cancelada",           cor: "#991B1B", bg: "#FEE2E2" },
  unpaid:    { txt: "Não pago",            cor: "#991B1B", bg: "#FEE2E2" },
  none:      { txt: "Sem plano",           cor: "#374151", bg: "#F3F4F6" },
};

export function AssinaturaPage() {
  const { success, error: toastErr } = useToast();
  const [status, setStatus]   = useState(null);
  const [loading, setLoading] = useState(true);
  const [checkoutLoading, setCheckoutLoading] = useState("");

  useEffect(() => {
    api.assinaturaStatus()
      .then(setStatus)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const assinar = async (plano) => {
    setCheckoutLoading(plano);
    try {
      const { redirect_url } = await api.checkout(plano);
      window.location.href = redirect_url;
    } catch (ex) {
      toastErr("Erro", ex.message);
    } finally {
      setCheckoutLoading("");
    }
  };

  const abrirPortal = async () => {
    try {
      const { redirect_url } = await api.portal();
      window.open(redirect_url, "_blank");
    } catch (ex) {
      toastErr("Erro ao abrir portal", ex.message);
    }
  };

  if (loading) return (
    <PageLayout title="Minha Assinatura">
      <div style={{ padding: 40, textAlign: "center" }}><Spinner size={28}/></div>
    </PageLayout>
  );

  const sl = STATUS_LABEL[status?.status] || STATUS_LABEL.none;
  const ativa = ["active","trialing"].includes(status?.status);

  return (
    <PageLayout title="Minha Assinatura">

      {/* Status atual */}
      <div className="card" style={{ marginBottom: 20 }}>
        <div style={{ display:"flex", alignItems:"center", justifyContent:"space-between", flexWrap:"wrap", gap:12 }}>
          <div style={{ display:"flex", alignItems:"center", gap:14 }}>
            <div style={{ padding:"8px 16px", borderRadius:20, background:sl.bg, color:sl.cor, fontSize:13, fontWeight:600 }}>
              {sl.txt}
            </div>
            {status?.plano && (
              <div style={{ fontSize:13, color:"var(--txt-secondary,#475569)" }}>
                Plano: <strong style={{ color:"var(--txt-primary,#0F172A)", textTransform:"capitalize" }}>{status.plano}</strong>
              </div>
            )}
          </div>
          <div style={{ display:"flex", gap:8, flexWrap:"wrap" }}>
            {ativa && (
              <button className="btn" onClick={abrirPortal}>
                Gerenciar plano / faturas
              </button>
            )}
          </div>
        </div>

        {/* Info trial */}
        {status?.status === "trialing" && status?.trial_ends && (
          <div style={{ marginTop:14, padding:"10px 14px", background:"var(--amber-lt,#FFFBEB)", border:"1px solid var(--amber-mid,#FDE68A)", borderRadius:8, fontSize:12, color:"var(--amber,#D97706)" }}>
            ⏱ Seu período de teste termina em <strong>{fmtD(status.trial_ends)}</strong>. Após essa data, seu cartão será cobrado automaticamente.
          </div>
        )}

        {/* Aviso past_due */}
        {status?.status === "past_due" && (
          <div style={{ marginTop:14, padding:"10px 14px", background:"var(--red-lt,#FEF2F2)", border:"1px solid var(--red-mid,#FECACA)", borderRadius:8, fontSize:12, color:"var(--red,#DC2626)" }}>
            ⚠ Pagamento pendente. <button style={{ background:"none", border:"none", cursor:"pointer", color:"var(--blue,#2563EB)", textDecoration:"underline", fontSize:12, fontFamily:"inherit" }} onClick={abrirPortal}>Atualize seu cartão aqui</button> para evitar suspensão do acesso.
          </div>
        )}
      </div>

      {/* Planos */}
      {!ativa && (
        <>
          <div style={{ fontSize:13, color:"var(--txt-secondary,#475569)", marginBottom:16 }}>
            Escolha um plano. Os primeiros <strong>7 dias são gratuitos</strong> — cancele a qualquer momento antes da cobrança.
          </div>
          <div style={{ display:"grid", gridTemplateColumns:"repeat(auto-fit, minmax(240px,1fr))", gap:16, marginBottom:20 }}>
            {PLANOS.map(p => (
              <div key={p.id} className="card" style={{
                border: p.destaque ? "2px solid var(--blue,#2563EB)" : undefined,
                position:"relative"
              }}>
                {p.destaque && (
                  <div style={{ position:"absolute", top:-12, left:"50%", transform:"translateX(-50%)", background:"var(--blue,#2563EB)", color:"white", fontSize:10, fontWeight:700, padding:"3px 12px", borderRadius:10, whiteSpace:"nowrap" }}>
                    MAIS POPULAR
                  </div>
                )}
                <div style={{ fontSize:15, fontWeight:600, color:"var(--txt-primary,#0F172A)", marginBottom:4 }}>{p.nome}</div>
                <div style={{ fontSize:24, fontWeight:700, color:"var(--blue,#2563EB)", marginBottom:2 }}>{p.preco}<span style={{ fontSize:12, fontWeight:400, color:"var(--txt-secondary,#475569)" }}>/mês</span></div>
                <div style={{ fontSize:11, color:"var(--txt-tertiary,#94A3B8)", marginBottom:14 }}>{p.desc}</div>
                <div style={{ display:"flex", flexDirection:"column", gap:6, marginBottom:16 }}>
                  {p.itens.map((it,i) => (
                    <div key={i} style={{ fontSize:12, color:"var(--txt-secondary,#475569)", display:"flex", gap:6 }}>
                      <span style={{ color:"var(--green,#16A34A)", fontWeight:700, flexShrink:0 }}>✓</span>
                      {it}
                    </div>
                  ))}
                </div>
                <button
                  className={`btn${p.destaque ? " btn-primary" : ""}`}
                  style={{ width:"100%" }}
                  disabled={!!checkoutLoading}
                  onClick={() => assinar(p.id)}
                >
                  {checkoutLoading === p.id ? <Spinner size={14}/> : `Começar trial grátis`}
                </button>
              </div>
            ))}
          </div>
          <div style={{ fontSize:11, color:"var(--txt-tertiary,#94A3B8)", textAlign:"center" }}>
            7 dias grátis · Cancele a qualquer momento · Seu cartão não é cobrado durante o trial
          </div>
        </>
      )}

      {/* Se ativo, mostra resumo do plano */}
      {ativa && status?.plano && (
        <div className="card" style={{ background:"var(--bg-page,#F8FAFC)" }}>
          <div className="card-title">Seu plano atual</div>
          {(() => {
            const p = PLANOS.find(x => x.id === status.plano);
            if (!p) return null;
            return (
              <>
                <div style={{ fontSize:20, fontWeight:700, color:"var(--blue,#2563EB)", marginBottom:4 }}>{p.preco}<span style={{ fontSize:12, fontWeight:400, color:"var(--txt-secondary,#475569)" }}>/mês</span></div>
                <div style={{ fontSize:12, color:"var(--txt-tertiary,#94A3B8)", marginBottom:14 }}>{p.desc}</div>
                <div style={{ display:"grid", gridTemplateColumns:"1fr 1fr", gap:6 }}>
                  {p.itens.map((it,i) => (
                    <div key={i} style={{ fontSize:12, color:"var(--txt-secondary,#475569)", display:"flex", gap:6 }}>
                      <span style={{ color:"var(--green,#16A34A)", fontWeight:700 }}>✓</span>{it}
                    </div>
                  ))}
                </div>
              </>
            );
          })()}
        </div>
      )}

    </PageLayout>
  );
}
