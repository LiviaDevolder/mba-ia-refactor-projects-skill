from src.utils.constants import FAIXAS_DE_DESCONTO


def calcular_desconto(faturamento):
    return next((faturamento * taxa for minimo, taxa in FAIXAS_DE_DESCONTO if faturamento > minimo), 0)


class RelatorioController:
    def __init__(self, pedidos):
        self._pedidos = pedidos

    def vendas(self):
        resumo = self._pedidos.resumo_de_vendas()
        faturamento, total_pedidos = resumo["faturamento"], resumo["total_pedidos"]
        desconto = calcular_desconto(faturamento)
        return {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento - desconto, 2),
            "pedidos_pendentes": resumo["pendentes"],
            "pedidos_aprovados": resumo["aprovados"],
            "pedidos_cancelados": resumo["cancelados"],
            "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
        }
