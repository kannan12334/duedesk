from django.db import migrations

DEFAULT_CATEGORIES = [
    ("Subscriptions", "🎬", "#8b5cf6"),
    ("Gym & Fitness", "💪", "#f97316"),
    ("Electricity", "⚡", "#eab308"),
    ("Water", "💧", "#06b6d4"),
    ("Internet", "🌐", "#3b82f6"),
    ("Mobile & Phone", "📱", "#6366f1"),
    ("Insurance", "🛡️", "#10b981"),
    ("Rent & Housing", "🏠", "#ec4899"),
    ("Loan & EMI", "🏦", "#ef4444"),
    ("Education", "🎓", "#14b8a6"),
    ("Gas & Fuel", "🔥", "#f59e0b"),
    ("Cloud & Software", "💻", "#a855f7"),
    ("Healthcare", "🏥", "#22c55e"),
    ("Other", "✨", "#64748b"),
]


def add_categories(apps, schema_editor):
    Category = apps.get_model("expenses", "Category")
    for name, icon, color in DEFAULT_CATEGORIES:
        Category.objects.get_or_create(name=name, defaults={"icon": icon, "color": color})


class Migration(migrations.Migration):

    dependencies = [
        ("expenses", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(add_categories, migrations.RunPython.noop),
    ]