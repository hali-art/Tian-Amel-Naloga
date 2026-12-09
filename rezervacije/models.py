from datetime import time

from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models
from django.core.exceptions import ValidationError


class Storitev(models.Model):
    """Frizerska storitev (npr. striženje, barvanje)."""
    ime = models.CharField('ime', max_length=100, unique=True)
    opis = models.TextField('opis', blank=True)
    cena = models.DecimalField('cena (€)', max_digits=6, decimal_places=2,
                               validators=[MinValueValidator(0)])
    trajanje = models.PositiveIntegerField('trajanje (min)',
                                           validators=[MinValueValidator(5)])

    class Meta:
        verbose_name = 'storitev'
        verbose_name_plural = 'storitve'
        ordering = ['ime']

    def __str__(self):
        return f'{self.ime} ({self.trajanje} min, {self.cena} €)'


class Frizer(models.Model):
    """Frizer s svojim delovnim časom.

    Polje `uporabnik` je neobvezno: če je izpolnjeno, se frizer lahko
    prijavi in vidi svoj pregled rezervacij (pogled `pregled_frizer`).
    """
    ime = models.CharField('ime', max_length=100)
    uporabnik = models.OneToOneField(User, on_delete=models.SET_NULL,
                                     null=True, blank=True,
                                     related_name='frizer',
                                     verbose_name='uporabniški račun')
    zacetek_dela = models.TimeField('začetek dela', default=time(8, 0))
    konec_dela = models.TimeField('konec dela', default=time(17, 0))

    class Meta:
        verbose_name = 'frizer'
        verbose_name_plural = 'frizerji'
        ordering = ['ime']

    def clean(self):
        if self.zacetek_dela and self.konec_dela and self.zacetek_dela >= self.konec_dela:
            raise ValidationError('Začetek dela mora biti pred koncem dela.')

    def __str__(self):
        return self.ime


class Rezervacija(models.Model):
    """Rezervacija termina: uporabnik pri frizerju za izbrano storitev.

    Termin (datum + ura) je del rezervacije. Prosti termini se ne hranijo
    v bazi, ampak jih pogled `prosti_termini` izračuna iz delovnega časa
    frizerja, trajanja storitve in obstoječih potrjenih rezervacij.
    """
    STATUS_POTRJENA = 'potrjena'
    STATUS_PREKLICANA = 'preklicana'
    STATUSI = [
        (STATUS_POTRJENA, 'Potrjena'),
        (STATUS_PREKLICANA, 'Preklicana'),
    ]

    uporabnik = models.ForeignKey(User, on_delete=models.CASCADE,
                                  related_name='rezervacije',
                                  verbose_name='uporabnik')
    frizer = models.ForeignKey(Frizer, on_delete=models.PROTECT,
                               related_name='rezervacije',
                               verbose_name='frizer')
    storitev = models.ForeignKey(Storitev, on_delete=models.PROTECT,
                                 related_name='rezervacije',
                                 verbose_name='storitev')
    datum = models.DateField('datum')
    ura = models.TimeField('ura')
    status = models.CharField('status', max_length=10, choices=STATUSI,
                              default=STATUS_POTRJENA)
    ustvarjeno = models.DateTimeField('ustvarjeno', auto_now_add=True)

    class Meta:
        verbose_name = 'rezervacija'
        verbose_name_plural = 'rezervacije'
        ordering = ['datum', 'ura']
        indexes = [
            models.Index(fields=['frizer', 'datum']),
        ]
        constraints = [
            # isti frizer ne more imeti dveh potrjenih rezervacij ob isti uri
            models.UniqueConstraint(
                fields=['frizer', 'datum', 'ura'],
                condition=models.Q(status='potrjena'),
                name='unikatna_potrjena_rezervacija_frizerja',
            ),
        ]

    def __str__(self):
        return f'{self.uporabnik} – {self.storitev.ime} pri {self.frizer.ime}, {self.datum} ob {self.ura:%H:%M}'
