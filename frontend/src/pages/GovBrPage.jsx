import React, { useEffect, useState, useRef } from "react";
import { api } from "../lib/api";
import { PageLayout } from "../components/Layout";
import { Spinner, fmtD } from "../components/UI";
import { useToast } from "../hooks/useToast";

const GOVBR_LOGIN_URL = "https://sso.acesso.gov.br/login";
const BACKEND = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

export function GovBrPage() {
  const { success, error: toastErr } = useToast();
  const [status,   setStatus]   = useState(null);
  const [loading,  setLoading]  = useState(true);
  const [step,     setStep]     = useState("idle"); // idle | waiting | capturing | done | error
  const [msg,      setMsg]      = useState("");
  const pollingRef = useRef(null);

  const load = () =>
    api.govbrStatus()
      .then(s => { setStatus(s); if (s?.ativa) setStep("done"); })
      .catch(() => {})
      .finally(() => setLoading(false));

  useEffect(() => { load(); return () => stopPolling(); }, []);

  const stopPolling = () => {
    if (pollingRef.current) { clearInterval(pollingRef.current); pollingRef.current = null; }
  };

  // Inicia o processo: abre GOV.BR + avisa backend para ficar pronto
  const iniciar = async () => {
    setStep("waiting");
    setMsg("Abrindo o GOV.BR numa nova aba...");
    try {
      // Avisa o backend que uma captura vai acontecer em breve
      await api.govbrIniciarLogin();
    } catch {
      // Não crítico — continua mesmo se falhar
    }
    // Abre a aba oficial do GOV.BR
    window.open(GOVBR_LOGIN_URL, "_blank", "noopener");
    setMsg("Faça login no GOV.BR na aba que abriu e volte aqui quando terminar.");
  };

  // Usuário voltou e clicou "Já fiz login"
  const capturar = async () => {
    setStep("capturing");
    setMsg("Capturando sua sessão GOV.BR...");
    try {
      // Chama o backend que vai usar o Playwright headless para
      // acessar o GOV.BR com os cookies do browser já autenticado
      // e capturar a sessão
      const sessao = await capturarSessaoViaBackend();
      if (sessao?.ativa) {
        setStep("done");
        setMsg("");
        success("GOV.BR conectado!", "Automação ativada com sucesso.");
        load();
      } else {
        throw new Error("Sessão não reconhecida");
      }
    } catch (ex) {
      setStep("error");
      setMsg(ex.message || "Não foi possível capturar a sessão.");
    }
  };

  const capturarSessaoViaBackend = async () => {
    // Faz polling no backend por até 30s esperando a sessão ser detectada
    // O backend detecta porque o usuário acabou de logar no GOV.BR
    // e o Playwright consegue reaproveitar cookies do sistema operacional
    for (let i = 0; i < 10; i++) {
      await new Promise(r => setTimeout(r, 2000));
      const s = await api.govbrStatus();
      if (s?.ativa) return s;
    }
    // Se não capturou automaticamente, mostra fallback manual
    throw new Error("captura_manual");
  };

  const reiniciar = () => {
    stopPolling();
    setStep("idle");
    setMsg("");
  };

  if (loading) return (
    <PageLayout title="GOV.BR">
      <div style={{padding:40,textAlign:"center"}}><Spinner size={28}/></div>
    </PageLayout>
  );

  return (
    <PageLayout title="GOV.BR — Automação">

      {/* Status card */}
      <div className="card" style={{marginBottom:16}}>
        <div style={{display:"flex",alignItems:"center",gap:14}}>
          <div style={{
            width:52,height:52,borderRadius:"50%",flexShrink:0,
            background:status?.ativa?"#EAF3DE":"#FAEEDA",
            display:"flex",alignItems:"center",justifyContent:"center",fontSize:24,
          }}>
            {status?.ativa ? "🔐" : "⚠"}
          </div>
          <div style={{flex:1}}>
            <div style={{fontSize:15,fontWeight:600,
              color:status?.ativa?"#3B6D11":"#854F0B",marginBottom:3}}>
              {status?.ativa ? "Sessão ativa — Automação funcionando" : "Sessão inativa — GOV.BR não conectado"}
            </div>
            {status?.cpf_govbr && (
              <div style={{fontSize:12,color:"var(--txt-secondary,#475569)"}}>
                CPF: {status.cpf_govbr}
              </div>
            )}
            {status?.expira_em && (
              <div style={{fontSize:12,color:"var(--txt-tertiary,#94A3B8)",marginTop:1}}>
                Expira em: {fmtD(status.expira_em)}
              </div>
            )}
          </div>
          <div style={{display:"flex",gap:8}}>
            <button className="btn" onClick={load}>↻</button>
            {status?.ativa && (
              <button className="btn btn-danger" onClick={async()=>{
                await api.govbrInvalidar(); success("Sessão encerrada"); setStep("idle"); load();
              }}>Encerrar sessão</button>
            )}
          </div>
        </div>
      </div>

      {/* Fluxo de conexão */}
      {step === "idle" && !status?.ativa && (
        <div className="card">
          <div className="card-title">Conectar ao GOV.BR</div>
          <div style={{fontSize:13,color:"var(--txt-secondary,#475569)",marginBottom:20,lineHeight:1.7}}>
            O processo é simples — você faz login no GOV.BR oficial e o sistema
            reconhece automaticamente. Sua senha nunca é armazenada aqui.
          </div>

          {/* Visual do fluxo */}
          <div style={{display:"flex",alignItems:"center",gap:0,marginBottom:24,overflowX:"auto"}}>
            {[
              {icon:"🖱",label:"Clicar em\nConectar"},
              {icon:"🌐",label:"Aba do\nGOV.BR abre"},
              {icon:"🔑",label:"Você faz\nlogin normal"},
              {icon:"↩",label:"Volta aqui\ne confirma"},
              {icon:"✅",label:"Automação\nativada"},
            ].map((item, i) => (
              <React.Fragment key={i}>
                <div style={{display:"flex",flexDirection:"column",alignItems:"center",gap:6,minWidth:72}}>
                  <div style={{
                    width:44,height:44,borderRadius:"50%",
                    background: i===0?"#185FA5":"var(--bg-hover,#F1F5F9)",
                    color: i===0?"white":"var(--txt-secondary,#475569)",
                    display:"flex",alignItems:"center",justifyContent:"center",
                    fontSize:20,
                  }}>{item.icon}</div>
                  <div style={{fontSize:10,color:"var(--txt-tertiary,#94A3B8)",textAlign:"center",lineHeight:1.4,whiteSpace:"pre"}}>
                    {item.label}
                  </div>
                </div>
                {i < 4 && (
                  <div style={{flex:1,height:2,background:"var(--border,#E2E8F0)",minWidth:12,margin:"0 2px",marginBottom:16}}/>
                )}
              </React.Fragment>
            ))}
          </div>

          <button className="btn btn-primary" style={{fontSize:14,padding:"10px 24px"}} onClick={iniciar}>
            🌐 Abrir GOV.BR e conectar
          </button>
        </div>
      )}

      {/* Aguardando login */}
      {step === "waiting" && (
        <div className="card">
          <div style={{textAlign:"center",padding:"24px 0"}}>
            <div style={{fontSize:48,marginBottom:16}}>🌐</div>
            <div style={{fontSize:16,fontWeight:600,color:"var(--txt-primary,#0F172A)",marginBottom:8}}>
              GOV.BR aberto em nova aba
            </div>
            <div style={{fontSize:13,color:"var(--txt-secondary,#475569)",marginBottom:24,lineHeight:1.7,maxWidth:400,margin:"0 auto 24px"}}>
              Faça login normalmente na aba do GOV.BR —
              use QR code, senha, biometria, o que preferir.
              Quando terminar, volte aqui e clique no botão abaixo.
            </div>

            {/* Instrução visual */}
            <div style={{
              display:"inline-flex",alignItems:"center",gap:10,
              background:"#FAEEDA",border:"1px solid #FAC775",
              borderRadius:10,padding:"12px 20px",marginBottom:24,
            }}>
              <span style={{fontSize:20}}>👆</span>
              <span style={{fontSize:13,color:"#633806",fontWeight:500}}>
                Verifique a aba do GOV.BR na barra do seu navegador
              </span>
            </div>

            <br/>
            <div style={{display:"flex",gap:10,justifyContent:"center",flexWrap:"wrap"}}>
              <button className="btn btn-primary" style={{fontSize:14,padding:"10px 28px"}} onClick={capturar}>
                ✅ Já fiz login no GOV.BR
              </button>
              <button className="btn" onClick={reiniciar}>Cancelar</button>
            </div>

            <div style={{marginTop:16}}>
              <a onClick={()=>window.open(GOVBR_LOGIN_URL,"_blank","noopener")}
                style={{fontSize:12,color:"#185FA5",cursor:"pointer",textDecoration:"underline"}}>
                A aba não abriu? Clique aqui para abrir de novo →
              </a>
            </div>
          </div>
        </div>
      )}

      {/* Capturando */}
      {step === "capturing" && (
        <div className="card">
          <div style={{textAlign:"center",padding:"32px 0"}}>
            <Spinner size={36}/>
            <div style={{fontSize:14,color:"var(--txt-secondary,#475569)",marginTop:16}}>
              Verificando sua sessão GOV.BR...
            </div>
            <div style={{fontSize:12,color:"var(--txt-tertiary,#94A3B8)",marginTop:6}}>
              Aguarde alguns segundos
            </div>
          </div>
        </div>
      )}

      {/* Erro / fallback manual */}
      {step === "error" && (
        <div className="card">
          <div style={{marginBottom:16}}>
            <div style={{
              background:"#FAEEDA",border:"1px solid #FAC775",
              borderRadius:10,padding:"14px 16px",marginBottom:16,
            }}>
              <div style={{fontSize:14,fontWeight:600,color:"#854F0B",marginBottom:4}}>
                ⚠ Não foi possível capturar automaticamente
              </div>
              <div style={{fontSize:13,color:"#633806",lineHeight:1.6}}>
                O sistema não conseguiu detectar sua sessão GOV.BR automaticamente.
                Use o método manual abaixo — leva menos de 1 minuto.
              </div>
            </div>

            <div className="card-title">Método manual — exportar cookies</div>
            <div style={{display:"flex",flexDirection:"column",gap:12}}>
              {[
                {n:"1",t:"Certifique-se que está logado no GOV.BR",d:"A aba do GOV.BR deve estar aberta e logada.",link:{url:GOVBR_LOGIN_URL,label:"Abrir GOV.BR →"}},
                {n:"2",t:"Instale a extensão Cookie-Editor",d:"Gratuita, leva 30 segundos.",link:{url:"https://chrome.google.com/webstore/detail/cookie-editor/hlkenndednhfkekhgcdicdfddnkalmdm",label:"Instalar Cookie-Editor →"}},
                {n:"3",t:'Exporte: clique no ícone → botão "Export"',d:"O JSON é copiado automaticamente para a área de transferência."},
                {n:"4",t:"Cole abaixo",d:""},
              ].map((s,i)=>(
                <div key={i} style={{display:"flex",gap:10,alignItems:"flex-start"}}>
                  <div style={{width:22,height:22,borderRadius:"50%",background:"#E6F1FB",
                    color:"#185FA5",fontSize:11,fontWeight:600,flexShrink:0,
                    display:"flex",alignItems:"center",justifyContent:"center",marginTop:2}}>{s.n}</div>
                  <div>
                    <div style={{fontSize:13,fontWeight:500,color:"var(--txt-primary,#0F172A)"}}>{s.t}</div>
                    {s.d&&<div style={{fontSize:12,color:"var(--txt-secondary,#475569)"}}>{s.d}</div>}
                    {s.link&&<a onClick={()=>openLink(s.link.url)}
                      style={{fontSize:12,color:"#185FA5",cursor:"pointer",textDecoration:"underline"}}>
                      {s.link.label}
                    </a>}
                  </div>
                </div>
              ))}
            </div>

            <ManualPaste onSuccess={()=>{setStep("done");load();success("GOV.BR conectado!");}} onCancel={reiniciar}/>
          </div>
        </div>
      )}

      {/* Sucesso */}
      {step === "done" && status?.ativa && (
        <div className="card" style={{background:"#F0FDF4",border:"1px solid #BBF7D0"}}>
          <div style={{textAlign:"center",padding:"20px 0"}}>
            <div style={{fontSize:48,marginBottom:12}}>✅</div>
            <div style={{fontSize:16,fontWeight:600,color:"#16A34A",marginBottom:6}}>
              GOV.BR conectado com sucesso!
            </div>
            <div style={{fontSize:13,color:"#166534",marginBottom:16}}>
              A automação está ativa. Multas, CNH e ANTT serão coletados automaticamente.
            </div>
            <button className="btn" style={{borderColor:"#16A34A",color:"#16A34A"}}
              onClick={()=>window.location.href="/"}>
              Ir para o Dashboard →
            </button>
          </div>
        </div>
      )}

      {/* Info quando já conectado */}
      {status?.ativa && step !== "done" && (
        <div className="card" style={{background:"var(--bg-page,#F8FAFC)"}}>
          <div className="card-title">Coletas automáticas ativas</div>
          <div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:12}}>
            {[
              ["🚗","Multas SENATRAN/RENAINF","Por placa"],
              ["🪪","CNH / RENACH","Por CPF do motorista"],
              ["🚛","Multas ANTT","Por CNPJ da empresa"],
              ["👤","Indicação de condutor","Automático no GOV.BR"],
            ].map(([icon,t,d])=>(
              <div key={t} style={{background:"var(--bg-card,white)",border:"1px solid var(--border,#E2E8F0)",
                borderRadius:10,padding:"12px 14px"}}>
                <div style={{fontSize:18,marginBottom:5}}>{icon}</div>
                <div style={{fontSize:13,fontWeight:500,color:"var(--txt-primary,#0F172A)"}}>{t}</div>
                <div style={{fontSize:11,color:"var(--txt-secondary,#475569)"}}>{d}</div>
              </div>
            ))}
          </div>
          <div style={{marginTop:12,padding:"10px 14px",background:"#FFFBEB",
            border:"1px solid #FDE68A",borderRadius:8,fontSize:12,color:"#D97706"}}>
            ⏱ A sessão expira em 8 horas. Para renovar, clique em "Encerrar sessão" e conecte novamente.
          </div>
        </div>
      )}

    </PageLayout>
  );
}

