"""A tela de descanso do POS fica POR CIMA de tudo — **executado**, não lido.

**O defeito (fotografado pelo dono numa loja, 2026-10-08).** A tela era um
`div` fixo com `z-50`. O menu «Caixa» e as janelas vivem em portais no fim do
`body`, também com `z-50` — e por virem depois desenhavam-se POR CIMA dela.
Um menu deixado aberto ao fim de 5 minutos ficava a funcionar na tela de
descanso: «Abrir Gaveta», «Saída de Dinheiro», «Fechar Caixa», sem PIN
nenhum, em nome de quem lá estava antes. E o teclado passava por baixo: Tab até
ao botão «Caixa» escondido, Enter, e o menu abria outra vez.

**A correcção** é pedir ao browser a camada de cima: a tela é um `<dialog>`
aberto com `showModal()`, que fica acima de qualquer z-index e torna o resto
da página inerte. E três coisas que o inerte não faz e a revisão adversarial
apanhou: os eventos que nascem na tela não saem dela (o Radix ouve-os no
`document` e fechava, sem ninguém ver, a janela que estava por baixo — a
contagem do Fechar Caixa a meio); o foco volta para onde estava (o leitor de
QR é um teclado); e a tela sobrevive a um F5, que a tirava sem PIN.

**O que este ficheiro mede, e o que NÃO mede.** O jsdom não desenha nem
empilha nada, e o jsdom 16 deste repositório nem sequer tem `showModal`. Por
isso «o menu já não se vê nem se toca» provou-se num browser a sério (Chrome,
POS montado contra um servidor fabricado): antes da correcção o toque em
«Abrir Gaveta» na tela fazia chegar um `POST /pos/impressao/gaveta` com o
token da operadora anterior; depois, nem toque, nem Tab, nem Enter, nem `Esc`
chegaram lá, a «Saída de Dinheiro» meio escrita voltou intacta depois do PIN, e
a tela deslizou com um menu aberto por baixo. O que fica aqui de guarda é a
LIGAÇÃO que torna isso verdade.
"""
import pytest

from .test_a_faixa_do_modo_no_ecra import _montar_no_node

