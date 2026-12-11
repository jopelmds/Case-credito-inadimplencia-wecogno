"""Regras compartilhadas para avaliar parcelas de um contrato."""
import pandas as pd

CHAVES = ["id_cliente", "id_contrato"]
CHAVES_PARCELA = CHAVES + ["numero_parcela"]
chaves_over90 = CHAVES_PARCELA
CENARIOS = {"com_minimo": True, "sem_minimo": False}

REGRAS = {
    "Over30Mob3": ("over", 30, 3),
    "Over30Mob6": ("over", 30, 6),
    "Over90Mob6": ("over", 90, 6),
    "Ever30Mob3": ("ever", 30, 3),
    "Ever30Mob6": ("ever", 30, 6),
    "Ever30": ("ever", 30, None),
    "Ever90": ("ever", 90, None),
    "Over30": ("evento_atraso", 30, None),
    "Over90": ("evento_atraso", 90, None)
}

def calcular_evento_atraso(parcelas, pagamentos, com_minimo, dias):
    """Calcular o saldo no dia do evento de atraso."""
    colunas = chaves_over90 + ["data_prevista_pagamento", "valor_previsto_parcela"]
    evento = parcelas.loc[parcelas["valor_previsto_parcela"].gt(0), colunas].copy()
    evento["dia_90"] = evento["data_prevista_pagamento"] + pd.Timedelta(days=dias)
    historico = pagamentos.merge(
        evento[chaves_over90 + ["dia_90"]], on=chaves_over90, validate="many_to_one"
    )
    antes_do_dia_90 = historico["data_real_pagamento"].lt(historico["dia_90"])
    pago_antes = (
        historico.loc[antes_do_dia_90].groupby(chaves_over90)["valor_pago_parcela"]
        .sum().rename("pago_antes_dia_90")
    )
    pago_sem_data = (
        historico.loc[historico["data_real_pagamento"].isna()]
        .groupby(chaves_over90)["valor_pago_parcela"].sum().rename("pago_sem_data")
    )
    evento = evento.join(pago_antes, on=chaves_over90).join(pago_sem_data, on=chaves_over90)
    evento["saldo_dia_90"] = (
        evento["valor_previsto_parcela"] - evento["pago_antes_dia_90"].fillna(0)
    ).round(8)
    piso = 1 if com_minimo else 0
    positivo = evento["saldo_dia_90"].ge(piso) if com_minimo else evento["saldo_dia_90"].gt(piso)
    # Pagamento sem data só torna o evento indefinido se puder mudar o rótulo.
    menor_saldo_possivel = (evento["saldo_dia_90"] - evento["pago_sem_data"].fillna(0)).round(8)
    pode_quitar = menor_saldo_possivel.lt(piso) if com_minimo else menor_saldo_possivel.le(piso)
    incerto = positivo & pode_quitar
    evento["evento_over90"] = positivo.astype("boolean").mask(incerto)
    return evento[chaves_over90 + ["dia_90", "saldo_dia_90", "evento_over90"]].rename(columns={
        "dia_90": f"dia_{dias}", "saldo_dia_90": f"saldo_dia_{dias}", "evento_over90": f"evento_over{dias}",
    })


def agregar_evento_atraso(parcelas, chaves_grupo, corte, dias=90):
    dia_evento, indicador = f"dia_{dias}", f"evento_over{dias}"
    elegiveis = parcelas.loc[parcelas[dia_evento].le(corte), chaves_grupo + [indicador]].copy()
    elegiveis["indefinida"] = elegiveis[indicador].isna()
    resumo = elegiveis.groupby(chaves_grupo).agg(
        positivo=(indicador, "any"), tem_indefinida=("indefinida", "any")
    )
    return resumo["positivo"].where(resumo["positivo"] | ~resumo["tem_indefinida"], pd.NA).astype("boolean")


def resumir_pagamentos_no_corte(parcelas, corte, pagamentos):
    """Reconstituir o valor pago e a quitacao observavel por parcela."""
    consultas = parcelas[CHAVES_PARCELA + ["valor_previsto_parcela"]].reset_index(drop=True)
    consultas["corte"] = corte.to_numpy()
    consultas["_linha"] = consultas.index
    eventos = consultas.merge(
        pagamentos[CHAVES_PARCELA + ["data_real_pagamento", "valor_pago_parcela"]],
        on=CHAVES_PARCELA,
    )
    eventos = eventos.loc[eventos["data_real_pagamento"].le(eventos["corte"])]
    diario = eventos.groupby(["_linha", "data_real_pagamento"], as_index=False).agg(
        pago=("valor_pago_parcela", "sum"),
        previsto=("valor_previsto_parcela", "first"),
    )
    grupos = diario.groupby("_linha")
    saldo = (diario["previsto"] - grupos["pago"].cumsum()).round(2)
    quitada = saldo.le(0) & diario["previsto"].gt(0)
    cruza_quitacao = quitada & ~quitada.groupby(diario["_linha"]).shift(fill_value=False)
    quitacao = diario.loc[cruza_quitacao].groupby("_linha")["data_real_pagamento"].max()
    quitacao = quitacao.where(quitada.groupby(diario["_linha"]).last().reindex(quitacao.index))
    consultas["total_pago_no_corte"] = consultas["_linha"].map(grupos["pago"].sum()).fillna(0)
    consultas["data_quitacao"] = consultas["_linha"].map(quitacao)
    return consultas[["total_pago_no_corte", "data_quitacao"]].set_axis(parcelas.index)


