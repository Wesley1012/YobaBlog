from django import template
from blog.models import BlogPage

register = template.Library()

@register.inclusion_tag("blog/includes/sidebar.html", takes_context=True)
def blog_sidebar(context, limit=5):
    latest_posts = BlogPage.objects.live().public().order_by("-first_published_at")[:limit]
    # Собираем все теги из опубликованных статей
    all_tags = {}
    for post in BlogPage.objects.live().public():
        for tag in post.tags.all():
            all_tags[tag.name] = all_tags.get(tag.name, 0) + 1
    # Сортируем по частоте
    sorted_tags = sorted(all_tags.items(), key=lambda x: -x[1])
    return {
        "latest_posts": latest_posts,
        "tags": sorted_tags,
        "request": context.get("request"),
    }