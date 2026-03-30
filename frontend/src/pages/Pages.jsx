// src/pages/Pages.jsx — todas as páginas secundárias
import React, { useEffect, useState, useCallback } from "react";
import { api } from "../lib/api";
import { useAuth } from "../contexts/AuthContext";
import { Badge, Modal, FG, Inp, Sel, Tex, Table, EmptyState, Confirm, Spinner,
         fmtR, fmtD, diasRestantes, corPrazo } from "../components/UI";
import { PageLayout } from "../components/Layout";
import { useToast } from "../hooks/useToast";

// ── helpers ───────────────────────────────────────────────────────────────────
const useData = (fn, deps=[]) => {
  const [data, setData]     = useState([]);
  const [loading, setLoading] = useState(true);
  const load = useCallback(async () => {
    setLoading(true);
    try { setData(await fn()); } catch {}
    finally { setLoading(false); }
  }, deps);
  useEffect(() => { load(); }, [load]);
  return [data, loading, load, setData];
};

// ── MOTORISTAS ────────────────────────────────────────────────────────────────
export function MotoristasPage() {
  const { isOperador } = useAuth();
  const { success, error: toastErr } = useToast();
  const [items, loading, load] = useData(() => api.motoristas());
  const [empresas]              = useData(() => api.empresas());
  const [modal, setModal]       = useState(false);
  const [current, setCurrent]   = useState(null);
  const [confirm, setConfirm]   = useState(null);
  const [saving, setSaving]     = useState(false);
  const [search, setSearch]     = useState("");
  const EMPTY = { nome:"", cpf:"", empresa_id:"", email:"", telefone:"",
    cnh: { numero:"", categoria:"B", validade:"", pontuacao:0, suspensao:false },
    toxicologico: { proximo_exame:"" }
  };
  const [f, setF] = useState(EMPTY);
  const set = k => e => setF(p => ({...p, [k]: e.target.value}));
  const setCnh = k => e => setF(p => ({...p, cnh: {...p.cnh, [k]: e.target.value}}));
  const setTox = k => e => setF(p => ({...p, toxicologico: {...p.toxicologico, [k]: e.target.value}}));

  const openCreate = () => { setF(EMPTY); setCurrent(null); setModal(true); };
  const openEdit   = m  => { setF({...m, cnh: m.cnh||EMPTY.cnh, toxicologico: m.toxicologico||EMPTY.toxicologico}); setCurrent(m); setModal(true); };

  const save = async e => {
    e.preventDefault(); setSaving(true);
    try {
      current ? await api.updateMotorista(current.motorista_id, f) : await api.criarMotorista(f);
      success(current ? "Motorista atualizado!" : "Motorista cadastrado!");
      setModal(false); load();
    } catch(ex) { toastErr("Erro", ex.message); } finally { setSaving(false); }
  };

  const filtered = items.filter(m => !search || m.nome?.toLowerCase().includes(search.toLowerCase()) || m.cpf?.includes(search));
  const empNome = id => empresas.find(e => e.empresa_id === id)?.razao_social || "—";

  const RISCO_CORES = { baixo:"#3B6D11", medio:"#854F0B", alto:"#A32D2D", critico:"#791F1F" };

  const cols = [
    { label:"Nome",      render: r => <strong>{r.nome}</strong> },
    { label:"CPF",       render: r => <span style={{fontFamily:"monospace",fontSize:11}}>{r.cpf}</span> },
    { label:"Empresa",   render: r => empNome(r.empresa_id) },
    { label:"CNH Cat.",  render: r => r.cnh?.categoria || "—" },
    { label:"Val. CNH",  render: r => {
      const d = diasRestantes(r.cnh?.validade);
      return <span style={{color:corPrazo(d)}}>{fmtD(r.cnh?.validade)}{d !== null && d<=60 ? ` (${d}d)` : ""}</span>;
    }},
    { label:"Pontos",    render: r => <span style={{fontWeight:500,color:(r.cnh?.pontuacao||0)>=15?"#A32D2D":(r.cnh?.pontuacao||0)>=8?"#854F0B":undefined}}>{r.cnh?.pontuacao || 0}</span> },
    { label:"Toxicológico", render: r => {
      const d = diasRestantes(r.toxicologico?.proximo_exame);
      return <span style={{color:corPrazo(d)}}>{fmtD(r.toxicologico?.proximo_exame)}</span>;
    }},
    { label:"Risco",     render: r => <span className="badge" style={{background:RISCO_CORES[r.nivel_risco]+"22",color:RISCO_CORES[r.nivel_risco]}}>{r.nivel_risco||"baixo"}</span> },
    { label:"",          render: r => isOperador && (
      <div style={{display:"flex",gap:4}}>
        <button className="btn btn-sm" onClick={() => openEdit(r)}>Editar</button>
        <button className="btn btn-sm" onClick={() => { api.govbrColetarMotorista(r.motorista_id); success("Coleta CNH iniciada!"); }}>🔄 CNH</button>
        <button className="btn btn-sm btn-danger" onClick={() => setConfirm(r.motorista_id)}>✕</button>
      </div>
    )},
  ];

  return (
    <PageLayout title="Motoristas" actions={isOperador && <button className="btn btn-primary" onClick={openCreate}>+ Novo motorista</button>}>
      <Inp placeholder="Buscar nome, CPF..." value={search} onChange={e=>setSearch(e.target.value)} style={{maxWidth:260,marginBottom:12}}/>
      <div className="card"><Table cols={cols} rows={filtered} loading={loading} empty={<EmptyState icon="👤" title="Nenhum motorista" description="Cadastre o primeiro motorista." action={isOperador && <button className="btn btn-primary" onClick={openCreate}>+ Novo motorista</button>}/>}/></div>
      <Modal open={modal} onClose={()=>setModal(false)} title={current?"Editar motorista":"Novo motorista"} size="lg">
        <form onSubmit={save}>
          <div className="form-row">
            <FG label="Nome completo" required><Inp value={f.nome} onChange={set("nome")} required/></FG>
            <FG label="CPF" required><Inp value={f.cpf} onChange={set("cpf")} placeholder="000.000.000-00" required/></FG>
          </div>
          <div className="form-row">
            <FG label="Empresa" required><Sel value={f.empresa_id} onChange={set("empresa_id")} required><option value="">— selecionar —</option>{empresas.map(e=><option key={e.empresa_id} value={e.empresa_id}>{e.razao_social}</option>)}</Sel></FG>
            <FG label="Telefone"><Inp value={f.telefone||""} onChange={set("telefone")}/></FG>
          </div>
          <FG label="E-mail"><Inp type="email" value={f.email||""} onChange={set("email")}/></FG>
          <div style={{borderTop:"0.5px solid var(--color-border-tertiary)",margin:"12px 0",paddingTop:12}}>
            <div style={{fontSize:12,fontWeight:500,color:"var(--color-text-secondary)",marginBottom:8}}>CNH / RENACH</div>
            <div className="form-row">
              <FG label="Nº CNH"><Inp value={f.cnh?.numero||""} onChange={setCnh("numero")}/></FG>
              <FG label="Categoria"><Sel value={f.cnh?.categoria||"B"} onChange={setCnh("categoria")}>{["A","B","AB","C","D","E"].map(c=><option key={c}>{c}</option>)}</Sel></FG>
              <FG label="Validade"><Inp type="date" value={f.cnh?.validade?.slice?.(0,10)||""} onChange={setCnh("validade")}/></FG>
            </div>
            <div className="form-row">
              <FG label="Pontuação atual"><Inp type="number" value={f.cnh?.pontuacao||0} onChange={setCnh("pontuacao")}/></FG>
              <FG label="Situação"><Inp value={f.cnh?.situacao||""} onChange={setCnh("situacao")} placeholder="Regular, Suspensa..."/></FG>
            </div>
          </div>
          <div style={{borderTop:"0.5px solid var(--color-border-tertiary)",margin:"12px 0",paddingTop:12}}>
            <div style={{fontSize:12,fontWeight:500,color:"var(--color-text-secondary)",marginBottom:8}}>Exame Toxicológico</div>
            <div className="form-row">
              <FG label="Último exame"><Inp type="date" value={f.toxicologico?.ultimo_exame?.slice?.(0,10)||""} onChange={setTox("ultimo_exame")}/></FG>
              <FG label="Próximo exame"><Inp type="date" value={f.toxicologico?.proximo_exame?.slice?.(0,10)||""} onChange={setTox("proximo_exame")}/></FG>
            </div>
          </div>
          <div className="modal-footer" style={{padding:"16px 0 0",justifyContent:"flex-end",display:"flex",gap:8}}>
            <button type="button" className="btn" onClick={()=>setModal(false)}>Cancelar</button>
            <button type="submit" className="btn btn-primary" disabled={saving}>{saving?"Salvando...":"Salvar"}</button>
          </div>
        </form>
      </Modal>
      <Confirm open={!!confirm} onClose={()=>setConfirm(null)} onConfirm={async()=>{try{await api.deleteMotorista(confirm);success("Motorista excluído!");load();}catch(ex){toastErr("Erro",ex.message);}}} title="Excluir motorista" message="Confirma a exclusão?" danger/>
    </PageLayout>
  );
}