_CENARIO = "\n".join([
    # O preâmbulo põe o `PosBloqueado` entre os ecrãs substituídos: aqui é
    # ele que está a ser medido, por isso entra A SÉRIO. O `PosEntrar`
    # continua uma marca — é pelos props dela que se entra com o PIN.
    "SUBSTITUIDOS.delete(path.join(POS, 'PosBloqueado.js'));",
    # O mínimo do browser que o jsdom 16 não tem, e a CONTAGEM de cada forma
    # de abrir: é a diferença entre as duas que este ficheiro guarda. O
    # `showModal` leva o foco para a tela, como o browser faz.
    "const DIALOGO = dom.window.HTMLDialogElement.prototype;",
    "let modais = 0, naoModais = 0;",
    "Object.defineProperty(DIALOGO, 'open', { configurable: true,",
    "  get() { return this.hasAttribute('open'); } });",
    "DIALOGO.showModal = function () {",
    "  modais += 1; this.setAttribute('open', ''); this.tabIndex = -1; this.focus();",
    "};",
    "DIALOGO.show = function () { naoModais += 1; this.setAttribute('open', ''); };",
    "DIALOGO.close = function () {",
    "  this.removeAttribute('open');",
    "  this.dispatchEvent(new dom.window.Event('close'));",
    "};",
    # O que o Radix ouve, onde o Radix o ouve: toques, roda e dedo no
    # `document` a borbulhar, e as teclas na captura do `document`.
    "const ouvidosPeloRadix = [];",
    "for (const tipo of ['pointerdown', 'wheel', 'touchmove'])",
    "  document.addEventListener(tipo, () => ouvidosPeloRadix.push(tipo));",
    "document.addEventListener('keydown', (e) => ouvidosPeloRadix.push(e.key), true);",
    "let agora = 1000000;",
    "Date.now = () => agora;",
    "const lib = carregar(path.join(RAIZ, 'lib', 'pos.js'));",
    "lib.guardarOperador('token-da-ana', { id: 'o1', nome: 'Ana' });",
    "const PosBloqueado = carregar(path.join(POS, 'PosBloqueado.js')).default;",
    # A conta em curso, e o campo de uma janela meio escrita (o motivo da
    # Saída de Dinheiro), com o cursor a meio, onde a operadora o deixou.
    "const app = () => React.createElement(PosBloqueado, {},",
    "  React.createElement('button', { id: 'conta' }, 'A conta em curso'),",
    "  React.createElement('input', { id: 'motivo', defaultValue: 'fornecedor gelo' }));",
    # A folha do preâmbulo não tem a classe que decide se a tela recebe o
    # toque quando o Radix põe o `body` a `pointer-events: none`.
    "document.head.insertAdjacentHTML('beforeend',",
    "  '<style>.pointer-events-auto{pointer-events:auto}</style>');",
    # O relógio de 10 em 10 segundos do PosBloqueado. Cada mudança de
    # `bloqueado` regista um novo (o `clearInterval` do preâmbulo não faz
    # nada), e só o último vê o estado de agora.
    "const bater = async () => {",
    "  const r = relogios.filter((x) => x.ms === 10000).pop();",
    "  await act(async () => { r.fn(); });",
    "};",
    "const nDialogos = () => document.querySelectorAll('dialog').length;",
    "(async () => {",
    "  const passos = {};",
    "  const raiz = createRoot(document.getElementById('raiz'));",
    "  await act(async () => { raiz.render(app()); });",
    "  const conta = document.getElementById('conta');",
    "  const motivo = document.getElementById('motivo');",
    "  motivo.focus();",
    "  motivo.setSelectionRange(10, 10);",
    # O que um menu ou uma janela modal do Radix aberta por baixo faz ao body.
    "  document.body.style.pointerEvents = 'none';",
    "  agora += 5 * 60 * 1000 - 1000;",
    "  await bater();",
    "  passos.aos4m59 = { dialogos: nDialogos(), naSessao: lib.estaBloqueado() };",
    "  agora += 1000;",
    "  await bater();",
    "  const tela = document.querySelector('dialog');",
    "  passos.aos5m = {",
    "    dialogos: nDialogos(), modais, naoModais,",
    "    aberta: !!tela && tela.open,",
    "    visivel: !!tela && !tela.hidden",
    "      && dom.window.getComputedStyle(tela).display !== 'none'",
    "      && dom.window.getComputedStyle(tela).visibility !== 'hidden',",
    "    recebeOToque: !!tela && dom.window.getComputedStyle(tela).pointerEvents === 'auto',",
    "    comOPosEntrar: !!tela && !!tela.querySelector('[data-substituto=PosEntrar]'),",
    "    aMesmaConta: document.getElementById('conta') === conta,",
    "    contaForaDaTela: !!tela && !tela.contains(conta),",
    "    naSessao: lib.estaBloqueado(),",
    "  };",
    # Sem diálogo (a tela de volta a um `div`, que é o defeito) os passos
    # seguintes ficam a `null` e cada guarda falha pelo seu nome, em vez de o
    # guião rebentar e levar os outros atrás.
    "  if (tela) {",
    "    const cara = tela.querySelector('[data-substituto=PosEntrar]') || tela;",
    "    for (const tipo of ['pointerdown', 'wheel', 'touchmove'])",
    "      await act(async () => {",
    "        cara.dispatchEvent(new dom.window.Event(tipo, { bubbles: true })); });",
    "    const esc = new dom.window.KeyboardEvent('keydown',",
    "      { key: 'Escape', bubbles: true, cancelable: true });",
    "    await act(async () => { cara.dispatchEvent(esc); });",
    "    passos.eventos = { ouvidosPeloRadix: ouvidosPeloRadix.slice(),",
    "      escSemFecharNada: esc.defaultPrevented };",
    "    const cancel = new dom.window.Event('cancel', { cancelable: true });",
    "    await act(async () => { tela.dispatchEvent(cancel); });",
    "    passos.esc = { recusado: cancel.defaultPrevented, aberta: tela.open };",
    "    const antes = modais;",
    "    await act(async () => { tela.close(); });",
    "    passos.fechadaPeloBrowser = { aberta: tela.open, reabertaModal: modais - antes };",
    "  }",
    # O que o FocusScope do Radix faz à janela de baixo enquanto a tela está à
    # frente: tenta devolver-lhe o foco com `select: true` e, sem conseguir,
    # deixa o texto todo selecionado.
    "  motivo.select();",
    "  document.body.style.pointerEvents = '';",
    "  await act(async () => {",
    "    ultimosProps.PosEntrar.onEntrar('token-da-bia', { id: 'o2', nome: 'Bia' }); });",
    "  passos.depoisDoPin = {",
    "    dialogos: nDialogos(),",
    "    aMesmaConta: document.getElementById('conta') === conta,",
    "    focoDeVoltaNoMotivo: document.activeElement === motivo,",
    "    cursor: [motivo.selectionStart, motivo.selectionEnd],",
    "    operador: lib.getOperatorToken(),",
    "    naSessao: lib.estaBloqueado(),",
    "  };",
    # Desbloqueado, o `Esc` volta a ser do Radix: a guarda só vale com a tela
    # à frente, e uma que ficasse presa matava o `Esc` o resto do turno.
    "  const ouvidosAntes = ouvidosPeloRadix.length;",
    "  const escDepois = new dom.window.KeyboardEvent('keydown',",
    "    { key: 'Escape', bubbles: true, cancelable: true });",
    "  conta.dispatchEvent(escDepois);",
    "  passos.depoisDoPin.escChegaAoRadix = ouvidosPeloRadix.length === ouvidosAntes + 1",
    "    && !escDepois.defaultPrevented;",
    # O F5 com a tela à frente: a página vai-se embora e volta a montar com a
    # mesma sessão. Sem bater o relógio, a tela tem de lá estar.
    "  agora += 5 * 60 * 1000;",
    "  await bater();",
    "  await act(async () => { raiz.unmount(); });",
    "  const raiz2 = createRoot(document.getElementById('raiz'));",
    "  await act(async () => { raiz2.render(app()); });",
    "  passos.depoisDoF5 = { dialogos: nDialogos(),",
    "    aberta: !!document.querySelector('dialog') && document.querySelector('dialog').open };",
    "  await act(async () => {",
    "    ultimosProps.PosEntrar.onEntrar('token-da-carla', { id: 'o3', nome: 'Carla' }); });",
    "  passos.depoisDoF5.depoisDoPin = { dialogos: nDialogos(), naSessao: lib.estaBloqueado() };",
    # E sair (trocar de operador, dispositivo revogado) leva a tela com ela.
    "  lib.marcarBloqueado();",
    "  lib.esquecerOperador();",
    "  passos.sairLevaATela = !lib.estaBloqueado();",
    "  process.stdout.write(JSON.stringify(passos));",
    "})().catch((e) => { console.error(e); process.exit(3); });",
])


