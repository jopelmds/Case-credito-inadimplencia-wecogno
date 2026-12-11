# Vazamento temporal e separação das amostras

## Histórico de contratos

| Problema observado | Medida adotada |
|---|---|
| O histórico podia aceitar um contrato cuja data de referência era posterior à do contrato atual quando havia parcelas com vencimento retroativo. | O notebook 2 exige a data de referência do contrato anterior estritamente menor que a do atual. |
| O treino somava o total pago e o déficit consolidado da Silver, incluindo pagamentos feitos depois do contrato atual. O contrato 2701264, com referência em 20/02/2024, incorporava R$ 29.667,68 pagos em 18/04/2024 na parcela 4 do contrato 1954772. | Treino e submissão somam eventos datados disponíveis até a véspera da referência. O déficit, o percentual de déficit e os agregados históricos usam esse saldo. |
| O atraso histórico podia terminar na data de um pagamento futuro ou na data de um pagamento parcial que ainda deixava saldo. | O atraso vai até a quitação observável. Para parcela em aberto, vai até o corte. A quitação é reconstruída pelo acumulado diário. Se o saldo reabrir, uma quitação anterior deixa de encerrar o atraso em aberto. |
| Over com MOB aproximava o saldo intermediário pelo saldo consolidado e pela última data de pagamento. Isso podia ignorar pagamentos parciais feitos antes do fechamento. Ever inferia a quitação pelo saldo final e pela última data. | Over com MOB usa o acumulado de eventos até o fechamento de meses-calendário. Ever usa a quitação reconstruída a partir de eventos disponíveis até o fechamento ou o corte aplicável. |
| Usar uma janela histórica ainda incompleta como rótulo negativo reduziria artificialmente a taxa. | O notebook 2 aplica maturação por regra no contrato anterior. A taxa divide contratos inadimplentes por contratos avaliáveis e fica indefinida quando o denominador é zero. |

A tabela Silver de pagamentos preserva eventos datados e sem data. Os agregados no corte, as regras MOB e Ever usam eventos com data confirmada. A regra Over no dia 30 ou 90 usa pagamentos estritamente anteriores ao evento e conserva a regra de incerteza para pagamentos sem data capazes de alterar o rótulo. Sem a data ou o momento de disponibilização de um evento, sua presença no passado não pode ser comprovada.

## Treinamento e avaliação

- O split aleatório legado permite o mesmo par cliente–contrato em treino e teste quando a Raw tem duplicatas. Na reprodução anterior, 809 linhas de teste compartilhavam a chave com o treino. A Gold tem uma linha por par. O benchmark legado preserva o protocolo original para reprodução. Para estimar generalização, a referência atual é a separação temporal e a validação de unicidade.
- Os notebooks de modelagem excluem IDs, status do contrato, flags de maturação e outras targets de X. O pré-processamento e o balanceamento são ajustados no treino. A escolha do limiar usa validação interna.
- O WOE/IV global usa rótulos de toda a Gold para diagnóstico. Para usar IV em seleção de features, o ranking precisa ser ajustado apenas no treino. Na análise temporal, os grupos do pré-OOT são reaplicados no OOT.
- A Gold usa um corte final de observação para construir as targets. O treino e a validação interna filtram maturação pelo corte de cada período, mas ainda leem os rótulos já produzidos no corte final. Para um backtest que simule disponibilidade de rótulos, especialmente nas regras sem horizonte fixo, resta reconstruir os rótulos no corte de cada período ou definir um horizonte fixo que garanta a disponibilidade.
- A proxy escolhida usa o menor valor entre a referência original e o primeiro vencimento registrado. Resta validar se ambas as datas, o cronograma e a versão dos valores previstos eram conhecidos na decisão. O histórico usando data de pagamento não comprova a data de disponibilização desses outros campos.

## Validação

Após a correção, as 270 comparações da auditoria independente do notebook 2 coincidiram com as taxas do treino, em 15 contratos de referência e dois cenários. No caso do contrato 2701264, o pagamento de abril ficou fora do corte e o valor pago usado para a parcela foi R$ 0. Um teste com eventos sintéticos conferiu pagamento parcial, exclusão de pagamentos futuros, reabertura do saldo e nova quitação. A validação é amostral e depende da qualidade das datas da fonte.