// ── EMPRESAS ──────────────────────────────────────────────────────────────────
export function EmpresasPage() {
  const { isOperador } = useAuth();
  const { success, error: toastErr } = useToast();
  const [items, loading, load] = useData(() => api.empresas());
  const [modal, setModal]   = useState(false);
  const [current, setCurrent] = useState(null);
  const [confirm, setConfirm] = useState(null);
  const [saving, setSaving]   = useState(false);
  const EMPTY = { razao_social:"", cnpj:"", responsavel:"", email:"", telefone:"", endereco:"" };
  const [f, setF] = useState(EMPTY);
  const set = k => e => setF(p => ({...p, [k]: e.target.value}));
  const openCreate = () => { setF(EMPTY); setCurrent(null); setModal(true); };
  const openEdit   = e  => { setF(e); setCurrent(e); setModal(true); };
  const save = async ev => {
    ev.preventDefault(); setSaving(true);
    try { current ? await api.updateEmpresa(current.empresa_id, f) : await api.criarEmpresa(f); success("Empresa salva!"); setModal(false); load(); }
    catch(ex) { toastErr("Erro", ex.message); } finally { setSaving(false); }
  };
  const cols = [
    { label:"Razão Social",  render: r => <strong>{r.razao_social}</strong> },
    { label:"CNPJ",          render: r => <span style={{fontFamily:"monospace",fontSize:11}}>{r.cnpj}</span> },
    { label:"Responsável",   key:"responsavel" },
    { label:"Veículos",      key:"veiculos_count" },
    { label:"Multas",        key:"multas_count" },
    { label:"GOV.BR",        render: r => r.govbr_linked ? <span style={{color:"#3B6D11"}}>✓ Vinculado</span> : <span style={{color:"#888"}}>—</span> },
    { label:"Status",        render: r => <Badge status={r.status}/> },
    { label:"",              render: r => isOperador && <div style={{display:"flex",gap:4}}>
      <button className="btn btn-sm" onClick={()=>openEdit(r)}>Editar</button>
      <button className="btn btn-sm" onClick={()=>{api.govbrColetarAntt(r.empresa_id);success("Coleta ANTT iniciada!");}}>🚛 ANTT</button>
      <button className="btn btn-sm btn-danger" onClick={()=>setConfirm(r.empresa_id)}>✕</button>
    </div>},
  ];
  return (
    <PageLayout title="Empresas" actions={isOperador && <button className="btn btn-primary" onClick={openCreate}>+ Nova empresa</button>}>
      <div className="card"><Table cols={cols} rows={items} loading={loading} empty={<EmptyState icon="🏢" title="Nenhuma empresa" description="Cadastre a primeira empresa." action={isOperador&&<button className="btn btn-primary" onClick={openCreate}>+ Nova empresa</button>}/>}/></div>
      <Modal open={modal} onClose={()=>setModal(false)} title={current?"Editar empresa":"Nova empresa"}>
        <form onSubmit={save}>
          <FG label="Razão Social" required><Inp value={f.razao_social} onChange={set("razao_social")} required/></FG>
          <div className="form-row"><FG label="CNPJ" required><Inp value={f.cnpj} onChange={set("cnpj")} required/></FG><FG label="Telefone"><Inp value={f.telefone} onChange={set("telefone")}/></FG></div>
          <div className="form-row"><FG label="E-mail" required><Inp type="email" value={f.email} onChange={set("email")} required/></FG><FG label="Responsável" required><Inp value={f.responsavel} onChange={set("responsavel")} required/></FG></div>
          <FG label="Endereço"><Inp value={f.endereco||""} onChange={set("endereco")}/></FG>
          <div style={{display:"flex",justifyContent:"flex-end",gap:8,marginTop:16}}><button type="button" className="btn" onClick={()=>setModal(false)}>Cancelar</button><button type="submit" className="btn btn-primary" disabled={saving}>{saving?"Salvando...":"Salvar"}</button></div>
        </form>
      </Modal>
      <Confirm open={!!confirm} onClose={()=>setConfirm(null)} onConfirm={async()=>{try{await api.deleteEmpresa(confirm);success("Empresa excluída!");load();}catch(ex){toastErr("Erro",ex.message);}}} title="Excluir empresa" message="Confirma a exclusão? Esta ação não pode ser desfeita." danger/>
    </PageLayout>
  );
}

