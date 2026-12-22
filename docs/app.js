/* radar-vagas: busca e filtros das vagas coletadas.
 *
 * Funções puras no topo (sem DOM): filtrar, lerEstadoDaUrl, escreverEstadoNaUrl,
 * ehLinkSeguro e auxiliares de data. A interface só é montada quando há `document`.
 * Dados das fontes entram na página apenas por `textContent`.
 */
"use strict";

var NIVEIS = ["estagio", "trainee", "junior"];
var MODELOS = ["remoto", "hibrido", "presencial"];
var AREAS = ["dados", "automacao", "python", "ti"];
var LOCAIS = ["rdf", "br"];
var SITUACOES = ["abertas", "encerradas", "todas"];
var ORDENS = ["recentes", "prazo", "titulo"];
var DIAS_DE_NOVA = 2;

var ROTULOS = {
  nivel: { estagio: "Estágio", trainee: "Trainee", junior: "Júnior", nao_informado: "Nível não informado" },
  modelo: { remoto: "Remoto", hibrido: "Híbrido", presencial: "Presencial", nao_informado: "Modelo não informado" },
  area: { dados: "Dados", automacao: "Automação", python: "Python", ti: "TI" }
};

function temChave(objeto, chave) {
  return Object.prototype.hasOwnProperty.call(objeto, chave);
}

/* Rótulo legível de nível, modelo ou área. Só chaves próprias do dicionário:
 * um valor como "constructor" não pode ler o protótipo do objeto. */
function rotulo(tipo, valor) {
  var tabela = ROTULOS[tipo];
  var chave = String(valor);
  if (temChave(tabela, chave)) return tabela[chave];
  if (tipo === "area") return chave;
  return tabela.nao_informado;
}

/* Fontes do cabeçalho, em ordem alfabética, incluindo as desativadas. */
function listarFontes(fontes) {
  if (!fontes || typeof fontes !== "object") return [];
  return Object.keys(fontes).filter(function (nome) {
    return fontes[nome] && typeof fontes[nome] === "object";
  }).sort().map(function (nome) {
    var f = fontes[nome];
    var status = String(f.status || "desconhecido");
    return {
      nome: nome,
      status: status,
      classe: status === "ok" ? "fonte-ok" : status === "falhou" ? "fonte-falhou" : "fonte-outra",
      erro: f.erro ? String(f.erro) : null
    };
  });
}

function estadoPadrao() {
  return { q: "", local: "rdf", uf: "", nivel: [], modelo: [], area: [], situacao: "abertas", ordem: "recentes" };
}

function normalizarTexto(texto) {
  return String(texto || "")
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase();
}

function ehLinkSeguro(url) {
  if (typeof url !== "string" || url.trim() === "") return false;
  try {
    var u = new URL(url);
    return u.protocol === "http:" || u.protocol === "https:";
  } catch (e) {
    return false;
  }
}

/* Datas AAAA-MM-DD são tratadas como texto: nada de `new Date("AAAA-MM-DD")`,
 * que vira meia-noite UTC e cai no dia anterior no horário de Brasília. */
function partesDaData(iso) {
  var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || ""));
  return m ? { ano: +m[1], mes: +m[2], dia: +m[3], texto: m[0] } : null;
}

function formatarData(iso, comAno) {
  var p = partesDaData(iso);
  if (!p) return "";
  var dd = String(p.dia).padStart(2, "0");
  var mm = String(p.mes).padStart(2, "0");
  return comAno ? dd + "/" + mm + "/" + p.ano : dd + "/" + mm;
}

/* DD/MM no ano corrente; DD/MM/AAAA quando a data cai em outro ano (ex.: prazo em 2027). */
function formatarDataCurta(iso, hoje) {
  var p = partesDaData(iso);
  var h = partesDaData(hoje);
  return formatarData(iso, !!p && !!h && p.ano !== h.ano);
}

