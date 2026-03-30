import React, { useState, useEffect } from "react";
import "./App.css";
import { AuthProvider, useAuth } from "./contexts/AuthContext";
import { useToast } from "./hooks/useToast";
import { ToastContainer, Spinner } from "./components/UI";
import { Sidebar, Header } from "./components/Layout";
import LoginPage     from "./pages/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import { MotoristasPage, EmpresasPage, VeiculosPage, MultasPage,
         RecursosPage, AnttPage, CnhPage, PainelJuridico,
         ConfiguracoesPage } from "./pages/Pages";
import { GovBrPage } from "./pages/GovBrPage";
import { AssinaturaPage } from "./pages/AssinaturaPage";
import { api } from "./lib/api";

const TITLES = {
  dashboard:"Dashboard", painel:"Painel Jurídico", multas:"Multas",
  recursos:"Recursos", antt:"Multas ANTT", empresas:"Empresas",
  veiculos:"Veículos", motoristas:"Motoristas", cnh:"CNH / RENACH",
  govbr:"GOV.BR", configuracoes:"Configurações", usuarios:"Usuários",
};

function Shell() {
  const { user, loading } = useAuth();
  const toast = useToast();
  const [page, setPage]       = useState("dashboard");
  const [notifs, setNotifs]   = useState([]);
  const [notifOpen, setNotifOpen] = useState(false);
  const [pendCount, setPendCount] = useState(0);
  const [dark, setDark]       = useState(() => {
    const saved = localStorage.getItem("sp-theme");
    if (saved) return saved === "dark";
    return window.matchMedia("(prefers-color-scheme: dark)").matches;
  });

  // Apply dark mode to <html>
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
    localStorage.setItem("sp-theme", dark ? "dark" : "light");
  }, [dark]);

  useEffect(() => {
    if (!user) return;
    api.notificacoes().then(setNotifs).catch(() => {});
    api.multas("?status=pendente").then(f => setPendCount(f.length)).catch(() => {});
  }, [user, page]);

  if (loading) return (
    <div style={{display:"flex",alignItems:"center",justifyContent:"center",
      height:"100vh",flexDirection:"column",gap:16,background:"var(--bg-page)"}}>
      <div style={{width:48,height:48,background:"var(--blue)",borderRadius:12,
        display:"flex",alignItems:"center",justifyContent:"center"}}>
        <svg viewBox="0 0 16 16" width="26" height="26" fill="white">
          <path d="M8 1L2 4v4c0 3.3 2.5 6.4 6 7.1C11.5 14.4 14 11.3 14 8V4L8 1z"/>
        </svg>
      </div>
      <Spinner size={24}/>
    </div>
  );

  if (!user) return (
    <>
      <LoginPage onLogin={() => setPage("dashboard")}/>
      <ToastContainer toasts={toast.toasts} dismiss={toast.dismiss}/>
    </>
  );

  const unread = notifs.filter(n => !n.lida).length;
  const nav = (p) => { setPage(p); setNotifOpen(false); };

  const renderPage = () => {
    switch (page) {
      case "dashboard":     return <DashboardPage onNavigate={nav}/>;
      case "painel":        return <PainelJuridico onNavigate={nav}/>;
      case "multas":        return <MultasPage/>;
      case "recursos":      return <RecursosPage/>;
      case "antt":          return <AnttPage/>;
      case "empresas":      return <EmpresasPage/>;
      case "veiculos":      return <VeiculosPage/>;
      case "motoristas":    return <MotoristasPage/>;
      case "cnh":           return <CnhPage/>;
      case "govbr":         return <GovBrPage/>;
      case "assinatura":    return <AssinaturaPage/>;
      case "configuracoes": return <ConfiguracoesPage/>;
      default:              return <DashboardPage onNavigate={nav}/>;
    }
  };

  const DarkToggle = () => (
    <button className="theme-btn" onClick={() => setDark(!dark)}
      title={dark ? "Modo claro" : "Modo escuro"}>
      {dark ? "☀" : "🌙"}
    </button>
  );

  return (
    <>
      <div className="app">
        <Sidebar current={page} onChange={nav} badges={{ multas: pendCount }}/>
        <div className="main">
          <Header
            title={TITLES[page] || page}
            onNotifClick={() => setNotifOpen(!notifOpen)}
            notifCount={unread}
            actions={<DarkToggle/>}
          />

          {notifOpen && (
            <div className="notif-panel">
              <div className="notif-header">
                <span>Notificações</span>
                <button style={{background:"none",border:"none",cursor:"pointer",
                  fontSize:11,color:"var(--blue)",fontFamily:"inherit"}}
                  onClick={() => { api.lerTodas().then(() => api.notificacoes().then(setNotifs)); }}>
                  Ler todas
                </button>
              </div>
              {!notifs.length
                ? <div style={{padding:24,textAlign:"center",color:"var(--txt-tertiary)",fontSize:13}}>
                    Nenhuma notificação
                  </div>
                : notifs.slice(0, 15).map(n => (
                  <div key={n.notif_id} className="notif-item">
                    <div style={{width:7,height:7,borderRadius:"50%",flexShrink:0,marginTop:5,
                      background: n.lida ? "var(--txt-disabled)" : "var(--blue)"}}/>
                    <div>
                      <div className="notif-msg">{n.titulo}</div>
                      <div className="notif-time">{n.mensagem}</div>
                    </div>
                  </div>
                ))
              }
            </div>
          )}

          <div style={{flex:1,overflow:"auto"}}>{renderPage()}</div>
        </div>
      </div>
      <ToastContainer toasts={toast.toasts} dismiss={toast.dismiss}/>
    </>
  );
}

export default function App() {
  return <AuthProvider><Shell/></AuthProvider>;
}