// ── VEÍCULOS ──────────────────────────────────────────────────────────────────
export function VeiculosPage() {
  const { isOperador } = useAuth();
  const { success, error: toastErr } = useToast();
  const [items, loading, load] = useData(() => api.veiculos());
  const [empresas]              = useData(() => api.empresas());
  const [motoristas]            = useData(() => api.motoristas());
  const [modal, setModal] = useState(false);
  const [current, setCurrent] = useState(null);
  const [confirm, setConfirm] = useState(null);
  const [saving, setSaving]   = useState(false);
  const [hint, setHint]       = useState("");
  const EMPTY = { placa:"", renavam:"", marca:"", modelo:"", ano:new Date().getFullYear(), cor:"", empresa_id:"", motorista_id:"" };
  const [f, setF] = useState(EMPTY);
  const set = k => e => setF(p => ({...p, [k]: e.target.value}));

  const buscarPlaca = async () => {
    if (!f.placa || f.placa.replace(/\W/g,"").length < 7) return;
    setHint("🔍 Consultando..."); try { const r = await api.govbrColetarVeiculo(""); setHint(""); } catch { setHint(""); }
  };

  const save = async ev => {
    ev.preventDefault(); setSaving(true);
    try { current ? await api.updateVeiculo(current.veiculo_id, f) : await api.criarVeiculo(f); success("Veículo salvo!"); setModal(false); load(); }
    catch(ex) { toastErr("Erro", ex.message); } finally { setSaving(false); }
  };

  const empNome = id => empresas.find(e=>e.empresa_id===id)?.razao_social||"—";
  const motNome = id => motoristas.find(m=>m.motorista_id===id)?.nome||"—";

  const cols = [
    { label:"Placa",       render: r => <strong style={{fontFamily:"monospace"}}>{r.placa}</strong> },
    { label:"Marca/Modelo",render: r => `${r.marca} ${r.modelo}` },
    { label:"Ano",         key:"ano" },
    { label:"Empresa",     render: r => empNome(r.empresa_id) },
    { label:"Motorista",   render: r => motNome(r.motorista_id) },
    { label:"Multas",      render: r => <span className={`badge badge-${r.multas_count>0?"danger":"success"}`}>{r.multas_count}</span> },
    { label:"",            render: r => isOperador && <div style={{display:"flex",gap:4}}>
      <button className="btn btn-sm" onClick={()=>{setF(r);setCurrent(r);setModal(true);}}>Editar</button>
      <button className="btn btn-sm" onClick={()=>{api.govbrColetarVeiculo(r.veiculo_id);success("Coleta iniciada!");}}>🔄</button>
      <button className="btn btn-sm btn-danger" onClick={()=>setConfirm(r.veiculo_id)}>✕</button>
    </div>},
  ];

  return (
    <PageLayout title="Veículos" actions={isOperador&&<button className="btn btn-primary" onClick={()=>{setF(EMPTY);setCurrent(null);setHint("");setModal(true);}}>+ Novo veículo</button>}>
      <div className="card"><Table cols={cols} rows={items} loading={loading} empty={<EmptyState icon="🚗" title="Nenhum veículo" description="Cadastre o primeiro veículo."/>}/></div>
      <Modal open={modal} onClose={()=>setModal(false)} title={current?"Editar veículo":"Novo veículo"}>
        <form onSubmit={save}>
          <FG label="Placa" required hint={hint}><Inp value={f.placa} onChange={set("placa")} onBlur={buscarPlaca} placeholder="ABC-1234" required/></FG>
          <div className="form-row"><FG label="Marca" required><Inp value={f.marca} onChange={set("marca")} required/></FG><FG label="Modelo" required><Inp value={f.modelo} onChange={set("modelo")} required/></FG></div>
          <div className="form-row"><FG label="Ano"><Inp type="number" value={f.ano} onChange={set("ano")}/></FG><FG label="Cor"><Inp value={f.cor||""} onChange={set("cor")}/></FG><FG label="RENAVAM"><Inp value={f.renavam||""} onChange={set("renavam")}/></FG></div>
          <div className="form-row">
            <FG label="Empresa" required><Sel value={f.empresa_id} onChange={set("empresa_id")} required><option value="">— selecionar —</option>{empresas.map(e=><option key={e.empresa_id} value={e.empresa_id}>{e.razao_social}</option>)}</Sel></FG>
            <FG label="Motorista padrão"><Sel value={f.motorista_id||""} onChange={set("motorista_id")}><option value="">— nenhum —</option>{motoristas.map(m=><option key={m.motorista_id} value={m.motorista_id}>{m.nome}</option>)}</Sel></FG>
          </div>
          <div style={{display:"flex",justifyContent:"flex-end",gap:8,marginTop:16}}><button type="button" className="btn" onClick={()=>setModal(false)}>Cancelar</button><button type="submit" className="btn btn-primary" disabled={saving}>{saving?"Salvando...":"Salvar"}</button></div>
        </form>
      </Modal>
      <Confirm open={!!confirm} onClose={()=>setConfirm(null)} onConfirm={async()=>{try{await api.deleteVeiculo(confirm);success("Veículo excluído!");load();}catch(ex){toastErr("Erro",ex.message);}}} title="Excluir veículo" message="Confirma exclusão?" danger/>
    </PageLayout>
  );
}

