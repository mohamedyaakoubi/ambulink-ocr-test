"""Fictitious Tunisian company records, in French and in Arabic.

Every value is invented: names are built from generic words, matricules are random but follow the
official format, and each sheet says it is a fictitious document. Each record carries the three
answers the extractor must find (name, matricule, address) plus distractor fields (phone, RNE
number, capital, dates) that a careless extractor could confuse with them.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass

from ambulink_ocr.matricule import CATEGORY_CODES, KEY_LETTERS, VAT_CODES

# (French, Arabic) pairs so both languages describe the same kind of company.
ROOTS = [
    ("Ennour", "النور"), ("El Amel", "الأمل"), ("Essalem", "السلام"), ("El Wafa", "الوفاء"),
    ("Errahma", "الرحمة"), ("El Hayet", "الحياة"), ("Ettaoufik", "التوفيق"), ("El Fajr", "الفجر"),
    ("Ennajah", "النجاح"), ("Echifa", "الشفاء"), ("El Karama", "الكرامة"), ("Yasmine", "الياسمين"),
    ("Thyna", "ثينة"), ("Kerkennah", "قرقنة"), ("El Ons", "الأنس"), ("Errayhane", "الريحان"),
    ("El Baraka", "البركة"), ("Ezzitouna", "الزيتونة"), ("El Mostakbel", "المستقبل"), ("Ennakhil", "النخيل"),
]
# (French, Arabic inside a name "شركة النور للإسعاف", Arabic on its own for the activity field)
ACTIVITIES = [
    ("Ambulances", "للإسعاف", "الإسعاف"),
    ("Transport Sanitaire", "للنقل الصحي", "النقل الصحي"),
    ("Assistance Médicale", "للمساعدة الطبية", "المساعدة الطبية"),
    ("Secours Médical", "للنجدة الطبية", "النجدة الطبية"),
    ("Services de Santé", "للخدمات الصحية", "الخدمات الصحية"),
]
PREFIXES = [("Société", "شركة"), ("Ets", "مؤسسة"), ("Groupe", "مجمع"), ("Centre", "مركز")]
LEGAL_FORMS = [("SARL", "ش.ذ.م.م"), ("SA", "ش.خ.ا"), ("SUARL", "ش.ش.و.ذ.م.م")]

STREETS = [
    ("Rue Habib Bourguiba", "نهج الحبيب بورقيبة"),
    ("Avenue Farhat Hached", "شارع فرحات حشاد"),
    ("Rue Ibn Khaldoun", "نهج ابن خلدون"),
    ("Avenue Hédi Chaker", "شارع الهادي شاكر"),
    ("Rue Mongi Slim", "نهج المنجي سليم"),
    ("Avenue de la République", "شارع الجمهورية"),
    ("Rue Ali Belhouane", "نهج علي بلهوان"),
    ("Rue Tahar Sfar", "نهج الطاهر صفر"),
    ("Avenue Majida Boulila", "شارع ماجدة بوليلة"),
    ("Rue Abou El Kacem Chebbi", "نهج أبو القاسم الشابي"),
    ("Rue de Palestine", "نهج فلسطين"),
    ("Avenue des Martyrs", "شارع الشهداء"),
]
ROADS = [  # roads written with a kilometre marker instead of a street number
    ("Route de Tunis", "طريق تونس"), ("Route de Gabès", "طريق قابس"),
    ("Route de l'Aéroport", "طريق المطار"), ("Route de Mahdia", "طريق المهدية"),
]
CITIES = [
    ("Sfax", "صفاقس", "3000"), ("Sakiet Ezzit", "ساقية الزيت", "3021"),
    ("Sakiet Eddaier", "ساقية الدائر", "3011"), ("Tunis", "تونس", "1000"),
    ("Ariana", "أريانة", "2080"), ("Sousse", "سوسة", "4000"), ("Monastir", "المنستير", "5000"),
    ("Gabès", "قابس", "6000"), ("Kairouan", "القيروان", "3100"), ("Bizerte", "بنزرت", "7000"),
    ("Nabeul", "نابل", "8000"), ("Mahdia", "المهدية", "5100"), ("Gafsa", "قفصة", "2100"),
    ("Médenine", "مدنين", "4100"),
]


@dataclass
class Record:
    lang: str            # "fr" or "ar"
    name: str
    matricule: str       # canonical form, 1234567/K/A/M/000
    matricule_shown: str  # as printed on the sheet (separators vary)
    address_line1: str
    address_line2: str
    address: str         # the answer: both lines joined
    phone: str
    rne: str
    capital: str
    created: str
    activity: str

    def truth(self) -> dict:
        return {"company_name": self.name, "matricule_fiscal": self.matricule, "address": self.address}

    def to_dict(self) -> dict:
        return asdict(self)


def random_matricule(rng: random.Random) -> tuple[str, str]:
    number = f"{rng.randrange(0, 10**7):07d}"
    key = rng.choice(KEY_LETTERS)
    vat = rng.choice(VAT_CODES)
    category = "M" if rng.random() < 0.85 else rng.choice(CATEGORY_CODES)
    branch = "000" if rng.random() < 0.8 else f"{rng.randrange(1, 6):03d}"
    canonical = f"{number}/{key}/{vat}/{category}/{branch}"
    shown = rng.choice([
        canonical,
        f"{number}{key}/{vat}/{category}/{branch}",
        f"{number} {key} {vat} {category} {branch}",
        f"{number}/{key} {vat} {category}/{branch}",
    ])
    return canonical, shown


def make_record(rng: random.Random, lang: str) -> Record:
    i_root = rng.randrange(len(ROOTS))
    i_act = rng.randrange(len(ACTIVITIES))
    i_pre = rng.randrange(len(PREFIXES))
    i_form = rng.randrange(len(LEGAL_FORMS))
    city_fr, city_ar, postcode = rng.choice(CITIES)
    matricule, shown = random_matricule(rng)

    if rng.random() < 0.75:
        street_fr, street_ar = rng.choice(STREETS)
        num = rng.randint(1, 180)
        line1_fr, line1_ar = f"{num}, {street_fr}", f"{num} {street_ar}"
    else:
        road_fr, road_ar = rng.choice(ROADS)
        km = rng.choice(["2", "3.5", "4", "5", "7", "10.5"])
        line1_fr, line1_ar = f"{road_fr} Km {km}", f"{road_ar} كلم {km}"

    phone = f"+216 {rng.choice(['74', '73', '71', '75', '98', '55', '22'])} {rng.randint(100, 999)} {rng.randint(100, 999)}"
    rne = f"{rng.randrange(10**6, 10**7)}{rng.choice(KEY_LETTERS)}"
    capital = f"{rng.choice([1, 5, 10, 20, 50, 100])} 000"
    created = f"{rng.randint(1, 28):02d}/{rng.randint(1, 12):02d}/{rng.randint(1998, 2025)}"

    if lang == "fr":
        act = ACTIVITIES[i_act][0]
        name = f"{PREFIXES[i_pre][0]} {act} {ROOTS[i_root][0]} {LEGAL_FORMS[i_form][0]}"
        line2 = f"{postcode} {city_fr}"
        return Record("fr", name, matricule, shown, line1_fr, line2, f"{line1_fr}, {line2}",
                      phone, rne, f"{capital} TND", created, act)

    _, act_in_name, act = ACTIVITIES[i_act]
    name = f"{PREFIXES[i_pre][1]} {ROOTS[i_root][1]} {act_in_name} {LEGAL_FORMS[i_form][1]}"
    line2 = f"{city_ar} {postcode}"
    return Record("ar", name, matricule, shown, line1_ar, line2, f"{line1_ar}، {line2}",
                  phone, rne, f"{capital} دينار", created, act)
