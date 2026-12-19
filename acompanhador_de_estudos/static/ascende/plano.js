"use strict";

const buscar = (seletor, base = document) => base.querySelector(seletor);
const todos = (seletor, base = document) => [...base.querySelectorAll(seletor)];
const normalizar = texto => texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const dois = n => String(n).padStart(2, "0");
const duracao = s => [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].map(dois).join(":");
const artigos = todos("[data-assunto]");
const passos = todos(".passo");
const alerta = buscar('[role="alert"]');
const csrf = buscar('[name="csrfmiddlewaretoken"]').value;
const link = artigo => "#assunto-" + artigo.dataset.assunto;
let atual = 0;

// Se o navegador bloquear o armazenamento, o relógio ainda funciona nesta página.
function ler(chave) {
    try { return localStorage.getItem(chave); } catch { return null; }
}
function guardar(chave, valor) {
    try {
        if (valor == null) localStorage.removeItem(chave);
        else localStorage.setItem(chave, valor);
    } catch { /* O estado em memória continua disponível. */ }
}

function tema(escuro) {
    document.documentElement.dataset.tema = escuro ? "escuro" : "claro";
    buscar("#tema use").setAttribute("href", escuro ? "#sol" : "#lua");
    buscar("#tema").setAttribute("aria-label", escuro ? "Ativar tema claro" : "Ativar tema escuro");
}
tema(ler("tema") === "escuro");
buscar("#tema").onclick = () => {
    tema(document.documentElement.dataset.tema !== "escuro");
    guardar("tema", document.documentElement.dataset.tema);
};
const grupo = buscar("#grupo");
grupo.onchange = () => location.assign(grupo.value);
window.addEventListener("pageshow", () => {
    grupo.value = location.pathname + location.search;
    if (!grupo.value) grupo.selectedIndex = new URLSearchParams(location.search).get("grupo") === "pessoal" ? 1 : 0;
});

async function enviar(url, valores) {
    const resposta = await fetch(url, {
        method: "POST",
        headers: {"X-CSRFToken": csrf},
        body: new URLSearchParams(valores)
    });
    if (!resposta.ok) throw new Error("Falha ao salvar");
    return resposta.json();
}

function erro(mensagem) {
    alerta.textContent = mensagem;
    alerta.hidden = false;
    clearTimeout(erro.prazo);
    erro.prazo = setTimeout(() => alerta.hidden = true, 5000);
}

function atualizarResumo() {
    let obrigatorios = 0, feitos = 0, assuntos = 0, tempo = 0;
    artigos.forEach((artigo, i) => {
        const itens = todos("li:not([data-opcional]) input", artigo);
        const concluidos = itens.filter(item => item.checked).length;
        const completo = itens.length > 0 && itens.length === concluidos;
        feitos += concluidos;
        obrigatorios += itens.length;
        tempo += Number(artigo.dataset.tempo);
        if (completo) assuntos++;
        buscar(".feito", artigo).hidden = !completo;
        passos[i].classList.toggle("completo", completo);
        const numero = buscar(".numero", passos[i]);
        numero.style.setProperty("--parcial", (100 * concluidos / (itens.length || 1)) + "%");
        numero.textContent = completo ? "✓" : dois(passos[i].dataset.numero);
        passos[i].title = concluidos + " de " + itens.length + " atividades obrigatórias";
        buscar(".acumulado b", artigo).textContent = duracao(Number(artigo.dataset.tempo));
    });
    for (const bloco of todos(".trilha details")) {
        const total = todos(".passo", bloco).length;
        const prontos = todos(".completo", bloco).length;
        buscar("summary span", bloco).textContent = prontos + "/" + total;
    }
    const porcentagem = obrigatorios ? Math.floor(feitos * 1000 / obrigatorios) / 10 : 0;
    buscar("progress").value = porcentagem;
    buscar("progress").title = feitos + " de " + obrigatorios + " atividades obrigatórias";
    buscar("#percentual").textContent = porcentagem.toLocaleString("pt-BR") + "%";
    buscar("#conclusoes").textContent = assuntos + " de " + artigos.length + " assuntos concluídos";
    buscar("#tempo-geral").textContent = Math.floor(tempo / 3600) + "h " + dois(Math.floor(tempo / 60) % 60) + "min de estudo";
}