// ── MULTAS ────────────────────────────────────────────────────────────────────
export function MultasPage() {
  const { isOperador } = useAuth();
  const { success, error: toastErr } = useToast();
  const [items, loading, load] = useData(() => api.multas());
  const [empresas]              = useData(() => api.empresas());
  const [motoristas]            = useData(() => api.motoristas());
  const [filter, setFilter]     = useState("all");
  const [search, setSearch]     = useState("");
  const [modal, setModal]       = useState(false);
  const [current, setCurrent]   = useState(null);
  const [confirm, setConfirm]   = useState(null);
  const [saving, setSaving]     = useState(false);
  const EMPTY = { auto_infracao:"", placa:"", empresa_id:"", motorista_id:"", codigo_infracao:"", descricao:"", data_infracao:"", valor:"", vencimento:"", local:"", origem:"senatran", gravidade:"grave", pontos:5 };
  const [f, setF] = useState(EMPTY);
  const set = k => e => setF(p => ({...p, [k]: e.target.value}));
  const save = async ev => {
    ev.preventDefault(); setSaving(true);
    try { current ? await api.updateMulta(current.multa_id, f) : await api.criarMulta({...f,valor:parseFloat(f.valor)}); success("Multa salva!"); setModal(false); load(); }
    catch(ex) { toastErr("Erro", ex.message); } finally { setSaving(false); }
  };
  const filtered = items.filter(m => {
    if (filter!=="all" && m.status!==filter) return false;
    if (!search) return true;
    return m.placa?.includes(search.toUpperCase())||m.auto_infracao?.includes(search)||m.descricao?.toLowerCase().includes(search.toLowerCase());
  });
  const STATUS = ["pendente","paga","vencida","recurso","cancelada"];
  const empNome = id => empresas.find(e=>e.empresa_id===id)?.razao_social||"—";
  const motNome = id => motoristas.find(m=>m.motorista_id===id)?.nome||"—";
  const cols = [
    { label:"Auto",        render: r=><span style={{fontFamily:"monospace",fontSize:11}}>{r.auto_infracao}</span> },
    { label:"Placa",       render: r=><strong>{r.placa}</strong> },
    { label:"Empresa",     render: r=>empNome(r.empresa_id) },
    { label:"Motorista",   render: r=>motNome(r.motorista_id) },
    { label:"Origem",      render: r=><span className="badge badge-gray">{r.origem?.toUpperCase()}</span> },
    { label:"Valor",       render: r=>fmtR(r.valor) },
    { label:"Vencimento",  render: r=>{ const d=diasRestantes(r.vencimento); return <span style={{color:corPrazo(d)}}>{fmtD(r.vencimento)}</span>; } },
    { label:"Condutor",    render: r=>r.condutor_indicado?<span style={{color:"#3B6D11"}}>✓</span>:<span style={{color:"#A32D2D"}}>✗</span> },
    { label:"Status",      render: r=><Badge status={r.status}/> },
    { label:"",            render: r=>isOperador&&<div style={{display:"flex",gap:4}}>
      <button className="btn btn-sm" onClick={()=>{setF({...r,data_infracao:r.data_infracao?.slice?.(0,10),vencimento:r.vencimento?.slice?.(0,10)});setCurrent(r);setModal(true);}}>Editar</button>
      {!r.condutor_indicado && r.motorista_id && <button className="btn btn-sm" onClick={()=>{api.indicarCondutor(r.multa_id);success("Indicação enviada!");}}>👤→GOV</button>}
      <button className="btn btn-sm btn-danger" onClick={()=>setConfirm(r.multa_id)}>✕</button>
    </div>},
  ];
  return (
    <PageLayout title="Multas" actions={isOperador&&<button className="btn btn-primary" onClick={()=>{setF(EMPTY);setCurrent(null);setModal(true);}}>+ Nova multa</button>}>
      <div style={{display:"flex",gap:8,marginBottom:12,flexWrap:"wrap",alignItems:"center"}}>
        <Inp placeholder="Buscar placa, auto..." value={search} onChange={e=>setSearch(e.target.value)} style={{maxWidth:220}}/>
        <div style={{display:"flex",gap:6,flexWrap:"wrap"}}>
          {["all",...STATUS].map(s=><button key={s} className={`filter-chip${filter===s?" active":""}`} onClick={()=>setFilter(s)}>{s==="all"?`Todas (${items.length})`:s}</button>)}
        </div>
      </div>
      <div className="card"><Table cols={cols} rows={filtered} loading={loading} empty={<EmptyState icon="⚠" title="Nenhuma multa" description="Sem registros para o filtro selecionado."/>}/></div>
      <Modal open={modal} onClose={()=>setModal(false)} title={current?"Editar multa":"Nova multa"} size="lg">
        <form onSubmit={save}>
          <div className="form-row"><FG label="Nº Auto de Infração" required><Inp value={f.auto_infracao} onChange={set("auto_infracao")} required/></FG><FG label="Placa" required><Inp value={f.placa} onChange={set("placa")} required/></FG></div>
          <div className="form-row">
            <FG label="Empresa" required><Sel value={f.empresa_id} onChange={set("empresa_id")} required><option value="">—</option>{empresas.map(e=><option key={e.empresa_id} value={e.empresa_id}>{e.razao_social}</option>)}</Sel></FG>
            <FG label="Motorista"><Sel value={f.motorista_id||""} onChange={set("motorista_id")}><option value="">— nenhum —</option>{motoristas.map(m=><option key={m.motorista_id} value={m.motorista_id}>{m.nome}</option>)}</Sel></FG>
          </div>
          <div className="form-row"><FG label="Código da Infração" required><Inp value={f.codigo_infracao} onChange={set("codigo_infracao")} required/></FG><FG label="Origem"><Sel value={f.origem} onChange={set("origem")}>{["senatran","renainf","estadual","municipal","federal"].map(o=><option key={o} value={o}>{o.toUpperCase()}</option>)}</Sel></FG></div>
          <FG label="Descrição da Infração" required><Inp value={f.descricao} onChange={set("descricao")} required/></FG>
          <div className="form-row"><FG label="Data da Infração" required><Inp type="date" value={f.data_infracao} onChange={set("data_infracao")} required/></FG><FG label="Valor (R$)" required><Inp type="number" step="0.01" value={f.valor} onChange={set("valor")} required/></FG><FG label="Vencimento" required><Inp type="date" value={f.vencimento} onChange={set("vencimento")} required/></FG></div>
          <div className="form-row"><FG label="Gravidade"><Sel value={f.gravidade} onChange={set("gravidade")}>{["leve","media","grave","gravissima"].map(g=><option key={g} value={g}>{g}</option>)}</Sel></FG><FG label="Pontos"><Inp type="number" value={f.pontos} onChange={set("pontos")}/></FG></div>
          <FG label="Local"><Inp value={f.local||""} onChange={set("local")}/></FG>
          <div style={{display:"flex",justifyContent:"flex-end",gap:8,marginTop:16}}><button type="button" className="btn" onClick={()=>setModal(false)}>Cancelar</button><button type="submit" className="btn btn-primary" disabled={saving}>{saving?"Salvando...":"Salvar"}</button></div>
        </form>
      </Modal>
      <Confirm open={!!confirm} onClose={()=>setConfirm(null)} onConfirm={async()=>{try{await api.deleteMulta(confirm);success("Multa excluída!");load();}catch(ex){toastErr("Erro",ex.message);}}} title="Excluir multa" message="Esta ação excluirá também os recursos vinculados." danger/>
    </PageLayout>
  );
}

