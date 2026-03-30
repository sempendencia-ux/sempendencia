// src/components/Layout.jsx
import React, { useState } from "react";
import { useAuth } from "../contexts/AuthContext";

const NAV = [
  { key:"dashboard",      label:"Dashboard",       icon:"▦", section:"main" },
  { key:"painel",         label:"Painel Jurídico", icon:"⚖", section:"main" },
  { key:"multas",         label:"Multas",          icon:"⚠", badge:"multas", section:"main" },
  { key:"recursos",       label:"Recursos",        icon:"📋", section:"main" },
  { key:"antt",           label:"ANTT",            icon:"🚛", section:"main" },
  { key:"empresas",       label:"Empresas",        icon:"🏢", section:"cadastros" },
  { key:"veiculos",       label:"Veículos",        icon:"🚗", section:"cadastros" },
  { key:"motoristas",     label:"Motoristas",      icon:"👤", section:"cadastros" },
  { key:"cnh",            label:"CNH / RENACH",    icon:"🪪", section:"cadastros" },
  { key:"govbr",          label:"GOV.BR",          icon:"🔐", section:"sistema" },
  { key:"assinatura",     label:"Minha Assinatura", icon:"💳", section:"sistema" },
  { key:"configuracoes",  label:"Configurações",   icon:"⚙",  section:"sistema" },
  { key:"usuarios",       label:"Usuários",        icon:"🔑", section:"sistema", adminOnly:true },
];

const SECTIONS = [
  { key:"main",      label:"Principal"  },
  { key:"cadastros", label:"Cadastros"  },
  { key:"sistema",   label:"Sistema"    },
];

export function Sidebar({ current, onChange, badges = {} }) {
  const { user, logout, isAdmin } = useAuth();
  const [collapsed, setCollapsed] = useState(false);

  return (
    <aside className={`sidebar${collapsed?" sidebar-collapsed":""}`}>
      <div className="sidebar-logo">
        <div className="logo-icon">
          <svg viewBox="0 0 16 16" width="18" height="18" fill="white">
            <path d="M8 1L2 4v4c0 3.3 2.5 6.4 6 7.1C11.5 14.4 14 11.3 14 8V4L8 1z"/>
          </svg>
        </div>
        {!collapsed && (
          <div>
            <div className="logo-text">SemPendência</div>
            <div className="logo-sub">Gestão Jurídica</div>
          </div>
        )}
        <button className="collapse-btn" onClick={() => setCollapsed(!collapsed)}>{collapsed?"›":"‹"}</button>
      </div>

      <nav className="nav">
        {SECTIONS.map(sec => {
          const items = NAV.filter(n => n.section === sec.key && (!n.adminOnly || isAdmin));
          if (!items.length) return null;
          return (
            <div className="nav-section" key={sec.key}>
              {!collapsed && <div className="nav-section-label">{sec.label}</div>}
              {items.map(item => (
                <button key={item.key} className={`nav-item${current===item.key?" active":""}`}
                  onClick={() => onChange(item.key)} title={collapsed ? item.label : ""}>
                  <span className="nav-icon">{item.icon}</span>
                  {!collapsed && <span>{item.label}</span>}
                  {!collapsed && badges[item.badge] > 0 && (
                    <span className="nav-badge">{badges[item.badge]}</span>
                  )}
                </button>
              ))}
            </div>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <div className="user-chip">
          <div className="avatar av-blue">{(user?.nome||"U")[0].toUpperCase()}</div>
          {!collapsed && (
            <>
              <div className="user-info" style={{flex:1,minWidth:0}}>
                <div className="name" style={{overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap"}}>{user?.nome}</div>
                <div className="role" style={{textTransform:"capitalize"}}>{user?.role}</div>
              </div>
              <button onClick={logout} title="Sair"
                style={{background:"none",border:"none",cursor:"pointer",fontSize:16,color:"var(--color-text-tertiary)",padding:"4px",flexShrink:0}}>⏻</button>
            </>
          )}
        </div>
      </div>
    </aside>
  );
}

export function Header({ title, onNotifClick, notifCount = 0, actions }) {
  return (
    <header className="header">
      <span className="header-title">{title}</span>
      <div style={{flex:1}}/>
      {actions}
      <button className="header-btn" onClick={onNotifClick} title="Notificações">
        <svg viewBox="0 0 16 16" width="16" height="16" fill="currentColor">
          <path d="M8 1a5 5 0 00-5 5v3l-1.5 2H14.5L13 9V6a5 5 0 00-5-5zM6.5 13a1.5 1.5 0 003 0h-3z"/>
        </svg>
        {notifCount > 0 && <span className="notif-dot"/>}
      </button>
    </header>
  );
}

export function PageLayout({ title, actions, children }) {
  return (
    <div className="content">
      <div className="page-toolbar">
        <h2 style={{fontSize:16,fontWeight:500,margin:0,color:"var(--color-text-primary)"}}>{title}</h2>
        <div style={{flex:1}}/>
        {actions}
      </div>
      {children}
    </div>
  );
}
