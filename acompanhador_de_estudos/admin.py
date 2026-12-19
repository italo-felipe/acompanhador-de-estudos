from django.contrib import admin

# Register your models here.
from .models import *

admin.site.register(Assuntos)
admin.site.register(Materiais)
admin.site.register(Questoes)
admin.site.register(Tempo)




