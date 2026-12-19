from django.shortcuts import render
from django.views.generic import ListView
from .models import *


class IndexListView(ListView):
    model = Assuntos
    template_name = 'index.html'
    context_object_name = 'assunto'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['questoes'] = Questoes.objects.filter(assunto = self.object)
        context['materiais'] = Materiais.objects.filter(assunto = self.object)

        return context