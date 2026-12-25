"""**A gaveta abre com UM toque, ao lado do «Caixa» — e só aí.**

Pedido do dono. O «Abrir Gaveta» do menu Caixa pedia dois toques; com o botão da
barra a funcionar, mandou-o tirar. O que se prova é o que o toque FAZ.
"""
import json

from .test_a_faixa_do_modo_no_ecra import _montar_no_node
from .test_as_fotos_no_ecra import _COMPONENTES


def _toca(tmp_path, nome, toques=1, ha_programa=True):
    guiao = "\n".join([
        _COMPONENTES,
        "const path2 = require('path');",
        "const Barra = carregar(path2.join(RAIZ, 'pages', 'pos', 'PosMenuCaixa.js')).default;",
        "RESPOSTAS_POS['/pos/impressao/estado'] = () => ({ data: %s });"
        % json.dumps({"ha_programa": ha_programa, "por_sair": 0, "falhados": 0}),
        # O servidor não responde: é nesse intervalo que um segundo toque
        # mandava um segundo impulso.
        "RESPOSTAS_POS['POST /pos/impressao/gaveta'] = () => new Promise(() => {});",
        "const avisos = [];",
        "sonner.toast.error = (m, o) => { avisos.push(m + ' ' + ((o && o.description) || '')); };",
        "const alvo = document.getElementById('raiz');",
        "await act(async () => { createRoot(alvo).render(React.createElement(Barra, {",
        "  operador: { nome: 'Rafaela' }, lojaNome: 'Loja', modo: 'normal',",
        "  caixa: { id: 'c1', nome: 'Balcão' }, sessao: { fundo: 50 },",
        "  onSair: () => {}, onFecharCaixa: () => {},",
        "  onMovimentoRegistado: () => {}, onContaCopiada: () => {} })); });",
        "await act(async () => {});",
        "const botao = () => alvo.querySelector('[data-testid=\"abrir-gaveta-barra\"]');",
        "for (let i = 0; i < %d; i += 1) {" % toques,
        "  await act(async () => { botao().click(); });",
        "}",
        "process.stdout.write(JSON.stringify({ avisos, ecra: alvo.textContent,",
        "  pedidos: pedidos.filter((p) => p.url.endsWith('/pos/impressao/gaveta')).length }));",
        "process.exit(0);",
    ])
    return _montar_no_node(
        "(async () => {\n%s\n})().catch((e) => {"
        " process.stderr.write(String(e && e.stack || e)); process.exit(1); });"
        % guiao, tmp_path, "barra-%s.js" % nome)


def test_um_toque_pede_a_gaveta_ao_servidor(tmp_path):
    saida = _toca(tmp_path, "um")
    assert (saida["pedidos"], saida["avisos"]) == (1, [])


def test_dois_toques_seguidos_so_a_abrem_uma_vez(tmp_path):
    saida = _toca(tmp_path, "dois", toques=2)
    assert (saida["pedidos"], saida["avisos"]) == (1, [])


def test_sem_programa_de_impressao_o_toque_DIZ_porque_nao_abre(tmp_path):
    """A gaveta abre pela impressora. Sem ninguém a ouvir não se manda nada, e
    um botão que não responde deixava a operadora a carregar nele."""
    saida = _toca(tmp_path, "sem-programa", ha_programa=False)
    assert saida["pedidos"] == 0
    assert "programa de impressão" in saida["avisos"][0]


def test_o_menu_caixa_ja_nao_a_tem(tmp_path):
    """Nestes testes o menu monta-se sempre aberto: o que lá estiver, lê-se."""
    ecra = _toca(tmp_path, "menu", toques=0)["ecra"]
    assert "Ponto de Caixa" in ecra and "Fechar Caixa" in ecra, ecra
    assert "Abrir Gaveta" not in ecra, ecra