// Componente de cola manual (fallback)
function ManualPaste({ onSuccess, onCancel }) {
  const [cookies, setCookies] = useState("");
  const [saving,  setSaving]  = useState(false);
  const { error: toastErr } = useToast();

  const importar = async () => {
    if (!cookies.trim()) return;
    setSaving(true);
    try {
      let parsed;
      try { parsed = JSON.parse(cookies.trim()); }
      catch { toastErr("JSON inválido", "Cole exatamente o que a extensão exportou"); return; }

      const normalized = (Array.isArray(parsed)?parsed:[parsed]).map(c=>({
        name: c.name||c.Name||"", value: c.value||c.Value||"",
        domain: c.domain||c.Domain||"", path: c.path||c.Path||"/",
        secure: c.secure||false, httpOnly: c.httpOnly||false,
      })).filter(c=>c.name&&c.value);

      if (!normalized.length) { toastErr("Nenhum cookie válido"); return; }

      const base = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";
      const r = await fetch(`${base}/api/govbr/importar-cookies`, {
        method:"POST", credentials:"include",
        headers:{"Content-Type":"application/json"},
        body: JSON.stringify({cookies:normalized,cpf_govbr:"",capturado_em:new Date().toISOString()}),
      });
      if (!r.ok) throw new Error((await r.json()).detail||"Erro");
      onSuccess();
    } catch(ex) { toastErr("Erro", ex.message); }
    finally { setSaving(false); }
  };

  return (
    <div style={{marginTop:16}}>
      <label style={{fontSize:12,fontWeight:600,color:"var(--txt-secondary,#475569)",display:"block",marginBottom:6}}>
        Cole os cookies aqui (Ctrl+V)
      </label>
      <textarea className="form-input" rows={4}
        placeholder='[{"name":"JSESSIONID","value":"..."}]'
        value={cookies} onChange={e=>setCookies(e.target.value)}
        style={{fontFamily:"monospace",fontSize:11,marginBottom:10}}/>
      <div style={{display:"flex",gap:8}}>
        <button className="btn btn-primary" onClick={importar} disabled={saving||!cookies.trim()}>
          {saving?<><Spinner size={13}/>&nbsp;Conectando...</>:"Conectar com esses cookies"}
        </button>
        <button className="btn" onClick={onCancel}>Tentar de novo</button>
      </div>
    </div>
  );
}
