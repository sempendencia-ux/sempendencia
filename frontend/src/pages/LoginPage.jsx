// src/pages/LoginPage.jsx
import React, { useState } from "react";
import { useAuth } from "../contexts/AuthContext";
import { FG, Inp, Spinner } from "../components/UI";

export default function LoginPage({ onLogin }) {
  const { login } = useAuth();
  const [f, setF]   = useState({ email:"", password:"" });
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);
  const [show, setShow] = useState(false);
  const set = k => e => setF(p => ({...p, [k]: e.target.value}));

  const handle = async e => {
    e.preventDefault(); setErr(""); setLoading(true);
    try { await login(f.email, f.password); onLogin(); }
    catch(ex) { setErr(ex.message || "Credenciais inválidas"); }
    finally { setLoading(false); }
  };

  return (
    <div className="login-bg">
      <div className="login-card">
        <div className="login-logo">
          <div style={{width:42,height:42,background:"#185FA5",borderRadius:10,display:"flex",alignItems:"center",justifyContent:"center"}}>
            <svg viewBox="0 0 16 16" width="24" height="24" fill="white">
              <path d="M8 1L2 4v4c0 3.3 2.5 6.4 6 7.1C11.5 14.4 14 11.3 14 8V4L8 1z"/>
            </svg>
          </div>
          <div>
            <div style={{fontSize:20,fontWeight:500,color:"var(--color-text-primary)"}}>SemPendência</div>
            <div style={{fontSize:12,color:"var(--color-text-secondary)"}}>Gestão Jurídica de Trânsito</div>
          </div>
        </div>
        {err && <div className="alert alert-danger" style={{marginBottom:14}}>{err}</div>}
        <form onSubmit={handle}>
          <FG label="E-mail" required><Inp type="email" value={f.email} onChange={set("email")} autoComplete="email" required/></FG>
          <FG label="Senha" required>
            <div style={{position:"relative"}}>
              <Inp type={show?"text":"password"} value={f.password} onChange={set("password")} style={{paddingRight:40}} required/>
              <button type="button" onClick={()=>setShow(!show)}
                style={{position:"absolute",right:10,top:"50%",transform:"translateY(-50%)",background:"none",border:"none",cursor:"pointer",fontSize:11,color:"var(--color-text-tertiary)"}}>
                {show?"ocultar":"ver"}
              </button>
            </div>
          </FG>
          <button type="submit" className="btn btn-primary" style={{width:"100%",marginTop:6}} disabled={loading}>
            {loading ? <Spinner size={16}/> : "Entrar"}
          </button>
        </form>
      </div>
    </div>
  );
}
