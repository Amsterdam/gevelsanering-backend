from django.db import models


class ContactPersoon(models.Model):
    email = models.EmailField()
    telefoon = models.CharField(max_length=20)
    voornaam = models.CharField(max_length=255)
    achternaam = models.CharField(max_length=255)
    rol = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.voornaam} {self.achternaam} ({self.email})"

    class Meta:
        verbose_name = "Contactpersoon"
        verbose_name_plural = "Contactpersonen"


class Aannemer(models.Model):
    voornaam = models.CharField(max_length=255)
    achternaam = models.CharField(max_length=255)
    email = models.EmailField()
    telefoon = models.CharField(max_length=20)
    rol = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.voornaam} {self.achternaam} ({self.email})"

    class Meta:
        verbose_name = "Aannemer"
        verbose_name_plural = "Aannemers"


class SaneringsProject(models.Model):
    naam = models.CharField(max_length=255)
    contactpersoon = models.ForeignKey(ContactPersoon, on_delete=models.PROTECT)
    aanmaakdatum = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.naam

    class Meta:
        verbose_name = "Saneringsproject"
        verbose_name_plural = "Saneringsprojecten"


class UitvoeringsProject(models.Model):
    naam = models.CharField(max_length=255)
    saneringsproject = models.ForeignKey(SaneringsProject, on_delete=models.PROTECT)
    contactpersoon = models.ForeignKey(
        ContactPersoon, on_delete=models.PROTECT, null=True, blank=True
    )
    aannemer = models.ForeignKey(
        Aannemer, on_delete=models.PROTECT, null=True, blank=True
    )
    aanmaakdatum = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.saneringsproject} - uitvoeringsproject {self.pk}"

    class Meta:
        verbose_name = "Uitvoeringsproject"
        verbose_name_plural = "Uitvoeringsprojecten"


## Koppelingen
class SaneringsAdres(models.Model):
    sanerings_project = models.ForeignKey(SaneringsProject, on_delete=models.CASCADE)
    adres = models.ForeignKey("adres.Address", on_delete=models.PROTECT)
    status = models.CharField(max_length=255)  # TODO choices?

    def __str__(self):
        return f"{self.sanerings_project} - {self.adres}"

    class Meta:
        verbose_name = "Saneringsadres"
        verbose_name_plural = "Saneringsadressen"


# Een adres zit normaalgesproken maar in 1 uitvoeringsproject. Toch voorzie ik dat als er iets misloopt bij
# de uitvoering, dat een adres nogmaals kan worden toegevoegd aan een 2e uitvoeringsproject.
# (1e uitvoering krijgt dan een speciale status)
# Daarom is UitvoeringsAdres een los model, apart van SaneringsAdres.
class UitvoeringsAdres(models.Model):
    uitvoerings_project = models.ForeignKey(UitvoeringsProject, on_delete=models.CASCADE)
    sanerings_adres = models.ForeignKey(SaneringsAdres, on_delete=models.CASCADE)
    status = models.CharField(max_length=255)  # TODO choices?

    def __str__(self):
        return f"{self.uitvoerings_project} - {self.sanerings_adres.adres}"

    class Meta:
        verbose_name = "Uitvoeringsadres"
        verbose_name_plural = "Uitvoeringsadressen"
