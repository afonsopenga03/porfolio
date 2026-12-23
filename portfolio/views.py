# views.py

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.mail import send_mail
from django.conf import settings
from django.utils.text import slugify
from django.http import HttpResponse, Http404
from django.db.models import Q
import base64

from .assets_data import CV_AFONSO_PDF_B64, FOTO_AFONSO_JPG_B64

from .models import Category, Project, ProjectImage
from .forms import ProjectForm, ProjectImageFormSet


# Projectos/categorias retirados da montra pública a pedido do Afonso.
# Os dados ficam na base de dados; apenas deixam de ser listados/linkados.
_HIDDEN_TERMS = ("livros", "editorial")



def _visible_projects():
    return Project.objects.exclude(
        Q(slug__icontains="livros")
        | Q(title__icontains="livros")
        | Q(category__slug__icontains="livros")
        | Q(category__name__icontains="livros")
        | Q(category__slug__icontains="editorial")
        | Q(category__name__icontains="editorial")
    )


def _visible_categories():
    return Category.objects.exclude(
        Q(slug__icontains="livros")
        | Q(name__icontains="livros")
        | Q(slug__icontains="editorial")
        | Q(name__icontains="editorial")
    )


def _is_hidden_project(project):
    haystack = " ".join([
        project.slug or "", project.title or "",
        project.category.slug or "", project.category.name or "",
    ]).lower()
    return any(term in haystack for term in _HIDDEN_TERMS)


def index(request):
    category_slug = request.GET.get('category')
    projects = _visible_projects()
    if category_slug:
        projects = projects.filter(category__slug=category_slug)

    categories = _visible_categories()
    return render(request, 'index.html', {
        'projects': projects,
        'categories': categories
    })


def project_detail(request, slug):
    project = get_object_or_404(Project, slug=slug)
    if _is_hidden_project(project):
        raise Http404("Projecto não encontrado.")
    return render(request, 'project_detail.html', {'project': project})


def sobre(request):
    return render(request, "sobre.html")




def contato(request):
    if request.method == 'POST':
        nome = request.POST.get('name')
        email = request.POST.get('email')
        mensagem = request.POST.get('message')

        if nome and email and mensagem:
            try:
                send_mail(
                    f'Mensagem de {nome} - Contacto do site',
                    f'Nome: {nome}\nE-mail: {email}\n\nMensagem:\n{mensagem}',
                    settings.DEFAULT_FROM_EMAIL,
                    [getattr(settings, 'CONTACT_EMAIL', 'afonsopenga@outlook.com')],
                    fail_silently=False,
                )
                messages.success(request, 'Mensagem enviada com sucesso!')
            except Exception as e:
                messages.error(request, f'Erro ao enviar: {e}')
        else:
            messages.error(request, 'Todos os campos são obrigatórios.')
        return redirect('contato')

    return redirect('/#contato')


def projetos(request):
    context = {
        'projects': _visible_projects().order_by('-created_at'),
        'categories': _visible_categories(),
    }
    return render(request, 'projetos.html', context)


def trabalhos(request):
    return render(request, 'trabalhos.html')


@staff_member_required(login_url='admin:login')
def dashboard(request, project_id=None):
    instance = get_object_or_404(Project, id=project_id) if project_id else None

    if request.method == 'POST':
        form = ProjectForm(request.POST, instance=instance)
        # IMPORTANTE: Só passa instance se existir
        formset = ProjectImageFormSet(
            request.POST, request.FILES,
            instance=instance if instance else Project()
        )

        if form.is_valid():
            project = form.save()

            # Re-vincular o formset ao projeto salvo (crucial ao CRIAR)
            formset.instance = project

            if formset.is_valid():
                formset.save()
                action = "atualizado" if instance else "criado"
                messages.success(request, f"Projeto '{project.title}' {action} com sucesso!")
                return redirect('dashboard')
            else:
                messages.error(request, f"Erro nas imagens: {formset.errors}")
        else:
            messages.error(request, "Erro ao salvar. Verifique os campos abaixo.")
    else:
        form = ProjectForm(instance=instance)
        formset = ProjectImageFormSet(instance=instance if instance else Project())

    projects = Project.objects.all().order_by('-created_at')
    return render(request, 'dashboard.html', {
        'form': form,
        'formset': formset,
        'projects': projects,
        'is_editing': bool(instance),
        'project_instance': instance
    })


@staff_member_required(login_url='admin:login')
def delete_project(request, project_id):
    if request.method == 'POST':
        project = get_object_or_404(Project, id=project_id)
        project.delete()
        messages.warning(request, "Projeto removido permanentemente.")
    return redirect('dashboard')


def foto_afonso(request):
    """Serve a foto do Afonso (guardada em base64 em assets_data.py)."""
    response = HttpResponse(
        base64.b64decode(FOTO_AFONSO_JPG_B64), content_type="image/jpeg"
    )
    response["Cache-Control"] = "public, max-age=86400"
    return response


def cv_afonso(request):
    """Serve o CV em PDF do Afonso (guardado em base64 em assets_data.py)."""
    response = HttpResponse(
        base64.b64decode(CV_AFONSO_PDF_B64), content_type="application/pdf"
    )
    response["Content-Disposition"] = 'attachment; filename="cv-afonso-penga.pdf"'
    response["Cache-Control"] = "public, max-age=86400"
    return response
