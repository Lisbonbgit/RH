# CRM Purple House — lojas em Espanha

Data: 2026-11-13. Pedido do dono ("o sistema não deixa adicionar clientes na
Espanha"). Desenho aprovado em conversa ("ok pode avançar").

## 1. O que se pede

Passar a ser possível registar lojas em Espanha. Hoje o CRM só aceita
Portugal continental em quatro sítios: a validação das coordenadas (ficha da
loja, fábrica das definições, início e fim da rota, geocodificação inversa),
a pesquisa de moradas da Google (`includedRegionCodes: ['pt']`), a morada
sugerida pelo GPS (Geoapify: `country_code` só `pt`) e o código postal (só
`0000-000`). O telefone já aceita `+34`.

## 2. Decisões

| Assunto | Decisão |
|---|---|
| Área servida | **Portugal continental + Espanha peninsular.** As ilhas ficam de fora, como hoje (Madeira, Açores, Canárias; a carrinha não as serve). |
| Caixa das coordenadas (`crm/dominio/geo.py`) | Continua uma caixa **por coordenada** (a mesma forma de hoje, e a mesma "diferença assumida" do dossiê §5.5): `LAT 35.9 ≤ lat ≤ 43.8`, `LNG -9.6 ≤ lng ≤ 3.4`. Apanha também Andorra, Gibraltar, uma faixa do sul de França (Pirenéus, Biarritz, Toulouse) e as Baleares ocidentais: aceita-se, como hoje se aceitava "um pouco de Espanha junto à fronteira". Fica escrito no comentário e no dossiê. |
| Mensagem | `"Fora de Portugal e Espanha"` em todos os sítios onde hoje é "Fora de Portugal" (ficha, fábrica, início/fim da rota, inversa). A constante `MENSAGEM_PORTUGAL` passa a `MENSAGEM_FORA` (ou nome equivalente), em todos os módulos e testes. `contem_latitude`/`contem_longitude` mantêm o nome. |
| Pesquisa de moradas da Google (`lib/crm/lugarGoogle.js`) | `includedRegionCodes: ['pt', 'es']`. `REGIAO_PADRAO = 'PT'` (`carregadorGoogle.js`) não muda: é só o viés do mapa. |
| Morada sugerida pelo GPS (`crm/servicos/geoapify.py`) | Aceita `country_code` `pt` **ou** `es` (mesma comparação ASCII/minúsculas de hoje), dentro da caixa nova. `lang=pt` não muda. O `_codigo_postal` aceita também o formato espanhol. |
| Código postal (`crm/dominio/campos_loja.py`) | `0000-000` (Portugal) **ou** `00000` (Espanha, 5 algarismos ASCII). Mensagem: `"O código postal tem de ter o formato 0000-000 (Portugal) ou 00000 (Espanha)."` O que o portal mostra vem do servidor (422). |
| Telefone | Não muda (9 a 15 algarismos com `+` opcional: `+34 600 000 000` já passa). |
| Horários das lojas em Espanha | O CRM trabalha em hora de Portugal (rota, janelas, dias). **Não** se converte por país. A ficha lembra, junto do horário de receção: `TEXTO_SEM_HORARIO` passa a `"Sem horário, a loja recebe a qualquer hora do dia de trabalho. As horas são as de Portugal, também para lojas em Espanha."` (uma frase a seguir à de hoje, na mesma constante ou numa nova ao lado, conforme o `FormularioLoja.js` as mostre). |
| Regiões | Nada muda: o dono cria "Espanha"/"Galiza"/… nas Definições. |
| Rotas, navegação, cálculo | Nada muda (VROOM/ORS, Directions, Google Maps e Waze funcionam em Espanha). `navegacao.py` continua a aceitar o mundo. |
| Dados existentes | Nenhuma loja muda. Documentos antigos leem-se como hoje. |

## 3. Testes

- Servidor: `test_dominio_geo` (caixa nova: dentro em Lisboa, Bragança, Faro, Madrid, Sevilha, Vigo, Barcelona, Badajoz, Tarifa; fora em Paris, Marrocos/Tânger, Canárias, Madeira, Açores, Baleares orientais/Menorca, Greenwich; os limites incluídos; bool/texto/não-finitos nunca contam), `test_dominio_campos_loja` (código postal `1000-100` ✓, `28001` ✓, `2800` ✗, `280010` ✗, `28 001` ✗, `١٢٣٤٥` ✗, mensagem nova), `test_geoapify` (resultado `es` dentro ✓; `fr` fora; `es` fora da caixa fora; postcode `28001` passa, `2800` não), `test_dominio_validador_criacao`/`_alteracao` (Madrid passa a válida; Paris/Madeira como fora; mensagem nova), `test_dominio_validador_rota` e `test_dominio_definicoes` (início/fim e fábrica em Espanha ✓; fora com a mensagem nova), `test_morada` (inversa com ponto em Espanha), `test_lojas_criar`/`_editar`/`test_definicoes`/`test_rotas_*` onde a mensagem apareça, `test_consistencia_frontend` (automático).
- Portal: `lugarGoogle.test.js` (`['pt', 'es']`), `formularioLoja.test.js` (texto do horário), `seletor.test.js`/`fabrica.test.js`/`ficha.test.js`/`lojaNova.test.js` onde a mensagem "Fora de Portugal" apareça como fixture do 422 (passa a mensagem nova), `googleFalso.js` se fixar as regiões.
- Aceitação local no browser: criar/editar uma loja com o pino em Espanha (ex.: Badajoz, Vigo) e gravar sem erro; código postal `06001` aceite e `0600` recusado com a mensagem nova; a frase das horas na ficha; uma loja em Espanha na lista de Clientes. (A pesquisa da Google e a morada do GPS não se testam localmente: sem chaves.)

## 4. Documentação

- `CRM_PORTING_GUIDE.md`: §5.3 ("Portugal continental" → "Portugal continental e Espanha peninsular", caixa, mensagem, Google `['pt','es']`, Geoapify `pt`/`es`), §5 campos (código postal), §1/§7 onde diga "regiões de Portugal continental", §6 (mensagens do 422), a linha do `TEXTO_SEM_HORARIO` se existir, nota datada 2026-11-13 a pedido do dono (com a decisão das horas).
- Desenho `2026-10-09-crm-purple-house-no-portal-design.md` e `2026-10-14-crm-mapa-google-design.md`: nota datada 2026-11-13 onde falem de Portugal continental / `['pt']` (sem reescrever o histórico).
- Planos em `docs/superpowers/plans`: não se mexem (registos datados).

## 5. Fora do âmbito

Conversão automática de fusos horários; ilhas; validação do código postal por país; a morada em espanhol.
