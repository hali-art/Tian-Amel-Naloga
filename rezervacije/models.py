from django.db import models

# Create your models here.
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Kategorija(models.Model):
    """Kategorija storitev (npr. Moški, Ženske, Otroci, Barvanje)."""

    ime = models.CharField("Ime", max_length=100, unique=True)
    opis = models.TextField("Opis", blank=True)

    class Meta:
        verbose_name = "Kategorija"
        verbose_name_plural = "Kategorije"
        ordering = ["ime"]

    def __str__(self):
        return self.ime


class Storitev(models.Model):
    """Vrsta frizure oziroma storitve, ki jo lahko uporabnik izbere."""

    kategorija = models.ForeignKey(
        Kategorija,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="storitve",
        verbose_name="Kategorija",
    )
    ime = models.CharField("Ime storitve", max_length=150)
    opis = models.TextField("Opis", blank=True)
    cena = models.DecimalField("Cena (€)", max_digits=7, decimal_places=2)
    trajanje = models.DurationField(
        "Trajanje",
        default=timedelta(minutes=30),
        help_text="Format: HH:MM:SS, npr. 00:45:00",
    )
    slika = models.ImageField("Slika", upload_to="storitve/", blank=True, null=True)
    aktivna = models.BooleanField("Aktivna", default=True)

    class Meta:
        verbose_name = "Storitev"
        verbose_name_plural = "Storitve"
        ordering = ["kategorija__ime", "ime"]

    def __str__(self):
        return f"{self.ime} ({self.cena} €)"


class Frizer(models.Model):
    """Frizer, pri katerem si lahko uporabnik rezervira termin."""

    uporabnik = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="frizer_profil",
        verbose_name="Uporabniški račun",
    )
    ime = models.CharField("Ime", max_length=100)
    priimek = models.CharField("Priimek", max_length=100)
    opis = models.TextField("Opis / predstavitev", blank=True)
    telefon = models.CharField("Telefon", max_length=30, blank=True)
    email = models.EmailField("E-pošta", blank=True)
    fotografija = models.ImageField(
        "Fotografija", upload_to="frizerji/", blank=True, null=True
    )
    storitve = models.ManyToManyField(
        Storitev,
        related_name="frizerji",
        blank=True,
        verbose_name="Storitve, ki jih izvaja",
    )
    aktiven = models.BooleanField("Aktiven", default=True)

    class Meta:
        verbose_name = "Frizer"
        verbose_name_plural = "Frizerji"
        ordering = ["priimek", "ime"]

    def __str__(self):
        return f"{self.ime} {self.priimek}"

    @property
    def polno_ime(self):
        return f"{self.ime} {self.priimek}"


class DelovniCas(models.Model):
    """Redni tedenski delovni čas posameznega frizerja."""

    class Dan(models.IntegerChoices):
        PONEDELJEK = 0, "Ponedeljek"
        TOREK = 1, "Torek"
        SREDA = 2, "Sreda"
        CETRTEK = 3, "Četrtek"
        PETEK = 4, "Petek"
        SOBOTA = 5, "Sobota"
        NEDELJA = 6, "Nedelja"

    frizer = models.ForeignKey(
        Frizer,
        on_delete=models.CASCADE,
        related_name="delovni_casi",
        verbose_name="Frizer",
    )
    dan = models.IntegerField("Dan v tednu", choices=Dan.choices)
    od = models.TimeField("Začetek")
    do = models.TimeField("Konec")

    class Meta:
        verbose_name = "Delovni čas"
        verbose_name_plural = "Delovni časi"
        ordering = ["frizer", "dan", "od"]
        constraints = [
            models.UniqueConstraint(
                fields=["frizer", "dan", "od"], name="unikaten_delovni_cas"
            )
        ]

    def clean(self):
        if self.od and self.do and self.od >= self.do:
            raise ValidationError("Začetek mora biti pred koncem delovnega časa.")

    def __str__(self):
        return f"{self.frizer} – {self.get_dan_display()} {self.od:%H:%M}–{self.do:%H:%M}"


class Odsotnost(models.Model):
    """Dopust, bolniška ali druga odsotnost frizerja (termini niso na voljo)."""

    frizer = models.ForeignKey(
        Frizer,
        on_delete=models.CASCADE,
        related_name="odsotnosti",
        verbose_name="Frizer",
    )
    od = models.DateTimeField("Od")
    do = models.DateTimeField("Do")
    razlog = models.CharField("Razlog", max_length=200, blank=True)

    class Meta:
        verbose_name = "Odsotnost"
        verbose_name_plural = "Odsotnosti"
        ordering = ["-od"]

    def clean(self):
        if self.od and self.do and self.od >= self.do:
            raise ValidationError("Začetek odsotnosti mora biti pred koncem.")

    def __str__(self):
        return f"{self.frizer}: {self.od:%d.%m.%Y %H:%M} – {self.do:%d.%m.%Y %H:%M}"