function formatarAtualizacao(isoComHora) {
  /* "2026-12-04T08:17:42-03:00" já vem em Brasília: lê os campos sem converter fuso. */
  var m = /^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})/.exec(String(isoComHora || ""));
  if (!m) return "";
  return formatarData(m[1], true) + " às " + m[2] + ":" + m[3];
}

function hojeEmBrasilia(agora) {
  var instante = (agora instanceof Date ? agora : new Date()).getTime();
  return new Date(instante - 3 * 60 * 60 * 1000).toISOString().slice(0, 10);
}

function diasEntre(isoA, isoB) {
  var a = partesDaData(isoA);
  var b = partesDaData(isoB);
  if (!a || !b) return NaN;
  return Math.round((Date.UTC(b.ano, b.mes - 1, b.dia) - Date.UTC(a.ano, a.mes - 1, a.dia)) / 86400000);
}

/* A primeira coleta (`desde`) é linha de base: as vagas dela não ganham o selo "Nova". */
function ehNova(vaga, hoje, desde) {
  if (vaga.encerrada_em) return false;
  if (desde && vaga.vista_em === desde) return false;
  var d = diasEntre(vaga.vista_em, hoje);
  return d >= 0 && d <= DIAS_DE_NOVA;
}

function ehPrioritaria(vaga) {
  return vaga.modelo === "remoto" || vaga.uf === "DF";
}

function comparar(a, b) {
  return a < b ? -1 : a > b ? 1 : 0;
}

function compararRecentes(a, b) {
  return (
    comparar(b.vista_em || "", a.vista_em || "") ||
    comparar(b.publicada_em || "", a.publicada_em || "") ||
    comparar(a.id || "", b.id || "")
  );
}

function filtrar(vagas, estado) {
  var e = estado || estadoPadrao();
  var termos = normalizarTexto(e.q).split(/\s+/).filter(Boolean);
  var resultado = (vagas || []).filter(function (v) {
    if (e.situacao === "abertas" && v.encerrada_em) return false;
    if (e.situacao === "encerradas" && !v.encerrada_em) return false;
    if (e.local === "rdf" && !ehPrioritaria(v)) return false;
    if (e.uf && v.uf !== e.uf) return false;
    if (e.nivel.length && e.nivel.indexOf(v.nivel) < 0) return false;
    if (e.modelo.length && e.modelo.indexOf(v.modelo) < 0) return false;
    if (e.area.length && !(v.areas || []).some(function (a) { return e.area.indexOf(a) >= 0; })) return false;
    if (termos.length) {
      var alvo = normalizarTexto((v.titulo || "") + " " + (v.empresa || ""));
      if (!termos.every(function (t) { return alvo.indexOf(t) >= 0; })) return false;
    }
    return true;
  });
  if (e.ordem === "prazo") {
    resultado.sort(function (a, b) {
      if (a.prazo && !b.prazo) return -1;
      if (!a.prazo && b.prazo) return 1;
      return comparar(a.prazo || "", b.prazo || "") || compararRecentes(a, b);
    });
  } else if (e.ordem === "titulo") {
    resultado.sort(function (a, b) {
      return String(a.titulo || "").localeCompare(String(b.titulo || ""), "pt-BR", { sensitivity: "base" }) ||
        compararRecentes(a, b);
    });
  } else {
    resultado.sort(compararRecentes);
  }
  return resultado;
}

function lerLista(params, nome, permitidos) {
  var valores = [];
  params.getAll(nome).forEach(function (bruto) {
    String(bruto).split(",").forEach(function (v) {
      v = v.trim();
      if (permitidos.indexOf(v) >= 0 && valores.indexOf(v) < 0) valores.push(v);
    });
  });
  return permitidos.filter(function (v) { return valores.indexOf(v) >= 0; });
}