function aba(artigo, nome) {
    todos("[data-aba]", artigo).forEach(botao => {
        botao.setAttribute("aria-pressed", botao.dataset.aba === nome);
    });
    todos("[data-lista]", artigo).forEach(lista => lista.hidden = lista.dataset.lista !== nome);
}

// Os catálogos usam os mesmos itens do plano, sem uma segunda consulta ao banco.
function catalogo(pagina, lista) {
    const painel = buscar('[data-pagina="' + pagina + '"]');
    for (const artigo of artigos) {
        const origem = buscar('[data-lista="' + lista + '"]', artigo);
        if (!buscar("input", origem)) continue;
        const grupo = document.createElement("details");
        grupo.open = true;
        const titulo = document.createElement("summary");
        titulo.textContent = buscar("h2", artigo).textContent;
        titulo.append(buscar(".trilha summary svg").cloneNode(true));
        const copia = origem.cloneNode(true);
        copia.hidden = false;
        grupo.append(titulo, copia);
        painel.append(grupo);
    }
    const vazio = document.createElement("p");
    vazio.className = "vazio";
    vazio.textContent = "Nenhum resultado encontrado.";
    painel.append(vazio);
    const campo = buscar("input[type=search]", painel);
    function filtrar() {
        const termo = normalizar(campo.value.trim());
        for (const grupo of todos("details", painel)) {
            const nome = buscar("summary", grupo).textContent;
            for (const item of todos(".item", grupo)) {
                item.hidden = !normalizar(nome + " " + item.textContent).includes(termo);
            }
            grupo.hidden = !buscar(".item:not([hidden])", grupo);
            if (termo) grupo.open = true;
        }
        vazio.hidden = Boolean(buscar("details:not([hidden])", painel));
    }
    campo.oninput = filtrar;
    filtrar();
}

document.addEventListener("change", async event => {
    const item = event.target;
    if (!item.matches("input[data-url]")) return;
    const campos = todos("input[data-url]").filter(campo => campo.dataset.url === item.dataset.url);
    const marcado = item.checked;
    campos.forEach(campo => campo.disabled = true);
    try {
        await enviar(item.dataset.url, {concluido: marcado});
        campos.forEach(campo => campo.checked = marcado);
        atualizarResumo();
    } catch {
        item.checked = !marcado;
        erro("Não foi possível salvar a marcação. Tente novamente.");
    } finally {
        campos.forEach(campo => campo.disabled = false);
    }
});

// O relógio mede a diferença entre instantes. O intervalo só atualiza o visor.
function configurarRelogio(artigo, indice) {
    const chave = "ascende:inicio:" + artigo.dataset.assunto;
    const botao = buscar(".relogio button", artigo);
    const visor = buscar("time", artigo);
    let inicio = Number(ler(chave));
    let intervalo;
    let pendente = ler(chave + ":pendente");

    function estado(nome, icone) {
        buscar("span", botao).textContent = nome;
        buscar("use", botao).setAttribute("href", "#" + icone);
    }
    function segundos() {
        return Math.max(0, Math.floor((Date.now() - inicio) / 1000));
    }
    function iniciar() {
        if (!inicio) inicio = Date.now();
        guardar(chave, inicio);
        estado("Parar", "parar");
        passos[indice].classList.add("rodando");
        const atualizar = () => visor.textContent = duracao(segundos());
        atualizar();
        intervalo = setInterval(atualizar, 500);
    }
    if (pendente != null) {
        estado("Reenviar", "parar");
        visor.textContent = duracao(Number(pendente));
    } else if (inicio) {
        iniciar();
    }
    botao.onclick = async () => {
        if (!inicio && pendente == null) return iniciar();
        clearInterval(intervalo);
        pendente ??= segundos();
        guardar(chave + ":pendente", pendente);
        visor.textContent = duracao(Number(pendente));
        botao.disabled = true;
        try {
            const dados = await enviar(location.pathname, {id: artigo.dataset.assunto, segundos: pendente});
            artigo.dataset.tempo = dados.total;
            inicio = 0;
            pendente = null;
            guardar(chave, null);
            guardar(chave + ":pendente", null);
            passos[indice].classList.remove("rodando");
            visor.textContent = duracao(0);
            estado("Iniciar", "play");
            atualizarResumo();
        } catch {
            estado("Reenviar", "parar");
            erro("Não foi possível registrar o tempo. Tente reenviar.");
        } finally {
            botao.disabled = false;
        }
    };
}

