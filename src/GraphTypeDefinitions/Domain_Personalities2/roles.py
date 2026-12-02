# Role, které smí volat mutace domény Personalities2.
# Názvy rolí existují v UG (tabulka roletypes). Kdo přesně co smí, je doménové
# rozhodnutí – TODO: potvrdit se zadavatelem.

# číselníky typů (stromy) mění jen administrátor
CATALOG_EDIT_ROLES = ["administrátor"]

# kontakty a zaměstnání: administrátor, nebo sám uživatel nad vlastním záznamem
# (rbacobject_id záznamu = user_id, role "já" je role uživatele nad sebou samým)
PERSONAL_DATA_EDIT_ROLES = ["administrátor", "já"]
