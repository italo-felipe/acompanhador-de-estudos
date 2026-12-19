import json
from pathlib import Path

import django.db.models.deletion
from django.db import migrations, models


def importar_plano(apps, schema_editor):
    def tabela(nome):
        return apps.get_model("acompanhador_de_estudos", nome).objects.using(schema_editor.connection.alias)

    plano = json.loads(Path(__file__).with_name("icpc_2027.json").read_text(encoding="utf-8"))
    for ordem, bloco in enumerate(plano["assuntos"], start=1):
        assunto, _ = tabela("Assuntos").get_or_create(
            ordem_plano=ordem,
            defaults={chave: bloco[chave] for chave in ("titulo", "periodo", "horas", "meta")},
        )
        tabela("Tempo").get_or_create(assunto=assunto)
        for titulo in bloco["conteudos"]:
            tabela("Conteudo").get_or_create(assunto=assunto, titulo=titulo)
        for titulo, link in bloco["materiais"]:
            tabela("Materiais").get_or_create(assunto=assunto, titulo=titulo, link=link)
        for titulo, link in bloco["questoes"]:
            if link:
                tabela("Questoes").get_or_create(
                    assunto=assunto, titulo=titulo, link=link,
                    defaults={"opcional": "(extra)" in titulo or "(desafio)" in titulo},
                )
            else:
                # Os simulados têm tarefas de prática, sem enunciados específicos.
                tabela("Conteudo").get_or_create(assunto=assunto, titulo=titulo, pratica=True)

    for titulo, link in plano["referencias"]:
        tabela("Referencia").get_or_create(titulo=titulo, link=link)


def retirar_plano(apps, schema_editor):
    banco = schema_editor.connection.alias
    assuntos = apps.get_model("acompanhador_de_estudos", "Assuntos").objects.using(banco)
    assuntos.filter(ordem_plano__range=(1, 20)).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('acompanhador_de_estudos', '0003_checklist'),
    ]

    operations = [
        migrations.CreateModel(
            name='Referencia',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('titulo', models.CharField(max_length=150)),
                ('link', models.URLField()),
            ],
        ),
        migrations.AddField(
            model_name='assuntos',
            name='horas',
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='assuntos',
            name='meta',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='assuntos',
            name='ordem_plano',
            field=models.PositiveSmallIntegerField(blank=True, null=True, unique=True),
        ),
        migrations.AddField(
            model_name='assuntos',
            name='periodo',
            field=models.CharField(blank=True, max_length=50),
        ),
        migrations.AddField(
            model_name='questoes',
            name='opcional',
            field=models.BooleanField(default=False),
        ),
        migrations.CreateModel(
            name='Conteudo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('titulo', models.CharField(max_length=150)),
                ('pratica', models.BooleanField(default=False)),
                ('concluido', models.BooleanField(default=False)),
                ('assunto', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='conteudos', to='acompanhador_de_estudos.assuntos')),
            ],
        ),
        migrations.RunPython(importar_plano, retirar_plano),
    ]