// ── RECURSOS ──────────────────────────────────────────────────────────────────
export function RecursosPage() {
  const { isOperador } = useAuth();
  const { success, error: toastErr } = useToast();
  const [items, loading, load] = useData(() => api.recursos());
  const [multas]                = useData(() => api.multas("?status=pendente"));
  const [modal, setModal]       = useState(false);
  const [saving, setSaving]     = useState(false);
  const [confirm, setConfirm]   = useState(null);
  const EMPTY = { multa_id:"", tipo:"defesa_previa", motivo:"", argumentacao:"", protocolo:"" };
  const [f, setF] = useState(EMPTY);
  const set = k => e => setF(p => ({...p, [k]: e.target.value}));
  const save = async ev => {
    ev.preventDefault(); setSaving(true);
    try { await api.criarRecurso(f); success("Recurso registrado!"); setModal(false); load(); }
    catch(ex) { toastErr("Erro", ex.message); } finally { setSaving(false); }
  };
  const cols = [
    { label:"Multa",       render: r=>multas.find(m=>m.multa_id===r.multa_id)?.auto_infracao||r.multa_id },
    { label:"Tipo",        render: r=><Badge status={r.tipo}/> },
    { label:"Protocolo",   render: r=>r.protocolo||"—" },
    { label:"Prazo",       render: r=>{ const d=diasRestantes(r.prazo); return <span style={{color:corPrazo(d)}}>{fmtD(r.prazo)}{d!==null?` (${d}d)`:""}</span>; }},
    { label:"Status",      render: r=><Badge status={r.status}/> },
    { label:"",            render: r=>isOperador&&<div style={{display:"flex",gap:4}}>
      <Sel value={r.status} onChange={async e=>{try{await api.updateRecurso(r.recurso_id,{status:e.target.value});success("Status atualizado!");load();}catch(ex){toastErr("Erro",ex.message);}}} style={{padding:"3px 6px",fontSize:11,width:"auto"}}>
        {["pendente","protocolado","em_analise","deferido","indeferido"].map(s=><option key={s} value={s}>{s}</option>)}
      </Sel>
      <button className="btn btn-sm btn-danger" onClick={()=>setConfirm(r.recurso_id)}>✕</button>
    </div>},
  ];
  return (
    <PageLayout title="Recursos" actions={isOperador&&<button className="btn btn-primary" onClick={()=>{setF(EMPTY);setModal(true);}}>+ Novo recurso</button>}>
      <div className="prazo-alert" style={{marginBottom:12}}><span>ℹ</span><span>Prazos legais: Defesa prévia 30 dias, JARI 30 dias, CETRAN/CONTRAN 30 dias após resultado do JARI.</span></div>
      <div className="card"><Table cols={cols} rows={items} loading={loading} empty={<EmptyState icon="📋" title="Nenhum recurso" description="Crie um recurso para uma multa pendente."/>}/></div>
      <Modal open={modal} onClose={()=>setModal(false)} title="Novo recurso">
        <form onSubmit={save}>
          <FG label="Multa" required><Sel value={f.multa_id} onChange={set("multa_id")} required><option value="">— selecionar —</option>{multas.map(m=><option key={m.multa_id} value={m.multa_id}>{m.auto_infracao} — {m.placa} (R$ {m.valor?.toFixed(2)})</option>)}</Sel></FG>
          <FG label="Tipo de recurso" required><Sel value={f.tipo} onChange={set("tipo")}><option value="defesa_previa">Defesa Prévia</option><option value="jari">JARI</option><option value="cetran">CETRAN/CONTRAN</option></Sel></FG>
          <FG label="Protocolo (preencha após protocolar)"><Inp value={f.protocolo} onChange={set("protocolo")}/></FG>
          <FG label="Motivo" required><Inp value={f.motivo} onChange={set("motivo")} required/></FG>
          <FG label="Argumentação" required><Tex value={f.argumentacao} onChange={set("argumentacao")} rows={4} required/></FG>
          <div style={{display:"flex",justifyContent:"flex-end",gap:8,marginTop:16}}><button type="button" className="btn" onClick={()=>setModal(false)}>Cancelar</button><button type="submit" className="btn btn-primary" disabled={saving}>{saving?"Salvando...":"Registrar"}</button></div>
        </form>
      </Modal>
      <Confirm open={!!confirm} onClose={()=>setConfirm(null)} onConfirm={async()=>{try{await api.deleteRecurso(confirm);success("Recurso excluído!");load();}catch(ex){toastErr("Erro",ex.message);}}} title="Excluir recurso" message="Confirma exclusão?" danger/>
    </PageLayout>
  );
}