const trilha = buscar(".estudo");
const alternar = buscar("#abrir-trilha");
function mostrarTrilha(aberta) {
    trilha.classList.toggle("aberta", aberta);
    alternar.setAttribute("aria-expanded", aberta);
    if (aberta) {
        posicionarPasso();
        if (matchMedia("(pointer: fine)").matches) buscar("#buscar-assunto").focus({preventScroll: true});
    }
}
document.addEventListener("click", event => {
    if (!event.target.closest("aside, #abrir-trilha")) mostrarTrilha(false);
});
document.addEventListener("keydown", event => {
    if (event.key === "Escape" && trilha.classList.contains("aberta")) {
        mostrarTrilha(false);
        alternar.focus();
    }
});
alternar.onclick = () => mostrarTrilha(!trilha.classList.contains("aberta"));
buscar("#buscar-assunto").oninput = event => {
    const termo = normalizar(event.target.value.trim());
    passos.forEach(passo => passo.hidden = !normalizar(passo.textContent).includes(termo));
    for (const grupo of todos(".trilha details")) {
        grupo.hidden = !buscar(".passo:not([hidden])", grupo);
        if (termo) grupo.open = true;
    }
    buscar(".trilha .vazio").hidden = passos.some(passo => !passo.hidden);
};

function posicionarPasso() {
    const passo = passos[atual];
    if (!passo || passo.hidden) return;
    passo.closest("details").open = true;
    const lista = buscar(".trilha");
    const pos = passo.getBoundingClientRect().top - lista.getBoundingClientRect().top;
    if (pos < 0 || pos + passo.offsetHeight > lista.clientHeight) lista.scrollTop += pos - 80;
}

function navegar() {
    const hash = location.hash;
    const pagina = ["#biblioteca", "#questoes"].includes(hash) ? hash.slice(1) : "plano";
    const indice = artigos.findIndex(artigo => link(artigo) === hash);
    if (indice !== -1) atual = indice;
    todos("[data-pagina]").forEach(el => el.hidden = el.dataset.pagina !== pagina);
    todos("nav a").forEach(el => el.setAttribute("aria-current", el.hash === "#" + pagina ? "page" : "false"));
    artigos.forEach((artigo, i) => {
        artigo.hidden = i !== atual;
        passos[i].setAttribute("aria-current", i === atual ? "step" : "false");
    });
    buscar("#anterior").disabled = atual === 0;
    buscar("#proximo").disabled = atual === artigos.length - 1;
    mostrarTrilha(false);
    if (pagina === "plano") {
        if (passos[atual]?.hidden) {
            buscar("#buscar-assunto").value = "";
            buscar("#buscar-assunto").dispatchEvent(new Event("input"));
        }
        posicionarPasso();
    }
    window.scrollTo(0, 0);
}
buscar("#anterior").onclick = () => location.hash = link(artigos[atual - 1]);
buscar("#proximo").onclick = () => location.hash = link(artigos[atual + 1]);
passos.forEach(passo => passo.onclick = () => mostrarTrilha(false));
artigos.forEach((artigo, i) => {
    const abas = todos("[data-aba]", artigo);
    abas.forEach(botao => botao.onclick = () => aba(artigo, botao.dataset.aba));
    aba(artigo, abas[0].dataset.aba);
    configurarRelogio(artigo, i);
});
catalogo("biblioteca", "materiais");
catalogo("questoes", "questoes");
atualizarResumo();
window.addEventListener("hashchange", navegar);
navegar();
