// src/lib/api.js
const BASE = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

async function req(method, path, body, isForm = false) {
  const opts = {
    method,
    credentials: "include",
    headers: isForm ? {} : { "Content-Type": "application/json" },
  
  // Assinaturas
  assinaturaStatus:   ()       => get("/assinaturas/status"),
  checkout:           (plano)  => post(\`/assinaturas/checkout/\${plano}\`),
  portal:             ()       => get("/assinaturas/portal"),
  cancelarAssinatura: ()       => del("/assinaturas/cancelar"),
};
  if (body) opts.body = isForm ? body : JSON.stringify(body);
  const res = await fetch(`${BASE}/api${path}`, opts);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Erro desconhecido");
  }
  if (res.status === 204) return null;
  return res.json();
}

const get  = (p)    => req("GET",    p);
const post = (p, b) => req("POST",   p, b);
const put  = (p, b) => req("PUT",    p, b);
const del  = (p)    => req("DELETE", p);
const form = (p, f) => req("POST",   p, f, true);

export const api = {
  // Auth
  login:    (b)  => post("/auth/login", b),
  register: (b)  => post("/auth/register", b),
  logout:   ()   => post("/auth/logout"),
  me:       ()   => get("/auth/me"),

  // Dashboard
  dashStats:      () => get("/dashboard/stats"),
  painelJuridico: () => get("/dashboard/painel-juridico"),

  // Usuários
  usuarios:      ()       => get("/usuarios"),
  updateUsuario: (id, b)  => put(`/usuarios/${id}`, b),
  deleteUsuario: (id)     => del(`/usuarios/${id}`),

  // Empresas
  empresas:      ()       => get("/empresas"),
  getEmpresa:    (id)     => get(`/empresas/${id}`),
  criarEmpresa:  (b)      => post("/empresas", b),
  updateEmpresa: (id, b)  => put(`/empresas/${id}`, b),
  deleteEmpresa: (id)     => del(`/empresas/${id}`),

  // Motoristas
  motoristas:       ()       => get("/motoristas"),
  getMotorista:     (id)     => get(`/motoristas/${id}`),
  criarMotorista:   (b)      => post("/motoristas", b),
  updateMotorista:  (id, b)  => put(`/motoristas/${id}`, b),
  deleteMotorista:  (id)     => del(`/motoristas/${id}`),
  historicoMultas:  (id)     => get(`/motoristas/${id}/historico-multas`),

  // Veículos
  veiculos:      ()       => get("/veiculos"),
  getVeiculo:    (id)     => get(`/veiculos/${id}`),
  criarVeiculo:  (b)      => post("/veiculos", b),
  updateVeiculo: (id, b)  => put(`/veiculos/${id}`, b),
  deleteVeiculo: (id)     => del(`/veiculos/${id}`),

  // Multas
  multas:        (q="")   => get(`/multas${q}`),
  getMulta:      (id)     => get(`/multas/${id}`),
  criarMulta:    (b)      => post("/multas", b),
  updateMulta:   (id, b)  => put(`/multas/${id}`, b),
  deleteMulta:   (id)     => del(`/multas/${id}`),
  uploadPdfMulta:(id, fd) => form(`/multas/${id}/upload-pdf`, fd),

  // Recursos
  recursos:      ()       => get("/recursos"),
  criarRecurso:  (b)      => post("/recursos", b),
  updateRecurso: (id, b)  => put(`/recursos/${id}`, b),
  deleteRecurso: (id)     => del(`/recursos/${id}`),

  // ANTT
  antt:          (q="")   => get(`/antt${q}`),
  criarAntt:     (b)      => post("/antt", b),
  updateAntt:    (id, b)  => put(`/antt/${id}`, b),
  deleteAntt:    (id)     => del(`/antt/${id}`),

  // CNH
  cnh:                () => get("/cnh"),
  atualizarCnhGovbr: (id) => post(`/cnh/atualizar/${id}`),

  // GOV.BR
  govbrStatus:          ()    => get("/govbr/status"),
  govbrIniciarLogin:    ()    => post("/govbr/iniciar-login"),
  govbrInvalidar:       ()    => post("/govbr/invalidar"),
  govbrColetarVeiculo:  (id)  => post(`/govbr/coletar-veiculo/${id}`),
  govbrColetarMotorista:(id)  => post(`/govbr/coletar-motorista/${id}`),
  govbrColetarAntt:     (id)  => post(`/govbr/coletar-antt/${id}`),
  indicarCondutor:      (id)  => post(`/govbr/indicar-condutor/${id}`),

  // Configurações
  getConfig:       ()    => get("/configuracoes"),
  salvarConfig:    (b)   => put("/configuracoes", b),
  testarWhatsapp:  ()    => post("/configuracoes/testar-whatsapp"),
  resetConfig:     ()    => post("/configuracoes/reset"),

  // Notificações
  notificacoes:    () => get("/notificacoes"),
  naoLidas:        () => get("/notificacoes/nao-lidas"),
  lerNotif:        (id) => put(`/notificacoes/${id}/ler`),
  lerTodas:        ()   => put("/notificacoes/ler-todas"),
  deleteNotif:     (id) => del(`/notificacoes/${id}`),

  // Assinaturas
  assinaturaStatus:   ()       => get("/assinaturas/status"),
  checkout:           (plano)  => post(\`/assinaturas/checkout/\${plano}\`),
  portal:             ()       => get("/assinaturas/portal"),
  cancelarAssinatura: ()       => del("/assinaturas/cancelar"),
};
