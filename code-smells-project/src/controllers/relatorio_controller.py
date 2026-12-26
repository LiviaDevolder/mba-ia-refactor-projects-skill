from src.utils.constants import FAIXAS_DESCONTO, STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE
from src.utils.numbers import finito


def calcular_desconto(faturamento):
    return next((faturamento * taxa for minimo, taxa in FAIXAS_DESCONTO if faturamento > minimo), 0)


class RelatorioController:
    def __init__(self, relatorios):
        self.relatorios = relatorios

    def vendas(self):
        resumo = self.relatorios.resumo_por_status()
        total_pedidos = sum(quantidade for quantidade, _ in resumo.values())
        faturamento = sum(total for _, total in resumo.values())
        desconto = calcular_desconto(faturamento)

        def quantos(status):
            return resumo.get(status, (0, 0))[0]

        return {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": finito(faturamento, 2),
            "desconto_aplicavel": finito(desconto, 2),
            "faturamento_liquido": finito(faturamento - desconto, 2),
            "pedidos_pendentes": quantos(STATUS_PENDENTE),
            "pedidos_aprovados": quantos(STATUS_APROVADO),
            "pedidos_cancelados": quantos(STATUS_CANCELADO),
            "ticket_medio": finito(faturamento / total_pedidos, 2) if total_pedidos else 0,
        }
