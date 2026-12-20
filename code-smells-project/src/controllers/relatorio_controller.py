"""Relatório de vendas (regra de desconto por faixa de faturamento)."""
from src.models import relatorio_model
from src.utils.constants import desconto_para


class RelatorioController:
    def __init__(self, db):
        self.db = db

    def vendas(self):
        totais = relatorio_model.totais_vendas(self.db)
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