// ── ANTT ──────────────────────────────────────────────────────────────────────
export function AnttPage() {
  const { isOperador } = useAuth();
  const { success, error: toastErr } = useToast();
  const [items, loading, load] = useData(() => api.antt());
  const [empresas]              = useData(() => api.empresas());
  const [modal, setModal]       = useState(false);
  const [saving, setSaving]     = useState(false);
  const [confirm, setConfirm]   = useState(null);
  const EMPTY = { empresa_id:"", cnpj:"", auto_infracao:"", valor:"", local:"", situacao:"", descricao:"" };
  const [f, setF] = useState(EMPTY);
  const set = k => e => setF(p => ({...p, [k]: e.target.value}));
  const save = async ev => {
    ev.preventDefault(); setSaving(true);
    try { await api.criarAntt({...f, valor:parseFloat(f.valor)}); success("ANTT registrada!"); setModal(false); load(); }
    catch(ex) { toastErr("Erro", ex.message); } finally { setSaving(false); }
  };
  const empNome = id => empresas.find(e=>e.empresa_id===id)?.razao_social||"—";
  const cols = [
    { label:"Empresa",     render: r=>empNome(r.empresa_id) },
    { label:"CNPJ",        render: r=><span style={{fontFamily:"monospace",fontSize:11}}>{r.cnpj}</span> },
    { label:"Auto",        render: r=><span style={{fontFamily:"monospace",fontSize:11}}>{r.auto_infracao}</span> },
    { label:"Valor",       render: r=>fmtR(r.valor) },
    { label:"Local",       key:"local" },
    { label:"Situação",    key:"situacao" },
    { label:"",            render: r=>isOperador&&<button className="btn btn-sm btn-danger" onClick={()=>setConfirm(r.antt_id)}>✕</button> },
  ];
  return (
    <PageLayout title="Multas ANTT" actions={isOperador&&<button className="btn btn-primary" onClick={()=>{setF(EMPTY);setModal(true);}}>+ Registrar ANTT</button>}>
      <div className="card"><Table cols={cols} rows={items} loading={loading} empty={<EmptyState icon="🚛" title="Nenhuma multa ANTT" description="Sem registros ANTT."/>}/></div>
      <Modal open={modal} onClose={()=>setModal(false)} title="Nova multa ANTT">
        <form onSubmit={save}>
          <FG label="Empresa" required><Sel value={f.empresa_id} onChange={e=>{setF(p=>({...p,empresa_id:e.target.value,cnpj:empresas.find(em=>em.empresa_id===e.target.value)?.cnpj||""}));}} required><option value="">—</option>{empresas.map(e=><option key={e.empresa_id} value={e.empresa_id}>{e.razao_social}</option>)}</Sel></FG>
          <FG label="CNPJ"><Inp value={f.cnpj} onChange={set("cnpj")}/></FG>
          <div className="form-row"><FG label="Auto de Infração" required><Inp value={f.auto_infracao} onChange={set("auto_infracao")} required/></FG><FG label="Valor (R$)" required><Inp type="number" step="0.01" value={f.valor} onChange={set("valor")} required/></FG></div>
          <div className="form-row"><FG label="Local"><Inp value={f.local} onChange={set("local")}/></FG><FG label="Situação"><Inp value={f.situacao} onChange={set("situacao")}/></FG></div>
          <FG label="Descrição"><Tex value={f.descricao} onChange={set("descricao")}/></FG>
          <div style={{display:"flex",justifyContent:"flex-end",gap:8,marginTop:16}}><button type="button" className="btn" onClick={()=>setModal(false)}>Cancelar</button><button type="submit" className="btn btn-primary" disabled={saving}>{saving?"Salvando...":"Salvar"}</button></div>
        </form>
      </Modal>
      <Confirm open={!!confirm} onClose={()=>setConfirm(null)} onConfirm={async()=>{try{await api.deleteAntt(confirm);success("Excluído!");load();}catch(ex){toastErr("Erro",ex.message);}}} title="Excluir ANTT" message="Confirma exclusão?" danger/>
    </PageLayout>
  );
}

// ── CNH / RENACH ──────────────────────────────────────────────────────────────
export function CnhPage() {
  const { success } = useToast();
  const [items, loading, load] = useData(() => api.cnh());
  const RISCO = { baixo:"#3B6D11", medio:"#854F0B", alto:"#A32D2D", critico:"#791F1F" };
  const cols = [
    { label:"Motorista",    render: r=><strong>{r.nome}</strong> },
    { label:"Nº CNH",       render: r=><span style={{fontFamily:"monospace",fontSize:11}}>{r.cnh?.numero||"—"}</span> },
    { label:"Cat.",         render: r=>r.cnh?.categoria||"—" },
    { label:"Validade",     render: r=>{ const d=diasRestantes(r.cnh?.validade); return <span style={{color:corPrazo(d),fontWeight:d!==null&&d<=30?500:400}}>{fmtD(r.cnh?.validade)}{d!==null&&d<=60?` (${d}d)`:""}</span>; }},
    { label:"Pontos",       render: r=><span style={{fontWeight:500,color:(r.cnh?.pontuacao||0)>=15?"#A32D2D":undefined}}>{r.cnh?.pontuacao||0}</span> },
    { label:"Situação",     render: r=><span className={`badge badge-${r.cnh?.situacao==="Regular"?"success":"danger"}`}>{r.cnh?.situacao||"Não coletado"}</span> },
    { label:"Suspensão",    render: r=>r.cnh?.suspensao?<span style={{color:"#A32D2D"}}>✓ Sim</span>:<span style={{color:"#888"}}>—</span> },
    { label:"Toxicológico", render: r=>{ const d=diasRestantes(r.toxicologico?.proximo_exame); return <span style={{color:corPrazo(d)}}>{fmtD(r.toxicologico?.proximo_exame)}</span>; }},
    { label:"Risco",        render: r=><span className="badge" style={{background:(RISCO[r.nivel_risco]||"#888")+"22",color:RISCO[r.nivel_risco]||"#888"}}>{r.nivel_risco||"baixo"}</span> },
    { label:"",             render: r=><button className="btn btn-sm" onClick={async()=>{try{await api.atualizarCnhGovbr(r.motorista_id);success("Atualização CNH iniciada!");}catch{}}}>🔄 Atualizar</button> },
  ];
  return (
    <PageLayout title="CNH / RENACH">
      <div className="prazo-alert" style={{marginBottom:12,background:"#E6F1FB",borderColor:"#85B7EB"}}><span>ℹ</span><span>Os dados são coletados automaticamente do RENACH via GOV.BR. Clique em "Atualizar" para forçar uma coleta individual.</span></div>
      <div className="card"><Table cols={cols} rows={items} loading={loading} empty={<EmptyState icon="🪪" title="Nenhum motorista cadastrado" description="Cadastre motoristas para monitorar as CNHs."/>}/></div>
    </PageLayout>
  );
}

