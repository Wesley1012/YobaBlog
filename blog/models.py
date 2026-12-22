from django.db import models
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from modelcluster.fields import ParentalKey
from modelcluster.contrib.taggit import ClusterTaggableManager
from taggit.models import TaggedItemBase
from wagtail.admin.panels import MultiFieldPanel
from wagtail.models import Page
from wagtail.fields import RichTextField
from wagtail.admin.panels import FieldPanel
from wagtail.search import index


class BlogPageTag(TaggedItemBase):
    content_object = ParentalKey(
        "BlogPage",
        related_name="tagged_items",
        on_delete=models.CASCADE,
    )

class BlogPage(Page):
    main_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    date = models.DateField("Post date")
    intro = models.CharField(max_length=250)
    body = RichTextField(blank=True)

    search_fields = Page.search_fields + [
        index.SearchField("intro"),
        index.SearchField("body"),
    ]

    content_panels = Page.content_panels + [
        FieldPanel("date"),
        FieldPanel("main_image"),   # было ImageChooserPanel("main_image")
        FieldPanel("intro"),
        FieldPanel("body"),
    ]

    tags = ClusterTaggableManager(through=BlogPageTag, blank=True)

    content_panels = Page.content_panels + [
        MultiFieldPanel([
            FieldPanel("date"),
            FieldPanel("tags"),
        ], heading="Информация о статье"),
        FieldPanel("main_image"),
        FieldPanel("intro"),
        FieldPanel("body"),
    ]

    def get_related_posts(self, limit=3):
        """Похожие статьи по общим тегам, максимум limit штук."""
        tag_ids = self.tags.all().values_list("id", flat=True)
        if not tag_ids:
            return BlogPage.objects.none()

        return (
            BlogPage.objects.live()
            .public()
            .filter(tags__id__in=tag_ids)
            .exclude(pk=self.pk)
            .annotate(shared_tags=Count("tags"))
            .order_by("-shared_tags", "-first_published_at")
            .distinct()[:limit]
        )



class BlogIndexPage(Page):
    intro = RichTextField(blank=True)

    content_panels = Page.content_panels + [
        FieldPanel("intro"),
    ]

    cover_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    hero_title = models.CharField(max_length=200, blank=True)
    hero_subtitle = models.CharField(max_length=300, blank=True)
    cta_text = models.CharField(max_length=80, blank=True)
    cta_link = models.CharField(max_length=255, blank=True)

    content_panels = Page.content_panels + [
        FieldPanel("intro"),
        MultiFieldPanel(
            [
                FieldPanel("cover_image"),
                FieldPanel("hero_title"),
                FieldPanel("hero_subtitle"),
                FieldPanel("cta_text"),
                FieldPanel("cta_link"),
            ],
            heading="Hero-секция",
        ),
    ]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        all_posts = self.get_children().live().order_by("-first_published_at")
        paginator = Paginator(all_posts, 9)
        page = request.GET.get("page")
        try:
            posts = paginator.page(page)
        except PageNotAnInteger:
            posts = paginator.page(1)
        except EmptyPage:
            posts = paginator.page(paginator.num_pages)
        context["blogpages"] = posts
        return context

class BlogTagIndexPage(Page):
    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        tag = request.GET.get("tag")
        blogpages = BlogPage.objects.filter(tags__name=tag).live().public()
        context["blogpages"] = blogpages
        context["tag"] = tag
        return context