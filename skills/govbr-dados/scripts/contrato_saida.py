"""Helper compartilhado do contrato semântico de saída (nucleo/contrato-saida.md).

Todo script do núcleo que verifica algo monta a saída com montar_saida() e
decide o código de saída com decidir_exit(). Regra central: código 0 nunca
é, isoladamente, autorização para usar um resultado; antes de usar, o
responsável confere verification_status, coverage_status e blocking_issues.

Modos:
  diagnostico  exit 0 mesmo com verificações pendentes, desde que cada
               pendência esteja declarada em blocking_issues com next_action.
  estrito      controles obrigatórios não verificados, resultados
               incompletos ou falhas materiais devolvem exit diferente de 0.

Uso (o script fica no mesmo diretório que este módulo, nas skills também):
    import contrato_saida
    resultado = contrato_saida.montar_saida(
        execution_status="concluido", validation_status="valido",
        verification_status="verificado", coverage_status="completa",
        dados={"total": 3})
    raise SystemExit(contrato_saida.imprimir(resultado, modo=args.modo))
"""
import json

EXECUTION_STATUS = ("concluido", "concluido_com_pendencias", "falhou", "bloqueado")
VALIDATION_STATUS = ("valido", "invalido", "nao_aplicavel", "nao_verificado")
VERIFICATION_STATUS = ("verificado", "parcialmente_verificado", "divergente",
                       "nao_verificado", "nao_encontrado", "erro", "nao_aplicavel")
COVERAGE_STATUS = ("completa", "parcial", "inexistente", "desconhecida")
MODOS = ("diagnostico", "estrito")

# Estados de verificação que, no modo estrito, impedem o uso do resultado.
# Verificação parcial conta como não concluída: "parcialmente_verificado"
# não é "verificado", e o portão estrito só deixa passar o que foi
# verificado e coberto (nucleo/contrato-saida.md).
_VERIFICACAO_BLOQUEANTE = ("parcialmente_verificado", "divergente", "nao_verificado",
                           "nao_encontrado", "erro")
_COBERTURA_BLOQUEANTE = ("parcial", "inexistente")


def montar_saida(*, execution_status="concluido", validation_status="nao_aplicavel",
                 verification_status="nao_aplicavel", coverage_status="desconhecida",
                 blocking_issues=None, next_action="", dados=None):
    """Monta o dicionário de saída do contrato. `dados` traz os campos
    próprios do script; os campos do contrato nunca são sobrescritos por ele."""
    for campo, valor, vocabulario in (
            ("execution_status", execution_status, EXECUTION_STATUS),
            ("validation_status", validation_status, VALIDATION_STATUS),
            ("verification_status", verification_status, VERIFICATION_STATUS),
            ("coverage_status", coverage_status, COVERAGE_STATUS)):
        if valor not in vocabulario:
            raise ValueError(f"{campo}_invalido: {valor}")
    pendencias = list(blocking_issues or [])
    if pendencias and not next_action:
        next_action = "Resolver as pendências listadas em blocking_issues antes de usar o resultado."
    saida = {
        "execution_status": execution_status,
        "validation_status": validation_status,
        "verification_status": verification_status,
        "coverage_status": coverage_status,
        "blocking_issues": pendencias,
        "next_action": next_action,
    }
    for chave, valor in (dados or {}).items():
        if chave not in saida:
            saida[chave] = valor
    # "ok" é conveniência e compatibilidade; nunca é autorização de uso.
    saida["ok"] = (execution_status == "concluido" and not pendencias
                   and validation_status not in ("invalido", "nao_verificado")
                   and verification_status not in _VERIFICACAO_BLOQUEANTE
                   and coverage_status not in ("inexistente",))
    return saida


def decidir_exit(resultado, modo="estrito", *, exigir_verificacao=True, exigir_cobertura=True):
    """Devolve o código de saída. No modo diagnóstico, 0 quando o script
    executou e declarou as pendências; no modo estrito, diferente de 0
    quando há pendência, falha de execução, validade ou verificação
    obrigatória não concluída — o que inclui verificação parcial
    ("parcialmente_verificado") —, ou cobertura incompleta exigida."""
    if modo not in MODOS:
        raise ValueError(f"modo_invalido: {modo}")
    if resultado.get("execution_status") in ("falhou", "bloqueado"):
        return 1
    if modo == "diagnostico":
        # Só sai 0 com pendências declaradas; sem next_action, não é diagnóstico.
        if resultado.get("blocking_issues") and not resultado.get("next_action"):
            return 1
        return 0
    if resultado.get("blocking_issues"):
        return 1
    if resultado.get("validation_status") in ("invalido", "nao_verificado"):
        return 1
    if exigir_verificacao and resultado.get("verification_status") in _VERIFICACAO_BLOQUEANTE:
        return 1
    if exigir_cobertura and resultado.get("coverage_status") in _COBERTURA_BLOQUEANTE:
        return 1
    if resultado.get("execution_status") != "concluido":
        return 1
    return 0


def imprimir(resultado, modo="estrito", **opcoes):
    """Imprime a saída em JSON e devolve o código de saída."""
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return decidir_exit(resultado, modo, **opcoes)