// ── PAINEL JURÍDICO ───────────────────────────────────────────────────────────
export function PainelJuridico({ onNavigate }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  useEffect(()=>{ api.painelJuridico().then(setData).catch(()=>{}).finally(()=>setLoading(false)); },[]);
  if (loading) return <div style={{padding:40,textAlign:"center"}}><Spinner size={28}/></div>;
  if (!data) return null;
  const { prazos_criticos, risco_critico, sem_condutor, cnh_criticas } = data;
  const Section = ({ title, icon, count, color, children }) => (
    <div className="card" style={{marginBottom:16}}>
      <div style={{display:"flex",alignItems:"center",gap:8,marginBottom:12}}>
        <span style={{fontSize:18}}>{icon}</span>
        <div className="card-title" style={{margin:0}}>{title}</div>
        <span className={`badge badge-${color}`} style={{marginLeft:"auto"}}>{count}</span>
      </div>
      {children}
    </div>
  );
  return (
    <PageLayout title="Painel Jurídico">
      <Section title="Prazos críticos de recursos" icon="⏰" count={prazos_criticos.length} color={prazos_criticos.length?"danger":"success"}>
        {prazos_criticos.length ? prazos_criticos.map((r,i)=>(
          <div key={i} style={{display:"flex",justifyContent:"space-between",padding:"8px 0",borderBottom:"0.5px solid var(--color-border-tertiary)",fontSize:13}}>
            <span>{r.multa?.auto_infracao||r.recurso_id} — <Badge status={r.tipo}/></span>
            <span style={{color:corPrazo(r.dias_restantes),fontWeight:500}}>{r.dias_restantes}d restantes</span>
          </div>
        )) : <div style={{fontSize:13,color:"var(--color-text-tertiary)"}}>Nenhum prazo crítico</div>}
      </Section>
      <Section title="Motoristas com risco alto/crítico" icon="⚠" count={risco_critico.length} color={risco_critico.length?"danger":"success"}>
        {risco_critico.length ? risco_critico.map((m,i)=>(
          <div key={i} style={{display:"flex",justifyContent:"space-between",padding:"8px 0",borderBottom:"0.5px solid var(--color-border-tertiary)",fontSize:13}}>
            <span>{m.nome}</span>
            <span>{m.pontuacao} pts {m.suspensao&&"| Suspenso"}</span>
          </div>
        )) : <div style={{fontSize:13,color:"var(--color-text-tertiary)"}}>Nenhum motorista em risco alto</div>}
      </Section>
      <Section title="Multas sem condutor indicado" icon="👤" count={sem_condutor.length} color={sem_condutor.length?"warning":"success"}>
        {sem_condutor.length ? sem_condutor.slice(0,10).map((m,i)=>(
          <div key={i} style={{display:"flex",justifyContent:"space-between",padding:"8px 0",borderBottom:"0.5px solid var(--color-border-tertiary)",fontSize:13}}>
            <span>{m.auto_infracao} — {m.placa}</span>
            <span>{fmtR(m.valor)}</span>
          </div>
        )) : <div style={{fontSize:13,color:"var(--color-text-tertiary)"}}>Todos os condutores indicados</div>}
      </Section>
      <Section title="CNH vencidas ou vencendo (60 dias)" icon="🪪" count={cnh_criticas.length} color={cnh_criticas.length?"warning":"success"}>
        {cnh_criticas.length ? cnh_criticas.map((m,i)=>(
          <div key={i} style={{display:"flex",justifyContent:"space-between",padding:"8px 0",borderBottom:"0.5px solid var(--color-border-tertiary)",fontSize:13}}>
            <span>{m.nome}</span>
            <span style={{color:corPrazo(m.dias_restantes),fontWeight:500}}>{m.dias_restantes}d</span>
          </div>
        )) : <div style={{fontSize:13,color:"var(--color-text-tertiary)"}}>Nenhuma CNH crítica</div>}
      </Section>
    </PageLayout>
  );
}

// ── GOV.BR ────────────────────────────────────────────────────────────────────
export function GovBrPage() {
  const { success, error: toastErr } = useToast();
  const [status, setStatus] = useState(null);
  const [polling, setPolling] = useState(false);

  const loadStatus = () => api.govbrStatus().then(setStatus).catch(()=>{});
  useEffect(()=>{ loadStatus(); },[]);
  useEffect(()=>{
    if (!polling) return;
    const t = setInterval(()=>{ api.govbrStatus().then(s=>{ setStatus(s); if(s.ativa){ setPolling(false); success("GOV.BR conectado com sucesso!"); clearInterval(t); } }); }, 3000);
    return () => clearInterval(t);
  }, [polling]);

  const iniciarLogin = async () => {
    try { await api.govbrIniciarLogin(); setPolling(true); success("Janela GOV.BR aberta no servidor. Faça login lá."); }
    catch(ex) { toastErr("Erro", ex.message); }
  };

  return (
    <PageLayout title="GOV.BR — Automação">
      <div className="card" style={{marginBottom:16}}>
        <div className="card-title">Status da sessão GOV.BR</div>
        {status ? (
          <div style={{display:"flex",flexDirection:"column",gap:10}}>
            <div style={{display:"flex",alignItems:"center",gap:10}}>
              <span style={{fontSize:20}}>{status.ativa?"🔐":"⚠"}</span>
              <div>
                <div style={{fontSize:14,fontWeight:500,color:status.ativa?"#3B6D11":"#A32D2D"}}>{status.ativa?"Sessão ativa":"Sessão inativa"}</div>
                {status.cpf_govbr && <div style={{fontSize:12,color:"var(--color-text-secondary)"}}>CPF: {status.cpf_govbr}</div>}
                {status.expira_em && <div style={{fontSize:12,color:"var(--color-text-secondary)"}}>Expira: {fmtD(status.expira_em)}</div>}
              </div>
            </div>
            {polling && <div className="prazo-alert"><Spinner size={14}/><span>Aguardando login no GOV.BR... Esta janela atualiza automaticamente.</span></div>}
          </div>
        ) : <Spinner/>}
        <div style={{display:"flex",gap:8,marginTop:16}}>
          <button className="btn btn-primary" onClick={iniciarLogin} disabled={polling}>{polling?"Aguardando login...":"🔐 Iniciar login GOV.BR"}</button>
          {status?.ativa && <button className="btn btn-danger" onClick={async()=>{await api.govbrInvalidar();loadStatus();}}>Invalidar sessão</button>}
          <button className="btn" onClick={loadStatus}>Atualizar status</button>
        </div>
      </div>
      <div className="card">
        <div className="card-title">Como funciona</div>
        <div style={{display:"flex",flexDirection:"column",gap:10,marginTop:4}}>
          {[
            ["1","Clique em 'Iniciar login GOV.BR'","O servidor abre uma janela do navegador com o GOV.BR"],
            ["2","Faça login normalmente","Use seu CPF e senha no GOV.BR — o sistema nunca vê sua senha"],
            ["3","Sessão capturada automaticamente","Os cookies são criptografados e salvos no banco de dados"],
            ["4","Automação ativa","O sistema coleta multas, CNH e ANTT automaticamente nos intervalos configurados"],
          ].map(([n,t,d])=>(
            <div key={n} style={{display:"flex",gap:12,alignItems:"flex-start"}}>
              <div style={{width:26,height:26,borderRadius:"50%",background:"#E6F1FB",color:"#185FA5",fontSize:12,fontWeight:500,display:"flex",alignItems:"center",justifyContent:"center",flexShrink:0}}>{n}</div>
              <div><div style={{fontSize:13,fontWeight:500,color:"var(--color-text-primary)"}}>{t}</div><div style={{fontSize:12,color:"var(--color-text-secondary)"}}>{d}</div></div>
            </div>
          ))}
        </div>
      </div>
    </PageLayout>
  );
}