function lerEstadoDaUrl(search) {
  var params = new URLSearchParams(search || "");
  var e = estadoPadrao();
  e.q = (params.get("q") || "").slice(0, 100);
  var local = params.get("local");
  if (LOCAIS.indexOf(local) >= 0) e.local = local;
  var uf = (params.get("uf") || "").toUpperCase();
  if (/^[A-Z]{2}$/.test(uf)) {
    e.uf = uf;
    e.local = "br";
  }
  e.nivel = lerLista(params, "nivel", NIVEIS);
  e.modelo = lerLista(params, "modelo", MODELOS);
  e.area = lerLista(params, "area", AREAS);
  var situacao = params.get("situacao");
  if (SITUACOES.indexOf(situacao) >= 0) e.situacao = situacao;
  var ordem = params.get("ordem");
  if (ORDENS.indexOf(ordem) >= 0) e.ordem = ordem;
  return e;
}

function escreverEstadoNaUrl(estado) {
  var p = estadoPadrao();
  var params = new URLSearchParams();
  var q = String(estado.q || "").trim();
  if (q) params.set("q", q);
  if (estado.local !== p.local) params.set("local", estado.local);
  if (estado.uf) params.set("uf", estado.uf);
  ["nivel", "modelo", "area"].forEach(function (nome) {
    (estado[nome] || []).forEach(function (v) { params.append(nome, v); });
  });
  if (estado.situacao !== p.situacao) params.set("situacao", estado.situacao);
  if (estado.ordem !== p.ordem) params.set("ordem", estado.ordem);
  var texto = params.toString();
  return texto ? "?" + texto : "";
}

function contarFiltrosAtivos(estado) {
  var p = estadoPadrao();
  var n = estado.nivel.length + estado.modelo.length + estado.area.length;
  if (estado.local !== p.local) n += 1;
  if (estado.uf) n += 1;
  if (estado.situacao !== p.situacao) n += 1;
  return n;
}

function plural(n, singular, pluralTexto) {
  return n + " " + (n === 1 ? singular : pluralTexto);
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    filtrar: filtrar,
    lerEstadoDaUrl: lerEstadoDaUrl,
    escreverEstadoNaUrl: escreverEstadoNaUrl,
    ehLinkSeguro: ehLinkSeguro,
    rotulo: rotulo,
    listarFontes: listarFontes,
    estadoPadrao: estadoPadrao,
    formatarData: formatarData,
    formatarDataCurta: formatarDataCurta,
    formatarAtualizacao: formatarAtualizacao,
    hojeEmBrasilia: hojeEmBrasilia,
    diasEntre: diasEntre,
    ehNova: ehNova,
    contarFiltrosAtivos: contarFiltrosAtivos
  };
}

/* ------------------------------------------------------------------ */
/* Interface                                                           */
/* ------------------------------------------------------------------ */

