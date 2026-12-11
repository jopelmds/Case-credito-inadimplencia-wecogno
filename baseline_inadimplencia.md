# Baseline de inadimplência

O baseline vigente usa **apenas atraso observado de pelo menos 30 dias**, sem condição de déficit. As duas regras anteriores estão na tabela para comparabilidade.

O caso de referência reproduz o experimento original de [inadimplencia.ipynb](inadimplencia.ipynb) com os dados Raw. A variação de 90 dias usa o mesmo procedimento de treino e muda a regra do rótulo.

## Transformações e treino

1. Ler cadastro, histórico de empréstimos, histórico de parcelas e base de submissão. O benchmark usa as três primeiras fontes.
2. Calcular o atraso como a diferença entre a data real de pagamento e o vencimento. Para cada cliente, contrato, parcela e data de pagamento, manter a última versão. Somar os pagamentos por parcela para calcular o déficit a partir do valor previsto.
3. Na regra original, o contrato é positivo se alguma parcela tem **atraso observado de pelo menos 30 dias** ou **atraso observado de pelo menos um dia com déficit acima de R$ 1**. Na variação de 90 dias, basta uma parcela com **atraso observado de pelo menos 90 dias**.
4. Juntar cadastro e empréstimos por cliente e acrescentar o rótulo por cliente e contrato. Usar data de decisão, liberação ou primeiro vencimento, nessa ordem, como referência. Preencher o valor do bem com o valor solicitado quando faltar. Calcular faixa de idade na data de referência e renda anual por membro da família. Tratar tamanho familiar ausente ou inferior a um como um e representar as notas de região como categorias.
5. Preencher rótulos ausentes como negativos, conforme o protocolo legado. Separar aleatoriamente **80% para treino e 20% para teste**, com seed 42. Variáveis numéricas recebem mediana, indicador de ausência e padronização. Categóricas recebem a moda e depois codificação por frequência se têm mais de cinco categorias no treino, ou one-hot nos outros casos.
6. O notebook explora Random Forest, LightGBM e XGBoost, testa hiperparâmetros com Optuna e compara tamanhos de seleção por importância. O benchmark abaixo usa **LightGBM Top 10 com SMOTE no treino** e limiar **0,5**. O ranking é refeito com a target de cada rodada.

## Comparação no teste 80/20

| Regra | Positivos no teste | Precisão | Recall | F1 | ROC-AUC | PR-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Apenas atraso observado de pelo menos 30 dias** | 3521 | 0.6091 | 0.3243 | 0.4233 | 0.8302 | 0.4113 | 0.0587 |
| Regra original de 30 dias ou atraso com déficit | 3581 | 0.6031 | 0.3242 | 0.4217 | 0.8287 | 0.4154 | 0.0597 |
| Apenas atraso observado de pelo menos 90 dias | 668 | 0.1111 | 0.0015 | 0.0030 | 0.6835 | 0.0303 | 0.0159 |

As duas rodadas usam 171,628 linhas de treino e 42,907 de teste. O F1 original salvo no notebook era 0,4194. Os resultados da tabela usam a [reprodução do protocolo legado](notebooks/4_reproducao_inadimplencia.ipynb) e calculam ROC-AUC e PR-AUC sobre os scores. A regra de 90 dias na Raw depende da data de pagamento registrada. A Gold Over90 mede saldo no dia 90.

O split original preserva as duplicatas e a convenção de rótulos ausentes do baseline. Essas escolhas limitam a comparação direta com a Gold e com uma avaliação temporal.