@pytest.fixture(scope="module")
def tela(tmp_path_factory):
    return _montar_no_node(_CENARIO, tmp_path_factory.mktemp("tela"), "tela.js")


def test_aos_5_minutos_a_tela_abre_como_DIALOGO_MODAL_e_ve_se(tela):
    """É o `showModal()` que a põe acima dos portais do menu e das janelas.
    Um `show()`, um `<dialog open>` ou o `div` de antes desenhavam a mesma
    tela — e o menu deixado aberto voltava a ficar por cima dela. E tem de se
    VER: um `showModal()` numa tela escondida deixava a página inteira inerte
    e sem cara nenhuma onde tocar."""
    assert tela["aos4m59"]["dialogos"] == 0
    aos5m = tela["aos5m"]
    assert aos5m["dialogos"] == 1
    assert aos5m["aberta"]
    assert aos5m["visivel"]
    assert aos5m["comOPosEntrar"]
    assert aos5m["modais"] == 1
    assert aos5m["naoModais"] == 0


def test_a_conta_em_curso_fica_montada_por_baixo(tela):
    """A tela vai por cima, nunca em vez: a conta não desmonta, e não fica
    DENTRO do diálogo (lá dentro deixava de estar inerte)."""
    assert tela["aos5m"]["aMesmaConta"]
    assert tela["aos5m"]["contaForaDaTela"]
    assert tela["depoisDoPin"]["aMesmaConta"]