class Rezervacija(models.Model):
    """Rezervacija termina pri frizerju za določeno storitev."""

    class Status(models.TextChoices):
        CAKA = "caka", "Čaka na potrditev"
        POTRJENA = "potrjena", "Potrjena"
        OPRAVLJENA = "opravljena", "Opravljena"
        PREKLICANA = "preklicana", "Preklicana"
        NE_PRISOTEN = "ne_prisoten", "Stranka se ni pojavila"

    stranka = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="rezervacije",
        verbose_name="Stranka",
    )
    frizer = models.ForeignKey(
        Frizer,
        on_delete=models.PROTECT,
        related_name="rezervacije",
        verbose_name="Frizer",
    )
    storitev = models.ForeignKey(
        Storitev,
        on_delete=models.PROTECT,
        related_name="rezervacije",
        verbose_name="Storitev",
    )
    zacetek = models.DateTimeField("Začetek termina")
    konec = models.DateTimeField("Konec termina", editable=False)
    status = models.CharField(
        "Status", max_length=20, choices=Status.choices, default=Status.CAKA
    )
    opomba = models.TextField("Opomba stranke", blank=True)
    cena = models.DecimalField(
        "Cena ob rezervaciji (€)", max_digits=7, decimal_places=2, editable=False
    )
    ustvarjeno = models.DateTimeField("Ustvarjeno", auto_now_add=True)
    posodobljeno = models.DateTimeField("Posodobljeno", auto_now=True)

    class Meta:
        verbose_name = "Rezervacija"
        verbose_name_plural = "Rezervacije"
        ordering = ["zacetek"]
        indexes = [
            models.Index(fields=["frizer", "zacetek"]),
            models.Index(fields=["stranka", "zacetek"]),
        ]

    def __str__(self):
        return (
            f"{self.stranka} – {self.storitev.ime} pri {self.frizer} "
            f"({self.zacetek:%d.%m.%Y %H:%M})"
        )

    def _izracunaj_konec(self):
        return self.zacetek + self.storitev.trajanje

    def clean(self):
        if not (self.zacetek and self.storitev_id and self.frizer_id):
            return

        konec = self._izracunaj_konec()

        if self.zacetek < timezone.now() and not self.pk:
            raise ValidationError("Termina ni mogoče rezervirati v preteklosti.")

        if not self.frizer.storitve.filter(pk=self.storitev_id).exists():
            raise ValidationError("Izbrani frizer te storitve ne izvaja.")

        # Preveri, ali je termin znotraj delovnega časa frizerja
        lokalni_zacetek = timezone.localtime(self.zacetek)
        lokalni_konec = timezone.localtime(konec)
        v_delovnem_casu = self.frizer.delovni_casi.filter(
            dan=lokalni_zacetek.weekday(),
            od__lte=lokalni_zacetek.time(),
            do__gte=lokalni_konec.time(),
        ).exists()
        if lokalni_zacetek.date() != lokalni_konec.date() or not v_delovnem_casu:
            raise ValidationError("Termin je izven delovnega časa frizerja.")

        # Preveri odsotnost
        if self.frizer.odsotnosti.filter(od__lt=konec, do__gt=self.zacetek).exists():
            raise ValidationError("Frizer je v tem času odsoten.")

        # Preveri prekrivanje z drugimi aktivnimi rezervacijami
        prekrivanja = Rezervacija.objects.filter(
            frizer=self.frizer,
            zacetek__lt=konec,
            konec__gt=self.zacetek,
        ).exclude(status__in=[self.Status.PREKLICANA, self.Status.NE_PRISOTEN])
        if self.pk:
            prekrivanja = prekrivanja.exclude(pk=self.pk)
        if prekrivanja.exists():
            raise ValidationError("Ta termin je že zaseden.")

    def save(self, *args, **kwargs):
        self.konec = self._izracunaj_konec()
        if self._state.adding and not self.cena:
            self.cena = self.storitev.cena
        super().save(*args, **kwargs)

    @property
    def je_aktivna(self):
        return self.status in (self.Status.CAKA, self.Status.POTRJENA)