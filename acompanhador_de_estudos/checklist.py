from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from .models import Conteudo, Materiais, Questoes


@require_POST
def atualizar_checklist(request, tipo, pk):
    modelo = {"material": Materiais, "questao": Questoes, "conteudo": Conteudo}.get(tipo)
    if modelo is None:
        raise Http404

    concluido = request.POST.get("concluido")
    if concluido not in ("true", "false"):
        return JsonResponse({"erro": "Marcação inválida."}, status=400)

    item = get_object_or_404(modelo, pk=pk)
    item.concluido = concluido == "true"
    item.save(update_fields=["concluido"])
    return JsonResponse({"finalizado": item.assunto.finalizado})