def test_o_que_se_faz_na_tela_nao_chega_ao_que_esta_por_baixo(tela):
    """O toque numa cara era «um toque fora» para a janela do Radix aberta por
    baixo e fechava-a sem ninguém a ver; o `Esc` também; e o deslizar era
    engolido pelo bloqueio de scroll dela."""
    eventos = tela.get("eventos")
    assert eventos, "Não houve diálogo nenhum onde tocar."
    assert tela["aos5m"]["recebeOToque"], (
        "Com o body a pointer-events:none (o Radix), a tela herda-o: o toque "
        "passa-lhe ao lado e chega ao Radix como «toque fora».")
    assert eventos["ouvidosPeloRadix"] == []
    assert eventos["escSemFecharNada"], (
        "Sem o preventDefault no keydown, o Chrome fecha o diálogo ao 2.º Esc.")


def test_desbloqueado_o_Esc_volta_a_ser_do_que_esta_aberto(tela):
    """A guarda do `Esc` só vale com a tela à frente — presa, matava o `Esc`
    de todas as janelas o resto do turno."""
    assert tela["depoisDoPin"]["escChegaAoRadix"]


def test_o_Esc_nao_tira_a_tela(tela):
    assert tela.get("esc"), "Não houve diálogo nenhum onde carregar no Esc."
    assert tela["esc"]["recusado"]
    assert tela["esc"]["aberta"]


def test_se_o_browser_a_fechar_ela_volta_a_abrir_por_cima(tela):
    """A última rede: fechada por onde for, volta a abrir — e outra vez MODAL."""
    assert tela.get("fechadaPeloBrowser"), "Não houve diálogo nenhum para fechar."
    assert tela["fechadaPeloBrowser"]["aberta"]
    assert tela["fechadaPeloBrowser"]["reabertaModal"] == 1


def test_so_a_cara_e_o_PIN_a_tiram_e_quem_entra_passa_a_assinar(tela):
    assert tela["depoisDoPin"]["dialogos"] == 0
    assert tela["depoisDoPin"]["operador"] == "token-da-bia"


def test_depois_do_PIN_o_foco_e_o_cursor_voltam_para_onde_estavam(tela):
    """O leitor de QR do balcão é um teclado: com o foco no `body`, a leitura
    da pergunta dos pontos ia para o vazio. E com o texto todo selecionado
    (o que o Radix deixa), a primeira tecla apagava o que estava escrito."""
    assert tela["depoisDoPin"]["focoDeVoltaNoMotivo"]
    assert tela["depoisDoPin"]["cursor"] == [10, 10]


def test_um_F5_com_a_tela_a_frente_nao_a_tira(tela):
    """A sessão sobrevive a um F5 de propósito, e a tela tem de ir com ela —
    senão uma tecla devolvia o POS em nome de quem lá estava, sem PIN."""
    assert not tela["aos4m59"]["naSessao"]
    assert tela["aos5m"]["naSessao"]
    assert not tela["depoisDoPin"]["naSessao"]
    assert tela["depoisDoF5"]["dialogos"] == 1
    assert tela["depoisDoF5"]["aberta"]
    assert tela["depoisDoF5"]["depoisDoPin"]["dialogos"] == 0
    assert not tela["depoisDoF5"]["depoisDoPin"]["naSessao"]
    assert tela["sairLevaATela"]
