from flask import Blueprint, jsonify, request


def criar_blueprint(controller, auth):
    """controller: função que devolve o ProdutoController da requisição atual."""
    bp = Blueprint("produtos", __name__)

    @bp.get("/produtos")
    def listar_produtos():
        return jsonify({"dados": controller().listar(), "sucesso": True})

    @bp.get("/produtos/busca")
    def buscar_produtos():
        produtos = controller().buscar(
            request.args.get("q"),
            request.args.get("categoria"),
            request.args.get("preco_min"),
            request.args.get("preco_max"),
        )
        return jsonify({"dados": produtos, "total": len(produtos), "sucesso": True})

    @bp.get("/produtos/<int:produto_id>")
    def buscar_produto(produto_id):
        return jsonify({"dados": controller().obter(produto_id), "sucesso": True})

    @bp.post("/produtos")
    @auth.exigir_admin
    def criar_produto():
        produto_id = controller().criar(request.get_json(silent=True))
        return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201

    @bp.put("/produtos/<int:produto_id>")
    @auth.exigir_admin
    def atualizar_produto(produto_id):
        controller().atualizar(produto_id, request.get_json(silent=True))
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"})

    @bp.delete("/produtos/<int:produto_id>")
    @auth.exigir_admin
    def deletar_produto(produto_id):
        controller().deletar(produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"})

    return bp
