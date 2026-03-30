// src/pages/DashboardPage.jsx
import React, { useEffect, useState } from "react";
import { api } from "../lib/api";
import { fmtR, fmtD, Spinner, EmptyState } from "../components/UI";
import { PageLayout } from "../components/Layout";

const MESES = ["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"];

function Stat({ label, value, sub, color, onClick }) {
  return (
    <div className={`stat-card${color?" "+color:""}`} onClick={onClick} style={onClick?{cursor:"pointer"}:{}}>
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {sub && <div className="stat-sub">{sub}</div>}
    </div>
  );
}

function BarChart({ data }) {
  if (!data?.length) return null;
  const max = Math.max(...data.map(d => d.total), 1);
  return (
    <div className="chart-bars">
      {data.map((d, i) => {
        const mes = d.mes?.split("-")[1];
        return (
          <div key={i} className="bar-col" title={`${d.total} multas`}>
            <div className="bar" style={{height: d.total ? Math.max(6,(d.total/max)*88) : 4}}/>
            <div className="bar-label">{MESES[parseInt(mes,10)-1]||mes}</div>
          </div>
        );
      })}
    </div>
  );
}

export default function DashboardPage({ onNavigate }) {
  const [s, setS] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.dashStats().then(setS).catch(()=>{}).finally(()=>setLoading(false));
  }, []);

  if (loading) return <div style={{display:"flex",alignItems:"center",justifyContent:"center",height:300}}><Spinner size={32}/></div>;
  if (!s) return <EmptyState icon="📊" title="Erro ao carregar" description="Tente recarregar."/>;

  const { entidades, multas, antt, alertas, multas_por_mes, multas_recentes, govbr } = s;
  const temAlerta = Object.values(alertas).some(v => v > 0);

  return (
    <PageLayout title="Dashboard">
      {/* GOV.BR status strip */}
      <div className={`govbr-strip ${govbr.ativa?"govbr-ok":"govbr-off"}`} style={{marginBottom:16}}>
        <span>{govbr.ativa ? "🔐" : "⚠"}</span>
        <span>
          {govbr.ativa
            ? `GOV.BR conectado${govbr.cpf ? " — " + govbr.cpf : ""}. Automação ativa.`
            : "GOV.BR não conectado. Acesse a aba GOV.BR para ativar a automação."}
        </span>
        {!govbr.ativa && <button className="btn btn-sm" style={{marginLeft:"auto"}} onClick={()=>onNavigate("govbr")}>Conectar</button>}
      </div>

      {/* Alertas */}
      {temAlerta && (
        <div className="prazo-alert" style={{marginBottom:16,flexWrap:"wrap",gap:12}}>
          <span>⚠</span>
          <div style={{display:"flex",flexWrap:"wrap",gap:8,flex:1}}>
            {alertas.sem_condutor     > 0 && <span className="badge badge-danger">{alertas.sem_condutor} sem condutor</span>}
            {alertas.recursos_expirando>0 && <span className="badge badge-danger">{alertas.recursos_expirando} recursos expirando</span>}
            {alertas.cnh_vencendo     > 0 && <span className="badge badge-warning">{alertas.cnh_vencendo} CNH vencendo</span>}
            {alertas.toxico_vencendo  > 0 && <span className="badge badge-warning">{alertas.toxico_vencendo} toxicológico vencendo</span>}
            {alertas.risco_alto       > 0 && <span className="badge badge-danger">{alertas.risco_alto} motoristas risco alto</span>}
          </div>
          <button className="btn btn-sm" onClick={()=>onNavigate("painel")}>Ver painel jurídico</button>
        </div>
      )}

      {/* Stats */}
      <div className="stats-grid" style={{marginBottom:20}}>
        <Stat label="Empresas"   value={entidades.empresas}   sub="ativas"      onClick={()=>onNavigate("empresas")}/>
        <Stat label="Veículos"   value={entidades.veiculos}   sub="cadastrados" onClick={()=>onNavigate("veiculos")}/>
        <Stat label="Motoristas" value={entidades.motoristas} sub="ativos"      onClick={()=>onNavigate("motoristas")}/>
        <Stat label="Pendentes"  value={multas.pendentes} sub={fmtR(multas.valor_total)} color="warning" onClick={()=>onNavigate("multas")}/>
        <Stat label="Vencidas"   value={multas.vencidas}  sub="sem pagamento"  color="danger"  onClick={()=>onNavigate("multas")}/>
        <Stat label="Em Recurso" value={multas.recurso}   sub="em tramitação"  color="info"    onClick={()=>onNavigate("recursos")}/>
        <Stat label="ANTT"       value={antt.total}       sub="registros"      onClick={()=>onNavigate("antt")}/>
      </div>

      {/* Charts */}
      <div className="grid-2" style={{marginBottom:16}}>
        <div className="card" style={{gridColumn:"1/-1"}}>
          <div className="card-title">Multas por mês</div>
          <BarChart data={multas_por_mes}/>
        </div>
      </div>

      {/* Recent fines */}
      <div className="card">
        <div style={{display:"flex",alignItems:"center",justifyContent:"space-between",marginBottom:12}}>
          <div className="card-title" style={{margin:0}}>Multas recentes</div>
          <button className="btn btn-sm" onClick={()=>onNavigate("multas")}>Ver todas</button>
        </div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Auto</th><th>Placa</th><th>Origem</th><th>Valor</th><th>Vencimento</th><th>Condutor</th><th>Status</th></tr></thead>
            <tbody>
              {(multas_recentes||[]).map(m => (
                <tr key={m.multa_id}>
                  <td style={{fontFamily:"monospace",fontSize:11}}>{m.auto_infracao}</td>
                  <td><strong>{m.placa}</strong></td>
                  <td><span className="badge badge-gray">{m.origem?.toUpperCase()}</span></td>
                  <td>{fmtR(m.valor)}</td>
                  <td>{fmtD(m.vencimento)}</td>
                  <td>{m.condutor_indicado ? <span style={{color:"#3B6D11"}}>✓</span> : <span style={{color:"#A32D2D"}}>✗</span>}</td>
                  <td><span className={`badge badge-${m.status==="pendente"?"warning":m.status==="paga"?"success":"danger"}`}>{m.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </PageLayout>
  );
}