// ── CONFIGURAÇÕES ─────────────────────────────────────────────────────────────
export function ConfiguracoesPage() {
  const { success, error: toastErr } = useToast();
  const [cfg, setCfg] = useState(null);
  const [saving, setSaving] = useState(false);
  useEffect(()=>{ api.getConfig().then(setCfg).catch(()=>{}); },[]);
  const set = k => e => setCfg(p => ({...p, [k]: e.target.type==="checkbox"?e.target.checked:e.target.value}));
  const save = async e => {
    e.preventDefault(); setSaving(true);
    try { const r = await api.salvarConfig(cfg); setCfg(r); success("Configurações salvas!"); }
    catch(ex) { toastErr("Erro", ex.message); } finally { setSaving(false); }
  };
  if (!cfg) return <div style={{padding:40,textAlign:"center"}}><Spinner/></div>;
  const Toggle = ({ label, desc, k }) => (
    <div style={{display:"flex",alignItems:"flex-start",justifyContent:"space-between",padding:"10px 0",borderBottom:"0.5px solid var(--color-border-tertiary)"}}>
      <div><div style={{fontSize:13,fontWeight:500,color:"var(--color-text-primary)"}}>{label}</div><div style={{fontSize:11,color:"var(--color-text-secondary)"}}>{desc}</div></div>
      <button type="button" onClick={()=>setCfg(p=>({...p,[k]:!p[k]}))}
        style={{width:36,height:20,borderRadius:10,background:cfg[k]?"#185FA5":"var(--color-border-secondary)",border:"none",cursor:"pointer",position:"relative",flexShrink:0,transition:"background .2s"}}>
        <span style={{position:"absolute",width:16,height:16,borderRadius:"50%",background:"white",top:2,left:cfg[k]?18:2,transition:"left .2s"}}/>
      </button>
    </div>
  );
  return (
    <PageLayout title="Configurações">
      <form onSubmit={save}>
        <div className="card" style={{marginBottom:16}}>
          <div className="card-title">WhatsApp — Z-API</div>
          <div className="form-row">
            <FG label="Número WhatsApp" hint="Ex: 5511999999999"><Inp value={cfg.whatsapp_numero||""} onChange={set("whatsapp_numero")} placeholder="55119..."/></FG>
            <FG label="Instância Z-API"><Inp value={cfg.zapi_instance||""} onChange={set("zapi_instance")}/></FG>
          </div>
          <FG label="Token Z-API"><Inp type="password" value={cfg.zapi_token||""} onChange={set("zapi_token")}/></FG>
          <button type="button" className="btn" style={{marginTop:8}} onClick={async()=>{try{const r=await api.testarWhatsapp();success("Mensagem enviada!",r.mensagem||"");}catch(ex){toastErr("Erro",ex.message);}}}>Testar WhatsApp</button>
        </div>

        <div className="card" style={{marginBottom:16}}>
          <div className="card-title">Intervalos de verificação</div>
          <div className="form-row">
            <FG label="Multas (horas)"><Inp type="number" min="1" max="168" value={cfg.intervalo_multas_horas||6} onChange={set("intervalo_multas_horas")}/></FG>
            <FG label="ANTT (horas)"><Inp type="number" min="1" max="168" value={cfg.intervalo_antt_horas||12} onChange={set("intervalo_antt_horas")}/></FG>
          </div>
          <div className="form-row">
            <FG label="CNH (horas)"><Inp type="number" min="1" max="168" value={cfg.intervalo_cnh_horas||24} onChange={set("intervalo_cnh_horas")}/></FG>
            <FG label="Toxicológico (horas)"><Inp type="number" min="1" max="168" value={cfg.intervalo_toxicologico_horas||24} onChange={set("intervalo_toxicologico_horas")}/></FG>
          </div>
        </div>

        <div className="card" style={{marginBottom:16}}>
          <div className="card-title">Automações</div>
          <Toggle label="Automação geral" desc="Habilita/desabilita todas as coletas automáticas" k="automacao_ativa"/>
          <Toggle label="Notificações WhatsApp" desc="Envia alertas via Z-API" k="notificacoes_ativas"/>
          <Toggle label="Indicação automática de condutor" desc="Preenche o GOV.BR automaticamente ao detectar nova multa com motorista vinculado" k="indicacao_automatica"/>
        </div>

        <div style={{display:"flex",gap:8}}>
          <button type="submit" className="btn btn-primary" disabled={saving}>{saving?"Salvando...":"Salvar configurações"}</button>
          <button type="button" className="btn btn-danger" onClick={async()=>{if(confirm("Resetar todas as configurações?"))try{await api.resetConfig();const r=await api.getConfig();setCfg(r);success("Resetado!");}catch(ex){toastErr("Erro",ex.message);}}}>Reset</button>
        </div>
      </form>
    </PageLayout>
  );
}
