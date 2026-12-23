from django.db import models
from cloudinary_storage.storage import MediaCloudinaryStorage


# Nomes de apresentação das categorias (corrige grafias antigas guardadas
# na base de dados, ex.: "Brandig" -> "Branding", sem alterar os dados).
CATEGORY_DISPLAY_NAMES = {
    "brandig": "Branding",
    "branding": "Branding",
    "designs": "Design",
    "design": "Design",
    "grafica": "Gráfica",
    "gráfica": "Gráfica",
    "livros": "Livros",
}

# Descrições honestas por categoria. Vivem no código (sem colunas novas
# na base de dados) para o site funcionar sem correr migrações no deploy.
CATEGORY_FALLBACK = {
    "branding": (
        "Projecto de identidade visual: construção da marca e das suas "
        "aplicações, com a galeria a mostrar as peças finais do trabalho.",
        ["Logótipo e identidade visual", "Aplicações da marca", "Peças finais para uso digital e impressão"],
    ),
    "design": (
        "Projecto de design criado por Afonso Penga. A galeria "
        "apresenta as peças finais e as principais aplicações do trabalho.",
        ["Conceito visual", "Peças de design", "Aplicações finais"],
    ),
    "grafica": (
        "Projecto de design gráfico e produção de materiais visuais. "
        "A galeria apresenta as peças finais prontas a usar.",
        ["Materiais gráficos", "Artes finais", "Ficheiros prontos para impressão e digital"],
    ),
    "livros": (
        "Projecto editorial: design e paginação de livro, da capa ao miolo. "
        "A galeria mostra as páginas e peças finais do trabalho.",
        ["Capa", "Paginação e miolo", "Artes finais para impressão"],
    ),
}

# Subtítulos para diferenciar projectos com o mesmo título (ex.: Helpinova)
# conforme a categoria em que foram registados.
TITLE_CATEGORY_SUBTITLES = {
    "helpinova": {
        "branding": "Identidade visual",
        "grafica": "Materiais gráficos",
        "design": "Design digital",
    },
}


def _category_key(name):
    key = (name or "").strip().lower()
    if key == "brandig":
        return "branding"
    if key in ("designs",):
        return "design"
    if key in ("gráfica",):
        return "grafica"
    return key


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)

    @property
    def display_name(self):
        return CATEGORY_DISPLAY_NAMES.get(
            (self.name or "").strip().lower(), self.name
        )

    def __str__(self):
        return self.name


class Project(models.Model):
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name='projects'
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def display_subtitle(self):
        by_category = TITLE_CATEGORY_SUBTITLES.get(
            (self.title or "").strip().lower(), {}
        )
        return by_category.get(_category_key(self.category.name), "")

    @property
    def display_description(self):
        fallback = CATEGORY_FALLBACK.get(_category_key(self.category.name))
        if fallback:
            return fallback[0]
        return (
            "Projecto criado por Afonso Penga. A galeria apresenta "
            "as peças finais do trabalho."
        )

    @property
    def deliverables_list(self):
        fallback = CATEGORY_FALLBACK.get(_category_key(self.category.name))
        return list(fallback[1]) if fallback else []

    def __str__(self):
        return self.title


class ProjectImage(models.Model):
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE, related_name='images'
    )
    # FORÇAR o storage do Cloudinary directamente no campo
    image = models.ImageField(
        upload_to='projects/',
        storage=MediaCloudinaryStorage(),
    )

    def __str__(self):
        return f"Imagem de {self.project.title}"
