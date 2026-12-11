# Análise de política de crédito

## Decisão a partir do score

Considere inadimplência como a classe positiva. Uma proposta com score maior ou igual ao limiar recebe alerta de rejeição. A regra pressupõe que a decisão de crédito usa esse sinal para aprovar ou rejeitar a proposta.

| Resultado | Decisão | Consequência |
|---|---|---|
| Verdadeiro negativo (VN) | Aprovar um bom pagador | Receita do contrato |
| Falso positivo (FP) | Rejeitar um bom pagador | Receita que deixa de ser realizada |
| Falso negativo (FN) | Aprovar um inadimplente | Perda média do contrato |
| Verdadeiro positivo (VP) | Rejeitar um inadimplente | Perda evitada em relação a aprovar a proposta |

Um limiar mais baixo aumenta os alertas e tende a reduzir FN e aumentar FP. O limiar padrão de 0,5 serve como referência para a execução do modelo. A decisão pode usar scores de modelos treinados com SMOTE ou pesos de classe. A interpretação desses scores como probabilidades exige verificar a calibração.

## Comparar limiares

Separe uma validação dentro do treino para escolher o limiar. Reserve o teste para estimar o desempenho do corte já escolhido. Compare os cortes nos mesmos scores, com a mesma população e a mesma definição de inadimplência.

Registre VP, VN, FP, FN, total de alertas, acertos e erros. A taxa de falsos positivos é FP/(FP + VN) e a taxa de falsos negativos é FN/(FN + VP). A precisão é VP/(VP + FP), o recall é VP/(VP + FN) e o F1 é 2 × VP/(2 × VP + FP + FN).

### Maior F1

Calcule o F1 na validação para cada limiar candidato e selecione o maior. Esse critério combina precisão e recall. Ele usa métricas de classificação e deixa os valores financeiros fora da função objetivo.

### Variação dos falsos positivos

Use uma grade de 0% a 100% em passos de 0,5 ponto percentual. Trace FP e FN por limiar, com um detalhe da faixa em que os erros mudam mais. Para cada intervalo, divida a queda de FP pela largura do intervalo em pontos percentuais.

Encontre a maior queda e escolha, após esse pico, o primeiro intervalo cuja queda seja menor ou igual à metade do máximo. Use o extremo direito do intervalo como limiar discreto. Se a curva carecer de um pico positivo ou de um cruzamento posterior, registre o critério como indisponível. A escolha depende do tamanho do passo e do formato da curva. Confira a matriz de confusão e o resultado financeiro antes de adotar o corte.

## Otimização financeira

Use os valores anuais médios por contrato da hipótese de trabalho. Seja R a contribuição de um bom pagador aprovado e L a perda de um inadimplente aprovado.

- Lucro estimado = R × VN − L × FN.
- Receita que deixou de ser realizada = R × FP.
- Ganho em relação a aprovar todos = L × VP − R × FP.

A receita perdida em FP já fica fora do lucro estimado. Se houver uma penalidade adicional independente por falso positivo, inclua-a em uma análise de sensibilidade e explicite a hipótese. Para o cenário inicial, use R = R$ 13.688 e L = R$ 44.727. Para a sensibilidade de custo dez vezes maior, use L = 10 × R = R$ 136.880.

Avalie os scores distintos da validação como limiares candidatos e inclua as políticas de aprovar todos e rejeitar todos. Escolha o limiar de maior lucro na validação. No teste, reporte lucro, perda, receita não realizada, ganho frente a aprovar todos, matriz de confusão e volume de aprovações.

Com valores constantes por contrato, a rejeição tem ganho econômico quando a proporção de inadimplentes entre os rejeitados supera R/(R + L). Se o score estiver calibrado como probabilidade de inadimplência, essa expressão também dá o ponto de equilíbrio por contrato. Teste hipóteses alternativas se montante, margem ou perda esperada variarem entre propostas.
