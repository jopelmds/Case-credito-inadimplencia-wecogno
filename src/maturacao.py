"""Seleção de contratos maduros para as targets de inadimplência da Gold."""

import pandas as pd


# Uma regra usa dias corridos ou meses completos, conforme a definição da target.
MATURACAO_TARGETS = {
    "target_over30mob3": (None, 3),
    "target_over30mob6": (None, 6),
    "target_over90mob6": (None, 6),
    "target_ever30mob3": (None, 3),
    "target_ever30mob6": (None, 6),
    "target_ever30": (30, None),
    "target_ever90": (90, None),
    "target_over30": (30, None),
    "target_over90": (90, None),
}


def adicionar_flags_maturacao(base, data_corte):
    """Marca dias corridos e MOB em colunas independentes."""
    datas = base["proxy_data_solicitacao"]
    corte = data_corte if isinstance(data_corte, pd.Series) else pd.Timestamp(data_corte)
    for dias in (30, 90, 180):
        base[f"maturacao_{dias}d"] = datas.add(pd.Timedelta(days=dias)).le(corte).astype("int8")
    for meses in (3, 6):
        base[f"maturacao_mob{meses}"] = datas.add(pd.DateOffset(months=meses)).le(corte).astype("int8")


def listar_targets(base):
    """Lista as targets da base e exige uma regra para cada uma."""
    targets = [coluna for coluna in base if coluna.startswith("target_")]
    sem_regra = [target for target in targets if target not in MATURACAO_TARGETS]
    if sem_regra:
        raise ValueError(f"Targets sem definição de maturação: {sem_regra}")
    return targets


def filtrar_target_madura(base, target, corte):
    """Aplica a flag da target e entrega somente seu rótulo e os dados de entrada."""
    dias, meses = MATURACAO_TARGETS[target]
    datas = base["proxy_data_solicitacao"]
    corte = pd.Timestamp(corte)
    # As flags da Gold usam o corte final. Recalcular para aplicar cortes anteriores.
    if meses is None:
        flag = f"maturacao_{dias}d"
        fim_janela = datas.add(pd.Timedelta(days=dias))
    else:
        flag = f"maturacao_mob{meses}"
        fim_janela = datas.add(pd.DateOffset(months=meses))
    maturou_no_corte = fim_janela.le(corte)
    if flag in base:
        maturou_no_corte &= base[flag].eq(1).fillna(False)
    colunas = [
        coluna for coluna in base
        if coluna == target or not coluna.startswith(("target_", "maturacao_"))
    ]
    return base.loc[maturou_no_corte & base[target].notna(), colunas].copy()


def separar_periodos_maduros(base, target, inicio_oot, fim_oot, corte_oot):
    """Separa treino completo, treino interno, validação e OOT da mesma target."""
    datas = base["proxy_data_solicitacao"]
    corte_pre_oot = inicio_oot - pd.Timedelta(days=1)
    pre_oot = filtrar_target_madura(base.loc[datas.lt(inicio_oot)], target, corte_pre_oot)
    oot = filtrar_target_madura(
        base.loc[datas.between(inicio_oot, fim_oot)], target, corte_oot
    )
    inicio_validacao = pre_oot["proxy_data_solicitacao"].max() - pd.DateOffset(months=3)
    valida = pre_oot["proxy_data_solicitacao"].ge(inicio_validacao)
    validacao = pre_oot.loc[valida]
    treino_interno = filtrar_target_madura(
        pre_oot.loc[~valida], target, inicio_validacao - pd.Timedelta(days=1)
    )
    return pre_oot, treino_interno, validacao, oot
