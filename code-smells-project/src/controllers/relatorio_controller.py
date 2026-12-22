"""Relatório de vendas com regra de desconto por faixa de faturamento."""
from src.utils.constants import FAIXAS_DESCONTO


def desconto_para(faturamento):
    return next((faturamento * taxa for piso, taxa in FAIXAS_DESCONTO if faturamento > piso), 0)


class RelatorioController:
    def __init__(self, relatorio_model):
        self.relatorios = relatorio_model

    def vendas(self):
        totais = self.relatorios.totais_vendas()
        faturamento = totais["faturamento"]
        total_pedidos = totais["total_pedidos"]
        desconto = desconto_para(faturamento)
        return {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento - desconto, 2),
            "pedidos_pendentes": totais["pendentes"],
            "pedidos_aprovados": totais["aprovados"],
            "pedidos_cancelados": totais["cancelados"],
            "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
        }
