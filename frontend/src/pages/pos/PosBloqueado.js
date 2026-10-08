import React, { useEffect, useRef, useState } from 'react';
import PosEntrar from './PosEntrar';
import { guardarOperador, estaBloqueado, marcarBloqueado } from '@/lib/pos';

const CINCO_MINUTOS_MS = 5 * 60 * 1000;
const INTERVALO_VERIFICACAO_MS = 10 * 1000;
// Qualquer um destes é "a funcionária está a mexer no ecrã" — não só toques:
// um PC de balcão também tem rato e teclado (ver Global Constraints do
// plano). mousemove entra na lista mas só actualiza uma ref, nunca um
// state — senão cada pixel de movimento do rato pedia um novo render.
const EVENTOS_DE_ATIVIDADE = ['pointerdown', 'keydown', 'touchstart', 'wheel', 'mousemove'];

// **Um `<dialog>` aberto com `showModal()`, e não um `div` com z-index.** O
// `div` fixo que cá estava só TAPAVA a app: o menu «Caixa» e as janelas dos
// diálogos vivem em portais no fim do `body`, com o mesmo `z-50`, e por isso
// desenhavam-se POR CIMA da tela de descanso — um menu deixado aberto ficava
// a funcionar sem PIN nenhum (o dono fotografou-o assim numa loja, e a gaveta
// abria em nome de quem lá estava antes). E o teclado passava por baixo: Tab
// até ao botão «Caixa» escondido, Enter, e o menu abria outra vez. O diálogo
// modal resolve as duas coisas com o próprio browser: fica na camada de cima,
// acima de qualquer z-index, e torna tudo o resto inerte.
//
// **O inerte não trava os EVENTOS**, e o Radix ouve-os no `document`: um
// toque na tela é «um toque fora» para o menu ou a janela que ficou aberta
// por baixo, um `Esc` fecha-os, e um deslizar é engolido pelo bloqueio de
// scroll deles (a tela deixava de deslizar, e abaixo de ~630px de altura é a
// deslizar que se chega ao «0» do PIN). Fechavam-se sem ninguém os ver — a
// contagem do Fechar Caixa a meio perdia-se, e um `Esc` respondia «Não» à
// pergunta dos pontos. Por isso nada do que nasce na tela sai dela
// (`naoPassa`), e o `Esc` morre na `window`, antes da captura do Radix no
// `document` (`engolirEsc`). O `preventDefault` desse `Esc` é também o que
// impede o browser de fechar a tela: o Chrome deixa fechar um diálogo modal
// ao segundo `Esc`, mesmo com o `cancel` recusado. O `onCancel` e o `onClose`
// ficam de rede, para o instante antes de a guarda entrar.
const abrirPorCima = (tela) => { if (tela && !tela.open) tela.showModal(); };
const naoPassa = (e) => e.stopPropagation();
const engolirEsc = (e) => {
  if (e.key !== 'Escape') return;
  e.preventDefault();
  e.stopImmediatePropagation();
};

// Envolve a app já com operador (Task 2 em diante) e, ao fim de 5 minutos
// sem toques, SOBREPÕE a mesma tela de entrada — sem desmontar `children`.
// A venda em curso (quando existir, Task 3) fica exactamente como estava:
// só a tela aparece por cima, nunca troca a árvore de baixo.
export default function PosBloqueado({ children, onOperadorMudou, onDispositivoInvalido }) {
  // Começa bloqueado se a tela já estava à frente antes de um F5 — ver
  // `estaBloqueado` no lib/pos.
  const [bloqueado, setBloqueado] = useState(estaBloqueado);
  const ultimaAtividade = useRef(Date.now());
  // Onde estava o foco quando a tela caiu, e o cursor lá dentro. O
  // `showModal()` leva o foco para a tela e, sem o devolver, ficava no `body`
  // depois do PIN: o leitor de QR do balcão é um teclado, e a leitura seguinte
  // da pergunta dos pontos escrevia no vazio. O cursor também: enquanto a tela
  // está à frente, o Radix tenta devolver o foco à janela de baixo e, sem
  // conseguir, deixa o campo com o texto TODO selecionado — a primeira tecla
  // depois do PIN apagava o motivo da Saída de Dinheiro.
  const focoAntes = useRef(null);

  useEffect(() => {
    const marcar = () => { ultimaAtividade.current = Date.now(); };
    EVENTOS_DE_ATIVIDADE.forEach((ev) => document.addEventListener(ev, marcar, { passive: true }));
    const intervalo = setInterval(() => {
      if (!bloqueado && Date.now() - ultimaAtividade.current >= CINCO_MINUTOS_MS) {
        const el = document.activeElement;
        focoAntes.current = {
          el,
          cursor: typeof el?.selectionStart === 'number' ? [el.selectionStart, el.selectionEnd] : null,
        };
        marcarBloqueado();
        setBloqueado(true);
      }
    }, INTERVALO_VERIFICACAO_MS);
    return () => {
      EVENTOS_DE_ATIVIDADE.forEach((ev) => document.removeEventListener(ev, marcar));
      clearInterval(intervalo);
    };
  }, [bloqueado]);

  useEffect(() => {
    if (!bloqueado) {
      const { el, cursor } = focoAntes.current || {};
      el?.focus({ preventScroll: true });
      if (cursor) el.setSelectionRange(...cursor);
      focoAntes.current = null;
      return undefined;
    }
    window.addEventListener('keydown', engolirEsc, true);
    return () => window.removeEventListener('keydown', engolirEsc, true);
  }, [bloqueado]);

  const desbloquear = (operatorToken, operador) => {
    // "Volta-se com a cara e o PIN" (spec) — quem desbloqueia pode ser
    // outra pessoa a assumir o balcão, não necessariamente quem estava lá
    // antes; o token/operador guardados passam a ser os desta entrada, tal
    // como aconteceria com um login novo.
    guardarOperador(operatorToken, operador);
    ultimaAtividade.current = Date.now();
    setBloqueado(false);
    if (onOperadorMudou) onOperadorMudou(operatorToken, operador);
  };

  return (
    <>
      {children}
      {bloqueado && (
        // O `pointer-events-auto` não é enfeite: com um menu do Radix aberto
        // por baixo, o `body` fica com `pointer-events: none`, e a tela
        // herdava-o — o primeiro toque numa cara não fazia nada a não ser
        // fechar, sem ninguém ver, o que estava por baixo.
        // O `text-foreground` repõe a cor que o browser tira a um `<dialog>`.
        <dialog
          ref={abrirPorCima}
          onCancel={(e) => e.preventDefault()}
          onClose={(e) => e.currentTarget.showModal()}
          onPointerDown={naoPassa}
          onWheel={naoPassa}
          onTouchMove={naoPassa}
          className="fixed inset-0 m-0 h-full w-full max-h-none max-w-none border-0 p-0 outline-none pointer-events-auto bg-background/98 text-foreground backdrop-blur-sm animate-fade-in overflow-y-auto"
        >
          <PosEntrar
            onEntrar={desbloquear}
            onDispositivoInvalido={onDispositivoInvalido}
            subtitulo="Sessão em pausa — toque na sua cara para continuar"
          />
        </dialog>
      )}
    </>
  );
}