if (typeof document !== "undefined") {
  (function () {
    var CHAVE_TEMA = "radar-vagas:tema";
    var TEMAS = ["auto", "claro", "escuro"];
    var NOMES_TEMA = { auto: "automático", claro: "claro", escuro: "escuro" };

    function lerTema() {
      try {
        var t = localStorage.getItem(CHAVE_TEMA);
        return TEMAS.indexOf(t) >= 0 ? t : "auto";
      } catch (e) {
        return "auto";
      }
    }

    function aplicarTema(tema) {
      var raiz = document.documentElement;
      if (tema === "auto") raiz.removeAttribute("data-tema");
      else raiz.setAttribute("data-tema", tema);
    }

    /* Antes do primeiro desenho, para não piscar o tema errado. */
    aplicarTema(lerTema());

    function el(tag, classe, texto) {
      var no = document.createElement(tag);
      if (classe) no.className = classe;
      if (texto !== undefined && texto !== null) no.textContent = texto;
      return no;
    }

    function iniciar() {
      var form = document.getElementById("filtros");
      var campoQ = document.getElementById("q");
      var campoUf = document.getElementById("uf");
      var campoSituacao = document.getElementById("situacao-filtro");
      var campoOrdem = document.getElementById("ordem");
      var painel = document.getElementById("painel");
      var painelResumo = document.getElementById("painel-resumo");
      var contagem = document.getElementById("contagem");
      var aviso = document.getElementById("aviso");
      var lista = document.getElementById("lista");
      var situacao = document.getElementById("situacao");
      var botaoTema = document.getElementById("tema");
      var rotuloTema = document.getElementById("tema-rotulo");
      var botaoLimpar = document.getElementById("limpar");

      var vagas = [];
      var carregado = false;
      var estado = lerEstadoDaUrl(window.location.search);
      var hoje = hojeEmBrasilia(new Date());
      var desde = null;

      /* Tema */
      function mostrarTema(tema) {
        rotuloTema.textContent = "Tema: " + (tema === "auto" ? "auto" : tema);
        botaoTema.setAttribute("aria-label", "Tema: " + NOMES_TEMA[tema] + ". Mudar tema");
        botaoTema.setAttribute("data-tema-atual", tema);
      }
      mostrarTema(lerTema());
      botaoTema.addEventListener("click", function () {
        var atual = lerTema();
        var proximo = TEMAS[(TEMAS.indexOf(atual) + 1) % TEMAS.length];
        try { localStorage.setItem(CHAVE_TEMA, proximo); } catch (e) { /* modo privado: vale só nesta visita */ }
        aplicarTema(proximo);
        mostrarTema(proximo);
      });

      /* Filtros no celular ficam recolhidos; em telas largas, sempre abertos. */
      var telaLarga = window.matchMedia("(min-width: 48rem)");
      function ajustarPainel() { painel.open = telaLarga.matches; }
      ajustarPainel();
      if (telaLarga.addEventListener) telaLarga.addEventListener("change", ajustarPainel);

      function marcarGrupo(nome, valores) {
        form.querySelectorAll('input[name="' + nome + '"]').forEach(function (input) {
          input.checked = valores.indexOf(input.value) >= 0;
        });
      }

      function garantirOpcaoUf(uf) {
        if (!uf) return;
        for (var i = 0; i < campoUf.options.length; i++) {
          if (campoUf.options[i].value === uf) return;
        }
        var opcao = el("option", null, uf);
        opcao.value = uf;
        campoUf.appendChild(opcao);
      }

      function aplicarEstadoNosCampos() {
        campoQ.value = estado.q;
        form.querySelectorAll('input[name="local"]').forEach(function (input) {
          input.checked = input.value === estado.local;
        });
        garantirOpcaoUf(estado.uf);
        campoUf.value = estado.uf;
        marcarGrupo("nivel", estado.nivel);
        marcarGrupo("modelo", estado.modelo);
        marcarGrupo("area", estado.area);
        campoSituacao.value = estado.situacao;
        campoOrdem.value = estado.ordem;
      }

      function lerEstadoDosCampos() {
        var e = estadoPadrao();
        e.q = campoQ.value;
        var local = form.querySelector('input[name="local"]:checked');
        e.local = local ? local.value : "rdf";
        e.uf = campoUf.value;
        ["nivel", "modelo", "area"].forEach(function (nome) {
          form.querySelectorAll('input[name="' + nome + '"]:checked').forEach(function (input) {
            e[nome].push(input.value);
          });
        });
        e.situacao = campoSituacao.value;
        e.ordem = campoOrdem.value;
        return e;
      }

      function preencherUfs() {
        var ufs = [];
        vagas.forEach(function (v) {
          if (v.uf && /^[A-Z]{2}$/.test(v.uf) && ufs.indexOf(v.uf) < 0) ufs.push(v.uf);
        });
        ufs.sort().forEach(garantirOpcaoUf);
        campoUf.value = estado.uf;
      }

      function textoLocal(v) {
        if (v.cidade && v.uf) return v.cidade + "-" + v.uf;
        if (v.cidade) return v.cidade;
        if (v.uf) return v.uf;
        return v.modelo === "remoto" ? "" : "Local não informado";
      }

      function criarCartao(v) {
        var nova = ehNova(v, hoje, desde);
        var item = el("li", "vaga");
        if (v.encerrada_em) item.classList.add("vaga-encerrada");
        if (nova) item.classList.add("vaga-nova");

        var artigo = el("article");
        var cabeca = el("div", "vaga-cabeca");
        var titulo = el("h3", "vaga-titulo");
        if (nova) titulo.appendChild(el("span", "selo-nova", "Nova"));
        titulo.appendChild(el("span", null, v.titulo || "Vaga sem título"));
        cabeca.appendChild(titulo);
        var nivelConhecido = temChave(ROTULOS.nivel, String(v.nivel)) ? v.nivel : "nao_informado";
        cabeca.appendChild(el("span", "vaga-nivel nivel-" + nivelConhecido, rotulo("nivel", nivelConhecido)));
        artigo.appendChild(cabeca);

        var meta = el("ul", "vaga-meta");
        meta.setAttribute("aria-label", "Detalhes");
        [
          v.empresa || "Empresa não informada",
          textoLocal(v),
          rotulo("modelo", v.modelo),
          (Array.isArray(v.areas) ? v.areas : []).map(function (a) { return rotulo("area", a); }).join(", ")
        ].forEach(function (texto, i) {
          if (!texto) return;
          var li = el("li", i === 0 && !v.empresa ? "vazio" : null, texto);
          meta.appendChild(li);
        });
        artigo.appendChild(meta);

        var pe = el("div", "vaga-pe");
        var datas = el("p", "vaga-datas");
        function trecho(rotulo, iso, classe) {
          var s = el("span", classe || null);
          s.appendChild(document.createTextNode(rotulo + " "));
          var t = el("time", null, formatarDataCurta(iso, hoje));
          t.setAttribute("datetime", partesDaData(iso).texto);
          s.appendChild(t);
          datas.appendChild(s);
        }
        if (v.encerrada_em && partesDaData(v.encerrada_em)) trecho("encerrada em", v.encerrada_em, "encerrada");
        if (partesDaData(v.vista_em)) trecho("vista em", v.vista_em);
        if (!v.encerrada_em && partesDaData(v.prazo)) trecho("inscrições até", v.prazo);
        datas.appendChild(el("span", "vaga-fonte", v.fonte || ""));
        pe.appendChild(datas);

        if (ehLinkSeguro(v.link)) {
          var a = el("a", "ver-vaga");
          a.href = v.link;
          a.target = "_blank";
          a.rel = "noopener noreferrer";
          a.appendChild(el("span", null, "Ver vaga"));
          a.appendChild(el("span", "sr", " (abre em nova aba): " + (v.titulo || "")));
          var seta = el("span", "seta", "↗");
          seta.setAttribute("aria-hidden", "true");
          a.appendChild(seta);
          pe.appendChild(a);
        } else {
          pe.appendChild(el("span", "sem-link", "Link indisponível"));
        }
        artigo.appendChild(pe);
        item.appendChild(artigo);
        return item;
      }

      function limparAviso() {
        aviso.hidden = true;
        aviso.replaceChildren();
      }

      function mostrarResumoDoPainel() {
        var n = contarFiltrosAtivos(estado);
        painelResumo.textContent = n ? "Filtros (" + plural(n, "ativo", "ativos") + ")" : "Filtros";
      }

      function renderizar() {
        mostrarResumoDoPainel();
        if (!carregado) return;
        lista.replaceChildren();
        limparAviso();
        if (!vagas.length) {
          contagem.textContent = "Ainda não há vagas coletadas.";
          aviso.textContent = "As coletas rodam três vezes por semana, às 8h.";
          aviso.hidden = false;
          return;
        }
        var achadas = filtrar(vagas, estado);
        if (!achadas.length) {
          contagem.textContent = "Nenhuma vaga com esses filtros";
          aviso.appendChild(document.createTextNode(
            estado.local === "rdf"
              ? "Tente outro termo, inclua todo o Brasil ou "
              : "Tente outro termo ou "));
          var botao = el("button", "botao-texto", "limpe os filtros");
          botao.type = "button";
          botao.addEventListener("click", limpar);
          aviso.appendChild(botao);
          aviso.appendChild(document.createTextNode("."));
          aviso.hidden = false;
          return;
        }
        contagem.textContent = plural(achadas.length, "vaga encontrada", "vagas encontradas");
        var fragmento = document.createDocumentFragment();
        achadas.forEach(function (v) { fragmento.appendChild(criarCartao(v)); });
        lista.appendChild(fragmento);
      }

      function atualizarUrl() {
        var novaUrl = window.location.pathname + escreverEstadoNaUrl(estado) + window.location.hash;
        try { window.history.replaceState(null, "", novaUrl); } catch (e) { /* file:// em alguns navegadores */ }
      }

      function aoMudar() {
        estado = lerEstadoDosCampos();
        atualizarUrl();
        renderizar();
      }

      var espera = null;
      form.addEventListener("input", function (ev) {
        if (ev.target !== campoQ) return;
        clearTimeout(espera);
        espera = setTimeout(aoMudar, 250);
      });
      form.addEventListener("change", function (ev) {
        var alvo = ev.target;
        if (alvo === campoQ) return;
        if (alvo === campoUf && campoUf.value) {
          form.querySelector('input[name="local"][value="br"]').checked = true;
        }
        if (alvo.name === "local" && alvo.value === "rdf") campoUf.value = "";
        aoMudar();
      });
      form.addEventListener("submit", function (ev) {
        ev.preventDefault();
        clearTimeout(espera);
        aoMudar();
      });

      function limpar() {
        clearTimeout(espera);
        estado = estadoPadrao();
        aplicarEstadoNosCampos();
        atualizarUrl();
        renderizar();
      }
      botaoLimpar.addEventListener("click", limpar);

      function mostrarCabecalho(dados) {
        situacao.replaceChildren();
        var quando = formatarAtualizacao(dados.atualizado_em);
        situacao.appendChild(el("span", "atualizado", quando ? "Atualizado em " + quando : "Data de atualização desconhecida"));
        var fontes = listarFontes(dados.fontes);
        if (!fontes.length) return;
        var listaFontes = el("ul", "fontes");
        listaFontes.setAttribute("aria-label", "Situação das fontes na última coleta");
        fontes.forEach(function (f) {
          var li = el("li", "fonte " + f.classe, f.nome + " " + f.status);
          if (f.erro) li.title = f.erro;
          listaFontes.appendChild(li);
        });
        situacao.appendChild(listaFontes);
      }

      function mostrarErro(detalhe) {
        carregado = false;
        situacao.textContent = "Dados indisponíveis no momento.";
        contagem.textContent = "Não foi possível carregar as vagas.";
        lista.replaceChildren();
        aviso.replaceChildren();
        aviso.appendChild(document.createTextNode(detalhe + " Os dados brutos podem ser abertos direto em "));
        var a = el("a", null, "dados/vagas.json");
        a.href = "dados/vagas.json";
        aviso.appendChild(a);
        aviso.appendChild(document.createTextNode("."));
        aviso.hidden = false;
      }

      aplicarEstadoNosCampos();
      mostrarResumoDoPainel();

      fetch("dados/vagas.json", { cache: "no-cache" })
        .then(function (resposta) {
          if (!resposta.ok) throw new Error("O arquivo de vagas respondeu com HTTP " + resposta.status + ".");
          return resposta.json().catch(function () {
            throw new Error("O arquivo de vagas não é um JSON válido.");
          });
        })
        .then(function (dados) {
          if (!dados || !Array.isArray(dados.vagas)) throw new Error("O arquivo de vagas não tem a lista de vagas.");
          vagas = dados.vagas.filter(function (v) { return v && typeof v === "object"; });
          desde = typeof dados.desde === "string" ? dados.desde : null;
          carregado = true;
          mostrarCabecalho(dados);
          preencherUfs();
          renderizar();
        })
        .catch(function (erro) {
          mostrarErro(erro && erro.message && erro.message.indexOf("O arquivo") === 0
            ? erro.message
            : "A página não conseguiu buscar o arquivo de vagas.");
        });
    }

    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
    else iniciar();
  })();
}
