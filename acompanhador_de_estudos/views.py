from django.shortcuts import render
from .models import *


def index(request):
    assuntos = Assuntos.objects.all()
    materiais = []
    questoes = []
    for elemento in assuntos:
        material =  Materiais.objects.filter(assunto = elemento)
        materiais.append(material)
        questao = Questoes.objects.filter(assunto = elemento)

        questoes.append(questao)
    context = {
        'assuntos':assuntos,
        'materiais':materiais,
        'questoes': questoes
    }

    return render(request, 'acompanhador_de_estudos/index.html', context)