def avaliar_over_no_corte(parcelas, corte, limite, pagamentos, com_minimo=True):
    """Verificar o atraso e o saldo com pagamentos datados ate o fechamento."""
    previsto = parcelas["valor_previsto_parcela"]
    elegivel = (corte - parcelas["data_prevista_pagamento"]).dt.days.gt(limite) & previsto.gt(0)
    selecionadas = parcelas.loc[elegivel]
    pago = resumir_pagamentos_no_corte(selecionadas, corte.loc[elegivel], pagamentos)
    saldo = (selecionadas["valor_previsto_parcela"] - pago["total_pago_no_corte"]).round(8)
    if com_minimo:
        indicador = saldo.ge(1) & saldo.div(selecionadas["valor_previsto_parcela"]).ge(0.05)
    else:
        indicador = saldo.gt(0)
    return indicador.astype("boolean").reindex(parcelas.index)


def calcular_indicador_contrato(base_parcelas, chaves_grupo, tipo, limite, meses, com_minimo, pagamentos, historico=False):
    corte = base_parcelas["data_observacao"]
    if historico:
        flag = f"maturacao_mob{meses}" if meses else f"maturacao_{limite}d"
        janela_historica = base_parcelas[flag].eq(1)
    else:
        janela_historica = True
    if meses is not None:
        fim_mob = base_parcelas["proxy_data_solicitacao"] + pd.DateOffset(months=meses)
        janela_completa = fim_mob.le(corte)
        corte = fim_mob
    else:
        janela_completa = base_parcelas["proxy_data_solicitacao"].le(corte)

    janela_completa &= janela_historica
    if tipo == "evento_atraso":
        janela_completa &= (corte - base_parcelas["proxy_data_solicitacao"]).dt.days.ge(limite)
        return agregar_evento_atraso(base_parcelas.loc[janela_completa], chaves_grupo, corte, dias=limite)

    vencimento = base_parcelas["data_prevista_pagamento"]
    if tipo == "over":
        indicador = avaliar_over_no_corte(
            base_parcelas.loc[janela_completa], corte.loc[janela_completa], limite, pagamentos, com_minimo
        ).reindex(base_parcelas.index)
        elegivel = janela_completa & indicador.notna()
        por_parcela = base_parcelas.loc[elegivel, chaves_grupo].assign(
            indicador=indicador.loc[elegivel]
        )
        return por_parcela.groupby(chaves_grupo)["indicador"].max()

    elegivel = janela_completa & vencimento.le(corte)
    avaliaveis = base_parcelas.loc[elegivel]
    corte_avaliavel = corte.loc[elegivel]
    quitacao = resumir_pagamentos_no_corte(avaliaveis, corte_avaliavel, pagamentos)["data_quitacao"]
    dias_atraso = (quitacao.fillna(corte_avaliavel) - vencimento.loc[elegivel]).dt.days.clip(lower=0)
    por_parcela = avaliaveis[chaves_grupo].assign(dias_atraso=dias_atraso)
    return por_parcela.groupby(chaves_grupo)["dias_atraso"].sum().ge(limite)


def preparar_parcelas(parc, pagamentos, datas_contrato, com_minimo):
    parcelas = parc[CHAVES_PARCELA + [
        "data_prevista_pagamento", "valor_previsto_parcela", "data_real_pagamento", "deficit",
    ]].copy()
    parcelas = parcelas.loc[parcelas["valor_previsto_parcela"].gt(0)]
    for coluna in ("data_prevista_pagamento", "data_real_pagamento"):
        parcelas[coluna] = pd.to_datetime(parcelas[coluna])
    parcelas = parcelas.merge(datas_contrato, on=CHAVES, validate="many_to_one")
    for dias in (30, 90):
        evento = calcular_evento_atraso(parc, pagamentos, com_minimo, dias)
        parcelas = parcelas.merge(
            evento[CHAVES_PARCELA + [f"dia_{dias}", f"evento_over{dias}"]],
            on=CHAVES_PARCELA, how="left", validate="one_to_one",
        )
    return parcelas
