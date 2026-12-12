from django.core.management.base import BaseCommand

from apps.service_catalog.models import ServiceItem

INITIAL_SERVICE_ITEMS = [
    {
        "name": "Remorquage plateau",
        "description": "Transport sécurisé du véhicule en panne vers le garage ou l'adresse choisie.",
        "category": "TOWING",
        "icon": "truck",
        "is_active": True,
    },
    {
        "name": "Dépannage batterie & démarrage",
        "description": "Diagnostic rapide, booster 12V/24V et remplacement de batterie sur place.",
        "category": "BATTERY",
        "icon": "battery-charging",
        "is_active": True,
    },
    {
        "name": "Changement & réparation de pneu",
        "description": "Montage de roue de secours, réparation crevaison ou remorquage vers station.",
        "category": "TIRE",
        "icon": "disc",
        "is_active": True,
    },
    {
        "name": "Livraison de carburant",
        "description": "Ravitaillement d'urgence (essence ou gasoil) en cas de panne sèche.",
        "category": "FUEL",
        "icon": "fuel",
        "is_active": True,
    },
    {
        "name": "Diagnostic mécanique sur place",
        "description": "Lecture valise OBD-II et inspection moteur avant prise en charge.",
        "category": "ENGINE",
        "icon": "wrench",
        "is_active": True,
    },
    {
        "name": "Extraction & treuillage",
        "description": "Sortie de fossé, parking souterrain ou terrain difficile par treuil.",
        "category": "TOWING",
        "icon": "anchor",
        "is_active": True,
    },
]


class Command(BaseCommand):
    help = "Seed initial DepanneGo service catalog items idempotently."

    def handle(self, *args, **options):
        created_count = 0
        for item_data in INITIAL_SERVICE_ITEMS:
            _, created = ServiceItem.objects.get_or_create(
                name=item_data["name"],
                defaults={
                    "description": item_data["description"],
                    "category": item_data["category"],
                    "icon": item_data["icon"],
                    "is_active": item_data["is_active"],
                },
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Service catalog seed complete ({created_count} created, "
                f"{len(INITIAL_SERVICE_ITEMS) - created_count} already present)."
            )
        )
