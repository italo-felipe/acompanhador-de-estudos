from urllib.parse import urlsplit

from django.db.models import F, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods

from .models import Assuntos, Referencia, Tempo


def salvar_tempo(request):
    try:
        segundos = int(request.POST["segundos"])
        pk = int(request.POST["id"])
    except (KeyError, ValueError):
        return JsonResponse({"erro": "Informe o assunto e o tempo."}, status=400)
    if not 0 <= segundos <= 2147483647 or not 1 <= pk < 2**63:
        return JsonResponse({"erro": "Tempo ou assunto inválido."}, status=400)

    assunto = get_object_or_404(Assuntos, pk=pk)
    tempos = Tempo.objects.filter(assunto=assunto)
    tempo = tempos.first()
    if tempo is None:
        Tempo.objects.create(assunto=assunto, segundos=segundos)
    else:
        tempos.filter(pk=tempo.pk).update(segundos=F("segundos") + segundos)
    return JsonResponse({"total": tempos.aggregate(total=Sum("segundos"))["total"]})


def recurso(item):
    # Os cadastros anteriores ao plano podem conter texto no lugar de uma URL.
    try:
        destino = urlsplit(getattr(item, "link", ""))
        item.url = item.link if destino.scheme in ("http", "https") and destino.hostname else ""
    except ValueError:
        item.url = ""
    return item


@require_http_methods(["GET", "POST"])
def index(request):
    if request.method == "POST":
        return salvar_tempo(request)

    pessoal = request.GET.get("grupo") == "pessoal"
    assuntos = Assuntos.objects.filter(ordem_plano__isnull=pessoal).order_by(
        "ordem_plano", "pk"
    ).prefetch_related("materiais_set", "questoes_set", "conteudos", "tempo_set")
    grupos = {"Meus assuntos": []} if pessoal else {"Pré-Posniak": [], "Aprofundamento": []}
    for a in assuntos:
        if pessoal:
            a.numero = len(grupos["Meus assuntos"]) + 1
            a.fase = "Meus assuntos"
            a.unidade = "Assunto"
        else:
            a.numero = (a.ordem_plano - 1) % 10 + 1
            a.fase = "Pré-Posniak" if a.ordem_plano <= 10 else "Aprofundamento"
            a.unidade = "Semana" if a.ordem_plano <= 10 else "Etapa"
        grupos[a.fase].append(a)
        a.tempo = sum(t.segundos for t in a.tempo_set.all())
        a.topicos = [c for c in a.conteudos.all() if not c.pratica]
        a.materiais = [recurso(m) for m in a.materiais_set.all()]
        a.questoes = [recurso(q) for q in a.questoes_set.all()]
        a.pratica = [c for c in a.conteudos.all() if c.pratica]

    return render(request, "acompanhador_de_estudos/index.html", {
        "pessoal": pessoal,
        "assuntos": assuntos,
        "grupos": grupos,
        "referencias": [] if pessoal else [recurso(r) for r in Referencia.objects.order_by("pk")],
    })
